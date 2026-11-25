"""Korak 6: uzorak testnih rečenica i tablica za ručno označavanje testa.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave):

    python src/korak6_uzorak.py

Što radi:
1. Iz data/group_split.csv uzima 6 testnih grupa (split = test), a iz data/sentences.csv
   sve kandidate tih grupa (nakon dijeljenja v3 očekuje se 960).
2. Izvlači slučajni uzorak od 250 rečenica, razmjerno po godinama (odjeljak 10 upute),
   sjeme 42. Broj po godini: 250 x udio godine u testnim kandidatima, zaokruženo metodom
   najvećeg ostatka (zbroj je točno 250).
3. Sprema tablicu za označavanje data/oznacavanje/korak6_test_250.xlsx, istog oblika kao
   u koraku 5 (padajući izbornici, podsjetnik), BEZ ikakvih prijedloga oznaka.
   Rečenice su izmiješane (godine i institucije nisu poredane).

data/sentences.csv i data/group_split.csv se samo čitaju, ne mijenjaju se.
Postojeća tablica se ne prepisuje (možda je već označena).
"""

import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from korak5_uzorak import kljuc_teksta, spremi_tablicu, ucitaj_csv  # noqa: E402

try:
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
except ImportError:
    raise SystemExit("Nedostaje biblioteka openpyxl. Upiši:  pip install openpyxl")

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
MAPA_OZNACAVANJE = DATA / "oznacavanje"
IZLAZ = MAPA_OZNACAVANJE / "korak6_test_250.xlsx"

SJEME = 42
VELICINA_UZORKA = 250
OCEKIVANO_TESTNIH = 960   # nakon dijeljenja v3 (stanje 24. 11. 2026.)


TEKSTNI_STUPCI = ("prev_sentence", "sentence", "next_sentence")


def za_excel(tekst):
    """Uklanja nevidljive kontrolne znakove iz PDF-a koje Excel ne prihvaća (npr. uz oznaku •).

    Isto čišćenje radi korak6_upis.py prije usporedbe s data/sentences.csv.
    Sam data/sentences.csv se ne mijenja.
    """
    return ILLEGAL_CHARACTERS_RE.sub("", tekst or "")


def razmjerno_po_godinama(broj_po_godini, n):
    """Metoda najvećeg ostatka: cijeli dijelovi pa ostatak redom najvećih ostataka."""
    ukupno = sum(broj_po_godini.values())
    kvote = {g: n * c / ukupno for g, c in broj_po_godini.items()}
    dodijeljeno = {g: int(k) for g, k in kvote.items()}
    ostatak = n - sum(dodijeljeno.values())
    for g in sorted(kvote, key=lambda g: (-(kvote[g] - dodijeljeno[g]), g))[:ostatak]:
        dodijeljeno[g] += 1
    return dodijeljeno


def main():
    institucije = ucitaj_csv(DATA / "institutions.csv")
    kandidati = ucitaj_csv(DATA / "sentences.csv")
    split = ucitaj_csv(DATA / "group_split.csv")
    imena = {i["institution_id"]: i["name"] for i in institucije}
    inst_u_grupu = {i["institution_id"]: i["parent_group"] for i in institucije}

    testne = sorted(r["parent_group"] for r in split if r["split"] == "test")
    print(f"Testne grupe iz data/group_split.csv ({len(testne)}): {', '.join(testne)}")

    if any(k.get("label_vrsta", "").strip() for k in kandidati):
        print("Napomena: data/sentences.csv već ima neke oznake (to ne smeta uzorku).")

    testni = [k for k in kandidati if inst_u_grupu[k["institution_id"]] in testne]
    print(f"Kandidata u testnim grupama: {len(testni)} (očekivano {OCEKIVANO_TESTNIH})")
    po_grupi = Counter(inst_u_grupu[k["institution_id"]] for k in testni)
    for g in testne:
        print(f"  {g:<32}{po_grupi[g]:>5}")
    if len(testni) != OCEKIVANO_TESTNIH:
        print("  UPOZORENJE: broj se razlikuje od očekivanog. Zalijepi ispis asistentu prije označavanja.")

    po_godini = Counter(k["year"] for k in testni)
    godine = sorted(po_godini)
    kvote = razmjerno_po_godinama(po_godini, min(VELICINA_UZORKA, len(testni)))

    rng = random.Random(SJEME)
    uzorak = []
    for g in godine:
        pool = sorted((k for k in testni if k["year"] == g), key=lambda k: k["sentence_id"])
        uzorak += rng.sample(pool, kvote[g])
    rng.shuffle(uzorak)

    print()
    print(f"UZORAK (sjeme {SJEME}): {len(uzorak)} rečenica")
    print(f"  {'godina':<8}{'kandidata':>10}{'udio':>8}{'u uzorku':>10}")
    for g in godine:
        udio = f"{po_godini[g] / len(testni):.1%}".replace(".", ",")
        print(f"  {g:<8}{po_godini[g]:>10}{udio:>8}{kvote[g]:>10}")
    u_uzorku_po_grupi = Counter(inst_u_grupu[k["institution_id"]] for k in uzorak)
    print("  Po grupi: " + ", ".join(f"{g} {u_uzorku_po_grupi[g]}" for g in testne))
    print(f"  Različitih izvješća (institucija i godina): "
          f"{len({(k['institution_id'], k['year']) for k in uzorak})}")
    tekstovi = Counter(kljuc_teksta(k["sentence"]) for k in uzorak)
    ponovljeni = sum(c - 1 for c in tekstovi.values() if c > 1)
    print(f"  Isti tekst iz različitih godina (ponavljanja u uzorku): {ponovljeni}")

    MAPA_OZNACAVANJE.mkdir(parents=True, exist_ok=True)
    if IZLAZ.exists():
        print(f"\n  data/oznacavanje/{IZLAZ.name} već postoji i NIJE prepisan (možda je već označen).")
        return
    ocisceno = 0
    za_tablicu = []
    for k in uzorak:
        kopija = dict(k)
        for stupac in TEKSTNI_STUPCI:
            kopija[stupac] = za_excel(k[stupac])
            ocisceno += kopija[stupac] != k[stupac]
        za_tablicu.append(kopija)
    print(f"  Polja iz kojih su uklonjeni kontrolni znakovi (samo u tablici): {ocisceno}")
    spremi_tablicu(IZLAZ, za_tablicu, imena)
    print(f"\n  Spremljeno: data/oznacavanje/{IZLAZ.name}")


if __name__ == "__main__":
    main()
