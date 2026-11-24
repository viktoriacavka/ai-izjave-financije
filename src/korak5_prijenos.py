"""Korak 5.3: prijenos oznaka probe na rečenice iz ponovnog izdvajanja (dijeljenje v3).

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave),
NAKON ponovnog pokretanja src/extract.py:

    python src/korak5_prijenos.py

Ulaz (data/oznacavanje/):
- korak5_proba_100.xlsx          Viktorijine oznake (prvi krug, kodni list v1)
- korak5_prijedlozi_v2.csv       asistentovi prijedlozi po kodnom listu v2
- korak5_provjera_20.xlsx        20 neoznačenih rečenica za završnu provjeru
- data/sentences.csv             novo izdvajanje

Što radi:
1. Svaku staru rečenicu traži u novom sentences.csv, u istom dokumentu:
   najprije isti tekst, a ako ga nema, novu rečenicu koja sadrži staru ili je sadržana u njoj
   (to su rečenice koje su odluke I i J podijelile ili spojile).
2. Sprema data/oznacavanje/korak5_proba_v2.xlsx: novi tekst, tvoja oznaka iz prvog kruga,
   prijedlog v2 i stupci KONAČNO, unaprijed popunjeni prijedlogom v2. Stupac "pregledati" = da
   kad se tvoja oznaka i prijedlog razlikuju ili se tekst rečenice promijenio.
3. Sprema data/oznacavanje/korak5_provjera_20_v2.xlsx (novi tekst, bez oznaka).

Stare datoteke se ne mijenjaju.
"""

import csv
import re
import sys
from pathlib import Path

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:
    raise SystemExit("Nedostaje biblioteka openpyxl. Upiši:  pip install openpyxl")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from korak5_uzorak import OZNAKE_PODRUCJE, OZNAKE_VRSTA, spremi_tablicu  # noqa: E402

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
MAPA = DATA / "oznacavanje"


def norm(tekst):
    return re.sub(r"\s+", " ", (tekst or "")).strip().lower()


def report_iz_id(sentence_id):
    return sentence_id.rsplit("_p", 1)[0]


def ucitaj_xlsx(putanja):
    ws = load_workbook(putanja)["oznake"]
    zaglavlje = [c.value for c in ws[1]]
    return [dict(zip(zaglavlje, r)) for r in ws.iter_rows(min_row=2, values_only=True)]


def nadji_parove(stari_id, stari_tekst, po_izvjescu):
    nove = po_izvjescu.get(report_iz_id(stari_id), [])
    s = norm(stari_tekst)
    isti = [n for n in nove if norm(n["sentence"]) == s]
    if isti:
        return isti[:1], "isti tekst"
    slicni = [n for n in nove if len(norm(n["sentence"])) > 20
              and (norm(n["sentence"]) in s or s in norm(n["sentence"]))]
    if len(slicni) == 1:
        return slicni, "tekst izmijenjen"
    if len(slicni) > 1:
        return slicni, "podijeljena: više kandidata"
    return [], "nema para"


STUPCI = [
    # (naslov, širina, vrsta stupca)
    ("rb", 5, "info"), ("pregledati", 10, "info"), ("status", 16, "info"),
    ("institucija", 14, "info"), ("godina", 7, "info"), ("str.", 6, "info"),
    ("prethodna rečenica", 34, "kontekst"), ("REČENICA (nova)", 58, "recenica"),
    ("sljedeća rečenica", 34, "kontekst"), ("stari tekst (ako se promijenio)", 34, "kontekst"),
    ("tvoja v1: vrsta", 17, "v1"), ("tvoja v1: područje", 17, "v1"), ("tvoja v1: upravljanje", 9, "v1"),
    ("prijedlog v2: napomena", 30, "v2"),
    ("label_vrsta", 20, "unos"), ("label_podrucje", 21, "unos"),
    ("upravljanje_konkretno", 12, "unos"), ("note", 12, "unos"), ("komentar", 26, "unos"),
    ("sentence_id", 30, "info"), ("stari sentence_id", 30, "info"),
]


def spremi_probu_v2(putanja, retci):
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
    for r, red in enumerate(retci, start=2):
        najdulji = 1
        for i, (naslov, sirina, vrsta) in enumerate(STUPCI, start=1):
            v = red.get(naslov)
            c = ws.cell(row=r, column=i, value=v)
            c.alignment = gore
            if vrsta in ("kontekst", "v1"):
                c.font = sivo
            elif vrsta == "recenica":
                c.font = Font(bold=True)
                c.fill = zuto
            elif vrsta == "unos":
                c.fill = plavo
            if naslov == "pregledati" and v == "da":
                c.fill = narancasto
            if isinstance(v, str):
                najdulji = max(najdulji, -(-len(v) // max(int(sirina * 1.15), 1)))
        ws.row_dimensions[r].height = min(15 * najdulji + 4, 409)
    zadnji = len(retci) + 1
    slova = {n: ws.cell(row=1, column=i).column_letter for i, (n, _, _) in enumerate(STUPCI, start=1)}
    for naslov, popis in [("label_vrsta", OZNAKE_VRSTA), ("label_podrucje", OZNAKE_PODRUCJE),
                          ("upravljanje_konkretno", ["da", "ne"])]:
        dv = DataValidation(type="list", formula1='"' + ",".join(popis) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{slova[naslov]}2:{slova[naslov]}{zadnji}")
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:{slova['stari sentence_id']}{zadnji}"
    wb.save(putanja)


def main():
    with open(DATA / "sentences.csv", newline="", encoding="utf-8") as f:
        nove = list(csv.DictReader(f))
    with open(DATA / "institutions.csv", newline="", encoding="utf-8") as f:
        imena = {r["institution_id"]: r["name"] for r in csv.DictReader(f)}
    po_izvjescu = {}
    for n in nove:
        po_izvjescu.setdefault(n["report_id"], []).append(n)

    with open(MAPA / "korak5_prijedlozi_v2.csv", newline="", encoding="utf-8") as f:
        prijedlozi = {r["old_sentence_id"]: r for r in csv.DictReader(f)}
    proba = ucitaj_xlsx(MAPA / "korak5_proba_100.xlsx")

    retci, statusi = [], {}
    for stari in proba:
        sid = stari["sentence_id"]
        stari_tekst = stari["REČENICA (označava se ova)"]
        parovi, status = nadji_parove(sid, stari_tekst, po_izvjescu)
        statusi[status] = statusi.get(status, 0) + 1
        p = prijedlozi.get(sid, {})
        v1 = (stari.get("label_vrsta") or "", stari.get("label_podrucje") or "",
              stari.get("upravljanje_konkretno") or "")
        v2 = (p.get("prijedlog_vrsta", ""), p.get("prijedlog_podrucje", ""),
              p.get("prijedlog_upravljanje", ""))
        for novi in (parovi or [None]):
            promijenjen = status != "isti tekst"
            retci.append({
                "rb": stari["rb"],
                "pregledati": "da" if (v1 != v2 or promijenjen or not v2[0]) else "ne",
                "status": status,
                "institucija": imena.get(novi["institution_id"], "") if novi else stari["institucija"],
                "godina": int(novi["year"]) if novi else stari["godina"],
                "str.": int(novi["page"]) if novi else stari["str."],
                "prethodna rečenica": novi["prev_sentence"] if novi else stari["prethodna rečenica"],
                "REČENICA (nova)": novi["sentence"] if novi else "(nema para u novom izdvajanju)",
                "sljedeća rečenica": novi["next_sentence"] if novi else stari["sljedeća rečenica"],
                "stari tekst (ako se promijenio)": stari_tekst if promijenjen else "",
                "tvoja v1: vrsta": v1[0], "tvoja v1: područje": v1[1], "tvoja v1: upravljanje": v1[2],
                "prijedlog v2: napomena": p.get("napomena", ""),
                "label_vrsta": v2[0], "label_podrucje": v2[1], "upravljanje_konkretno": v2[2],
                "note": p.get("prijedlog_note", ""), "komentar": "",
                "sentence_id": novi["sentence_id"] if novi else "",
                "stari sentence_id": sid,
            })

    izlaz = MAPA / "korak5_proba_v2.xlsx"
    if izlaz.exists():
        raise SystemExit(f"{izlaz.name} već postoji i neće biti prepisan. Javi asistentu.")
    spremi_probu_v2(izlaz, retci)

    print("PROBA: prijenos na novo izdvajanje")
    for s in ["isti tekst", "tekst izmijenjen", "podijeljena: više kandidata", "nema para"]:
        print(f"  {s:<30}{statusi.get(s, 0):>4}")
    print(f"  redaka u novoj tablici: {len(retci)}")
    print(f"  za pregled (pregledati = da): {sum(r['pregledati'] == 'da' for r in retci)}")
    print("  Promijenjene rečenice:")
    for r in retci:
        if r["status"] != "isti tekst":
            print(f"    rb {r['rb']:>3} {r['status']}: {r['REČENICA (nova)'][:160]}")
    print(f"  Spremljeno: data/oznacavanje/{izlaz.name}")

    # Završna provjera: isti postupak, bez oznaka
    provjera = ucitaj_xlsx(MAPA / "korak5_provjera_20.xlsx")
    nove_provjere, nema = [], 0
    for stari in provjera:
        parovi, status = nadji_parove(stari["sentence_id"], stari["REČENICA (označava se ova)"], po_izvjescu)
        if not parovi:
            nema += 1
        nove_provjere += parovi[:1]
    izlaz2 = MAPA / "korak5_provjera_20_v2.xlsx"
    if izlaz2.exists():
        raise SystemExit(f"{izlaz2.name} već postoji i neće biti prepisan. Javi asistentu.")
    spremi_tablicu(izlaz2, nove_provjere, imena)
    print()
    print(f"PROVJERA: {len(nove_provjere)} rečenica preneseno, bez para: {nema}")
    print(f"  Spremljeno: data/oznacavanje/{izlaz2.name}")


if __name__ == "__main__":
    main()
