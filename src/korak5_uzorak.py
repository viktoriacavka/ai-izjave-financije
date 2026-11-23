"""Korak 5.1: odabir testnih grupa i uzorak rečenica za probu označavanja.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave):

    python src/korak5_uzorak.py

Što radi:
1. Testne grupe (odjeljak 10 upute): iz 30 vlasničkih grupa (stupac parent_group) nasumično,
   sa sjemenom 42, izvlači 3 bankarske i 3 osigurateljne grupe. Ako zajedno imaju manje od
   150 kandidata, dodaje sljedeću bankarsku i sljedeću osigurateljnu grupu iz istog ždrijeba.
   Rezultat sprema u data/group_split.csv (sve grupe, redoslijed ždrijeba, split = test ili prazno).
2. Uzorak za probu (korak 5): samo iz grupa koje NISU testne. Po 12 rečenica za svaku godinu
   i sektor (5 godina x 2 sektora x 12 = 120), najviše 2 rečenice iz istog izvješća
   (institucija i godina), bez istog teksta dvaput. Od svakih 12: 10 ide u probu (100 rečenica),
   2 u završnu provjeru (20 novih rečenica za uvjet "gotovo kad").
3. Sprema dvije tablice s padajućim izbornicima:
   data/oznacavanje/korak5_proba_100.xlsx i data/oznacavanje/korak5_provjera_20.xlsx

data/sentences.csv se samo čita, ne mijenja se.
"""

import csv
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:
    raise SystemExit(
        "Nedostaje biblioteka openpyxl.\n"
        "Upiši:  pip install openpyxl\n"
        "pa ponovno pokreni:  python src/korak5_uzorak.py"
    )

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
MAPA_OZNACAVANJE = DATA / "oznacavanje"

SJEME = 42
TESTNIH_PO_SEKTORU = 3
NAJMANJE_TESTNIH_KANDIDATA = 150
PO_CELIJI = 12            # godina x sektor
U_PROBU_PO_CELIJI = 10    # ostatak (2) ide u završnu provjeru
NAJVISE_PO_IZVJESCU = 2

OZNAKE_VRSTA = ["izvan_opsega", "rizik_upravljanje", "konkretna_primjena", "plan", "opcenita_izjava"]
OZNAKE_PODRUCJE = [
    "rizik_cijena", "operativna_obrada", "klijenti_prodaja", "prijevare_uskladjenost",
    "interni_rad", "ostalo", "vise_podrucja", "nije_navedeno",
]


def ucitaj_csv(putanja):
    with open(putanja, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def kljuc_teksta(tekst):
    return re.sub(r"\s+", " ", tekst).strip().lower()


# ---------------------------------------------------------------------------
# 1. Testne grupe
# ---------------------------------------------------------------------------

def odaberi_testne_grupe(institucije, kandidati):
    sektor_grupe = {}
    for inst in institucije:
        sektor_grupe[inst["parent_group"]] = inst["sector"]
    inst_u_grupu = {inst["institution_id"]: inst["parent_group"] for inst in institucije}

    broj_po_grupi = Counter(inst_u_grupu[k["institution_id"]] for k in kandidati)

    rng = random.Random(SJEME)
    redoslijed = {}
    testne = []
    for sektor in ["banka", "osiguratelj"]:
        grupe = sorted(g for g, s in sektor_grupe.items() if s == sektor)
        izmijesane = rng.sample(grupe, len(grupe))
        for i, g in enumerate(izmijesane, start=1):
            redoslijed[g] = i
        testne += izmijesane[:TESTNIH_PO_SEKTORU]

    # Pravilo iz odjeljka 10: ako testne grupe imaju manje od 150 kandidata, dodaj po jednu.
    dodano = 0
    while sum(broj_po_grupi[g] for g in testne) < NAJMANJE_TESTNIH_KANDIDATA:
        dodano += 1
        for sektor in ["banka", "osiguratelj"]:
            sljedeca = [g for g, r in redoslijed.items()
                        if sektor_grupe[g] == sektor and r == TESTNIH_PO_SEKTORU + dodano]
            testne += sljedeca
        if dodano > 5:
            raise SystemExit("Testne grupe i nakon dodavanja imaju premalo kandidata. Javi asistentu.")

    retci = []
    for g in sorted(sektor_grupe, key=lambda x: (sektor_grupe[x], redoslijed[x])):
        retci.append({
            "parent_group": g,
            "sector": sektor_grupe[g],
            "n_candidates": broj_po_grupi[g],
            "draw_order": redoslijed[g],
            "seed": SJEME,
            "split": "test" if g in testne else "",
        })
    return set(testne), retci, inst_u_grupu, dodano


def spremi_ili_provjeri_split(retci):
    putanja = DATA / "group_split.csv"
    stupci = ["parent_group", "sector", "n_candidates", "draw_order", "seed", "split"]
    if putanja.exists():
        postojece = ucitaj_csv(putanja)
        stare = {r["parent_group"]: r["split"] for r in postojece}
        nove = {r["parent_group"]: r["split"] for r in retci}
        if stare != nove:
            raise SystemExit(
                "data/group_split.csv već postoji i razlikuje se od novog ždrijeba.\n"
                "Skripta ga neće prepisati. Javi asistentu."
            )
        print("data/group_split.csv već postoji i jednak je novom ždrijebu (nije prepisan).")
        return
    with open(putanja, "w", newline="", encoding="utf-8") as f:
        pisac = csv.DictWriter(f, fieldnames=stupci)
        pisac.writeheader()
        pisac.writerows(retci)
    print("Spremljeno: data/group_split.csv")


# ---------------------------------------------------------------------------
# 2. Uzorak za probu
# ---------------------------------------------------------------------------

def uzorkuj(kandidati, testne, inst_u_grupu):
    izvan_testa = [k for k in kandidati if inst_u_grupu[k["institution_id"]] not in testne]
    celije = defaultdict(list)
    for k in izvan_testa:
        celije[(k["year"], k["sector"])].append(k)

    rng = random.Random(SJEME)
    vidjeni_tekstovi = set()
    proba, provjera, manjak = [], [], []
    for celija in sorted(celije):
        pool = sorted(celije[celija], key=lambda k: k["sentence_id"])
        rng.shuffle(pool)
        po_izvjescu = Counter()
        odabrane = []
        for k in pool:
            izvjesce = (k["institution_id"], k["year"])
            tekst = kljuc_teksta(k["sentence"])
            if po_izvjescu[izvjesce] >= NAJVISE_PO_IZVJESCU or tekst in vidjeni_tekstovi:
                continue
            odabrane.append(k)
            po_izvjescu[izvjesce] += 1
            vidjeni_tekstovi.add(tekst)
            if len(odabrane) == PO_CELIJI:
                break
        if len(odabrane) < PO_CELIJI:
            manjak.append((celija, len(odabrane)))
        proba += odabrane[:U_PROBU_PO_CELIJI]
        provjera += odabrane[U_PROBU_PO_CELIJI:]
    rng.shuffle(proba)
    rng.shuffle(provjera)
    return proba, provjera, manjak, len(izvan_testa)


# ---------------------------------------------------------------------------
# 3. Tablice za označavanje
# ---------------------------------------------------------------------------

STUPCI_TABLICE = [
    # (naslov, širina, izvor)
    ("rb", 5, None),
    ("institucija", 14, "institucija"),
    ("sektor", 11, "sector"),
    ("godina", 7, "year"),
    ("str.", 6, "page"),
    ("prethodna rečenica", 38, "prev_sentence"),
    ("REČENICA (označava se ova)", 62, "sentence"),
    ("sljedeća rečenica", 38, "next_sentence"),
    ("label_vrsta", 20, ""),
    ("label_podrucje", 21, ""),
    ("upravljanje_konkretno", 12, ""),
    ("dvojba", 8, ""),
    ("komentar (zašto dvojba, koja druga oznaka)", 34, ""),
    ("note", 12, ""),
    ("keyword_hit", 16, "keyword_hit"),
    ("sentence_id", 30, "sentence_id"),
]


def procjena_visine(redak_vrijednosti):
    redaka = 1
    for (naslov, sirina, _), vrijednost in zip(STUPCI_TABLICE, redak_vrijednosti):
        if vrijednost and isinstance(vrijednost, str):
            znakova_u_retku = max(sirina * 1.15, 1)
            redaka = max(redaka, math.ceil(len(vrijednost) / znakova_u_retku))
    return min(15 * redaka + 4, 409)


def spremi_tablicu(putanja, retci, imena_institucija):
    wb = Workbook()
    ws = wb.active
    ws.title = "oznake"

    zaglavlje_font = Font(bold=True)
    for stupac, (naslov, sirina, _) in enumerate(STUPCI_TABLICE, start=1):
        celija = ws.cell(row=1, column=stupac, value=naslov)
        celija.font = zaglavlje_font
        celija.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[celija.column_letter].width = sirina

    sivo = Font(size=10, color="555555")
    istaknuto = Font(size=11, bold=True)
    zuto = PatternFill("solid", fgColor="FFF6CC")
    za_unos = PatternFill("solid", fgColor="E8F1FB")
    gore = Alignment(wrap_text=True, vertical="top")

    for i, k in enumerate(retci, start=1):
        red = i + 1
        vrijednosti = []
        for naslov, _, izvor in STUPCI_TABLICE:
            if izvor is None:
                vrijednosti.append(i)
            elif izvor == "institucija":
                vrijednosti.append(imena_institucija.get(k["institution_id"], k["institution_id"]))
            elif izvor in ("year", "page"):
                vrijednosti.append(int(k[izvor]))
            elif izvor == "":
                vrijednosti.append(None)
            else:
                vrijednosti.append(k[izvor])
        for stupac, vrijednost in enumerate(vrijednosti, start=1):
            celija = ws.cell(row=red, column=stupac, value=vrijednost)
            celija.alignment = gore
            naslov = STUPCI_TABLICE[stupac - 1][0]
            if naslov.startswith("prethodna") or naslov.startswith("sljedeća"):
                celija.font = sivo
            elif naslov.startswith("REČENICA"):
                celija.font = istaknuto
                celija.fill = zuto
            elif STUPCI_TABLICE[stupac - 1][2] == "":
                celija.fill = za_unos
        ws.row_dimensions[red].height = procjena_visine(vrijednosti)

    zadnji = len(retci) + 1

    def izbornik(popis, slovo_stupca):
        dv = DataValidation(type="list", formula1='"' + ",".join(popis) + '"', allow_blank=True)
        dv.error = "Odaberi vrijednost s popisa."
        dv.showErrorMessage = True
        ws.add_data_validation(dv)
        dv.add(f"{slovo_stupca}2:{slovo_stupca}{zadnji}")

    slova = {naslov: ws.cell(row=1, column=i).column_letter
             for i, (naslov, _, _) in enumerate(STUPCI_TABLICE, start=1)}
    izbornik(OZNAKE_VRSTA, slova["label_vrsta"])
    izbornik(OZNAKE_PODRUCJE, slova["label_podrucje"])
    izbornik(["da", "ne"], slova["upravljanje_konkretno"])
    izbornik(["da", "ne"], slova["dvojba"])

    ws.freeze_panes = "B2"

    # Drugi list: kratki podsjetnik (puna pravila su u docs/codebook.md)
    ws2 = wb.create_sheet("podsjetnik")
    podsjetnik = [
        "Pravila se primjenjuju ovim redom; prvo koje vrijedi određuje oznaku. Puna pravila: docs/codebook.md",
        "1 izvan_opsega: ne govori o AI-ju u samoj instituciji (trendovi, gospodarstvo, AI kod klijenata, životopis).",
        "2 rizik_upravljanje: glavna tema je rizik koji AI donosi instituciji ili pravila, tijela i politike za AI; nijedna primjena.",
        "3 konkretna_primjena: AI se već koristi i navedeno je barem jedno: što sustav radi, mjerljiv podatak ili naziv sustava.",
        "4 plan: imenovana primjena u budućnosti, pilotu, testiranju ili razvoju (i završen pilot bez uvođenja).",
        "5 opcenita_izjava: sve ostalo o vlastitom AI-ju.",
        "Pomoćno pitanje između 3 i 5: bi li čitatelj mogao provjeriti tvrdnju?",
        "label_podrucje: za sve osim izvan_opsega. upravljanje_konkretno: samo za rizik_upravljanje.",
        "dvojba: 'da' kad se dvoumiš; u komentar upiši između kojih oznaka i zašto.",
        "note: podaci, npr. 'tablica' (zalijepljena tablica ili zaglavlje) ili 'OCR'.",
    ]
    for i, tekst in enumerate(podsjetnik, start=1):
        ws2.cell(row=i, column=1, value=tekst).alignment = Alignment(wrap_text=True)
    ws2.column_dimensions["A"].width = 120

    wb.save(putanja)


# ---------------------------------------------------------------------------

def main():
    institucije = ucitaj_csv(DATA / "institutions.csv")
    kandidati = ucitaj_csv(DATA / "sentences.csv")
    imena = {i["institution_id"]: i["name"] for i in institucije}
    print(f"Učitano: {len(institucije)} institucija, {len(kandidati)} kandidata")
    print()

    testne, retci_split, inst_u_grupu, dodano = odaberi_testne_grupe(institucije, kandidati)

    print(f"TESTNE GRUPE (sjeme {SJEME}):")
    po_grupi_godini = Counter((inst_u_grupu[k["institution_id"]], k["year"]) for k in kandidati)
    godine = sorted({k["year"] for k in kandidati})
    print(f"  {'grupa':<32}{'sektor':<13}" + "".join(f"{g:>7}" for g in godine) + f"{'ukupno':>9}")
    for r in retci_split:
        if r["split"] == "test":
            g = r["parent_group"]
            print(f"  {g:<32}{r['sector']:<13}"
                  + "".join(f"{po_grupi_godini[(g, god)]:>7}" for god in godine)
                  + f"{r['n_candidates']:>9}")
    ukupno_test = sum(r["n_candidates"] for r in retci_split if r["split"] == "test")
    print(f"  Ukupno kandidata u testnim grupama: {ukupno_test} (uvjet: najmanje {NAJMANJE_TESTNIH_KANDIDATA})")
    print(f"  Dodano grupa po sektoru zbog premalo kandidata: {dodano}")
    print()
    spremi_ili_provjeri_split(retci_split)
    print()

    proba, provjera, manjak, broj_izvan = uzorkuj(kandidati, testne, inst_u_grupu)
    print(f"UZORAK ZA PROBU (samo izvan testnih grupa: {broj_izvan} kandidata)")
    print(f"  proba: {len(proba)} rečenica, završna provjera: {len(provjera)} rečenica")

    # Provjera da nijedna rečenica nije iz testne grupe
    iz_testa = [k for k in proba + provjera if inst_u_grupu[k["institution_id"]] in testne]
    print(f"  rečenica iz testnih grupa u uzorku: {len(iz_testa)} (mora biti 0)")
    if iz_testa:
        raise SystemExit("Greška: uzorak sadrži rečenice testnih grupa. Javi asistentu.")

    print()
    print("  Proba po godini i sektoru:")
    raspodjela = Counter((k["year"], k["sector"]) for k in proba)
    for god in godine:
        print(f"    {god}: banka {raspodjela[(god, 'banka')]:>2}, osiguratelj {raspodjela[(god, 'osiguratelj')]:>2}")
    print(f"  Proba: različitih institucija {len({k['institution_id'] for k in proba})}, "
          f"različitih izvješća {len({(k['institution_id'], k['year']) for k in proba})}")
    if manjak:
        print("  Upozorenje, ćelije s manje od 12 rečenica: "
              + ", ".join(f"{c[0]} {c[1]}: {n}" for c, n in manjak))

    MAPA_OZNACAVANJE.mkdir(parents=True, exist_ok=True)
    for ime, retci in [("korak5_proba_100.xlsx", proba), ("korak5_provjera_20.xlsx", provjera)]:
        putanja = MAPA_OZNACAVANJE / ime
        if putanja.exists():
            print(f"  data/oznacavanje/{ime} već postoji i NIJE prepisan (možda je već označen).")
            continue
        spremi_tablicu(putanja, retci, imena)
        print(f"  Spremljeno: data/oznacavanje/{ime}")


if __name__ == "__main__":
    main()
