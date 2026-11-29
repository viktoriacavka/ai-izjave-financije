"""Korak 8: upis drugih oznaka u label_vrsta_pass2 i Cohenov kappa.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave),
NAKON što je data/oznacavanje/korak8_ponovno_150.xlsx označen i spremljen (Excel zatvoren):

    python -u src/korak8_upis.py | tee results/ispis_korak8.txt

Što radi:
1. Tehnička provjera tablice (sadržaj oznaka se ne provjerava): 150 redaka, label_vrsta
   popunjen i s popisa, sentence_id postoji, rečenica je testna (split = test), tekst je isti
   kao u data/sentences.csv, nijedna rečenica dvaput. Kod problema ništa ne mijenja i ne
   ispisuje nijednu prvu oznaku.
2. Upisuje drugu oznaku u stupac label_vrsta_pass2 u data/sentences.csv (ako stupca nema,
   dodaje ga iza stupca split). Prva oznaka (label_vrsta) i ostali stupci se NE mijenjaju.
3. Računa slaganje prve (korak 6) i druge oznake (korak 8) PRIJE usklađivanja:
   postotak slaganja, Cohenov kappa, 95 % interval pouzdanosti (bootstrap, 2.000 uzoraka,
   sjeme 42), kappa po klasi (klasa naspram svih ostalih) i matricu prva x druga oznaka.
   Sprema results/korak8_kappa.json.

Skripta se smije pokretati više puta: ako su druge oznake već upisane i iste, samo ponovno
računa kappa.
"""

import csv
import json
import os
import sys
from collections import Counter
from datetime import date
from pathlib import Path

try:
    import numpy as np
    from openpyxl import load_workbook
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    from sklearn.metrics import cohen_kappa_score, confusion_matrix
except ImportError as e:
    raise SystemExit(f"Nedostaje biblioteka ({e.name}). Upiši:  pip install openpyxl scikit-learn")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from korak5_uzorak import OZNAKE_VRSTA, kljuc_teksta  # noqa: E402

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
RESULTS = KORIJEN / "results"
TABLICA = DATA / "oznacavanje" / "korak8_ponovno_150.xlsx"
SENTENCES = DATA / "sentences.csv"
STUPAC_RECENICE = "REČENICA (označava se ova)"

POTREBNO = 150
DATUM_PRVOG = date(2026, 11, 25)       # korak 6, ručno označavanje testa
SJEME = 42
BOOTSTRAP = 2000
PRAG_UPUTE = 0.6                       # odjeljak 16 upute
KRATICE = {"izvan_opsega": "izvan", "rizik_upravljanje": "rizik", "konkretna_primjena": "konkr",
           "plan": "plan", "opcenita_izjava": "opcen"}


def vrijednost(v):
    return "" if v is None else str(v).strip()


def opis_kappe(k):
    """Ljestvica Landisa i Kocha (1977.), uobičajena za tumačenje kappe."""
    if k < 0:
        return "lošije od slučajnog"
    for granica, opis in [(0.20, "neznatno"), (0.40, "slabo"), (0.60, "umjereno"),
                          (0.80, "znatno"), (1.00, "gotovo potpuno")]:
        if k <= granica:
            return opis
    return "gotovo potpuno"


def main():
    if (RESULTS / "korak8_uskladivanje.csv").exists():
        raise SystemExit("Usklađivanje je već napravljeno (results/korak8_uskladivanje.csv postoji). Kappa se ne\n"
                         "računa ponovno, jer bi se računao na usklađenim oznakama. Vrijedi results/korak8_kappa.json.")
    if not TABLICA.exists():
        raise SystemExit(f"Nema tablice {TABLICA.relative_to(KORIJEN)}. Prvo pokreni src/korak8_tablica.py.")
    ws = load_workbook(TABLICA)["oznake"]
    zaglavlje = [c.value for c in ws[1]]
    retci = [dict(zip(zaglavlje, r)) for r in ws.iter_rows(min_row=2, values_only=True)]
    retci = [r for r in retci if vrijednost(r.get("sentence_id"))]

    with open(SENTENCES, newline="", encoding="utf-8") as f:
        citac = csv.DictReader(f)
        stupci = list(citac.fieldnames)
        recenice = list(citac)
    po_id = {r["sentence_id"]: r for r in recenice}

    # 1. Tehnička provjera (bez ispisa prvih oznaka)
    problemi = []
    druge = {}
    if len(retci) != POTREBNO:
        problemi.append(f"tablica ima {len(retci)} redaka sa sentence_id, očekivano {POTREBNO}")
    for r in retci:
        rb = r.get("rb")
        sid = vrijednost(r["sentence_id"])
        vrsta = vrijednost(r.get("label_vrsta"))

        def problem(opis):
            problemi.append(f"rb {rb}: {opis}")

        if not vrsta:
            problem("label_vrsta je prazan")
        elif vrsta not in OZNAKE_VRSTA:
            problem(f"label_vrsta '{vrsta}' nije s popisa")
        izvor = po_id.get(sid)
        if izvor is None:
            problem(f"sentence_id {sid} ne postoji u data/sentences.csv")
        else:
            if izvor["split"] != "test":
                problem("rečenica nije testna (split nije test)")
            izvorni = ILLEGAL_CHARACTERS_RE.sub("", izvor["sentence"])
            if kljuc_teksta(izvorni) != kljuc_teksta(vrijednost(r.get(STUPAC_RECENICE))):
                problem("tekst rečenice u tablici razlikuje se od teksta u data/sentences.csv")
            if izvor.get("label_vrsta", "").strip() not in OZNAKE_VRSTA:
                problem("u data/sentences.csv ova testna rečenica nema valjanu prvu oznaku")
            stara = izvor.get("label_vrsta_pass2", "").strip()
            if stara and vrsta and stara != vrsta:
                problem("u data/sentences.csv već piše druga label_vrsta_pass2; ne prepisujem")
        if sid in druge:
            problem(f"sentence_id {sid} se u tablici pojavljuje dvaput")
        druge[sid] = vrsta

    print(f"Redaka u tablici: {len(retci)}")
    if problemi:
        print(f"PRONAĐENO PROBLEMA: {len(problemi)}. data/sentences.csv NIJE mijenjan.")
        for p in problemi:
            print("  " + p)
        print("Ispravi tablicu, spremi je i ponovno pokreni skriptu.")
        sys.exit(1)

    # 2. Upis u label_vrsta_pass2
    if "label_vrsta_pass2" not in stupci:
        mjesto = stupci.index("split") + 1 if "split" in stupci else len(stupci)
        stupci.insert(mjesto, "label_vrsta_pass2")
        for r in recenice:
            r["label_vrsta_pass2"] = ""
        print("  Stupac label_vrsta_pass2 nije postojao; dodan iza stupca split.")
    for sid, vrsta in druge.items():
        po_id[sid]["label_vrsta_pass2"] = vrsta
    privremena = SENTENCES.with_suffix(".csv.tmp")
    with open(privremena, "w", newline="", encoding="utf-8") as f:
        pisac = csv.DictWriter(f, fieldnames=stupci)
        pisac.writeheader()
        pisac.writerows(recenice)
    os.replace(privremena, SENTENCES)

    with open(SENTENCES, newline="", encoding="utf-8") as f:
        provjera = list(csv.DictReader(f))
    test = [r for r in provjera if r["split"] == "test"]
    s_drugom = [r for r in test if r["label_vrsta_pass2"].strip()]
    print("Provjera prošla, druge oznake upisane u data/sentences.csv (label_vrsta_pass2).")
    print(f"  redaka u sentences.csv: {len(provjera)} (prije upisa {len(recenice)})")
    print(f"  split = test: {len(test)}, od toga s drugom oznakom: {len(s_drugom)}")
    print(f"  label_vrsta_pass2 izvan testa: {sum(1 for r in provjera if r['split'] != 'test' and r['label_vrsta_pass2'].strip())} (mora biti 0)")

    # 3. Slaganje i kappa (prije usklađivanja)
    prve = [r["label_vrsta"] for r in s_drugom]
    drug = [r["label_vrsta_pass2"] for r in s_drugom]
    n = len(prve)
    slaganje = sum(a == b for a, b in zip(prve, drug)) / n
    c1, c2 = Counter(prve), Counter(drug)
    slucajno = sum(c1[o] / n * c2[o] / n for o in OZNAKE_VRSTA)
    kappa = cohen_kappa_score(prve, drug, labels=OZNAKE_VRSTA)
    kappa_rucno = (slaganje - slucajno) / (1 - slucajno)

    rng = np.random.default_rng(SJEME)
    a, b = np.array(prve), np.array(drug)
    uzorci = []
    for _ in range(BOOTSTRAP):
        idx = rng.integers(0, n, n)
        if len(set(a[idx]) | set(b[idx])) > 1:
            uzorci.append(cohen_kappa_score(a[idx], b[idx], labels=OZNAKE_VRSTA))
    ip = [float(np.percentile(uzorci, 2.5)), float(np.percentile(uzorci, 97.5))]

    po_klasi = {}
    for o in OZNAKE_VRSTA:
        x = [p == o for p in prve]
        y = [d == o for d in drug]
        oba = sum(p and d for p, d in zip(x, y))
        k = cohen_kappa_score(x, y) if (any(x) or any(y)) and not (all(x) and all(y)) else float("nan")
        po_klasi[o] = {"prvo": sum(x), "drugo": sum(y), "oba_puta": oba, "kappa": round(float(k), 4)}

    matrica = confusion_matrix(prve, drug, labels=OZNAKE_VRSTA).tolist()
    danas = date.today()
    razmak = (danas - DATUM_PRVOG).days
    razlike = n - sum(a == b for a, b in zip(prve, drug))
    dvojbi = sum(1 for r in retci if vrijednost(r.get("dvojba")) == "da")

    print()
    print("=" * 72)
    print(f"SLAGANJE PRVOG (korak 6, {DATUM_PRVOG:%d. %m. %Y.}) I DRUGOG OZNAČAVANJA "
          f"({danas:%d. %m. %Y.}), PRIJE USKLAĐIVANJA")
    print(f"  razmak: {razmak} dana; rečenica: {n}")
    postotak = f"{slaganje * 100:.1f}".replace(".", ",")
    print(f"  iste oznake: {n - razlike} od {n} ({postotak} %); različite: {razlike}")
    print(f"  očekivano slučajno slaganje: {slucajno:.3f}")
    print(f"  COHENOV KAPPA: {kappa:.3f} (provjera ručno: {kappa_rucno:.3f}); "
          f"95 % interval (bootstrap): {ip[0]:.3f} do {ip[1]:.3f}")
    print(f"  tumačenje (Landis i Koch, 1977.): {opis_kappe(kappa)}; "
          f"prag iz upute {PRAG_UPUTE}: {'iznad' if kappa >= PRAG_UPUTE else 'ISPOD'}")
    print()
    print(f"  {'oznaka':<22}{'prvo':>6}{'drugo':>7}{'oba puta':>10}{'kappa':>8}")
    for o in OZNAKE_VRSTA:
        k = po_klasi[o]
        print(f"  {o:<22}{k['prvo']:>6}{k['drugo']:>7}{k['oba_puta']:>10}{k['kappa']:>8.3f}")
    print()
    print("  matrica (retci: prva oznaka, korak 6; stupci: druga oznaka, korak 8)")
    print("  " + " " * 22 + "".join(f"{KRATICE[o]:>7}" for o in OZNAKE_VRSTA))
    for o, red in zip(OZNAKE_VRSTA, matrica):
        print(f"  {o:<22}" + "".join(f"{v:>7}" for v in red))
    print(f"\n  dvojba = da u tablici koraka 8: {dvojbi} (ostaje samo u tablici)")

    rezultat = {
        "korak": 8,
        "opis": "slaganje prvog i drugog ručnog označavanja iste označivačice, oznaka vrsta, prije usklađivanja",
        "datum_prvog": DATUM_PRVOG.isoformat(),
        "datum_upisa_drugog": danas.isoformat(),
        "razmak_dana": razmak,
        "n": n,
        "iste": n - razlike,
        "razlicite": razlike,
        "postotak_slaganja": round(slaganje, 4),
        "ocekivano_slucajno_slaganje": round(slucajno, 4),
        "cohen_kappa": round(float(kappa), 4),
        "ip95_bootstrap": [round(ip[0], 4), round(ip[1], 4)],
        "bootstrap": {"uzoraka": BOOTSTRAP, "sjeme": SJEME},
        "tumacenje_landis_koch": opis_kappe(kappa),
        "prag_upute": PRAG_UPUTE,
        "po_klasi": po_klasi,
        "matrica": {"retci_prva_stupci_druga": OZNAKE_VRSTA, "vrijednosti": matrica},
        "dvojba_u_koraku8": dvojbi,
        "napomena": (f"Razmak {razmak} dana umjesto tjedan dana (rok). Kraći razmak može povisiti kappa "
                     "zbog pamćenja prvih oznaka. Kappa je izračunat prije usklađivanja testnih oznaka."),
    }
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / "korak8_kappa.json", "w", encoding="utf-8") as f:
        json.dump(rezultat, f, ensure_ascii=False, indent=2)
    print("\nSpremljeno: results/korak8_kappa.json")


if __name__ == "__main__":
    main()
