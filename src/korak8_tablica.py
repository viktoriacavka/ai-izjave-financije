"""Korak 8: tablica za ponovno označavanje 150 testnih rečenica.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave):

    python src/korak8_tablica.py

Što radi:
1. Iz data/sentences.csv uzima testne rečenice (split = test, očekivano 250).
2. Izvlači 150 od njih, razmjerno po godinama (metoda najvećeg ostatka, kao u koraku 6),
   sjeme 42, i miješa ih u novi redoslijed.
3. Provjerava da je redoslijed drukčiji od data/oznacavanje/korak6_test_250.xlsx (iz te
   tablice čita samo stupac sentence_id, oznake ne čita).
4. Sprema data/oznacavanje/korak8_ponovno_150.xlsx: institucija, godina, stranica i kontekst
   kao u koraku 6, BEZ prvih oznaka, napomena i dvojbi iz koraka 6 i bez ikakvih prijedloga.
   Upisuje se samo label_vrsta (dvojba i komentar po želji). Područje i upravljanje_konkretno
   se ne traže, jer kappa iz upute (odjeljak 11) mjeri samo oznaku vrsta.

Skripta ne ispisuje i ne sprema nijednu prvu oznaku. data/sentences.csv se samo čita.
Postojeća tablica se ne prepisuje (možda je već označena).
"""

import math
import random
import sys
from collections import Counter
from pathlib import Path

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:
    raise SystemExit("Nedostaje biblioteka openpyxl. Upiši:  pip install openpyxl")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from korak5_uzorak import OZNAKE_VRSTA, ucitaj_csv  # noqa: E402
from korak6_uzorak import razmjerno_po_godinama, za_excel  # noqa: E402

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
MAPA_OZNACAVANJE = DATA / "oznacavanje"
TABLICA_KORAK6 = MAPA_OZNACAVANJE / "korak6_test_250.xlsx"
IZLAZ = MAPA_OZNACAVANJE / "korak8_ponovno_150.xlsx"

SJEME = 42
VELICINA = 150
OCEKIVANO_TESTNIH = 250
TEKSTNI_STUPCI = ("prev_sentence", "sentence", "next_sentence")

STUPCI_TABLICE = [
    # (naslov, širina, izvor); izvor "" = stupac za unos
    ("rb", 5, None),
    ("institucija", 14, "institucija"),
    ("sektor", 11, "sector"),
    ("godina", 7, "year"),
    ("str.", 6, "page"),
    ("prethodna rečenica", 38, "prev_sentence"),
    ("REČENICA (označava se ova)", 62, "sentence"),
    ("sljedeća rečenica", 38, "next_sentence"),
    ("label_vrsta", 20, ""),
    ("dvojba", 8, ""),
    ("komentar (zašto dvojba, koja druga oznaka)", 34, ""),
    ("keyword_hit", 16, "keyword_hit"),
    ("sentence_id", 30, "sentence_id"),
]

PODSJETNIK = [
    "Ponovno označavanje (korak 8). Označi svaku rečenicu iznova, po kodnom listu v2.2 (docs/codebook.md).",
    "Ne otvaraj korak6_test_250.xlsx i ne gledaj testne oznake u sentences.csv dok kappa nije izračunat.",
    "Upisuje se samo label_vrsta. Dvojba i komentar po želji.",
    "Pravila se primjenjuju ovim redom; prvo koje vrijedi određuje oznaku.",
    "1 izvan_opsega: ne govori o AI-ju u samoj instituciji (trendovi, gospodarstvo, AI kod klijenata, životopis).",
    "2 rizik_upravljanje: glavna tema je rizik koji AI donosi instituciji ili pravila, tijela i politike za AI; nijedna primjena.",
    "3 konkretna_primjena: AI se već koristi i navedeno je barem jedno: što sustav radi, mjerljiv podatak ili naziv sustava.",
    "4 plan: imenovana primjena u budućnosti, pilotu, testiranju ili razvoju (i završen pilot bez uvođenja).",
    "5 opcenita_izjava: sve ostalo o vlastitom AI-ju.",
    "Pomoćno pitanje između 3 i 5: bi li čitatelj mogao provjeriti tvrdnju?",
    "Spojene rečenice (pravilo F): jedna oznaka; (1) nijedan dio o vlastitom AI-ju -> izvan_opsega; "
    "(2) nema imenovane primjene, a dio govori o riziku ili upravljanju -> rizik_upravljanje; "
    "(3) inače najkonkretniji dio.",
]


def procjena_visine(vrijednosti):
    redaka = 1
    for (_, sirina, _), v in zip(STUPCI_TABLICE, vrijednosti):
        if v and isinstance(v, str):
            redaka = max(redaka, math.ceil(len(v) / max(sirina * 1.15, 1)))
    return min(15 * redaka + 4, 409)


def spremi_tablicu(putanja, retci, imena):
    wb = Workbook()
    ws = wb.active
    ws.title = "oznake"
    for stupac, (naslov, sirina, _) in enumerate(STUPCI_TABLICE, start=1):
        c = ws.cell(row=1, column=stupac, value=naslov)
        c.font = Font(bold=True)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[c.column_letter].width = sirina

    sivo = Font(size=10, color="555555")
    istaknuto = Font(size=11, bold=True)
    zuto = PatternFill("solid", fgColor="FFF6CC")
    za_unos = PatternFill("solid", fgColor="E8F1FB")
    gore = Alignment(wrap_text=True, vertical="top")

    for i, k in enumerate(retci, start=1):
        vrijednosti = []
        for _, _, izvor in STUPCI_TABLICE:
            if izvor is None:
                vrijednosti.append(i)
            elif izvor == "institucija":
                vrijednosti.append(imena.get(k["institution_id"], k["institution_id"]))
            elif izvor in ("year", "page"):
                vrijednosti.append(int(k[izvor]))
            elif izvor == "":
                vrijednosti.append(None)
            else:
                vrijednosti.append(k[izvor])
        for stupac, v in enumerate(vrijednosti, start=1):
            c = ws.cell(row=i + 1, column=stupac, value=v)
            c.alignment = gore
            naslov, _, izvor = STUPCI_TABLICE[stupac - 1]
            if naslov.startswith(("prethodna", "sljedeća")):
                c.font = sivo
            elif naslov.startswith("REČENICA"):
                c.font = istaknuto
                c.fill = zuto
            elif izvor == "":
                c.fill = za_unos
        ws.row_dimensions[i + 1].height = procjena_visine(vrijednosti)

    zadnji = len(retci) + 1
    slova = {naslov: ws.cell(row=1, column=i).column_letter
             for i, (naslov, _, _) in enumerate(STUPCI_TABLICE, start=1)}
    for popis, naslov in [(OZNAKE_VRSTA, "label_vrsta"), (["da", "ne"], "dvojba")]:
        dv = DataValidation(type="list", formula1='"' + ",".join(popis) + '"', allow_blank=True)
        dv.error = "Odaberi vrijednost s popisa."
        dv.showErrorMessage = True
        ws.add_data_validation(dv)
        dv.add(f"{slova[naslov]}2:{slova[naslov]}{zadnji}")
    ws.freeze_panes = "B2"

    ws2 = wb.create_sheet("podsjetnik")
    for i, tekst in enumerate(PODSJETNIK, start=1):
        ws2.cell(row=i, column=1, value=tekst).alignment = Alignment(wrap_text=True)
    ws2.column_dimensions["A"].width = 120
    wb.save(putanja)


def redoslijed_koraka6():
    """Samo stupac sentence_id iz tablice koraka 6, redom kojim su rečenice bile označavane."""
    if not TABLICA_KORAK6.exists():
        return None
    ws = load_workbook(TABLICA_KORAK6, read_only=True)["oznake"]
    retci = ws.iter_rows(values_only=True)
    zaglavlje = list(next(retci))
    stupac = zaglavlje.index("sentence_id")
    return [str(r[stupac]).strip() for r in retci if r[stupac]]


def main():
    institucije = ucitaj_csv(DATA / "institutions.csv")
    imena = {i["institution_id"]: i["name"] for i in institucije}
    inst_u_grupu = {i["institution_id"]: i["parent_group"] for i in institucije}
    testni = [r for r in ucitaj_csv(DATA / "sentences.csv") if r["split"] == "test"]

    print(f"Testnih rečenica u data/sentences.csv: {len(testni)} (očekivano {OCEKIVANO_TESTNIH})")
    if len(testni) != OCEKIVANO_TESTNIH:
        raise SystemExit("Broj se razlikuje od očekivanog. Tablica NIJE napravljena. Zalijepi ispis asistentu.")
    if any(r.get("label_vrsta_pass2", "").strip() for r in testni):
        print("  UPOZORENJE: neke testne rečenice već imaju label_vrsta_pass2. Zalijepi ispis asistentu.")

    po_godini = Counter(r["year"] for r in testni)
    godine = sorted(po_godini)
    kvote = razmjerno_po_godinama(po_godini, VELICINA)
    rng = random.Random(SJEME)
    uzorak = []
    for g in godine:
        pool = sorted((r for r in testni if r["year"] == g), key=lambda r: r["sentence_id"])
        uzorak += rng.sample(pool, kvote[g])
    rng.shuffle(uzorak)

    print(f"\nUZORAK (sjeme {SJEME}): {len(uzorak)} rečenica")
    print(f"  {'godina':<8}{'testnih':>9}{'u uzorku':>10}")
    for g in godine:
        print(f"  {g:<8}{po_godini[g]:>9}{kvote[g]:>10}")
    po_grupi = Counter(inst_u_grupu[r["institution_id"]] for r in uzorak)
    print("  Po grupi: " + ", ".join(f"{g} {n}" for g, n in sorted(po_grupi.items())))

    stari = redoslijed_koraka6()
    if stari is None:
        print("  Napomena: korak6_test_250.xlsx nije pronađen, usporedba redoslijeda preskočena.")
    else:
        mjesto = {sid: i for i, sid in enumerate(stari)}
        novi = [r["sentence_id"] for r in uzorak]
        nepoznati = [s for s in novi if s not in mjesto]
        if nepoznati:
            raise SystemExit(f"{len(nepoznati)} rečenica iz uzorka nema u korak6_test_250.xlsx. Javi asistentu.")
        susjedni = sum(1 for a, b in zip(novi, novi[1:]) if abs(mjesto[a] - mjesto[b]) == 1)
        isto_mjesto = sum(1 for i, s in enumerate(novi) if mjesto[s] == i)
        print(f"  Redoslijed prema koraku 6: parova koji su i tada bili jedan do drugoga {susjedni} "
              f"od {len(novi) - 1}; na istom rednom broju {isto_mjesto} (slučajno se očekuje oko 1 i oko 0,6)")

    MAPA_OZNACAVANJE.mkdir(parents=True, exist_ok=True)
    if IZLAZ.exists():
        print(f"\n  data/oznacavanje/{IZLAZ.name} već postoji i NIJE prepisan (možda je već označen).")
        return
    ocisceno = 0
    za_tablicu = []
    for r in uzorak:
        kopija = {k: r[k] for k in ("institution_id", "sector", "year", "page", "keyword_hit", "sentence_id")}
        for s in TEKSTNI_STUPCI:
            kopija[s] = za_excel(r[s])
            ocisceno += kopija[s] != r[s]
        za_tablicu.append(kopija)
    print(f"  Polja iz kojih su uklonjeni kontrolni znakovi (samo u tablici): {ocisceno}")
    spremi_tablicu(IZLAZ, za_tablicu, imena)
    print(f"\n  Spremljeno: data/oznacavanje/{IZLAZ.name}")


if __name__ == "__main__":
    main()
