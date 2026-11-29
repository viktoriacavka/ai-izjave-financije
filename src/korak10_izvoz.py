"""Korak 10: izvoz rečenica za dotreniranje i mjerenje u Google Colabu.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave):

    python src/korak10_izvoz.py

    Tek NAKON koraka 8 i usklađivanja testnih oznaka:
    python src/korak10_izvoz.py --test
    python src/korak10_izvoz.py --sve

Ulaz: data/sentences.csv (samo čita, ne mijenja).

Izlaz:
- bez argumenta: data/korak10_trainval.csv, samo split = train i val (750 rečenica). Testne
  rečenice se NE izvoze, pa ih Colab ne može vidjeti.
- --test: data/korak10_test.csv (250 testnih rečenica s oznakama).
- --sve (dodano 29. 11. 2026.): data/korak10_svi.csv, svi kandidati (4.265, s oznakom ili bez),
  za predviđanja konačnog modela na svim kandidatima (indeks, korak 12).
  --test i --sve skripta odbija dok label_vrsta_pass2 nije popunjen za 150 testnih rečenica (korak 8).

Stupci: sentence_id, split, institution_id, year, vel_izvjesca, prev_sentence, sentence,
next_sentence, label_vrsta. vel_izvjesca = broj svih kandidata institucije u toj godini
(za rezultate po veličini izvješća, odjeljak 11 upute).
"""

import argparse
import csv
from collections import Counter
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
OZNAKE_VRSTA = ["izvan_opsega", "rizik_upravljanje", "konkretna_primjena", "plan", "opcenita_izjava"]
STUPCI = ["sentence_id", "split", "institution_id", "year", "vel_izvjesca",
          "prev_sentence", "sentence", "next_sentence", "label_vrsta"]
POTREBNO_PASS2 = 150


def main():
    parser = argparse.ArgumentParser()
    skupina = parser.add_mutually_exclusive_group()
    skupina.add_argument("--test", action="store_true", help="izvezi test (SAMO nakon koraka 8 i usklađivanja)")
    skupina.add_argument("--sve", action="store_true", help="izvezi sve kandidate (SAMO nakon koraka 8 i usklađivanja)")
    args = parser.parse_args()

    with open(DATA / "sentences.csv", newline="", encoding="utf-8") as f:
        sve = list(csv.DictReader(f))
    vel = Counter((r["institution_id"], r["year"]) for r in sve)

    if args.test or args.sve:
        pass2 = sum(1 for r in sve if r["split"] == "test" and r.get("label_vrsta_pass2", "").strip())
        if pass2 < POTREBNO_PASS2:
            raise SystemExit(f"Odbijeno: label_vrsta_pass2 popunjen je za {pass2} testnih rečenica "
                             f"(potrebno {POTREBNO_PASS2}). Test se izvozi tek nakon koraka 8 i usklađivanja.")
    if args.test:
        retci, izlaz = [r for r in sve if r["split"] == "test"], DATA / "korak10_test.csv"
    elif args.sve:
        retci, izlaz = sve, DATA / "korak10_svi.csv"
    else:
        retci, izlaz = [r for r in sve if r["split"] in ("train", "val")], DATA / "korak10_trainval.csv"

    s_oznakom = [r for r in retci if r["split"]]
    bez = [r["sentence_id"] for r in s_oznakom if r["label_vrsta"] not in OZNAKE_VRSTA]
    if bez:
        raise SystemExit(f"{len(bez)} rečenica nema valjanu oznaku (npr. {bez[0]}). Ništa nije spremljeno.")

    with open(izlaz, "w", newline="", encoding="utf-8") as f:
        pisac = csv.DictWriter(f, fieldnames=STUPCI)
        pisac.writeheader()
        for r in retci:
            pisac.writerow({**{k: r[k] for k in STUPCI if k in r},
                            "vel_izvjesca": vel[(r["institution_id"], r["year"])]})

    print(f"Spremljeno: {izlaz.relative_to(KORIJEN)}, {len(retci)} rečenica")
    for s in ["train", "val", "test"]:
        c = Counter(r["label_vrsta"] for r in retci if r["split"] == s)
        if sum(c.values()):
            print(f"  {s}: {sum(c.values())} (" + ", ".join(f"{o} {c[o]}" for o in OZNAKE_VRSTA) + ")")
    if args.sve:
        print(f"  bez splita (bez oznake): {sum(1 for r in retci if not r['split'])}")
    print(f"  testnih rečenica u datoteci: {sum(1 for r in retci if r['split'] == 'test')}"
          + ("" if (args.test or args.sve) else " (mora biti 0)"))


if __name__ == "__main__":
    main()
