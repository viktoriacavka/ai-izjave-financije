"""Korak 8, usklađivanje testa: upis konačnih testnih oznaka u data/sentences.csv.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave),
NAKON što je data/oznacavanje/korak8_uskladivanje_250.xlsx pregledan i spremljen (Excel zatvoren):

    python -u src/korak8_uskl_upis.py | tee results/ispis_korak8_uskladivanje.txt

Što radi:
1. Tehnička provjera svih 250 redaka: konacna_vrsta s popisa; konacno_podrucje prazno točno za
   izvan_opsega, inače s popisa; konacno_upravljanje (da/ne) točno za rizik_upravljanje;
   razlog_promjene upisan uz svaku promjenu vrste; tekst i sentence_id isti kao u
   data/sentences.csv; rečenica je testna. Kod problema ništa ne mijenja.
2. Upisuje konačne vrijednosti u label_vrsta, label_podrucje, upravljanje_konkretno i note.
   label_vrsta_pass2 se NE mijenja (kappa ostaje izračunat na oznakama prije usklađivanja,
   results/korak8_kappa.json). Prve oznake ostaju u korak6_test_250.xlsx i u povijesti gita.
3. Sprema popis promjena results/korak8_uskladivanje.csv i ispisuje sažetak za README.

Smije se pokretati više puta: usporedba ide prema prvoj oznaci zapisanoj u tablici.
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
from korak5_uzorak import OZNAKE_PODRUCJE, OZNAKE_VRSTA, kljuc_teksta  # noqa: E402

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
TABLICA = DATA / "oznacavanje" / "korak8_uskladivanje_250.xlsx"
SENTENCES = DATA / "sentences.csv"
POPIS = KORIJEN / "results" / "korak8_uskladivanje.csv"
STUPAC_RECENICE = "REČENICA (označava se ova)"
KRATICE = {"izvan_opsega": "izvan", "rizik_upravljanje": "rizik", "konkretna_primjena": "konkr",
           "plan": "plan", "opcenita_izjava": "opcen"}


def v(x):
    return "" if x is None else str(x).strip()


def main():
    if not TABLICA.exists():
        raise SystemExit(f"Nema tablice {TABLICA.relative_to(KORIJEN)}. Prvo pokreni src/korak8_uskl_tablica.py.")
    ws = load_workbook(TABLICA)["uskladivanje"]
    zaglavlje = [c.value for c in ws[1]]
    retci = [dict(zip(zaglavlje, r)) for r in ws.iter_rows(min_row=2, values_only=True)]
    retci = [r for r in retci if v(r.get("sentence_id"))]

    with open(SENTENCES, newline="", encoding="utf-8") as f:
        citac = csv.DictReader(f)
        stupci = citac.fieldnames
        recenice = list(citac)
    po_id = {r["sentence_id"]: r for r in recenice}

    problemi, odluke, vidjeni = [], [], set()
    if len(retci) != 250:
        problemi.append(f"tablica ima {len(retci)} redaka, očekivano 250")
    for r in retci:
        rb, sid = r.get("rb"), v(r["sentence_id"])
        prva, druga = v(r.get("prva_vrsta (korak 6)")), v(r.get("druga_vrsta (korak 8)"))
        kv, kp = v(r.get("konacna_vrsta")), v(r.get("konacno_podrucje"))
        ku, kn, razlog = v(r.get("konacno_upravljanje")), v(r.get("konacni_note")), v(r.get("razlog_promjene"))

        def problem(opis):
            problemi.append(f"rb {rb}: {opis}")

        if kv not in OZNAKE_VRSTA:
            problem("konacna_vrsta je prazna" if not kv else f"konacna_vrsta '{kv}' nije s popisa")
        if kv == "izvan_opsega" and kp:
            problem("izvan_opsega, a konacno_podrucje je popunjeno; treba ostati prazno")
        if kv and kv != "izvan_opsega":
            if not kp:
                problem(f"{kv}, a konacno_podrucje je prazno")
            elif kp not in OZNAKE_PODRUCJE:
                problem(f"konacno_podrucje '{kp}' nije s popisa")
        if kv == "rizik_upravljanje" and ku not in ("da", "ne"):
            problem("rizik_upravljanje, a konacno_upravljanje nije da ili ne")
        if kv and kv != "rizik_upravljanje" and ku:
            problem(f"{kv}, a konacno_upravljanje je popunjeno; treba ostati prazno")
        if kv and prva and kv != prva and not razlog:
            problem("vrsta je promijenjena, a razlog_promjene je prazan")
        izvor = po_id.get(sid)
        if izvor is None:
            problem(f"sentence_id {sid} ne postoji u data/sentences.csv")
        else:
            if izvor["split"] != "test":
                problem("rečenica nije testna")
            if kljuc_teksta(ILLEGAL_CHARACTERS_RE.sub("", izvor["sentence"])) != kljuc_teksta(v(r.get(STUPAC_RECENICE))):
                problem("tekst rečenice razlikuje se od teksta u data/sentences.csv")
            if izvor["label_vrsta"] not in (prva, kv):
                problem("oznaka u data/sentences.csv nije ni prva ni konačna iz tablice; javi asistentu")
            if izvor.get("label_vrsta_pass2", "").strip() != druga:
                problem("druga oznaka u tablici razlikuje se od label_vrsta_pass2; javi asistentu")
        if sid in vidjeni:
            problem(f"sentence_id {sid} se pojavljuje dvaput")
        vidjeni.add(sid)
        odluke.append(dict(sentence_id=sid, skupina=v(r.get("skupina")), prva=prva, druga=druga,
                           konacna=kv, podrucje=kp, upravljanje=ku, note=kn, razlog=razlog,
                           p6=izvor and (izvor["label_podrucje"], izvor["upravljanje_konkretno"], izvor["note"])))

    print(f"Redaka u tablici: {len(retci)}")
    if problemi:
        print(f"PRONAĐENO PROBLEMA: {len(problemi)}. data/sentences.csv NIJE mijenjan.")
        for p in problemi:
            print("  " + p)
        print("Ispravi tablicu, spremi je i ponovno pokreni skriptu.")
        sys.exit(1)

    for o in odluke:
        red = po_id[o["sentence_id"]]
        red["label_vrsta"], red["label_podrucje"] = o["konacna"], o["podrucje"]
        red["upravljanje_konkretno"], red["note"] = o["upravljanje"], o["note"]
    privremena = SENTENCES.with_suffix(".csv.tmp")
    with open(privremena, "w", newline="", encoding="utf-8") as f:
        pisac = csv.DictWriter(f, fieldnames=stupci)
        pisac.writeheader()
        pisac.writerows(recenice)
    os.replace(privremena, SENTENCES)

    promjene = [o for o in odluke if o["konacna"] != o["prva"]]
    POPIS.parent.mkdir(exist_ok=True)
    with open(POPIS, "w", newline="", encoding="utf-8") as f:
        pisac = csv.writer(f)
        pisac.writerow(["sentence_id", "skupina", "prva_vrsta", "druga_vrsta", "konacna_vrsta", "razlog_promjene"])
        for o in odluke:
            if o["konacna"] != o["prva"] or o["skupina"] == "razlika":
                pisac.writerow([o["sentence_id"], o["skupina"], o["prva"], o["druga"], o["konacna"], o["razlog"]])

    with open(SENTENCES, newline="", encoding="utf-8") as f:
        test = [r for r in csv.DictReader(f) if r["split"] == "test"]
    razl = [o for o in odluke if o["skupina"] == "razlika"]
    print("Provjera prošla, konačne testne oznake upisane u data/sentences.csv.")
    print(f"  split = test: {len(test)}, s oznakom: {sum(1 for r in test if r['label_vrsta'])}, "
          f"s drugom oznakom (nepromijenjeno): {sum(1 for r in test if r['label_vrsta_pass2'].strip())}")
    print()
    print(f"PROMJENE OZNAKE VRSTA: {len(promjene)} od 250")
    print(f"  u {len(razl)} rečenica s različitom prvom i drugom oznakom: zadržana prva "
          f"{sum(o['konacna'] == o['prva'] for o in razl)}, uzeta druga {sum(o['konacna'] == o['druga'] for o in razl)}, "
          f"treća oznaka {sum(o['konacna'] not in (o['prva'], o['druga']) for o in razl)}")
    ostale = [o for o in promjene if o["skupina"] != "razlika"]
    print(f"  izvan tih rečenica (pregled tema): {len(ostale)} "
          f"(od toga s istom prvom i drugom oznakom {sum(o['skupina'] == 'isto' for o in ostale)}, "
          f"samo s prvom {sum(o['skupina'] == 'samo_prvo' for o in ostale)})")
    ostalo_promijenjeno = sum(1 for o in odluke if o["p6"] and (o["podrucje"], o["upravljanje"], o["note"]) != o["p6"])
    print(f"  promijenjeno područje, upravljanje_konkretno ili note (bilo koja rečenica): {ostalo_promijenjeno}")
    print("  prijelazi prva -> konačna: " + (", ".join(
        f"{KRATICE[a]} -> {KRATICE[b]} {n}" for (a, b), n in sorted(Counter((o["prva"], o["konacna"]) for o in promjene).items()))
        or "nema"))
    print("  razlozi: " + ("; ".join(f"{t} ({n})" for t, n in Counter(o["razlog"] for o in promjene).most_common()) or "nema"))
    print()
    print("KONAČNA RASPODJELA TESTA (n = 250)")
    pr, ko = Counter(o["prva"] for o in odluke), Counter(o["konacna"] for o in odluke)
    for o in OZNAKE_VRSTA:
        print(f"  {o:<22} prije {pr[o]:>4}   poslije {ko[o]:>4}")
    uk = Counter(r["upravljanje_konkretno"] for r in test if r["label_vrsta"] == "rizik_upravljanje")
    print(f"  upravljanje_konkretno: da {uk['da']}, ne {uk['ne']}")
    print(f"\nSpremljeno: {POPIS.relative_to(KORIJEN)}")


if __name__ == "__main__":
    main()
