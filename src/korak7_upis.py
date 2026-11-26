"""Korak 7.3: upis oznaka treninga i validacije u data/sentences.csv i podjela grupa.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave),
NAKON što je data/oznacavanje/korak7_pregled_630.xlsx pregledan i spremljen (Excel zatvoren):

    python -u src/korak7_upis.py | tee results/ispis_korak7.txt

Ulaz (data/oznacavanje/):
- korak7_pregled_630.xlsx           630 novih oznaka (Viktorijin pregled prijedloga asistenta)
- korak7_prijedlozi_asistenta.csv   prijedlozi asistenta (za brojanje promjena)
- korak5_proba_v2.xlsx              oznake probe iz koraka 5 (retci bez sentence_id se preskaču)
- korak5_provjera_20_v2.xlsx        oznake završne provjere iz koraka 5

Što radi:
1. Tehnička provjera svakog retka (sadržaj oznaka se ne provjerava), kao korak6_upis.py:
   oznake s popisa, područje prazno točno kod izvan_opsega, upravljanje_konkretno točno kod
   rizik_upravljanje, sentence_id postoji, tekst je isti (samo za tablicu koraka 7), rečenica nije
   iz testne grupe, ista rečenica nema dvije različite oznake, u sentences.csv nema druge oznake.
2. Ako ijedan redak ima problem, ispisuje popis i NE MIJENJA ništa.
3. Podjela 24 netestne grupe na trening i validaciju (odjeljak 10 upute): validaciju čine 2 bankarske
   i 2 osigurateljske grupe. Skripta prolazi sve kombinacije (66 x 66 = 4.356) i bira onu u kojoj
   (a) svaka oznaka vrsta ima u validaciji barem 3 rečenice, ako je to moguće, i
   (b) je zbroj odstupanja najmanji: |udio validacije - 15 %| + zbroj po oznakama
       |udio oznake u validaciji - udio oznake u svim označenima|.
   Kod jednakog odstupanja odlučuje abecedni redoslijed imena grupa (bez slučajnosti).
4. Upisuje u data/sentences.csv label_vrsta, label_podrucje, upravljanje_konkretno, note i
   split = train ili val za svih 750 označenih rečenica. Ostali retci ostaju isti.
5. Ispisuje koliko je prijedloga asistenta Viktoria promijenila (za README).

Skripta se smije pokretati više puta: rezultat je uvijek isti, a kod problema ništa ne mijenja.
"""

import csv
import os
import sys
from collections import Counter
from itertools import combinations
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
MAPA = DATA / "oznacavanje"
SENTENCES = DATA / "sentences.csv"
TABLICA7 = MAPA / "korak7_pregled_630.xlsx"
PRIJEDLOZI = MAPA / "korak7_prijedlozi_asistenta.csv"
TABLICE5 = [MAPA / "korak5_proba_v2.xlsx", MAPA / "korak5_provjera_20_v2.xlsx"]

CILJ_VAL = 0.15
VAL_PO_SEKTORU = 2
NAJMANJE_PO_OZNACI_U_VAL = 3


def vrijednost(v):
    return "" if v is None else str(v).strip()


def ucitaj_xlsx(putanja):
    if not putanja.exists():
        raise SystemExit(f"Nema datoteke {putanja.relative_to(KORIJEN)}.")
    ws = load_workbook(putanja, read_only=True)["oznake"]
    retci = ws.iter_rows(values_only=True)
    zaglavlje = list(next(retci))
    return [dict(zip(zaglavlje, r)) for r in retci]


def ucitaj_oznake():
    """Vraća popis (izvor, rb, sentence_id, vrsta, podrucje, upravljanje, note, tekst ili None)."""
    sve = []
    for r in ucitaj_xlsx(TABLICA7):
        if not vrijednost(r.get("sentence_id")):
            continue
        sve.append(("korak7", vrijednost(r.get("rb")), vrijednost(r["sentence_id"]),
                    vrijednost(r.get("label_vrsta")), vrijednost(r.get("label_podrucje")),
                    vrijednost(r.get("upravljanje_konkretno")), vrijednost(r.get("note")),
                    vrijednost(r.get("REČENICA (označava se ova)"))))
    for putanja in TABLICE5:
        for r in ucitaj_xlsx(putanja):
            if not vrijednost(r.get("sentence_id")):
                continue
            sve.append((putanja.stem, vrijednost(r.get("rb")), vrijednost(r["sentence_id"]),
                        vrijednost(r.get("label_vrsta")), vrijednost(r.get("label_podrucje")),
                        vrijednost(r.get("upravljanje_konkretno")), vrijednost(r.get("note")), None))
    return sve


def odstupanje(val_brojac, ukupno_brojac, n_val, n_ukupno):
    d = abs(n_val / n_ukupno - CILJ_VAL)
    for o in OZNAKE_VRSTA:
        d += abs((val_brojac[o] / n_val if n_val else 0) - ukupno_brojac[o] / n_ukupno)
    return d


def main():
    institucije = ucitaj_csv(DATA / "institutions.csv")
    inst_u_grupu = {i["institution_id"]: i["parent_group"] for i in institucije}
    sektor_grupe = {i["parent_group"]: i["sector"] for i in institucije}
    testne = {r["parent_group"] for r in ucitaj_csv(DATA / "group_split.csv") if r["split"] == "test"}

    with open(SENTENCES, newline="", encoding="utf-8") as f:
        citac = csv.DictReader(f)
        stupci = citac.fieldnames
        recenice = list(citac)
    po_id = {r["sentence_id"]: r for r in recenice}

    # 1. Provjera
    problemi, oznake = [], {}
    sve = ucitaj_oznake()
    for izvor, rb, sid, vrsta, podrucje, upravljanje, note, tekst in sve:
        def problem(opis):
            problemi.append(f"{izvor} rb {rb}: {opis}")
        if vrsta not in OZNAKE_VRSTA:
            problem(f"label_vrsta '{vrsta}' je prazan ili nije s popisa")
        if vrsta == "izvan_opsega" and podrucje:
            problem(f"izvan_opsega, a label_podrucje je popunjen ('{podrucje}')")
        if vrsta and vrsta != "izvan_opsega" and podrucje not in OZNAKE_PODRUCJE:
            problem(f"{vrsta}, a label_podrucje je prazan ili nije s popisa")
        if vrsta == "rizik_upravljanje" and upravljanje not in ("da", "ne"):
            problem("rizik_upravljanje, a upravljanje_konkretno nije da ili ne")
        if vrsta and vrsta != "rizik_upravljanje" and upravljanje:
            problem(f"{vrsta}, a upravljanje_konkretno je popunjen ('{upravljanje}')")
        red = po_id.get(sid)
        if red is None:
            problem(f"sentence_id {sid} ne postoji u data/sentences.csv")
        else:
            if inst_u_grupu.get(red["institution_id"]) in testne:
                problem("rečenica je iz testne grupe")
            if tekst is not None:
                izvorni = ILLEGAL_CHARACTERS_RE.sub("", red["sentence"])
                if kljuc_teksta(izvorni) != kljuc_teksta(tekst):
                    problem("tekst rečenice u tablici razlikuje se od teksta u data/sentences.csv")
            stara = red.get("label_vrsta", "").strip()
            if stara and stara != vrsta:
                problem(f"u data/sentences.csv već piše druga oznaka ('{stara}'); ne prepisujem")
        nova = (vrsta, podrucje, upravljanje, note)
        if sid in oznake and oznake[sid][0] != nova:
            problem(f"sentence_id {sid} već ima drugu oznaku iz {oznake[sid][1]}")
        oznake.setdefault(sid, (nova, f"{izvor} rb {rb}"))

    po_izvoru = Counter(s[0] for s in sve)
    print("Učitano oznaka: " + ", ".join(f"{k} {v}" for k, v in po_izvoru.items())
          + f"; različitih rečenica {len(oznake)}")
    if problemi:
        print(f"PRONAĐENO PROBLEMA: {len(problemi)}. data/sentences.csv NIJE mijenjan.")
        for p in problemi:
            print("  " + p)
        print("Ispravi tablicu, spremi je, zatvori Excel i ponovno pokreni skriptu.")
        sys.exit(1)

    # 2. Podjela grupa
    po_grupi = {}
    for sid, (nova, _) in oznake.items():
        g = inst_u_grupu[po_id[sid]["institution_id"]]
        po_grupi.setdefault(g, Counter())[nova[0]] += 1
    ukupno = Counter()
    for c in po_grupi.values():
        ukupno.update(c)
    n_ukupno = sum(ukupno.values())
    netestne = sorted(g for g in sektor_grupe if g not in testne)
    banke = [g for g in netestne if sektor_grupe[g] == "banka"]
    osig = [g for g in netestne if sektor_grupe[g] == "osiguratelj"]

    najbolja = None
    for vb in combinations(banke, VAL_PO_SEKTORU):
        for vo in combinations(osig, VAL_PO_SEKTORU):
            val = vb + vo
            c = Counter()
            for g in val:
                c.update(po_grupi.get(g, Counter()))
            n_val = sum(c.values())
            manjak = sum(1 for o in OZNAKE_VRSTA if c[o] < NAJMANJE_PO_OZNACI_U_VAL)
            kljuc = (manjak, round(odstupanje(c, ukupno, n_val, n_ukupno), 10), sorted(val))
            if najbolja is None or kljuc < najbolja[0]:
                najbolja = (kljuc, set(val), c, n_val)
    (manjak, dist, _), val_grupe, val_c, n_val = najbolja

    print()
    print("PODJELA NA TRENING I VALIDACIJU (po grupama)")
    print(f"  Validacijske grupe: {', '.join(sorted(val_grupe))}")
    print(f"  Odstupanje od cilja: {dist:.3f}; oznaka s manje od {NAJMANJE_PO_OZNACI_U_VAL} u validaciji: {manjak}")
    print(f"  {'oznaka':<22}{'sve':>6}{'udio':>8}{'val':>6}{'udio':>8}{'train':>7}")
    for o in OZNAKE_VRSTA:
        print(f"  {o:<22}{ukupno[o]:>6}{ukupno[o] / n_ukupno:>8.1%}{val_c[o]:>6}"
              f"{val_c[o] / n_val:>8.1%}{ukupno[o] - val_c[o]:>7}")
    print(f"  {'ukupno':<22}{n_ukupno:>6}{'':>8}{n_val:>6}{n_val / n_ukupno:>8.1%}{n_ukupno - n_val:>7}")

    # 3. Upis
    for sid, ((vrsta, podrucje, upravljanje, note), _) in oznake.items():
        red = po_id[sid]
        red["label_vrsta"] = vrsta
        red["label_podrucje"] = podrucje
        red["upravljanje_konkretno"] = upravljanje
        red["note"] = note
        red["split"] = "val" if inst_u_grupu[red["institution_id"]] in val_grupe else "train"
    privremena = SENTENCES.with_suffix(".csv.tmp")
    with open(privremena, "w", newline="", encoding="utf-8") as f:
        pisac = csv.DictWriter(f, fieldnames=stupci)
        pisac.writeheader()
        pisac.writerows(recenice)
    os.replace(privremena, SENTENCES)

    with open(SENTENCES, newline="", encoding="utf-8") as f:
        provjera = list(csv.DictReader(f))
    split = Counter(r["split"] for r in provjera)
    oznaceno = Counter(r["split"] for r in provjera if r["label_vrsta"])
    print()
    print("Upisano u data/sentences.csv.")
    print(f"  redaka: {len(provjera)} (prije upisa {len(recenice)})")
    for s in ["train", "val", "test"]:
        print(f"  split = {s}: {split[s]}, od toga s oznakom {oznaceno[s]}")
    print(f"  bez splita: {split['']}, od toga s oznakom {oznaceno['']} (mora biti 0)")
    print(f"  označeno ukupno: {sum(oznaceno.values())}")
    uk = Counter(r["upravljanje_konkretno"] for r in provjera
                 if r["split"] in ("train", "val") and r["label_vrsta"] == "rizik_upravljanje")
    print(f"  train + val, upravljanje_konkretno: da {uk['da']}, ne {uk['ne']}")

    # 4. Promjene prijedloga asistenta
    prijedlozi = {r["sentence_id"]: r for r in ucitaj_csv(PRIJEDLOZI)}
    k7 = [s for s in sve if s[0] == "korak7"]
    promjena_vrste = [s for s in k7 if prijedlozi[s[2]]["prijedlog_vrsta"] != s[3]]
    promjena_bilo = [s for s in k7 if (prijedlozi[s[2]]["prijedlog_vrsta"], prijedlozi[s[2]]["prijedlog_podrucje"],
                                       prijedlozi[s[2]]["prijedlog_upravljanje"], prijedlozi[s[2]]["prijedlog_note"])
                     != (s[3], s[4], s[5], s[6])]
    uz_dvojbu = [s for s in promjena_vrste if prijedlozi[s[2]]["dvojba_asistenta"] == "da"]
    n_dvojba = sum(1 for p in prijedlozi.values() if p["dvojba_asistenta"] == "da")
    print()
    print("PRIJEDLOZI ASISTENTA (korak 7, 630 rečenica)")
    print(f"  promijenjena oznaka vrsta: {len(promjena_vrste)} ({len(promjena_vrste) / len(k7):.1%})")
    print(f"    od toga među {n_dvojba} rečenica s dvojbom asistenta: {len(uz_dvojbu)}")
    print(f"  promijenjeno bilo što (vrsta, područje, upravljanje ili note): {len(promjena_bilo)}")
    prijelazi = Counter((prijedlozi[s[2]]["prijedlog_vrsta"], s[3]) for s in promjena_vrste)
    print("  prijelazi (prijedlog -> konačno):")
    for (a, b), n in prijelazi.most_common():
        print(f"    {a:<20} -> {b:<20}{n:>4}")


if __name__ == "__main__":
    main()
