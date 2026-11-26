"""Korak 7.2: tablica za pregled prijedloga asistenta (trening i validacija).

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave):

    python src/korak7_tablica.py

Ulaz (data/oznacavanje/):
- korak7_uzorak.csv                 630 rečenica iz koraka 7.1
- korak7_prijedlozi_asistenta.csv   prijedlozi asistenta (Claude Opus 5.5), po kodnom listu v2.1

Što radi:
1. Provjerava da obje datoteke imaju iste rečenice (rb i sentence_id) i da su prijedlozi s popisa.
2. Sprema data/oznacavanje/korak7_pregled_630.xlsx: stupci label_vrsta, label_podrucje,
   upravljanje_konkretno i note unaprijed su popunjeni prijedlozima. Retci u kojima se asistent
   dvoumio označeni su narančasto (stupac "dvojba asistenta" = da), uz komentar asistenta.
   Viktoria ispravlja samo ono s čime se ne slaže.

Prijedlozi ostaju i u zasebnoj datoteci (korak7_prijedlozi_asistenta.csv), da se nakon pregleda
može izbrojiti koliko ih je promijenjeno. Postojeća tablica se ne prepisuje.
"""

import csv
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from korak5_uzorak import OZNAKE_PODRUCJE, OZNAKE_VRSTA  # noqa: E402

try:
    from openpyxl import Workbook
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:
    raise SystemExit("Nedostaje biblioteka openpyxl. Upiši:  pip install openpyxl")

KORIJEN = Path(__file__).resolve().parent.parent
MAPA = KORIJEN / "data" / "oznacavanje"
UZORAK = MAPA / "korak7_uzorak.csv"
PRIJEDLOZI = MAPA / "korak7_prijedlozi_asistenta.csv"
IZLAZ = MAPA / "korak7_pregled_630.xlsx"

STUPCI = [
    # (naslov, širina, vrsta)
    ("rb", 5, "info"), ("dvojba asistenta", 9, "info"),
    ("institucija", 14, "info"), ("sektor", 11, "info"), ("godina", 7, "info"), ("str.", 6, "info"),
    ("prethodna rečenica", 36, "kontekst"), ("REČENICA (označava se ova)", 60, "recenica"),
    ("sljedeća rečenica", 36, "kontekst"),
    ("label_vrsta", 20, "unos"), ("label_podrucje", 21, "unos"), ("upravljanje_konkretno", 12, "unos"),
    ("note", 11, "unos"), ("komentar asistenta", 34, "kontekst"), ("tvoj komentar", 24, "unos"),
    ("keyword_hit", 16, "info"), ("sentence_id", 30, "info"),
]


def ucitaj(putanja):
    if not putanja.exists():
        raise SystemExit(f"Nema datoteke {putanja.relative_to(KORIJEN)}.")
    with open(putanja, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def za_excel(tekst):
    return ILLEGAL_CHARACTERS_RE.sub("", tekst or "")


def main():
    uzorak = ucitaj(UZORAK)
    prijedlozi = {r["rb"]: r for r in ucitaj(PRIJEDLOZI)}

    problemi = []
    for u in uzorak:
        p = prijedlozi.get(u["rb"])
        if p is None:
            problemi.append(f"rb {u['rb']}: nema prijedloga")
            continue
        if p["sentence_id"] != u["sentence_id"]:
            problemi.append(f"rb {u['rb']}: sentence_id se ne podudara")
        if p["prijedlog_vrsta"] not in OZNAKE_VRSTA:
            problemi.append(f"rb {u['rb']}: vrsta nije s popisa")
        if p["prijedlog_podrucje"] and p["prijedlog_podrucje"] not in OZNAKE_PODRUCJE:
            problemi.append(f"rb {u['rb']}: područje nije s popisa")
    if len(prijedlozi) != len(uzorak):
        problemi.append(f"broj prijedloga {len(prijedlozi)}, broj rečenica {len(uzorak)}")
    print(f"Rečenica u uzorku: {len(uzorak)}, prijedloga: {len(prijedlozi)}")
    if problemi:
        print(f"PROBLEMI ({len(problemi)}), tablica NIJE spremljena:")
        for p in problemi[:30]:
            print("  " + p)
        sys.exit(1)

    if IZLAZ.exists():
        print(f"data/oznacavanje/{IZLAZ.name} već postoji i NIJE prepisan (možda je već pregledan).")
        return

    wb = Workbook()
    ws = wb.active
    ws.title = "oznake"
    for i, (naslov, sirina, _) in enumerate(STUPCI, start=1):
        c = ws.cell(row=1, column=i, value=naslov)
        c.font = Font(bold=True)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[c.column_letter].width = sirina

    sivo = Font(size=10, color="555555")
    zuto = PatternFill("solid", fgColor="FFF6CC")
    plavo = PatternFill("solid", fgColor="E8F1FB")
    narancasto = PatternFill("solid", fgColor="FBE3D6")
    gore = Alignment(wrap_text=True, vertical="top")

    for r, u in enumerate(uzorak, start=2):
        p = prijedlozi[u["rb"]]
        vrijednosti = {
            "rb": int(u["rb"]), "dvojba asistenta": p["dvojba_asistenta"],
            "institucija": u["institucija"], "sektor": u["sector"], "godina": int(u["year"]),
            "str.": int(u["page"]), "prethodna rečenica": za_excel(u["prev_sentence"]),
            "REČENICA (označava se ova)": za_excel(u["sentence"]),
            "sljedeća rečenica": za_excel(u["next_sentence"]),
            "label_vrsta": p["prijedlog_vrsta"], "label_podrucje": p["prijedlog_podrucje"] or None,
            "upravljanje_konkretno": p["prijedlog_upravljanje"] or None,
            "note": p["prijedlog_note"] or None, "komentar asistenta": p["komentar_asistenta"] or None,
            "tvoj komentar": None, "keyword_hit": u["keyword_hit"], "sentence_id": u["sentence_id"],
        }
        najdulji = 1
        for i, (naslov, sirina, vrsta) in enumerate(STUPCI, start=1):
            v = vrijednosti[naslov]
            c = ws.cell(row=r, column=i, value=v)
            c.alignment = gore
            if vrsta == "kontekst":
                c.font = sivo
            elif vrsta == "recenica":
                c.font = Font(bold=True)
                c.fill = zuto
            elif vrsta == "unos":
                c.fill = plavo
            if naslov == "dvojba asistenta" and v == "da":
                c.fill = narancasto
            if isinstance(v, str):
                najdulji = max(najdulji, math.ceil(len(v) / max(sirina * 1.15, 1)))
        ws.row_dimensions[r].height = min(15 * najdulji + 4, 409)

    zadnji = len(uzorak) + 1
    slova = {n: ws.cell(row=1, column=i).column_letter for i, (n, _, _) in enumerate(STUPCI, start=1)}
    for naslov, popis in [("label_vrsta", OZNAKE_VRSTA), ("label_podrucje", OZNAKE_PODRUCJE),
                          ("upravljanje_konkretno", ["da", "ne"])]:
        dv = DataValidation(type="list", formula1='"' + ",".join(popis) + '"', allow_blank=True)
        dv.error = "Odaberi vrijednost s popisa."
        dv.showErrorMessage = True
        ws.add_data_validation(dv)
        dv.add(f"{slova[naslov]}2:{slova[naslov]}{zadnji}")
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:{slova['sentence_id']}{zadnji}"

    ws2 = wb.create_sheet("podsjetnik")
    podsjetnik = [
        "Oznake su prijedlozi asistenta (Claude Opus 5.5) po kodnom listu v2.1. Ispravi samo ono s čime se ne slažeš.",
        "Narančasto 'dvojba asistenta' = da: asistent se dvoumio, u komentaru piše između čega. Te retke pregledaj pažljivo.",
        "Kad si u dilemi, odaberi ono što bi odabrala da je rečenica u testu (ne automatski prijedlog).",
        "label_podrucje: prazno samo za izvan_opsega. upravljanje_konkretno: samo za rizik_upravljanje.",
        "note: tablica, spojene, prekinuta ili OCR (kodni list, odjeljak 5).",
        "Filtar u zaglavlju: npr. prikaži samo 'dvojba asistenta' = da ili samo jednu oznaku.",
    ]
    for i, t in enumerate(podsjetnik, start=1):
        ws2.cell(row=i, column=1, value=t).alignment = Alignment(wrap_text=True)
    ws2.column_dimensions["A"].width = 120
    wb.save(IZLAZ)

    from collections import Counter
    brojac = Counter(p["prijedlog_vrsta"] for p in prijedlozi.values())
    print("Prijedlozi po oznaci:")
    for o in OZNAKE_VRSTA:
        print(f"  {o:<22}{brojac[o]:>5}")
    print(f"  dvojba asistenta = da: {sum(p['dvojba_asistenta'] == 'da' for p in prijedlozi.values())}")
    print(f"Spremljeno: data/oznacavanje/{IZLAZ.name}")


if __name__ == "__main__":
    main()
