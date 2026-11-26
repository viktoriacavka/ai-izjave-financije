"""Korak 7.1: uzorak trening i validacijskih rečenica za označavanje uz prijedloge asistenta.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave):

    python src/korak7_uzorak.py 530

Broj na kraju je broj NOVIH rečenica (bez 120 već označenih iz koraka 5). Bez broja: 530.

Što radi:
1. Uzima samo kandidate iz 24 netestne grupe (data/group_split.csv, split prazan).
2. Već označene rečenice iz koraka 5 (korak5_proba_v2.xlsx i korak5_provjera_20_v2.xlsx)
   ne izvlači ponovno i ubraja ih u granicu od 30 po izvješću (institucija i godina).
3. Raspodjela po godinama: razmjerno broju kandidata, ali 2021. i 2022. imaju dvostruku težinu
   (odjeljak 10 upute: rane godine smiju imati prednost). Zaokruživanje metodom najvećeg ostatka.
4. Unutar godine slučajni odabir, sjeme 42, uz dva uvjeta: najviše 30 označenih rečenica po
   izvješću (zajedno s već označenima) i bez istog teksta dvaput (ni teksta koji je već označen).
   Ako u nekoj godini nema dovoljno rečenica, manjak se popunjava iz ostalih godina.
5. Sprema data/oznacavanje/korak7_uzorak.csv (izmiješan redoslijed). Tu datoteku Viktoria
   šalje asistentu, koji za svaku rečenicu predlaže oznake.

data/sentences.csv i ostale datoteke se samo čitaju. Postojeći korak7_uzorak.csv se ne prepisuje.
Podjela na trening i validaciju radi se tek nakon pregleda oznaka (korak 7.3), po grupama.
"""

import csv
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from korak5_uzorak import kljuc_teksta, ucitaj_csv  # noqa: E402

try:
    from openpyxl import load_workbook
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
except ImportError:
    raise SystemExit("Nedostaje biblioteka openpyxl. Upiši:  pip install openpyxl")

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
MAPA = DATA / "oznacavanje"
IZLAZ = MAPA / "korak7_uzorak.csv"
OZNACENO_KORAK5 = [MAPA / "korak5_proba_v2.xlsx", MAPA / "korak5_provjera_20_v2.xlsx"]

SJEME = 42
ZADANO_NOVIH = 530
NAJVISE_PO_IZVJESCU = 30
TEZINA_GODINE = {"2021": 2, "2022": 2}   # ostale godine: 1

STUPCI_IZLAZA = ["rb", "sentence_id", "institucija", "sector", "year", "page",
                 "prev_sentence", "sentence", "next_sentence", "keyword_hit"]


def ucitaj_oznacene_iz_koraka5():
    """Vraća {sentence_id: label_vrsta} iz tablica koraka 5 (retci bez sentence_id se preskaču)."""
    oznacene = {}
    for putanja in OZNACENO_KORAK5:
        if not putanja.exists():
            raise SystemExit(f"Nema datoteke {putanja.relative_to(KORIJEN)}. Javi asistentu.")
        ws = load_workbook(putanja, read_only=True)["oznake"]
        retci = ws.iter_rows(values_only=True)
        zaglavlje = list(next(retci))
        for r in retci:
            red = dict(zip(zaglavlje, r))
            sid = str(red.get("sentence_id") or "").strip()
            if sid:
                oznacene[sid] = str(red.get("label_vrsta") or "").strip()
    return oznacene


def razmjerno(tezine, n):
    """Metoda najvećeg ostatka; zbroj je točno n."""
    ukupno = sum(tezine.values())
    kvote = {k: n * t / ukupno for k, t in tezine.items()}
    dodijeljeno = {k: int(v) for k, v in kvote.items()}
    for k in sorted(kvote, key=lambda k: (-(kvote[k] - dodijeljeno[k]), k))[: n - sum(dodijeljeno.values())]:
        dodijeljeno[k] += 1
    return dodijeljeno


def main():
    broj_novih = int(sys.argv[1]) if len(sys.argv) > 1 else ZADANO_NOVIH

    institucije = ucitaj_csv(DATA / "institutions.csv")
    kandidati = ucitaj_csv(DATA / "sentences.csv")
    split = ucitaj_csv(DATA / "group_split.csv")
    imena = {i["institution_id"]: i["name"] for i in institucije}
    inst_u_grupu = {i["institution_id"]: i["parent_group"] for i in institucije}
    testne = {r["parent_group"] for r in split if r["split"] == "test"}
    netestne = sorted({g for g in inst_u_grupu.values() if g not in testne})

    pool = [k for k in kandidati if inst_u_grupu[k["institution_id"]] not in testne]
    print(f"Kandidata ukupno: {len(kandidati)}; u {len(netestne)} netestnih grupa: {len(pool)}")
    vec_u_csv = [k for k in pool if k.get("label_vrsta", "").strip()]
    if vec_u_csv:
        print(f"  UPOZORENJE: {len(vec_u_csv)} netestnih rečenica već ima oznaku u sentences.csv. "
              "Zalijepi ispis asistentu.")

    # Već označeno u koraku 5
    oznacene = ucitaj_oznacene_iz_koraka5()
    po_id = {k["sentence_id"]: k for k in kandidati}
    nepoznate = [s for s in oznacene if s not in po_id]
    iz_testa = [s for s in oznacene if s in po_id and inst_u_grupu[po_id[s]["institution_id"]] in testne]
    bez_oznake = [s for s, v in oznacene.items() if not v]
    print(f"Već označeno u koraku 5: {len(oznacene)} rečenica "
          f"(nema u sentences.csv: {len(nepoznate)}, iz testnih grupa: {len(iz_testa)}, "
          f"bez oznake: {len(bez_oznake)}; sve tri brojke moraju biti 0)")
    if nepoznate or iz_testa:
        raise SystemExit("Greška u oznakama koraka 5. Zalijepi ispis asistentu.")

    po_izvjescu = Counter()
    vidjeni = set()
    for s in oznacene:
        k = po_id[s]
        po_izvjescu[(k["institution_id"], k["year"])] += 1
        vidjeni.add(kljuc_teksta(ILLEGAL_CHARACTERS_RE.sub("", k["sentence"])))
    vec_po_godini = Counter(po_id[s]["year"] for s in oznacene)

    # Kvote po godinama
    slobodni = [k for k in pool if k["sentence_id"] not in oznacene]
    po_godini = Counter(k["year"] for k in pool)
    godine = sorted(po_godini)
    tezine = {g: po_godini[g] * TEZINA_GODINE.get(g, 1) for g in godine}
    kvote = razmjerno(tezine, broj_novih)

    rng = random.Random(SJEME)
    po_godini_pool = defaultdict(list)
    for k in sorted(slobodni, key=lambda k: k["sentence_id"]):
        po_godini_pool[k["year"]].append(k)
    for g in godine:
        rng.shuffle(po_godini_pool[g])

    def smije(k):
        izvjesce = (k["institution_id"], k["year"])
        tekst = kljuc_teksta(ILLEGAL_CHARACTERS_RE.sub("", k["sentence"]))
        return po_izvjescu[izvjesce] < NAJVISE_PO_IZVJESCU and tekst not in vidjeni, izvjesce, tekst

    uzorak, odabrani = [], set()
    for g in godine:
        uzeto = 0
        for k in po_godini_pool[g]:
            if uzeto == kvote[g]:
                break
            ok, izvjesce, tekst = smije(k)
            if ok:
                uzorak.append(k)
                odabrani.add(k["sentence_id"])
                po_izvjescu[izvjesce] += 1
                vidjeni.add(tekst)
                uzeto += 1
    manjak = broj_novih - len(uzorak)
    popunjeno = 0
    if manjak:
        ostatak = [k for g in godine for k in po_godini_pool[g] if k["sentence_id"] not in odabrani]
        rng.shuffle(ostatak)
        for k in ostatak:
            if popunjeno == manjak:
                break
            ok, izvjesce, tekst = smije(k)
            if ok:
                uzorak.append(k)
                po_izvjescu[izvjesce] += 1
                vidjeni.add(tekst)
                popunjeno += 1
    rng.shuffle(uzorak)

    # Ispis
    print()
    print(f"NOVI UZORAK (sjeme {SJEME}): {len(uzorak)} rečenica (traženo {broj_novih})")
    novo_po_godini = Counter(k["year"] for k in uzorak)
    print(f"  {'godina':<8}{'kandidata':>10}{'kvota':>8}{'novo':>7}{'već (k5)':>10}{'ukupno':>8}")
    for g in godine:
        print(f"  {g:<8}{po_godini[g]:>10}{kvote[g]:>8}{novo_po_godini[g]:>7}"
              f"{vec_po_godini[g]:>10}{novo_po_godini[g] + vec_po_godini[g]:>8}")
    print(f"  {'zbroj':<8}{len(pool):>10}{sum(kvote.values()):>8}{len(uzorak):>7}"
          f"{len(oznacene):>10}{len(uzorak) + len(oznacene):>8}")
    if manjak:
        print(f"  Manjak u godinama popunjen iz ostalih godina: {popunjeno} od {manjak}")
    sektor = Counter(k["sector"] for k in uzorak)
    print(f"  Po sektoru (novo): banka {sektor['banka']}, osiguratelj {sektor['osiguratelj']}")
    grupe = Counter(inst_u_grupu[k["institution_id"]] for k in uzorak)
    print(f"  Grupa zastupljeno: {len(grupe)} od {len(netestne)}; "
          f"najviše: {', '.join(f'{g} {c}' for g, c in grupe.most_common(3))}; "
          f"najmanje: {', '.join(f'{g} {c}' for g, c in sorted(grupe.items(), key=lambda x: x[1])[:3])}")
    print(f"  Izvješća na granici od {NAJVISE_PO_IZVJESCU}: "
          f"{sum(1 for c in po_izvjescu.values() if c >= NAJVISE_PO_IZVJESCU)}")
    print(f"  Iz testnih grupa u uzorku: "
          f"{sum(1 for k in uzorak if inst_u_grupu[k['institution_id']] in testne)} (mora biti 0)")

    if IZLAZ.exists():
        print(f"\n  data/oznacavanje/{IZLAZ.name} već postoji i NIJE prepisan.")
        return
    with open(IZLAZ, "w", newline="", encoding="utf-8") as f:
        pisac = csv.DictWriter(f, fieldnames=STUPCI_IZLAZA)
        pisac.writeheader()
        for i, k in enumerate(uzorak, start=1):
            pisac.writerow({"rb": i, "sentence_id": k["sentence_id"],
                            "institucija": imena.get(k["institution_id"], k["institution_id"]),
                            **{s: k[s] for s in STUPCI_IZLAZA[3:]}})
    print(f"\n  Spremljeno: data/oznacavanje/{IZLAZ.name}")


if __name__ == "__main__":
    main()
