"""Korak 11: pristup C, Claude Sonnet 5.5 bez treniranja (kodni list v2.2 u promptu).

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave):

    python -u src/korak11_llm.py --provjera
    python -u src/korak11_llm.py --nacin a --proba 5
    python -u src/korak11_llm.py --nacin a | tee results/ispis_korak11_a.txt
    python -u src/korak11_llm.py --nacin b --proba 5
    python -u src/korak11_llm.py --nacin b | tee results/ispis_korak11_b.txt
    python -u src/korak11_llm.py --ocijeni | tee results/ispis_korak11.txt

    Tek NAKON koraka 8, usklađivanja testa i python src/korak10_izvoz.py --test:
    python -u src/korak11_llm.py --test | tee results/ispis_korak11_test_pokretanje.txt
    python -u src/korak11_llm.py --ocijeni --test | tee results/ispis_korak11_test.txt

Ključ: datoteka .env u korijenu repozitorija, redak ANTHROPIC_API_KEY=sk-ant-...
(.env je u .gitignore; skripta ključ nikad ne ispisuje).

Ulaz:
- validacija: data/korak10_trainval.csv, samo split = val (116). Skripta odbija datoteku
  ako u njoj ima ijedna testna rečenica.
- test: data/korak10_test.csv, koji nastaje tek nakon koraka 8 (korak10_izvoz.py --test).
- prompt: docs/codebook.md (mora biti verzija 2.2), odjeljci 0, 1, 2 i 5 (sve što određuje
  oznaku vrsta). Odjeljci 3, 4 (područje, upravljanje_konkretno), 6 (Bothra, Barbieri) i
  7 (dnevnik) nisu u promptu. Primjeri u kodnom listu nisu iz testnih grupa.

Model dobiva instituciju, godinu izvješća, prethodnu rečenicu, CILJNU rečenicu i sljedeću
rečenicu, kao Viktoria pri označavanju. Pravilo konteksta iz odjeljka 0 je u promptu.
Izlaz je ograničen na pet oznaka (structured outputs, JSON shema s enum).

Načini (odluka Viktorije 29. 11. 2026.):
  a  bez razmišljanja unaprijed (thinking between_tools), effort low
  b  prilagodljivo razmišljanje (thinking adaptive), effort high
Temperatura se ne može postaviti: Sonnet 5.5 za temperature, top_p i top_k vraća pogrešku
400 (provjera: --provjera). Zato se svaki način pokreće 3 puta (pokretanja 1, 2, 3).

PRAVILO IZBORA (zapisano 29. 11. 2026., PRIJE pokretanja):
- Konačna oznaka rečenice je oznaka koju dobije barem 2 od 3 pokretanja (glasanje većinom);
  ako su sve tri različite, vrijedi oznaka iz pokretanja 1.
- Na test ide način s višim makro F1 glasanja većinom na validaciji; ako je jednak, način s
  višim prosječnim makro F1 tri pokretanja. Na testu se pokreće SAMO odabrani način.

Skripta se smije prekinuti (Ctrl + C) i ponovno pokrenuti: gotove rečenice se preskaču.
Svaki odgovor sprema se odmah u results/korak11/<skup>_<način>_r<pokretanje>.csv.
Cijena se računa iz broja tokena u odgovoru API-ja (cijene i tečaj ispod, bez PDV-a).
"""

import argparse
import csv
import hashlib
import json
import os
import statistics
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
RESULTS = KORIJEN / "results"
MAPA = RESULTS / "korak11"
KODNI_LIST = KORIJEN / "docs" / "codebook.md"
PROMPT_DATOTEKA = RESULTS / "korak11_prompt.txt"

MODEL = "claude-sonnet-5-5"
OZNAKE_VRSTA = ["izvan_opsega", "rizik_upravljanje", "konkretna_primjena", "plan", "opcenita_izjava"]
KRATICE = {"izvan_opsega": "izvan", "rizik_upravljanje": "rizik", "konkretna_primjena": "konkr",
           "plan": "plan", "opcenita_izjava": "opcen"}
NACINI = {
    "a": {"opis": "bez razmišljanja unaprijed (thinking between_tools), effort low",
          "thinking": {"type": "between_tools"}, "effort": "low", "max_tokens": 400},
    "b": {"opis": "prilagodljivo razmišljanje (thinking adaptive), effort high",
          "thinking": {"type": "adaptive"}, "effort": "high", "max_tokens": 16000},
}
POKRETANJA = [1, 2, 3]
# Cijene za Claude Sonnet 5.5 u USD po milijunu tokena (platform.claude.com, 29. 11. 2026.)
CIJENE_USD = {"input": 2.00, "cache_write": 2.50, "cache_read": 0.10, "output": 10.00}
USD_EUR = 0.86          # tečaj 29. 11. 2026. (Wise, srednji tečaj), samo za prikaz
PRAG_MALO_IZVJESCE = 10
RADNIKA = 4             # istodobni upiti
USPOREDBA_VAL = {"pravila v1": 0.494, "distilroberta_recenica": 0.695, "finbert_recenica": 0.698}

# Puni nazivi (iz institutions.csv), da model zna tko je "we".
NAZIVI = {
    "unicredit": "UniCredit", "intesa": "Intesa Sanpaolo", "santander": "Banco Santander",
    "bbva": "BBVA", "bnpparibas": "BNP Paribas", "socgen": "Société Générale", "ing": "ING Group",
    "deutschebank": "Deutsche Bank", "erste": "Erste Group", "rbi": "Raiffeisen Bank International",
    "kbc": "KBC Group", "nordea": "Nordea", "danske": "Danske Bank", "otp": "OTP Bank",
    "nlb": "NLB Group", "allianz": "Allianz", "axa": "AXA", "generali": "Generali",
    "munichre": "Munich Re", "talanx": "Talanx", "nngroup": "NN Group", "asr": "ASR Nederland",
    "ageas": "Ageas", "mapfre": "MAPFRE", "vig": "Vienna Insurance Group", "uniqa": "UNIQA",
    "sampo": "Sampo Group", "pzu": "PZU", "triglav": "Zavarovalnica Triglav", "tryg": "Tryg",
}

UVOD = """Označavaš rečenice iz godišnjih izvješća i izvješća o održivosti europskih banaka i osiguratelja (2021. do 2025.). Svaka rečenica sadrži ključnu riječ o umjetnoj inteligenciji (AI) i izdvojena je automatski iz PDF-a.

Zadatak: CILJNOJ REČENICI dodijeli točno jednu oznaku "vrsta" prema kodnom listu ispod: izvan_opsega, rizik_upravljanje, konkretna_primjena, plan ili opcenita_izjava. Pravila primjenjuj redom kako kodni list kaže. Prethodna i sljedeća rečenica služe samo kao kontekst, prema pravilu konteksta iz odjeljka 0. Oznake "područje" i "upravljanje_konkretno" koje se pojavljuju u primjerima ne određuješ. Odgovori samo JSON-om oblika {"oznaka": "<oznaka>"}.

KODNI LIST (verzija 2.2; odjeljci 0, 1, 2 i 5)

"""

PORUKA = """Institucija: {naziv}
Godina izvješća: {godina}

Prethodna rečenica (kontekst): {prev}

CILJNA REČENICA: {recenica}

Sljedeća rečenica (kontekst): {next}

Odredi oznaku "vrsta" za CILJNU REČENICU."""

FORMAT = {"type": "json_schema",
          "schema": {"type": "object",
                     "properties": {"oznaka": {"type": "string", "enum": OZNAKE_VRSTA}},
                     "required": ["oznaka"],
                     "additionalProperties": False}}


# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

def sustavni_prompt():
    if not KODNI_LIST.exists():
        raise SystemExit("Nema docs/codebook.md. Pokreni skriptu iz korijena repozitorija.")
    tekst = KODNI_LIST.read_text(encoding="utf-8")
    if "Verzija 2.2" not in tekst[:400]:
        raise SystemExit("docs/codebook.md nije verzija 2.2. Javi asistentu.")
    odjeljci, trenutni, ukljuci = [], [], False
    for redak in tekst.splitlines():
        if redak.startswith("## "):
            if ukljuci:
                odjeljci.append("\n".join(trenutni).strip())
            trenutni = [redak]
            ukljuci = redak.startswith(("## 0.", "## 1.", "## 2.", "## 5."))
            continue
        if ukljuci and "ne smiju biti iz testnih grupa" not in redak:
            trenutni.append(redak)
    if ukljuci:
        odjeljci.append("\n".join(trenutni).strip())
    if len(odjeljci) != 4:
        raise SystemExit(f"U kodnom listu nađeno {len(odjeljci)} od 4 odjeljka (0, 1, 2, 5). Javi asistentu.")
    return UVOD + "\n\n".join(odjeljci) + "\n"


def poruka(r):
    def ili_nema(t):
        t = (t or "").strip()
        return t if t else "(nema)"
    return PORUKA.format(naziv=NAZIVI.get(r["institution_id"], r["institution_id"]), godina=r["year"],
                         prev=ili_nema(r.get("prev_sentence")), recenica=r["sentence"].strip(),
                         next=ili_nema(r.get("next_sentence")))


def zapisi_prompt(sustav):
    """Sprema prompt; odbija ako se prompt promijenio nakon prvih pokretanja."""
    sazetak = hashlib.sha256(sustav.encode("utf-8")).hexdigest()
    if PROMPT_DATOTEKA.exists():
        staro = PROMPT_DATOTEKA.read_text(encoding="utf-8")
        if f"sha256: {sazetak}" not in staro:
            raise SystemExit("Prompt se razlikuje od onog u results/korak11_prompt.txt (promijenjen kodni "
                             "list?). Ništa nije pokrenuto. Javi asistentu.")
        return sazetak
    RESULTS.mkdir(exist_ok=True)
    zaglavlje = (f"Korak 11, pristup C. Prompt zapisan {datetime.now():%Y-%m-%d %H:%M}.\n"
                 f"model: {MODEL}\n"
                 + "".join(f"način {k}: {v['opis']}, max_tokens {v['max_tokens']}\n" for k, v in NACINI.items())
                 + "temperatura: ne može se postaviti (Sonnet 5.5 vraća pogrešku 400)\n"
                 + "izlaz: JSON shema, oznaka iz enum " + ", ".join(OZNAKE_VRSTA) + "\n"
                 + f"sha256: {sazetak}\n\n")
    PROMPT_DATOTEKA.write_text(zaglavlje + "===== SUSTAVNI PROMPT =====\n" + sustav
                               + "\n===== PORUKA (predložak) =====\n" + PORUKA + "\n", encoding="utf-8")
    print(f"Prompt zapisan: {PROMPT_DATOTEKA.relative_to(KORIJEN)} (sha256 {sazetak[:12]}...)")
    return sazetak


# ---------------------------------------------------------------------------
# Podaci
# ---------------------------------------------------------------------------

def citaj_csv(put):
    with open(put, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ucitaj_ulaz(skup):
    if skup == "val":
        put = DATA / "korak10_trainval.csv"
        if not put.exists():
            raise SystemExit("Nema data/korak10_trainval.csv. Prvo: python src/korak10_izvoz.py")
        sve = citaj_csv(put)
        if any(r["split"] == "test" for r in sve):
            raise SystemExit("data/korak10_trainval.csv sadrži testne rečenice. Ništa nije pokrenuto.")
        retci = [r for r in sve if r["split"] == "val"]
    else:
        put = DATA / "korak10_test.csv"
        if not put.exists():
            raise SystemExit("--test odbijen: nema data/korak10_test.csv. Test se izvozi tek nakon koraka 8 "
                             "i usklađivanja (python src/korak10_izvoz.py --test).")
        retci = [r for r in citaj_csv(put) if r["split"] == "test"]
    bez = [r["sentence_id"] for r in retci if r["label_vrsta"] not in OZNAKE_VRSTA]
    if bez:
        raise SystemExit(f"{len(bez)} rečenica nema valjanu oznaku (npr. {bez[0]}). Javi asistentu.")
    return retci


def u_promptu_ids(sustav, retci):
    """Rečenice čiji se dio od 60 znakova (barem 40) nalazi doslovno u promptu (dodano 29. 11.)."""
    import re
    prompt = re.sub(r"\s+", " ", sustav).lower()
    nadjene = []
    for r in retci:
        t = re.sub(r"\s+", " ", r["sentence"]).strip().lower()
        dijelovi = [t[i:i + 60] for i in range(0, max(1, len(t) - 59), 30)]
        if any(d in prompt for d in dijelovi if len(d) >= 40):
            nadjene.append(r["sentence_id"])
    return nadjene


def datoteka(skup, nacin, pokretanje):
    return MAPA / f"{skup}_{nacin}_r{pokretanje}.csv"


STUPCI = ["sentence_id", "institution_id", "year", "vel_izvjesca", "label_vrsta", "oznaka_llm",
          "stop_reason", "pokusaja", "input_tokens", "cache_write_tokens", "cache_read_tokens",
          "output_tokens", "trosak_usd", "model", "vrijeme"]


def gotovi(put):
    return {r["sentence_id"]: r for r in citaj_csv(put)} if put.exists() else {}


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

def klijent_api():
    try:
        import anthropic
        from dotenv import load_dotenv
    except ImportError:
        raise SystemExit("Nedostaju paketi. Upiši:  pip install anthropic python-dotenv")
    load_dotenv(KORIJEN / ".env")
    kljuc = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not kljuc.startswith("sk-ant-"):
        raise SystemExit("Nema ključa: u .env u korijenu repozitorija mora biti redak "
                         "ANTHROPIC_API_KEY=sk-ant-... (bez navodnika i razmaka).")
    return anthropic, anthropic.Anthropic(api_key=kljuc, max_retries=6, timeout=600)


def trosak(t):
    return sum(t[k] * CIJENE_USD[k] for k in CIJENE_USD) / 1_000_000


def klasificiraj(klijent, nacin, sustav, r):
    p = NACINI[nacin]
    t = Counter()
    oznaka, stop, model = "NEVALJANO", "", ""
    for pokusaj in range(1, 4):
        odg = klijent.messages.create(
            model=MODEL, max_tokens=p["max_tokens"],
            system=[{"type": "text", "text": sustav, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": poruka(r)}],
            extra_body={"thinking": p["thinking"],
                        "output_config": {"effort": p["effort"], "format": FORMAT}})
        u = odg.usage
        t["input"] += u.input_tokens or 0
        t["cache_write"] += getattr(u, "cache_creation_input_tokens", 0) or 0
        t["cache_read"] += getattr(u, "cache_read_input_tokens", 0) or 0
        t["output"] += u.output_tokens or 0
        stop, model = odg.stop_reason or "", odg.model or ""
        tekst = "".join(b.text for b in odg.content if getattr(b, "type", "") == "text")
        try:
            o = str(json.loads(tekst)["oznaka"]).strip().lower()
        except (ValueError, KeyError, TypeError):
            o = ""
        if o in OZNAKE_VRSTA:
            oznaka = o
            break
    return {"oznaka_llm": oznaka, "stop_reason": stop, "pokusaja": pokusaj, "input_tokens": t["input"],
            "cache_write_tokens": t["cache_write"], "cache_read_tokens": t["cache_read"],
            "output_tokens": t["output"], "trosak_usd": round(trosak(t), 6), "model": model,
            "vrijeme": datetime.now().isoformat(timespec="seconds")}


def provjera():
    anthropic, klijent = klijent_api()
    izlaz = {"datum": datetime.now().isoformat(timespec="seconds"), "model_zatrazen": MODEL,
             "anthropic_sdk": getattr(anthropic, "__version__", "?")}
    print(f"1) Upit s temperature=0 (model {MODEL}, paket anthropic {izlaz['anthropic_sdk']})...")
    # Novije verzije paketa anthropic nemaju argument temperature, pa se šalje izravno API-ju.
    try:
        klijent.messages.create(model=MODEL, max_tokens=16, extra_body={"temperature": 0},
                                messages=[{"role": "user", "content": "Odgovori samo: ok"}])
        izlaz["temperatura_0"] = "prihvaćena"
        print("   Prihvaćena. Javi asistentu (dokumentacija kaže suprotno).")
    except anthropic.BadRequestError as e:
        izlaz["temperatura_0"] = f"odbijena: {e.status_code} {getattr(e, 'message', str(e))[:300]}"
        print(f"   Odbijena, kako je i očekivano: pogreška {e.status_code}.")
    except anthropic.AuthenticationError:
        raise SystemExit("   Ključ nije prihvaćen (pogreška 401). Provjeri redak u .env.")
    print("2) Upit bez temperature, način a...")
    odg = klijent.messages.create(model=MODEL, max_tokens=50,
                                  messages=[{"role": "user", "content": "Odgovori samo riječju: ok"}],
                                  extra_body={"thinking": NACINI["a"]["thinking"],
                                              "output_config": {"effort": NACINI["a"]["effort"]}})
    izlaz["model_u_odgovoru"] = odg.model
    izlaz["odgovor"] = "".join(b.text for b in odg.content if getattr(b, "type", "") == "text")
    print(f"   U redu. Model u odgovoru: {odg.model}; odgovor: {izlaz['odgovor']!r}")
    MAPA.mkdir(parents=True, exist_ok=True)
    with open(MAPA / "provjera.json", "w", encoding="utf-8") as f:
        json.dump(izlaz, f, ensure_ascii=False, indent=2)
    print(f"Spremljeno: {(MAPA / 'provjera.json').relative_to(KORIJEN)}")


def pokreni(skup, nacin, pokretanja, proba, limit_eur):
    anthropic, klijent = klijent_api()
    sustav = sustavni_prompt()
    zapisi_prompt(sustav)
    retci = ucitaj_ulaz(skup)
    if skup == "test":
        u_promptu = u_promptu_ids(sustav, retci)
        if u_promptu:
            raise SystemExit(f"--test odbijen: {len(u_promptu)} testnih rečenica je (dijelom) u promptu, "
                             f"npr. {u_promptu[0]}. Ništa nije pokrenuto. Javi asistentu.")
        print("Provjera curenja: nijedna testna rečenica nije u promptu.")
    MAPA.mkdir(parents=True, exist_ok=True)
    print(f"Skup {skup}: {len(retci)} rečenica. Način {nacin}: {NACINI[nacin]['opis']}.")
    ukupno_usd = 0.0
    for pok in pokretanja:
        put = datoteka(skup, nacin, pok)
        vec = gotovi(put)
        cilj = retci[:proba] if proba else retci
        ostalo = [r for r in cilj if r["sentence_id"] not in vec]
        print(f"\nPokretanje {pok}: gotovo {len(vec)}, preostalo {len(ostalo)} (od {len(cilj)}).")
        if not ostalo:
            continue
        brava, stani = threading.Lock(), threading.Event()
        novo = [put.exists()]
        stanje = {"n": 0, "usd": 0.0, "greska": None}

        def upisi(r, rez):
            with brava:
                with open(put, "a", newline="", encoding="utf-8") as f:
                    pisac = csv.DictWriter(f, fieldnames=STUPCI)
                    if not novo[0]:
                        pisac.writeheader()
                        novo[0] = True
                    pisac.writerow({"sentence_id": r["sentence_id"], "institution_id": r["institution_id"],
                                    "year": r["year"], "vel_izvjesca": r["vel_izvjesca"],
                                    "label_vrsta": r["label_vrsta"], **rez})
                stanje["n"] += 1
                stanje["usd"] += rez["trosak_usd"]
                if (ukupno_usd + stanje["usd"]) * USD_EUR > limit_eur:
                    stani.set()
                if stanje["n"] % 10 == 0 or stanje["n"] == len(ostalo):
                    print(f"  {stanje['n']}/{len(ostalo)}  trošak dosad {stanje['usd'] * USD_EUR:.3f} €")

        def posao(r):
            if stani.is_set():
                return
            upisi(r, klasificiraj(klijent, nacin, sustav, r))

        try:
            # Prvi upit sam, da se kodni list spremi u međuspremnik prije istodobnih upita.
            posao(ostalo[0])
            with ThreadPoolExecutor(max_workers=RADNIKA) as izvrsitelj:
                buduci = [izvrsitelj.submit(posao, r) for r in ostalo[1:]]
                for b in as_completed(buduci):
                    try:
                        b.result()
                    except anthropic.APIError as e:
                        stani.set()
                        stanje["greska"] = e
        except anthropic.APIError as e:
            stanje["greska"] = e
        ukupno_usd += stanje["usd"]
        if stanje["greska"] is not None:
            e = stanje["greska"]
            raise SystemExit(f"\nPogreška API-ja: {getattr(e, 'status_code', '')} {str(e)[:300]}\n"
                             "Gotove rečenice su spremljene; nakon rješavanja pokreni istu naredbu ponovno.")
        if stani.is_set():
            raise SystemExit(f"\nZaustavljeno: dosegnuta granica {limit_eur} € (--limit-eur). Gotove rečenice "
                             "su spremljene. Javi asistentu prije nastavka.")
        sve = list(gotovi(put).values())
        nevaljano = sum(1 for x in sve if x["oznaka_llm"] == "NEVALJANO")
        print(f"  Gotovo: {len(sve)} rečenica u {put.relative_to(KORIJEN)}; nevaljanih odgovora {nevaljano}.")
    print(f"\nTrošak ovog pokretanja: {ukupno_usd:.4f} USD = {ukupno_usd * USD_EUR:.3f} € (bez PDV-a)")
    if proba:
        put = datoteka(skup, nacin, pokretanja[0])
        sve = list(gotovi(put).values())
        po_rec = sum(float(x["trosak_usd"]) for x in sve) / len(sve)
        izl = sum(int(x["output_tokens"]) for x in sve) / len(sve)
        procjena = po_rec * len(retci) * len(POKRETANJA) * USD_EUR
        print(f"Proba: prosječno {po_rec * USD_EUR:.4f} € po rečenici, {izl:.0f} izlaznih tokena po rečenici.")
        print(f"Procjena za cijeli skup {skup}, {len(POKRETANJA)} pokretanja: oko {procjena:.2f} € (bez PDV-a).")
        print("Točne oznake u probi se NE ispisuju; ocjena tek s --ocijeni.")


# ---------------------------------------------------------------------------
# Ocjena
# ---------------------------------------------------------------------------

def vecina(oznake):
    o, n = Counter(oznake).most_common(1)[0]
    return o if n >= 2 else oznake[0]


def metrike(tocno, pred):
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support
    p, r, f, n = precision_recall_fscore_support(tocno, pred, labels=OZNAKE_VRSTA, zero_division=0)
    return {"n": len(tocno),
            "tocnost": round(accuracy_score(tocno, pred), 4),
            "makro_f1": round(f1_score(tocno, pred, labels=OZNAKE_VRSTA, average="macro", zero_division=0), 4),
            "po_klasi": {o: {"preciznost": round(p[i], 4), "odziv": round(r[i], 4), "f1": round(f[i], 4),
                             "n": int(n[i])} for i, o in enumerate(OZNAKE_VRSTA)},
            "matrica_zabune": {"retci_tocno_stupci_predvideno": OZNAKE_VRSTA,
                               "vrijednosti": confusion_matrix(tocno, pred, labels=OZNAKE_VRSTA).tolist()}}


def po_skupinama(retci, pred):
    from sklearn.metrics import accuracy_score, f1_score
    skupine = {
        "godine_2021_2022": lambda r: int(r["year"]) <= 2022,
        "godine_2023_2025": lambda r: int(r["year"]) >= 2023,
        f"izvjesca_manje_od_{PRAG_MALO_IZVJESCE}": lambda r: int(r["vel_izvjesca"]) < PRAG_MALO_IZVJESCE,
        f"izvjesca_{PRAG_MALO_IZVJESCE}_i_vise": lambda r: int(r["vel_izvjesca"]) >= PRAG_MALO_IZVJESCE,
    }
    izlaz = {}
    for ime, uvjet in skupine.items():
        idx = [i for i, r in enumerate(retci) if uvjet(r)]
        if not idx:
            izlaz[ime] = {"n": 0}
            continue
        t = [retci[i]["label_vrsta"] for i in idx]
        p = [pred[i] for i in idx]
        izlaz[ime] = {"n": len(idx), "tocnost": round(accuracy_score(t, p), 4),
                      "makro_f1": round(f1_score(t, p, labels=OZNAKE_VRSTA, average="macro", zero_division=0), 4)}
    return izlaz


def ocijeni_nacin(skup, nacin, retci):
    from sklearn.metrics import cohen_kappa_score
    ids = [r["sentence_id"] for r in retci]
    pokretanja = []
    for pok in POKRETANJA:
        g = gotovi(datoteka(skup, nacin, pok))
        nedostaje = [i for i in ids if i not in g]
        if nedostaje:
            print(f"  Način {nacin}, pokretanje {pok}: nedostaje {len(nedostaje)} od {len(ids)} rečenica. Preskačem način.")
            return None
        pokretanja.append(g)
    tocno = [r["label_vrsta"] for r in retci]
    pred = [[g[i]["oznaka_llm"] for i in ids] for g in pokretanja]
    po_pok = [metrike(tocno, p) for p in pred]
    f1s = [m["makro_f1"] for m in po_pok]
    glas = [vecina([p[k] for p in pred]) for k in range(len(ids))]
    m_glas = metrike(tocno, glas)
    m_glas["po_skupinama"] = po_skupinama(retci, glas)
    sve_iste = sum(1 for k in range(len(ids)) if len({p[k] for p in pred}) == 1)
    kappe = [cohen_kappa_score(pred[a], pred[b]) for a, b in [(0, 1), (0, 2), (1, 2)]]
    usd = sum(float(x["trosak_usd"]) for g in pokretanja for x in g.values())
    izlaz_tok = [int(x["output_tokens"]) for g in pokretanja for x in g.values()]
    return {
        "opis": NACINI[nacin]["opis"],
        "model_u_odgovoru": sorted({x["model"] for g in pokretanja for x in g.values()}),
        "makro_f1_po_pokretanju": f1s,
        "makro_f1_prosjek": round(statistics.mean(f1s), 4),
        "makro_f1_sd": round(statistics.stdev(f1s), 4),
        "tocnost_po_pokretanju": [m["tocnost"] for m in po_pok],
        "glasanje_vecinom": m_glas,
        "slaganje_pokretanja": {"sve_tri_iste": sve_iste, "n": len(ids),
                                "udio": round(sve_iste / len(ids), 4),
                                "kappa_parovi_prosjek": round(statistics.mean(kappe), 4)},
        "nevaljanih_odgovora": sum(1 for p in pred for x in p if x == "NEVALJANO"),
        "izlaznih_tokena_prosjek": round(statistics.mean(izlaz_tok), 1),
        "trosak_usd": round(usd, 4), "trosak_eur_bez_pdv": round(usd * USD_EUR, 4),
        "_predvidanja": {"r1": pred[0], "r2": pred[1], "r3": pred[2], "vecina": glas},
    }


def ispisi(nacin, d):
    m = d["glasanje_vecinom"]
    print(f"\nNAČIN {nacin}: {d['opis']}")
    print(f"  makro F1 po pokretanju: " + ", ".join(f"{x:.3f}" for x in d["makro_f1_po_pokretanju"])
          + f"; prosjek {d['makro_f1_prosjek']:.3f}, sd {d['makro_f1_sd']:.3f}")
    print(f"  GLASANJE VEĆINOM: makro F1 {m['makro_f1']:.3f}, točnost {m['tocnost']:.3f} (n = {m['n']})")
    print(f"    {'oznaka':<22}{'precizn.':>9}{'odziv':>8}{'F1':>8}{'n':>6}")
    for o in OZNAKE_VRSTA:
        k = m["po_klasi"][o]
        print(f"    {o:<22}{k['preciznost']:>9.3f}{k['odziv']:>8.3f}{k['f1']:>8.3f}{k['n']:>6}")
    print("    matrica zabune (retci: točna oznaka, stupci: predviđena)")
    print("    " + " " * 22 + "".join(f"{KRATICE[o]:>7}" for o in OZNAKE_VRSTA))
    for o, red in zip(OZNAKE_VRSTA, m["matrica_zabune"]["vrijednosti"]):
        print(f"    {o:<22}" + "".join(f"{v:>7}" for v in red))
    print("    po skupinama:")
    for ime, v in m["po_skupinama"].items():
        print(f"      {ime:<26} " + (f"makro F1 {v['makro_f1']:.3f}, točnost {v['tocnost']:.3f} (n = {v['n']})"
                                       if v["n"] else "nema rečenica"))
    s = d["slaganje_pokretanja"]
    print(f"  slaganje pokretanja: sve tri iste u {s['sve_tri_iste']} od {s['n']} ({s['udio']:.1%}); "
          f"prosječna kappa parova {s['kappa_parovi_prosjek']:.3f}")
    print(f"  nevaljanih odgovora {d['nevaljanih_odgovora']}; izlaznih tokena prosječno {d['izlaznih_tokena_prosjek']}; "
          f"trošak {d['trosak_eur_bez_pdv']:.3f} € bez PDV-a; model {', '.join(d['model_u_odgovoru'])}")


def ocijeni(skup):
    try:
        import sklearn  # noqa: F401
    except ImportError:
        raise SystemExit("Nedostaje scikit-learn. Upiši:  pip install scikit-learn")
    retci = ucitaj_ulaz(skup)
    nacini = ["a", "b"]
    odabrani = None
    if skup == "test":
        odabrani = json.loads((RESULTS / "korak11_val.json").read_text(encoding="utf-8"))["odabrani_nacin"]
        nacini = [odabrani]
    rez = {n: ocijeni_nacin(skup, n, retci) for n in nacini}
    rez = {n: d for n, d in rez.items() if d}
    if not rez:
        raise SystemExit("Nijedan način nije potpun (3 pokretanja). Ništa nije spremljeno.")
    print(f"SKUP {skup.upper()} (n = {len(retci)}); raspodjela: "
          + ", ".join(f"{KRATICE[o]} {sum(1 for r in retci if r['label_vrsta'] == o)}" for o in OZNAKE_VRSTA))
    for n, d in rez.items():
        ispisi(n, d)
    if skup == "val":
        if len(rez) < 2:
            raise SystemExit("\nZa izbor trebaju oba načina s po 3 pokretanja. Izbor nije spremljen.")
        odabrani = max(rez, key=lambda n: (rez[n]["glasanje_vecinom"]["makro_f1"], rez[n]["makro_f1_prosjek"]))
        print(f"\nUsporedba na validaciji (makro F1): " + ", ".join(f"{k} {v:.3f}" for k, v in USPOREDBA_VAL.items()))
        print(f"ODABRAN NAČIN po pravilu izbora: {odabrani} ({NACINI[odabrani]['opis']})")
    izlaz = {"datum": datetime.now().isoformat(timespec="seconds"), "korak": 11, "skup": skup, "model": MODEL,
             "pravilo_izbora": ("glasanje većinom (2 od 3, inače pokretanje 1); na test ide način s višim makro F1 "
                                "glasanja na validaciji, kod jednakosti viši prosjek 3 pokretanja"),
             "odabrani_nacin": odabrani, "usporedba_val": USPOREDBA_VAL,
             "nacini": {n: {k: v for k, v in d.items() if k != "_predvidanja"} for n, d in rez.items()}}
    json_put = RESULTS / f"korak11_{skup}.json"
    with open(json_put, "w", encoding="utf-8") as f:
        json.dump(izlaz, f, ensure_ascii=False, indent=2)
    csv_put = RESULTS / f"predikcije_korak11_{skup}.csv"
    with open(csv_put, "w", newline="", encoding="utf-8") as f:
        pisac = csv.writer(f)
        zag = ["sentence_id", "institution_id", "year", "label_vrsta"]
        for n in rez:
            zag += [f"{n}_r1", f"{n}_r2", f"{n}_r3", f"{n}_vecina"]
        pisac.writerow(zag)
        for k, r in enumerate(retci):
            red = [r["sentence_id"], r["institution_id"], r["year"], r["label_vrsta"]]
            for n, d in rez.items():
                p = d["_predvidanja"]
                red += [p["r1"][k], p["r2"][k], p["r3"][k], p["vecina"][k]]
            pisac.writerow(red)
    print(f"\nSpremljeno: {json_put.relative_to(KORIJEN)} i {csv_put.relative_to(KORIJEN)}")


# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Korak 11: pristup C (Claude Sonnet 5.5)")
    ap.add_argument("--provjera", action="store_true", help="provjeri ključ i temperaturu 0")
    ap.add_argument("--nacin", choices=["a", "b"], help="način: a ili b")
    ap.add_argument("--pokretanje", type=int, nargs="+", choices=POKRETANJA, default=POKRETANJA)
    ap.add_argument("--proba", type=int, default=0, help="samo prvih N rečenica (pokretanje 1) i procjena cijene")
    ap.add_argument("--limit-eur", type=float, default=4.0, help="zaustavi kad trošak naredbe prijeđe iznos")
    ap.add_argument("--ocijeni", action="store_true", help="izračunaj metrike i odaberi način")
    ap.add_argument("--test", action="store_true", help="test (SAMO nakon koraka 8 i usklađivanja)")
    a = ap.parse_args()
    skup = "test" if a.test else "val"

    if a.provjera:
        return provjera()
    if a.ocijeni:
        return ocijeni(skup)
    if a.test:
        put = RESULTS / "korak11_val.json"
        if not put.exists():
            raise SystemExit("--test odbijen: nema results/korak11_val.json (prvo --ocijeni na validaciji).")
        odabrani = json.loads(put.read_text(encoding="utf-8"))["odabrani_nacin"]
        if a.nacin and a.nacin != odabrani:
            raise SystemExit(f"--test odbijen: na validaciji je odabran način {odabrani}, ne {a.nacin}.")
        a.nacin = odabrani
    if not a.nacin:
        ap.error("navedi --nacin a ili --nacin b (ili --provjera, --ocijeni)")
    pokretanja = [1] if a.proba else a.pokretanje
    pokreni(skup, a.nacin, pokretanja, a.proba, a.limit_eur)


if __name__ == "__main__":
    main()
