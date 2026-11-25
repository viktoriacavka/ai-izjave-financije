"""Korak 6: upis ručnih oznaka testa u data/sentences.csv.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave),
NAKON što je data/oznacavanje/korak6_test_250.xlsx označen i spremljen (Excel zatvoren):

    python src/korak6_upis.py

Što radi:
1. Tehnička provjera svakog retka tablice (sadržaj oznaka se ne provjerava):
   - label_vrsta je popunjen i s popisa,
   - label_podrucje je prazan točno kad je label_vrsta = izvan_opsega, inače s popisa,
   - upravljanje_konkretno (da/ne) popunjen je točno kad je label_vrsta = rizik_upravljanje,
   - sentence_id postoji u data/sentences.csv, tekst rečenice je isti i rečenica je iz testne grupe.
2. Ako ijedan redak ima problem, ispisuje popis i NE MIJENJA ništa.
3. Ako je sve u redu, upisuje u data/sentences.csv: label_vrsta, label_podrucje,
   upravljanje_konkretno, note i split = test. Ostali retci ostaju isti.
   Stupci dvojba i komentar ostaju samo u tablici.

Nakon upisa sentences.csv ima oznake, pa ga src/extract.py više neće prepisati.
"""

import csv
import os
import sys
from collections import Counter
from pathlib import Path

try:
    from openpyxl import load_workbook
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
except ImportError:
    raise SystemExit("Nedostaje biblioteka openpyxl. Upiši:  pip install openpyxl")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from korak5_uzorak import OZNAKE_PODRUCJE, OZNAKE_VRSTA, kljuc_teksta, ucitaj_csv  # noqa: E402

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
TABLICA = DATA / "oznacavanje" / "korak6_test_250.xlsx"
SENTENCES = DATA / "sentences.csv"
STUPAC_RECENICE = "REČENICA (označava se ova)"


def vrijednost(v):
    return "" if v is None else str(v).strip()


def main():
    if not TABLICA.exists():
        raise SystemExit(f"Nema tablice {TABLICA.relative_to(KORIJEN)}.")
    ws = load_workbook(TABLICA)["oznake"]
    zaglavlje = [c.value for c in ws[1]]
    retci = [dict(zip(zaglavlje, r)) for r in ws.iter_rows(min_row=2, values_only=True)]
    retci = [r for r in retci if vrijednost(r.get("sentence_id"))]

    institucije = ucitaj_csv(DATA / "institutions.csv")
    inst_u_grupu = {i["institution_id"]: i["parent_group"] for i in institucije}
    testne = {r["parent_group"] for r in ucitaj_csv(DATA / "group_split.csv") if r["split"] == "test"}

    with open(SENTENCES, newline="", encoding="utf-8") as f:
        citac = csv.DictReader(f)
        stupci = citac.fieldnames
        recenice = list(citac)
    po_id = {r["sentence_id"]: r for r in recenice}

    problemi = []
    oznake = {}
    for r in retci:
        rb = r.get("rb")
        sid = vrijednost(r["sentence_id"])
        vrsta = vrijednost(r.get("label_vrsta"))
        podrucje = vrijednost(r.get("label_podrucje"))
        upravljanje = vrijednost(r.get("upravljanje_konkretno"))
        note = vrijednost(r.get("note"))

        def problem(opis):
            problemi.append(f"rb {rb}: {opis}")

        if not vrsta:
            problem("label_vrsta je prazan")
        elif vrsta not in OZNAKE_VRSTA:
            problem(f"label_vrsta '{vrsta}' nije s popisa")
        if vrsta == "izvan_opsega" and podrucje:
            problem(f"izvan_opsega, a label_podrucje je popunjen ('{podrucje}'); treba ostati prazan")
        if vrsta and vrsta != "izvan_opsega":
            if not podrucje:
                problem(f"{vrsta}, a label_podrucje je prazan")
            elif podrucje not in OZNAKE_PODRUCJE:
                problem(f"label_podrucje '{podrucje}' nije s popisa")
        if vrsta == "rizik_upravljanje" and upravljanje not in ("da", "ne"):
            problem("rizik_upravljanje, a upravljanje_konkretno nije da ili ne")
        if vrsta and vrsta != "rizik_upravljanje" and upravljanje:
            problem(f"{vrsta}, a upravljanje_konkretno je popunjen ('{upravljanje}'); treba ostati prazan")

        izvor = po_id.get(sid)
        if izvor is None:
            problem(f"sentence_id {sid} ne postoji u data/sentences.csv")
        else:
            # korak6_uzorak.py je iz teksta za tablicu uklonio kontrolne znakove; isto i ovdje
            izvorni = ILLEGAL_CHARACTERS_RE.sub("", izvor["sentence"])
            if kljuc_teksta(izvorni) != kljuc_teksta(vrijednost(r.get(STUPAC_RECENICE))):
                problem("tekst rečenice u tablici razlikuje se od teksta u data/sentences.csv")
            if inst_u_grupu.get(izvor["institution_id"]) not in testne:
                problem("rečenica nije iz testne grupe")
            stara = izvor.get("label_vrsta", "").strip()
            if stara and stara != vrsta:
                problem(f"u data/sentences.csv već piše druga oznaka ('{stara}'); ne prepisujem")
        if sid in oznake:
            problem(f"sentence_id {sid} se u tablici pojavljuje dvaput")
        oznake[sid] = (vrsta, podrucje, upravljanje, note)

    print(f"Redaka u tablici: {len(retci)}")
    if problemi:
        print(f"PRONAĐENO PROBLEMA: {len(problemi)}. data/sentences.csv NIJE mijenjan.")
        for p in problemi:
            print("  " + p)
        print("Ispravi tablicu, spremi je i ponovno pokreni skriptu.")
        sys.exit(1)

    for sid, (vrsta, podrucje, upravljanje, note) in oznake.items():
        red = po_id[sid]
        red["label_vrsta"] = vrsta
        red["label_podrucje"] = podrucje
        red["upravljanje_konkretno"] = upravljanje
        red["note"] = note
        red["split"] = "test"

    privremena = SENTENCES.with_suffix(".csv.tmp")
    with open(privremena, "w", newline="", encoding="utf-8") as f:
        pisac = csv.DictWriter(f, fieldnames=stupci)
        pisac.writeheader()
        pisac.writerows(recenice)
    os.replace(privremena, SENTENCES)

    with open(SENTENCES, newline="", encoding="utf-8") as f:
        provjera = list(csv.DictReader(f))
    test = [r for r in provjera if r["split"] == "test"]
    print("Provjera prošla, oznake upisane u data/sentences.csv.")
    print(f"  redaka u sentences.csv: {len(provjera)} (prije upisa {len(recenice)})")
    print(f"  split = test: {len(test)}, od toga s oznakom: {sum(1 for r in test if r['label_vrsta'])}")
    print("  label_vrsta:")
    brojac = Counter(r["label_vrsta"] for r in test)
    for o in OZNAKE_VRSTA:
        print(f"    {o:<22}{brojac[o]:>5}")
    uk = Counter(r["upravljanje_konkretno"] for r in test if r["label_vrsta"] == "rizik_upravljanje")
    print(f"  upravljanje_konkretno: da {uk['da']}, ne {uk['ne']}")
    print(f"  s napomenom (note): {sum(1 for r in test if r['note'])}")
    dvojbe = sum(1 for r in retci if vrijednost(r.get("dvojba")) == "da")
    print(f"  dvojba = da u tablici: {dvojbe} (ostaje samo u tablici)")


if __name__ == "__main__":
    main()
