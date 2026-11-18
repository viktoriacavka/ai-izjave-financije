"""Provjere iz koraka 3c (proba).

Pokretanje (lokalno, iz korijena repozitorija, okruženje ai-izjave), nakon src/extract.py:

    python src/provjera_proba.py

Što radi:
1. Provjera 1: broji AI rečenice u tri dokumenta iz studije izvedivosti na tri načina:
   a) naše čitanje PDF-a i naš popis riječi (v2),
   b) naše čitanje PDF-a i popis riječi iz studije,
   c) cijeli postupak iz studije (njihovo čitanje, dijeljenje i popis, kod kako ga je dao drugi model).
2. Za svaki dokument iz data/reports.csv ispisuje oznake (bookmarks) PDF-a koje spominju
   nefinancijsko izvješće ili održivost, za provjeru stupca has_sustainability.
"""

import csv
import re
from pathlib import Path

import pymupdf

from extract import izdvoji_dokument, kljuc_duplikata

KORIJEN = Path(__file__).resolve().parent.parent
PDF_MAPA = KORIJEN / "data" / "pdf"
STUDIJA = {"unicredit_2025_ar": 81, "erste_2025_ar": 60, "pbz_2025_ar": 3}

# ---------------------------------------------------------------------------
# Kod iz studije izvedivosti, prepisan bez izmjena (odgovor drugog modela, 18. 11. 2026.)
# ---------------------------------------------------------------------------

STRICT_CI = re.compile(
    r"\b("
    r"artificial\s+intelligen\w*|"
    r"machine\s+learning|"
    r"deep\s+learning|"
    r"generative\s+ai|"
    r"large\s+language\s+model\w*|"
    r"foundation\s+model\w*|"
    r"neural\s+network\w*|"
    r"natural\s+language\s+processing|"
    r"computer\s+vision|"
    r"agentic\s+ai|"
    r"umjetn[aeuoi]\w*\s+inteligencij\w*|"
    r"strojn\w*\s+učenj\w*|"
    r"dubok\w*\s+učenj\w*|"
    r"velik\w*\s+jezičn\w*\s+model\w*|"
    r"generativn\w*\s+ui\b"
    r")",
    re.IGNORECASE
)

STRICT_CS = re.compile(
    r"(?<![A-Za-zÀ-ž])"
    r"(AI|GenAI|LLMs?|AI-driven|AI-powered|AI-based|AI-enabled|AI-assisted)"
    r"(?![A-Za-zÀ-ž])"
)

ITALIAN_FP = re.compile(
    r"\bAI\s+(SOCI|SENSI|FINI|CLIENTI|DIPENDENTI|PRINCIPI|MERCATI|"
    r"RISULTATI|CREDITI|DEBITI|VALORI|COSTI|RICAVI|LIVELLI|TERMINI)\b"
)

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-ZČĆŽŠĐ0-9\"'“„•\-])")


def is_strict_ai(s: str) -> bool:
    if len(s) < 25 or s.count(".") > 12 or "....." in s:
        return False
    if STRICT_CI.search(s):
        return True
    if STRICT_CS.search(s):
        if ITALIAN_FP.search(s):
            return False
        alpha = [c for c in s if c.isalpha()]
        if alpha and sum(1 for c in alpha if c.isupper()) / len(alpha) > 0.80 and len(s) < 90:
            return False
        return True
    return False


def count_ai_sentences_in_pdf(pdf_path: str):
    doc = pymupdf.open(pdf_path)
    all_sents = []
    for pno in range(len(doc)):
        txt = doc[pno].get_text("text")
        if not txt:
            continue
        txt = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", txt)
        txt = re.sub(r"\s*\n\s*", " ", txt)
        txt = re.sub(r"\s{2,}", " ", txt).strip()
        for s in SENT_SPLIT.split(txt):
            s = s.strip()
            if 25 <= len(s) <= 1200:
                all_sents.append((pno + 1, s))
    doc.close()
    hits = [(pno, s) for pno, s in all_sents if is_strict_ai(s)]
    return len(hits), hits


# ---------------------------------------------------------------------------

def provjera_1():
    print("PROVJERA 1: brojke iz studije izvedivosti (jedan dokument, bez duplikata)")
    print()
    print(f"{'dokument':<20}{'studija':>9}{'a) mi, naš popis':>18}{'b) mi, popis studije':>22}{'c) postupak studije':>21}")
    print("-" * 90)
    for report_id, iz_studije in STUDIJA.items():
        putanja = PDF_MAPA / f"{report_id}.pdf"
        if not putanja.exists():
            print(f"{report_id:<20} PDF nedostaje")
            continue
        recenice = izdvoji_dokument(putanja)["recenice"]
        nas = {kljuc_duplikata(r["text"]) for r in recenice if r["hits"]}
        njihov_popis = {kljuc_duplikata(r["text"]) for r in recenice if is_strict_ai(r["text"])}
        broj_c, _ = count_ai_sentences_in_pdf(str(putanja))
        print(f"{report_id:<20}{iz_studije:>9}{len(nas):>18}{len(njihov_popis):>22}{broj_c:>21}")
    print()
    print("Napomena: stupac c) računa i duplikate, kao i studija.")


OZNAKE_ODRZIVOST = re.compile(r"non-?financial|sustainab|ESRS|CSRD", re.I)


def provjera_sadrzaja():
    print()
    print("SADRŽAJ PDF-a: oznake (bookmarks) s pojmovima non-financial, sustainab, ESRS, CSRD")
    with open(KORIJEN / "data" / "reports.csv", newline="", encoding="utf-8") as f:
        izvjesca = list(csv.DictReader(f))
    for izv in izvjesca:
        putanja = PDF_MAPA / f"{izv['report_id']}.pdf"
        if not putanja.exists():
            continue
        doc = pymupdf.open(putanja)
        oznake = doc.get_toc(simple=True)
        doc.close()
        print()
        print(f"{izv['report_id']}  (has_sustainability sada: {izv['has_sustainability']})")
        if not oznake:
            print("   PDF nema oznaka (bookmarks)")
            continue
        pogodci = [o for o in oznake if OZNAKE_ODRZIVOST.search(o[1])]
        if not pogodci:
            print(f"   {len(oznake)} oznaka, nijedna s traženim pojmovima")
        for razina, naslov, stranica in pogodci[:8]:
            print(f"   razina {razina}  str. {stranica:>4}  {naslov[:90]}")
        if len(pogodci) > 8:
            print(f"   ... još {len(pogodci) - 8}")


if __name__ == "__main__":
    provjera_1()
    provjera_sadrzaja()
