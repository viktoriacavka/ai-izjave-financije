"""Korak 11, pomoćna provjera na VALIDACIJI (samo čita, ništa ne mijenja i ne zove API).

Pokretanje (iz korijena repozitorija, okruženje ai-izjave):

    python src/korak11_pogreske.py | tee results/ispis_korak11_pogreske.txt

1. Curenje: koliko se validacijskih rečenica (ili njihovih dijelova od 60 znakova) nalazi
   doslovno u promptu (results/korak11_prompt.txt). Kodni list v2.2 ima primjere iz koraka 7,
   a validacija su grupe ING, UniCredit, Talanx i Triglav.
2. Pogreške odabranog načina (glasanje većinom) s cijelim rečenicama i oznakom drugog načina.
"""

import csv
import json
import re
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent.parent
RESULTS = KORIJEN / "results"


def norm(t):
    return re.sub(r"\s+", " ", (t or "")).strip().lower()


def main():
    prompt = norm((RESULTS / "korak11_prompt.txt").read_text(encoding="utf-8"))
    with open(KORIJEN / "data" / "korak10_trainval.csv", newline="", encoding="utf-8") as f:
        val = {r["sentence_id"]: r for r in csv.DictReader(f) if r["split"] == "val"}
    with open(RESULTS / "predikcije_korak11_val.csv", newline="", encoding="utf-8") as f:
        pred = list(csv.DictReader(f))
    odabrani = json.loads((RESULTS / "korak11_val.json").read_text(encoding="utf-8"))["odabrani_nacin"]
    drugi = "a" if odabrani == "b" else "b"

    print("1. VALIDACIJSKE REČENICE KOJE SU (DIJELOM) U PROMPTU")
    nadjene = []
    for sid, r in val.items():
        t = norm(r["sentence"])
        dijelovi = [t[i:i + 60] for i in range(0, max(1, len(t) - 59), 30)]
        if t and any(d in prompt for d in dijelovi if len(d) >= 40):
            nadjene.append(sid)
    print(f"   nađeno {len(nadjene)} od {len(val)}")
    for sid in nadjene:
        p = next(x for x in pred if x["sentence_id"] == sid)
        print(f"   {sid} ({val[sid]['institution_id']} {val[sid]['year']}), točno {p['label_vrsta']}, "
              f"{odabrani} {p[odabrani + '_vecina']}, {drugi} {p[drugi + '_vecina']}")
        print(f"     \"{re.sub(chr(10), ' ', val[sid]['sentence'])[:300]}\"")

    print(f"\n2. POGREŠKE ODABRANOG NAČINA {odabrani} (glasanje većinom)")
    pogreske = [x for x in pred if x[odabrani + "_vecina"] != x["label_vrsta"]]
    print(f"   {len(pogreske)} od {len(pred)}")
    for x in pogreske:
        r = val[x["sentence_id"]]
        print(f"\n   {x['sentence_id']} ({r['institution_id']} {r['year']}): točno {x['label_vrsta']}, "
              f"{odabrani} {x[odabrani + '_vecina']} ({x[odabrani + '_r1']}/{x[odabrani + '_r2']}/{x[odabrani + '_r3']}), "
              f"{drugi} {x[drugi + '_vecina']}")
        print(f"     \"{re.sub(chr(10), ' ', r['sentence'])[:400]}\"")

    samo_drugi = [x for x in pred if x[drugi + "_vecina"] != x["label_vrsta"] and x[odabrani + "_vecina"] == x["label_vrsta"]]
    print(f"\n3. POGREŠKE SAMO NAČINA {drugi} (odabrani {odabrani} je točan): {len(samo_drugi)}")
    for x in samo_drugi:
        r = val[x["sentence_id"]]
        print(f"   {x['sentence_id']} ({r['institution_id']} {r['year']}): točno {x['label_vrsta']}, {drugi} {x[drugi + '_vecina']}")
        print(f"     \"{re.sub(chr(10), ' ', r['sentence'])[:400]}\"")


if __name__ == "__main__":
    main()
