"""Korak 9: osnovni modeli (pristup A): većinska klasa i pravila s riječima signalima.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave):

    python -u src/korak9_osnovni.py | tee results/ispis_korak9.txt

    Tek NAKON koraka 8 i usklađivanja testnih oznaka (odluka 26. 11. 2026.):
    python -u src/korak9_osnovni.py --test | tee results/ispis_korak9_test.txt

Ulaz: data/sentences.csv (samo čita, ne mijenja), data/institutions.csv.

Što radi:
1. Većinska klasa: oznaka koja je najčešća u TRENINGU dodjeljuje se svakoj rečenici.
2. Pravila v1 (zapisana 27. 11. 2026. iz kodnog lista v2.2 i odjeljka 10 upute, PRIJE
   pokretanja na podacima; ne prilagođavaju se prema rezultatima). Gleda se samo stupac
   sentence (kao ulaz "samo rečenica" u pristupu B). Redom, prvo pravilo koje vrijedi:
     P1 tablica      -> izvan_opsega        barem 40 % riječi sadrži znamenku
     P2 nije_vlastito -> izvan_opsega       nema "we/our/us", "the Group/Bank/Company..."
                                            ni naziva institucije
     P3 upravljanje  -> rizik_upravljanje   riječ o riziku ili upravljanju (governance,
                                            policy, risk, ethics, AI Act ...), a nema
                                            signala plana ni konkretne primjene
     P4 plan         -> plan                will, plan, pilot, test, trial, under development,
                                            godina iza godine izvješća ...
     P5 konkretno    -> konkretna_primjena  brojka koja nije godina (%, million, 300 ...),
                                            chatbot ili virtualni asistent, imenovan alat
                                            (ChatGPT, GPT, Copilot), naziv u navodnicima,
                                            glagol uvođenja (deployed, implemented, rolled out ...)
     P6 ostalo       -> opcenita_izjava
3. Metrike (odjeljak 11 upute): preciznost, odziv i F1 po klasi, makro F1, točnost, matrica
   zabune; po skupinama godina (2021.-2022. naspram 2023.-2025.) i veličine izvješća (manje od
   10 kandidata naspram 10 i više), uvijek s brojem rečenica.
4. Bez --test: računa samo na treningu i validaciji; testne rečenice se ne čitaju u izračun.
   Sprema results/baselines_val.json i results/predikcije_osnovni_val.csv.
   S --test (samo nakon koraka 8): dodaje test, sprema results/baselines.json i
   results/predikcije_osnovni_test.csv. Skripta odbija --test dok label_vrsta_pass2 nije
   popunjen za 150 testnih rečenica.

Skripta se smije pokretati više puta; rezultat je uvijek isti (nema slučajnosti).
"""

import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

try:
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support
except ImportError:
    raise SystemExit("Nedostaje biblioteka scikit-learn. Upiši:  pip install scikit-learn")

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
RESULTS = KORIJEN / "results"

OZNAKE_VRSTA = ["izvan_opsega", "rizik_upravljanje", "konkretna_primjena", "plan", "opcenita_izjava"]
KRATICE = {"izvan_opsega": "izvan", "rizik_upravljanje": "rizik", "konkretna_primjena": "konkr",
           "plan": "plan", "opcenita_izjava": "opcen"}
VERZIJA_PRAVILA = "pravila v1 (27. 11. 2026.)"
PRAG_MALO_IZVJESCE = 10      # odjeljak 11 upute: manje od 10 kandidata = manje izvješće
POTREBNO_PASS2 = 150         # korak 8

# ---------------------------------------------------------------------------
# Pravila v1
# ---------------------------------------------------------------------------

# Nazivi institucija (iz institutions.csv, bez općih riječi Group, Bank, Insurance) i
# uobičajene kratice. Velika i mala slova se razlikuju, da "ING" ne bude dio riječi.
NAZIVI_INSTITUCIJA = {
    "unicredit": ["UniCredit"], "intesa": ["Intesa Sanpaolo", "Intesa"],
    "santander": ["Santander"], "bbva": ["BBVA"], "bnpparibas": ["BNP Paribas", "BNP"],
    "socgen": ["Société Générale", "Societe Generale"], "ing": ["ING"],
    "deutschebank": ["Deutsche Bank"], "erste": ["Erste"], "rbi": ["Raiffeisen", "RBI"],
    "kbc": ["KBC"], "nordea": ["Nordea"], "danske": ["Danske"], "otp": ["OTP"], "nlb": ["NLB"],
    "allianz": ["Allianz"], "axa": ["AXA"], "generali": ["Generali"], "munichre": ["Munich Re"],
    "talanx": ["Talanx"], "nngroup": ["NN"], "asr": ["a.s.r.", "ASR"], "ageas": ["Ageas"],
    "mapfre": ["MAPFRE", "Mapfre"], "vig": ["Vienna Insurance Group", "VIG"], "uniqa": ["UNIQA"],
    "sampo": ["Sampo"], "pzu": ["PZU"], "triglav": ["Triglav"], "tryg": ["Tryg"],
}

VLASTITO = re.compile(
    r"\b(we|our|ours|ourselves)\b"
    r"|\bthe\s+(group|bank|company|insurer|institution|parent company|holding)\b"
    r"|\bgroup[- ]wide\b",
    re.IGNORECASE)
VLASTITO_US = re.compile(r"\bus\b")   # samo malim slovima, da "US" (SAD) ne bude vlastito

UPRAVLJANJE = re.compile(
    r"\b(governance|govern|policy|policies|framework|principles?|ethic\w*|responsibl[ey]|"
    r"trustworth\w*|transparen\w*|explainab\w*|accountab\w*|oversight|"
    r"regulat\w*|AI\s+Act|compliance|comply|committee|guidelines?|"
    r"risks?|threats?|cyber\w*|attacks?|deepfakes?|bias\w*|privacy|data\s+protection|safeguards?)\b",
    re.IGNORECASE)

PLAN = re.compile(
    r"\b(will|shall|plan|plans|planned|planning|pilot|pilots|piloted|piloting|"
    r"test|tests|tested|testing|trial|trials|proof[- ]of[- ]concept|PoC|"
    r"intend\w*|aim|aims|aiming|going\s+to|upcoming|roadmap|"
    r"under\s+development|being\s+developed|in\s+development|developing)\b",
    re.IGNORECASE)

ALATI = re.compile(
    r"\b(chat\s?bots?|virtual\s+assistants?|digital\s+assistants?|voice\s?bots?|robo[- ]advis\w*|"
    r"ChatGPT|GPT(-\w+)?|Copilots?)\b",
    re.IGNORECASE)

UVODENJE = re.compile(
    r"\b(deployed|implemented|rolled\s+out|went\s+live|in\s+production|is\s+live|are\s+live|"
    r"handled|handles|processed|processes|automates|automated)\b",
    re.IGNORECASE)

NAVODNICI = re.compile(r"[\"“]([A-Z][\w\- ]{1,30})[\"”]")

GODINA = re.compile(r"(?<![\w.,\-])(19|20)\d{2}(?![\w,.]\d)")
BROJ = re.compile(r"(?<![\w.,\-/])\d+(?:[.,]\d+)*(?:\s?(?:%|per\s?cent|percent|million|mn|bn|billion|thousand))?(?![\w\-])",
                  re.IGNORECASE)
ISPRED_BROJA_NE = re.compile(
    r"\b(article|art\.|pillar|tier|level|ifrs|ias|sdg|sdgs|note|notes|section|chapter|page|pages|p\.|pp\.|"
    r"stage|phase|line|esrs|gri|annex|table|figure|scope|step|wave)\s*$",
    re.IGNORECASE)


def brojke(tekst):
    """Vraća (brojke koje nisu godine, godine) iz teksta."""
    godine = [int(m.group(0)) for m in GODINA.finditer(tekst)]
    ostale = []
    for m in BROJ.finditer(tekst):
        s = m.group(0)
        if re.fullmatch(r"(19|20)\d{2}", s):
            continue
        if ISPRED_BROJA_NE.search(tekst[max(0, m.start() - 12):m.start()]):
            continue
        ostale.append(s)
    return ostale, godine


def je_tablica(tekst):
    rijeci = tekst.split()
    if not rijeci:
        return True
    sa_znamenkom = sum(1 for r in rijeci if re.search(r"\d", r))
    return sa_znamenkom / len(rijeci) >= 0.40


def ima_vlastito(tekst, institution_id):
    if VLASTITO.search(tekst) or VLASTITO_US.search(tekst):
        return True
    for naziv in NAZIVI_INSTITUCIJA.get(institution_id, []):
        if re.search(r"(?<!\w)" + re.escape(naziv) + r"(?!\w)", tekst):
            return True
    return False


def pravila(tekst, institution_id, godina_izvjesca):
    """Vraća (oznaka, pravilo koje je odlučilo)."""
    if je_tablica(tekst):
        return "izvan_opsega", "P1 tablica"
    if not ima_vlastito(tekst, institution_id):
        return "izvan_opsega", "P2 nije_vlastito"
    ostale_brojke, godine = brojke(tekst)
    plan = bool(PLAN.search(tekst)) or any(godina_izvjesca < g <= godina_izvjesca + 10 for g in godine)
    konkretno = bool(ostale_brojke or ALATI.search(tekst) or UVODENJE.search(tekst) or NAVODNICI.search(tekst))
    if UPRAVLJANJE.search(tekst) and not plan and not konkretno:
        return "rizik_upravljanje", "P3 upravljanje"
    if plan:
        return "plan", "P4 plan"
    if konkretno:
        return "konkretna_primjena", "P5 konkretno"
    return "opcenita_izjava", "P6 ostalo"


# ---------------------------------------------------------------------------
# Metrike
# ---------------------------------------------------------------------------

def metrike(tocno, predvideno):
    p, r, f, n = precision_recall_fscore_support(tocno, predvideno, labels=OZNAKE_VRSTA, zero_division=0)
    return {
        "n": len(tocno),
        "tocnost": round(accuracy_score(tocno, predvideno), 4),
        "makro_f1": round(f1_score(tocno, predvideno, labels=OZNAKE_VRSTA, average="macro", zero_division=0), 4),
        "po_klasi": {o: {"preciznost": round(p[i], 4), "odziv": round(r[i], 4), "f1": round(f[i], 4),
                         "n": int(n[i])} for i, o in enumerate(OZNAKE_VRSTA)},
        "matrica_zabune": {"retci_tocno_stupci_predvideno": OZNAKE_VRSTA,
                           "vrijednosti": confusion_matrix(tocno, predvideno, labels=OZNAKE_VRSTA).tolist()},
    }


def po_skupinama(retci, kljuc_pred):
    skupine = {
        "godine_2021_2022": [r for r in retci if int(r["year"]) <= 2022],
        "godine_2023_2025": [r for r in retci if int(r["year"]) >= 2023],
        f"izvjesca_manje_od_{PRAG_MALO_IZVJESCE}": [r for r in retci if r["_vel_izvjesca"] < PRAG_MALO_IZVJESCE],
        f"izvjesca_{PRAG_MALO_IZVJESCE}_i_vise": [r for r in retci if r["_vel_izvjesca"] >= PRAG_MALO_IZVJESCE],
    }
    izlaz = {}
    for ime, rr in skupine.items():
        if not rr:
            izlaz[ime] = {"n": 0}
            continue
        t = [r["label_vrsta"] for r in rr]
        pr = [r[kljuc_pred] for r in rr]
        izlaz[ime] = {"n": len(rr),
                      "tocnost": round(accuracy_score(t, pr), 4),
                      "makro_f1": round(f1_score(t, pr, labels=OZNAKE_VRSTA, average="macro", zero_division=0), 4)}
    return izlaz


def ispisi_metrike(naslov, m):
    print(f"  {naslov}: točnost {m['tocnost']:.3f}, makro F1 {m['makro_f1']:.3f} (n = {m['n']})")
    print(f"    {'oznaka':<22}{'precizn.':>9}{'odziv':>8}{'F1':>8}{'n':>6}")
    for o in OZNAKE_VRSTA:
        k = m["po_klasi"][o]
        print(f"    {o:<22}{k['preciznost']:>9.3f}{k['odziv']:>8.3f}{k['f1']:>8.3f}{k['n']:>6}")


def ispisi_matricu(m):
    print("    matrica zabune (retci: točna oznaka, stupci: predviđena)")
    print("    " + " " * 22 + "".join(f"{KRATICE[o]:>7}" for o in OZNAKE_VRSTA))
    for o, red in zip(OZNAKE_VRSTA, m["matrica_zabune"]["vrijednosti"]):
        print(f"    {o:<22}" + "".join(f"{v:>7}" for v in red))


def ispisi_skupine(sk):
    for ime, v in sk.items():
        if v["n"]:
            print(f"    {ime:<26} makro F1 {v['makro_f1']:.3f}, točnost {v['tocnost']:.3f} (n = {v['n']})")
        else:
            print(f"    {ime:<26} nema rečenica")


# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Korak 9: osnovni modeli")
    parser.add_argument("--test", action="store_true",
                        help="izračunaj i na testu (SAMO nakon koraka 8 i usklađivanja testnih oznaka)")
    args = parser.parse_args()

    with open(DATA / "sentences.csv", newline="", encoding="utf-8") as f:
        sve = list(csv.DictReader(f))
    print(f"Učitano: data/sentences.csv, {len(sve)} redaka. Verzija: {VERZIJA_PRAVILA}")

    # Veličina izvješća = broj svih kandidata institucije u toj godini (bez oznaka).
    vel = Counter((r["institution_id"], r["year"]) for r in sve)
    for r in sve:
        r["_vel_izvjesca"] = vel[(r["institution_id"], r["year"])]

    skupovi = ["train", "val"]
    if args.test:
        pass2 = sum(1 for r in sve if r["split"] == "test" and r.get("label_vrsta_pass2", "").strip())
        if pass2 < POTREBNO_PASS2:
            raise SystemExit(
                f"--test odbijen: label_vrsta_pass2 popunjen je za {pass2} testnih rečenica "
                f"(potrebno {POTREBNO_PASS2}). Test se mjeri tek nakon koraka 8 i usklađivanja.")
        print("Pokrenuto s --test. Provjeri da je usklađivanje testnih oznaka nakon koraka 8 gotovo.")
        skupovi.append("test")

    po_splitu = {s: [r for r in sve if r["split"] == s] for s in skupovi}
    for s, rr in po_splitu.items():
        bez = sum(1 for r in rr if r["label_vrsta"] not in OZNAKE_VRSTA)
        if bez:
            raise SystemExit(f"split = {s}: {bez} rečenica nema valjanu oznaku label_vrsta. Javi asistentu.")
    print("  " + ", ".join(f"{s} {len(rr)}" for s, rr in po_splitu.items()))

    # 1. Većinska klasa iz treninga
    brojac_train = Counter(r["label_vrsta"] for r in po_splitu["train"])
    vecinska = brojac_train.most_common(1)[0][0]
    print(f"  Većinska klasa u treningu: {vecinska} ({brojac_train[vecinska]} od {len(po_splitu['train'])})")

    # 2. Predviđanja
    for rr in po_splitu.values():
        for r in rr:
            r["pred_vecinska"] = vecinska
            r["pred_pravila"], r["pravilo"] = pravila(r["sentence"], r["institution_id"], int(r["year"]))

    rezultat = {
        "datum": date.today().isoformat(),
        "korak": 9,
        "verzija_pravila": VERZIJA_PRAVILA,
        "ulaz": "samo stupac sentence",
        "vecinska_klasa": vecinska,
        "napomena": ("Pravila su zapisana iz kodnog lista v2.2 prije pokretanja i nisu prilagođavana "
                     "prema rezultatima. Validacijske i testne oznake ne utječu ni na jedan model ovog koraka."),
        "skupovi": {},
    }
    for s, rr in po_splitu.items():
        t = [r["label_vrsta"] for r in rr]
        rezultat["skupovi"][s] = {
            "n": len(rr),
            "raspodjela_oznaka": {o: sum(1 for x in t if x == o) for o in OZNAKE_VRSTA},
            "vecinska_klasa": {**metrike(t, [r["pred_vecinska"] for r in rr]),
                               "po_skupinama": po_skupinama(rr, "pred_vecinska")},
            "pravila": {**metrike(t, [r["pred_pravila"] for r in rr]),
                        "po_skupinama": po_skupinama(rr, "pred_pravila"),
                        "koliko_puta_je_pravilo_odlucilo": dict(sorted(Counter(r["pravilo"] for r in rr).items()))},
        }

    # 3. Ispis
    for s in skupovi:
        d = rezultat["skupovi"][s]
        print()
        print("=" * 72)
        print(f"SKUP: {s.upper()} (n = {d['n']})")
        print("  raspodjela oznaka: " + ", ".join(f"{KRATICE[o]} {n}" for o, n in d["raspodjela_oznaka"].items()))
        print()
        ispisi_metrike("VEĆINSKA KLASA", d["vecinska_klasa"])
        print()
        ispisi_metrike("PRAVILA", d["pravila"])
        ispisi_matricu(d["pravila"])
        print("    po skupinama (pravila):")
        ispisi_skupine(d["pravila"]["po_skupinama"])
        print("    koliko je puta koje pravilo odlučilo: "
              + ", ".join(f"{k} {v}" for k, v in d["pravila"]["koliko_puta_je_pravilo_odlucilo"].items()))

    # Primjeri pogrešaka pravila na validaciji: najčešći parovi, po jedan primjer
    val = po_splitu["val"]
    parovi = Counter((r["label_vrsta"], r["pred_pravila"]) for r in val if r["label_vrsta"] != r["pred_pravila"])
    print()
    print("PRIMJERI POGREŠAKA PRAVILA NA VALIDACIJI (najčešćih 6 parova, prvi primjer po sentence_id)")
    for (tocno, pred), n in parovi.most_common(6):
        primjer = sorted((r for r in val if r["label_vrsta"] == tocno and r["pred_pravila"] == pred),
                         key=lambda r: r["sentence_id"])[0]
        tekst = re.sub(r"\s+", " ", primjer["sentence"]).strip()
        if len(tekst) > 260:
            tekst = tekst[:257] + "..."
        print(f"  točno {tocno} -> pravila {pred}: {n} puta. Npr. ({primjer['sentence_id']}, {primjer['pravilo']})")
        print(f"    \"{tekst}\"")

    # 4. Spremanje
    RESULTS.mkdir(exist_ok=True)
    nastavak = "" if args.test else "_val"
    json_put = RESULTS / f"baselines{nastavak}.json"
    with open(json_put, "w", encoding="utf-8") as f:
        json.dump(rezultat, f, ensure_ascii=False, indent=2)
    for ime_skupa, skupine_za_csv in ([("val", ["train", "val"])] if not args.test else [("test", ["test"])]):
        put = RESULTS / f"predikcije_osnovni_{ime_skupa}.csv"
        with open(put, "w", newline="", encoding="utf-8") as f:
            pisac = csv.writer(f)
            pisac.writerow(["sentence_id", "split", "label_vrsta", "pred_vecinska", "pred_pravila", "pravilo"])
            for s in skupine_za_csv:
                for r in po_splitu[s]:
                    pisac.writerow([r["sentence_id"], s, r["label_vrsta"], r["pred_vecinska"],
                                    r["pred_pravila"], r["pravilo"]])
        print()
        print(f"Spremljeno: {json_put.relative_to(KORIJEN)} i {put.relative_to(KORIJEN)}")


if __name__ == "__main__":
    main()
