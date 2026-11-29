"""Korak 8, usklađivanje testa: tablica za pregled svih 250 testnih oznaka.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave),
tek NAKON što je kappa izračunat (src/korak8_upis.py) i commitan:

    python src/korak8_uskl_tablica.py

Što radi (odluka 26. 11. 2026.): sprema data/oznacavanje/korak8_uskladivanje_250.xlsx sa svih
250 testnih rečenica.
- Gore su rečenice u kojima se prva (korak 6) i druga oznaka (korak 8) razlikuju
  (skupina "razlika"). Za njih je konacna_vrsta PRAZNA: Viktoria je mora odabrati.
- Zatim ostale (skupine "isto" i "samo_prvo"), poredane po prvoj oznaci, instituciji i
  godini, da se lakše pregledaju teme moguće nedosljednosti. Za njih su konačni stupci
  unaprijed popunjeni oznakama iz koraka 6; mijenjaju se samo gdje Viktoria odluči.
- Konačno područje, upravljanje_konkretno i note unaprijed su popunjeni iz koraka 6 u svim retcima.
- Uz svaku promjenu oznake vrsta upisuje se razlog (stupac razlog_promjene).

data/sentences.csv se samo čita. Postojeća tablica se ne prepisuje.
"""

import sys
from pathlib import Path

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:
    raise SystemExit("Nedostaje biblioteka openpyxl. Upiši:  pip install openpyxl")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from korak5_uzorak import OZNAKE_PODRUCJE, OZNAKE_VRSTA, ucitaj_csv  # noqa: E402
from korak6_uzorak import za_excel  # noqa: E402

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
MAPA = DATA / "oznacavanje"
TABLICA_KORAK6 = MAPA / "korak6_test_250.xlsx"
IZLAZ = MAPA / "korak8_uskladivanje_250.xlsx"
KAPPA = KORIJEN / "results" / "korak8_kappa.json"
KOMENTAR6 = "komentar (zašto dvojba, koja druga oznaka)"

STUPCI = [
    # (naslov, širina, izvor); izvor "" = stupac za unos
    ("rb", 5, None),
    ("skupina", 10, "skupina"),
    ("institucija", 14, "institucija"),
    ("godina", 7, "year"),
    ("str.", 6, "page"),
    ("prethodna rečenica", 34, "prev_sentence"),
    ("REČENICA (označava se ova)", 58, "sentence"),
    ("sljedeća rečenica", 34, "next_sentence"),
    ("prva_vrsta (korak 6)", 18, "label_vrsta"),
    ("druga_vrsta (korak 8)", 18, "label_vrsta_pass2"),
    ("dvojba i komentar iz koraka 6", 26, "komentar6"),
    ("konacna_vrsta", 18, "k_vrsta"),
    ("konacno_podrucje", 20, "k_podrucje"),
    ("konacno_upravljanje", 11, "k_upravljanje"),
    ("konacni_note", 12, "k_note"),
    ("razlog_promjene", 34, "razlog"),
    ("sentence_id", 30, "sentence_id"),
]
UNOS = {"konacna_vrsta", "konacno_podrucje", "konacno_upravljanje", "konacni_note", "razlog_promjene"}

PODSJETNIK = [
    "Usklađivanje testa (korak 8). Kappa je već izračunat na oznakama prije usklađivanja.",
    "Skupina 'razlika': prva i druga oznaka se razlikuju; konacna_vrsta je prazna i treba je odabrati.",
    "Ostale skupine: konačni stupci su oznake iz koraka 6; promijeni samo gdje pregled tema pokaže nedosljednost.",
    "Uz svaku promjenu vrste upiši kratak razlog (npr. 'pravilo A: vanjski propis').",
    "konacno_podrucje: prazno za izvan_opsega, inače s popisa. konacno_upravljanje (da/ne): samo za rizik_upravljanje.",
    "Ako promijeniš vrstu, provjeri i područje i upravljanje_konkretno u istom retku.",
    "Ključ za pregled: tekst se ne mijenja; mijenjaju se samo konačni stupci.",
]


def komentari_koraka6():
    if not TABLICA_KORAK6.exists():
        return {}
    ws = load_workbook(TABLICA_KORAK6, read_only=True)["oznake"]
    retci = ws.iter_rows(values_only=True)
    zaglavlje = list(next(retci))
    izlaz = {}
    for r in retci:
        d = dict(zip(zaglavlje, r))
        sid = str(d.get("sentence_id") or "").strip()
        if not sid:
            continue
        dijelovi = []
        if str(d.get("dvojba") or "").strip() == "da":
            dijelovi.append("dvojba")
        if str(d.get(KOMENTAR6) or "").strip():
            dijelovi.append(str(d[KOMENTAR6]).strip())
        izlaz[sid] = ": ".join(dijelovi)
    return izlaz


def main():
    if not KAPPA.exists():
        raise SystemExit("Nema results/korak8_kappa.json. Usklađivanje tek nakon izračuna kappe.")
    institucije = ucitaj_csv(DATA / "institutions.csv")
    imena = {i["institution_id"]: i["name"] for i in institucije}
    test = [r for r in ucitaj_csv(DATA / "sentences.csv") if r["split"] == "test"]
    if len(test) != 250 or sum(1 for r in test if r.get("label_vrsta_pass2", "").strip()) != 150:
        raise SystemExit("Očekivano 250 testnih rečenica, od toga 150 s drugom oznakom. Javi asistentu.")
    kom6 = komentari_koraka6()

    for r in test:
        p2 = r["label_vrsta_pass2"].strip()
        r["skupina"] = "samo_prvo" if not p2 else ("razlika" if p2 != r["label_vrsta"] else "isto")
        r["institucija"] = imena.get(r["institution_id"], r["institution_id"])
        r["komentar6"] = kom6.get(r["sentence_id"], "")
        r["k_vrsta"] = "" if r["skupina"] == "razlika" else r["label_vrsta"]
        r["k_podrucje"] = r["label_podrucje"]
        r["k_upravljanje"] = r["upravljanje_konkretno"]
        r["k_note"] = r["note"]
        r["razlog"] = ""

    razlika = sorted((r for r in test if r["skupina"] == "razlika"),
                     key=lambda r: (r["label_vrsta"], r["label_vrsta_pass2"], r["institucija"], r["year"]))
    ostale = sorted((r for r in test if r["skupina"] != "razlika"),
                    key=lambda r: (OZNAKE_VRSTA.index(r["label_vrsta"]), r["institucija"], r["year"], r["page"]))
    retci = razlika + ostale
    print(f"Testnih rečenica: {len(test)}; razlika {len(razlika)}, "
          f"isto {sum(r['skupina'] == 'isto' for r in test)}, samo_prvo {sum(r['skupina'] == 'samo_prvo' for r in test)}")

    if IZLAZ.exists():
        print(f"  data/oznacavanje/{IZLAZ.name} već postoji i NIJE prepisan (možda je već pregledan).")
        return

    wb = Workbook()
    ws = wb.active
    ws.title = "uskladivanje"
    for s, (naslov, sirina, _) in enumerate(STUPCI, start=1):
        c = ws.cell(row=1, column=s, value=naslov)
        c.font = Font(bold=True)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[c.column_letter].width = sirina
    gore = Alignment(wrap_text=True, vertical="top")
    sivo = Font(size=10, color="555555")
    zuto = PatternFill("solid", fgColor="FFF6CC")
    za_unos = PatternFill("solid", fgColor="E8F1FB")
    crveno = PatternFill("solid", fgColor="F8D7DA")
    for i, r in enumerate(retci, start=1):
        for s, (naslov, sirina, izvor) in enumerate(STUPCI, start=1):
            if izvor is None:
                v = i
            elif izvor in ("year", "page"):
                v = int(r[izvor])
            elif izvor in ("prev_sentence", "sentence", "next_sentence"):
                v = za_excel(r[izvor])
            else:
                v = r[izvor] or None
            c = ws.cell(row=i + 1, column=s, value=v)
            c.alignment = gore
            if naslov.startswith(("prethodna", "sljedeća")):
                c.font = sivo
            elif naslov.startswith("REČENICA"):
                c.font = Font(bold=True)
                c.fill = zuto
            elif naslov in UNOS:
                c.fill = za_unos
            elif naslov == "skupina" and r["skupina"] == "razlika":
                c.fill = crveno
        duljina = max(len(r["sentence"]) / 66, len(r["prev_sentence"]) / 39, len(r["next_sentence"]) / 39, 1)
        ws.row_dimensions[i + 1].height = min(15 * (int(duljina) + 1) + 4, 409)

    zadnji = len(retci) + 1
    slova = {n: ws.cell(row=1, column=i).column_letter for i, (n, _, _) in enumerate(STUPCI, start=1)}
    for popis, naslov in [(OZNAKE_VRSTA, "konacna_vrsta"), (OZNAKE_PODRUCJE, "konacno_podrucje"),
                          (["da", "ne"], "konacno_upravljanje")]:
        dv = DataValidation(type="list", formula1='"' + ",".join(popis) + '"', allow_blank=True)
        dv.error = "Odaberi vrijednost s popisa."
        dv.showErrorMessage = True
        ws.add_data_validation(dv)
        dv.add(f"{slova[naslov]}2:{slova[naslov]}{zadnji}")
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:{slova['sentence_id']}{zadnji}"

    ws2 = wb.create_sheet("podsjetnik")
    for i, t in enumerate(PODSJETNIK, start=1):
        ws2.cell(row=i, column=1, value=t).alignment = Alignment(wrap_text=True)
    ws2.column_dimensions["A"].width = 120
    wb.save(IZLAZ)
    print(f"  Spremljeno: data/oznacavanje/{IZLAZ.name} (filtar u zaglavlju: npr. samo jedna prva_vrsta)")


if __name__ == "__main__":
    main()
