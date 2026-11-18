"""Preuzimanje PDF-ova izvješća u mapu data/pdf/.

Pokretanje (lokalno, iz korijena repozitorija, okruženje ai-izjave):

    python src/download.py

Skripta čita data/reports.csv, svaki dokument sprema kao data/pdf/<report_id>.pdf
i na kraju ispisuje što je preuzeto, a što treba preuzeti ručno.
PDF-ovi ne idu u repozitorij.
"""

import csv
import ssl
import time
import urllib.request
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent.parent
REPORTS = KORIJEN / "data" / "reports.csv"
PDF_MAPA = KORIJEN / "data" / "pdf"

# Dokumenti koji služe samo za provjeru brojki iz studije izvedivosti.
# Nisu dio uzorka, pa nisu u reports.csv.
DODATNI = [
    {
        "report_id": "pbz_2025_ar",
        "url": "https://www.pbz.hr/document/documents/PBZ/Press/Godisnje-izvjesce/AR_2025-final.pdf",
    },
]

ZAGLAVLJA = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    ),
    "Accept": "application/pdf,*/*",
}


def je_pdf(putanja):
    """PDF datoteka počinje znakovima %PDF."""
    if not putanja.exists() or putanja.stat().st_size < 10_000:
        return False
    with open(putanja, "rb") as f:
        return f.read(5).startswith(b"%PDF")


def preuzmi(url, odrediste):
    zahtjev = urllib.request.Request(url, headers=ZAGLAVLJA)
    kontekst = ssl.create_default_context()
    with urllib.request.urlopen(zahtjev, timeout=120, context=kontekst) as odgovor:
        podaci = odgovor.read()
    privremeno = odrediste.with_suffix(".tmp")
    privremeno.write_bytes(podaci)
    if je_pdf(privremeno):
        privremeno.replace(odrediste)
        return True
    privremeno.unlink()
    return False


def main():
    PDF_MAPA.mkdir(parents=True, exist_ok=True)

    with open(REPORTS, newline="", encoding="utf-8") as f:
        dokumenti = [{"report_id": r["report_id"], "url": r["url"]} for r in csv.DictReader(f)]
    dokumenti += DODATNI

    gotovo, rucno = [], []

    for d in dokumenti:
        odrediste = PDF_MAPA / f"{d['report_id']}.pdf"
        if je_pdf(odrediste):
            print(f"već postoji   {odrediste.name}")
            gotovo.append(d)
            continue
        try:
            if preuzmi(d["url"], odrediste):
                mb = odrediste.stat().st_size / 1_000_000
                print(f"preuzeto      {odrediste.name}  ({mb:.1f} MB)")
                gotovo.append(d)
            else:
                print(f"nije PDF      {odrediste.name}")
                rucno.append(d)
        except Exception as greska:
            print(f"nije uspjelo  {odrediste.name}  ({type(greska).__name__}: {greska})")
            rucno.append(d)
        time.sleep(1)

    print()
    print(f"Preuzeto: {len(gotovo)} od {len(dokumenti)}")
    if rucno:
        print()
        print("Ove dokumente preuzmi ručno. Otvori poveznicu u pregledniku,")
        print("spremi PDF u mapu data/pdf/ i preimenuj ga točno ovako:")
        for d in rucno:
            print(f"  {d['report_id']}.pdf")
            print(f"      {d['url']}")
        print()
        print("Zatim ponovno pokreni: python src/download.py")
    else:
        print("Svi dokumenti su u mapi data/pdf/.")


if __name__ == "__main__":
    main()
