"""Izdvajanje rečenica kandidata iz PDF-ova izvješća.

Pokretanje (lokalno, iz korijena repozitorija, okruženje ai-izjave):

    python src/extract.py

Što radi:
1. čita popis dokumenata iz data/reports.csv i PDF-ove iz data/pdf/,
2. izvlači tekst po stranicama i odlomcima, spaja prelomljene odlomke i dijeli tekst na rečenice,
3. traži ključne riječi (popis i filtar iz odjeljka 8 upute, verzija v2),
4. sprema kandidate u data/sentences.csv, odbačene pogotke u
   data/rejected_hits.csv i brojeve u data/reports.csv,
5. ispisuje sažetak po dokumentu i po izvješću (institucija i godina).

Funkcije izdvoji_dokument() i nadji_pogotke() koristi i demo aplikacija.

Izmjene u v2 (18. 11. 2026.):
- "genAI" i "gen AI" (malim slovima) hvataju se kao AI,
- "generative" se ne računa u izrazima "cash generative" i "capital-generative",
- spajanje odlomaka prelomljenih u dva bloka (nastavak malim slovom; natuknica raspolovljena
  nakon prvog retka),
- riječ prelomljena mekom crticom na kraju retka spaja se bez razmaka ("process ing" -> "processing").

Izmjena dijeljenja na rečenice (odluka G, 21. 11. 2026.; popis ključnih riječi ostaje v2):
- rečenica se dijeli i kad nakon točke dolazi oznaka nabrajanja malim slovima u zagradi,
  npr. "...healthcare costs. (iv) Gen AI, and even predictive AI..." -> dvije rečenice.

Ispravak za dokumente očitane OCR-om (23. 11. 2026.; ostali dokumenti nepromijenjeni):
- mapfre_2022_sr i mapfre_2023_ar s mapfre.com imaju pokvareno kodiranje znakova, pa je tekst
  ponovno očitan OCR-om (ocrmypdf; izvornici su u data/pdf/izvorno/). OCR "AI" čita kao "Al",
  npr. "Although Al has great potential...". U tim se dokumentima samostalno "Al" (i "GenAl",
  "Gen Al") prije traženja ključnih riječi vraća u "AI". "Al" unutar riječi ("Also") ostaje.

Dijeljenje v3 (24. 11. 2026., nakon probe označavanja u koraku 5; ključne riječi ostaju v2):
- odluka I: rečenica se dijeli i na oznaci natuknice unutar odlomka (• ■ ▪ ●), npr.
  "• Ensuring client safety... • Offering proactive client-friendly solutions, powered by
  Artificial Intelligence... • Paying special attention..." -> tri natuknice,
- odluka J: rečenica koja završava veznikom, prijedlogom, članom ili kosom crtom spaja se sa
  sljedećom rečenicom istog dokumenta (i preko granice bloka ili stranice), npr.
  "We have launched our own GenAI solution, DanskeGPT, which by the end of" +
  "2024 had been adopted by over 14,000 employees." -> jedna rečenica.
"""

import csv
import re
from collections import defaultdict
from pathlib import Path

try:
    try:
        import pymupdf as fitz  # biblioteka PyMuPDF (novije verzije)
    except ImportError:
        import fitz  # biblioteka PyMuPDF (starije verzije)
except ImportError:
    raise SystemExit(
        "Nedostaje biblioteka PyMuPDF.\n"
        "Upiši:  pip install pymupdf\n"
        "pa ponovno pokreni:  python src/extract.py"
    )

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
PDF_MAPA = DATA / "pdf"
REZULTATI = KORIJEN / "results" / "proba"

VERZIJA_KLJUCNIH_RIJECI = "ključne riječi v2 (18. 11. 2026.)"
VERZIJA_DIJELJENJA = "dijeljenje v3: odluke G, I i J (24. 11. 2026.)"
VERZIJA_OCR = "ispravak \"Al\" -> \"AI\" za dokumente očitane OCR-om (23. 11. 2026.)"
NAJMANJE_RIJECI_U_ODLOMKU = 6

# Dokumenti za provjeru brojki iz studije izvedivosti: report_id -> broj iz studije.
PROVJERA_STUDIJE = {"unicredit_2025_ar": 81, "erste_2025_ar": 60, "pbz_2025_ar": 3}
# Dokumenti izvan uzorka (nisu u reports.csv), samo za provjeru.
DODATNI_DOKUMENTI = ["pbz_2025_ar"]

# Dokumenti čiji je tekst ponovno očitan OCR-om (23. 11. 2026.).
OCR_DOKUMENTI = {"mapfre_2022_sr", "mapfre_2023_ar"}
# Samostalno "Al" (OCR-om pogrešno pročitano "AI"), i "GenAl", "Gen Al", "genAl".
OCR_AL = re.compile(r"(?<![A-Za-z0-9])((?:[Gg]en ?)?)Al(?![A-Za-z0-9])")

STUPCI_SENTENCES = [
    "sentence_id", "report_id", "institution_id", "sector", "country", "year", "page",
    "prev_sentence", "sentence", "next_sentence", "keyword_hit",
    "label_vrsta", "label_podrucje", "upravljanje_konkretno", "split",
    "label_vrsta_pass2", "note",
]
STUPCI_REJECTED = ["report_id", "page", "line_text", "keyword_hit", "reason"]


# ---------------------------------------------------------------------------
# Ključne riječi (odjeljak 8 upute). Popis je zamrznut kao verzija v2.
# ---------------------------------------------------------------------------

# "AI" kao cijela riječ velikim slovima: AI, A.I., AI-based, AI-powered, GenAI, Gen AI,
# te od v2 i genAI, gen AI.
UZORAK_AI = re.compile(r"(?<![A-Za-z0-9])(?:(?:[Gg]en ?)?AI(?![A-Za-z0-9])|A\.I\.)")

# Ostali izrazi. Velika i mala slova nisu važna, osim za LLM i GPT.
OSTALI_UZORCI = [
    ("artificial intelligence", re.compile(r"artificial intelligence", re.I)),
    ("machine learning", re.compile(r"machine learning", re.I)),
    ("deep learning", re.compile(r"deep learning", re.I)),
    ("neural network", re.compile(r"neural network", re.I)),
    # v2: bez financijskih izraza "cash generative" i "capital-generative"
    ("generative", re.compile(r"(?<!cash[ -])(?<!capital[ -])\bgenerative\b", re.I)),
    ("large language model", re.compile(r"large language model", re.I)),
    ("LLM", re.compile(r"(?<![A-Za-z0-9])LLMs?(?![A-Za-z0-9])")),
    ("chatbot", re.compile(r"chatbot", re.I)),
    ("virtual assistant", re.compile(r"virtual assistant", re.I)),
    ("robo-advis", re.compile(r"robo-advis", re.I)),
    ("natural language processing", re.compile(r"natural language processing", re.I)),
    ("computer vision", re.compile(r"computer vision", re.I)),
    ("intelligent automation", re.compile(r"intelligent automation", re.I)),
    ("ChatGPT", re.compile(r"chatgpt", re.I)),
    ("GPT", re.compile(r"(?<![A-Za-z])GPT(?![A-Za-z])")),
    ("Copilot", re.compile(r"copilot", re.I)),
    ("foundation model", re.compile(r"foundation model", re.I)),
    ("language model", re.compile(r"language model", re.I)),
]


def nadji_pogotke(tekst):
    """Vraća popis pogodaka: (početak, kraj, naziv izraza, pronađeni tekst)."""
    pogoci = [(m.start(), m.end(), "AI", m.group(0)) for m in UZORAK_AI.finditer(tekst)]
    for naziv, uzorak in OSTALI_UZORCI:
        pogoci += [(m.start(), m.end(), naziv, m.group(0)) for m in uzorak.finditer(tekst)]
    return sorted(pogoci)


# ---------------------------------------------------------------------------
# Čišćenje teksta i slaganje odlomka iz redaka
# ---------------------------------------------------------------------------

MEKA_CRTICA = "­"


def ocisti_redak(redak):
    redak = redak.replace(MEKA_CRTICA, "")               # meka crtica
    redak = re.sub("[‐‑]", "-", redak)         # posebne spojnice
    redak = redak.replace(" ", " ")                 # neprelomivi razmak
    return re.sub(r"\s+", " ", redak).strip()


def je_velikim_slovima(redak, pogoci_ai):
    """Redak je 'velikim slovima' ako osim pogodaka AI ima još slova i sva su velika."""
    ostatak = redak
    for pocetak, kraj, _, _ in reversed(pogoci_ai):
        ostatak = ostatak[:pocetak] + ostatak[kraj:]
    slova = [z for z in ostatak if z.isalpha()]
    return len(slova) >= 2 and all(z.isupper() for z in slova)


def slozi_odlomak(sirovi_tekst):
    """Spaja retke odlomka u jedan tekst.

    Vraća: tekst, položaje odbačenih pogodaka AI i retke u kojima su bili.
    Filtar: pogodak AI u retku koji je cijeli napisan velikim slovima ne računa se
    ako u istom retku nema drugog izraza s popisa (npr. talijanski "AI SENSI").
    """
    tekst = ""
    odbaceni_polozaji = []
    odbaceni_retci = []
    prethodni_meka_crtica = False
    for sirovi_redak in sirovi_tekst.split("\n"):
        zavrsava_mekom = sirovi_redak.rstrip().endswith(MEKA_CRTICA)
        redak = ocisti_redak(sirovi_redak)
        if not redak:
            continue
        if prethodni_meka_crtica and tekst and redak[0].islower():
            # v2: riječ prelomljena mekom crticom: "process" + "ing" -> "processing"
            pass
        elif tekst.endswith("-") and len(tekst) >= 2 and tekst[-2].isalnum():
            # riječ prelomljena na kraju retka: "arti-" + "ficial" -> "artificial",
            # ali "AI-" + "based" ostaje "AI-based"
            if tekst[-2].islower() and redak[0].islower():
                tekst = tekst[:-1]
        elif tekst:
            tekst += " "
        prethodni_meka_crtica = zavrsava_mekom
        pocetak_retka = len(tekst)
        tekst += redak

        pogoci = nadji_pogotke(redak)
        pogoci_ai = [p for p in pogoci if p[2] == "AI"]
        ostali = [p for p in pogoci if p[2] != "AI"]
        if pogoci_ai and not ostali and je_velikim_slovima(redak, pogoci_ai):
            for pocetak, kraj, _, _ in pogoci_ai:
                odbaceni_polozaji.append((pocetak_retka + pocetak, pocetak_retka + kraj))
            odbaceni_retci.append(redak)
    return tekst, odbaceni_polozaji, odbaceni_retci


# ---------------------------------------------------------------------------
# v2: spajanje odlomaka prelomljenih u dva bloka
# ---------------------------------------------------------------------------

# Oznake natuknica na početku bloka: ■ • · ▪ ● ◦ ▶ > _ – te "- ".
NATUKNICA = re.compile(r"^(?:[■•·▪●◦▶>_–]|- )")
KRAJ_RECENICE = re.compile(r"[.!?][\"”’')\]]*$")
KRAJ_STAVKE = re.compile(r"[.!?;:][\"”’')\]]*$")


def spoji_prelomljene_blokove(blokovi):
    """Spaja susjedne blokove iste stranice kad je odlomak prelomljen u dva bloka.

    blokovi: popis rječnika {"x0", "tekst"} redom kojim ih daje PyMuPDF.
    Spaja se kad vrijedi jedno od dvoga:
      1. prethodni blok ne završava s . ! ? a ovaj počinje malim slovom
         (Erste 2023, str. 24: "...better understand the" + "needs of our customers..."),
      2. prethodni blok je natuknica koja ne završava interpunkcijom, a ovaj nije nova natuknica
         (AXA 2021, str. 31: "■ “TechOut”, ... leveraging Conversational" + "Artificial Intelligence...").
    Vraća popis rječnika {"x0", "tekst", "spojen"}.
    """
    rezultat = []
    for blok in blokovi:
        ovaj = ocisti_redak(blok["tekst"])
        if rezultat and ovaj:
            prethodni = ocisti_redak(rezultat[-1]["tekst"])
            if prethodni:
                pravilo1 = ovaj[0].islower() and not KRAJ_RECENICE.search(prethodni)
                pravilo2 = (
                    NATUKNICA.match(prethodni)
                    and not KRAJ_STAVKE.search(prethodni)
                    and not NATUKNICA.match(ovaj)
                )
                if pravilo1 or pravilo2:
                    rezultat[-1]["tekst"] = rezultat[-1]["tekst"].rstrip("\n") + "\n" + blok["tekst"]
                    rezultat[-1]["spojen"] = True
                    continue
        rezultat.append({"x0": blok["x0"], "tekst": blok["tekst"], "spojen": False})
    return rezultat


# ---------------------------------------------------------------------------
# Dijeljenje na rečenice
# ---------------------------------------------------------------------------

KRATICE = {
    "e.g", "i.e", "etc", "no", "nos", "art", "arts", "par", "para", "approx", "vs", "cf",
    "inc", "ltd", "co", "corp", "plc", "mr", "mrs", "ms", "dr", "prof", "st", "jr", "sr",
    "fig", "figs", "p", "pp", "ca", "incl", "excl", "est", "dept", "sec", "ref", "vol",
    "ch", "eur", "usd", "bn", "mn", "jan", "feb", "mar", "apr", "jun", "jul", "aug",
    "sep", "sept", "oct", "nov", "dec", "legisl", "reg", "resp", "cit", "op", "viz",
}
# Odluka G (21. 11. 2026.): granica je i kad nakon točke dolazi oznaka nabrajanja malim
# slovima u zagradi: rimski broj "(i)", "(iv)", "(xii)" ili jedno slovo "(a)", "(d)".
# Primjer: "...healthcare costs. (iv) Gen AI, and even predictive AI..." -> dvije rečenice.
# Velika slova i brojke u zagradi, npr. "(A)" ili "(1)", hvatala su se i prije.
OZNAKA_NABRAJANJA = r"\((?:[ivx]{1,4}|[a-z])\)\s"
GRANICA = re.compile(
    r"[.!?]+[\"”’')\]]*\s+(?=[\"“‘(\[]?[A-Z0-9]|" + OZNAKA_NABRAJANJA + r")"
)
# Odluka I (24. 11. 2026.): oznaka natuknice unutar odlomka (iza razmaka) počinje novu rečenicu.
NATUKNICA_UNUTAR = re.compile(r"(?<=\s)[•■▪●](?=\s)")


def podijeli_na_recenice(tekst):
    """Vraća popis (početak, kraj) rečenica u tekstu odlomka."""
    granice = []
    pocetak = 0
    for m in GRANICA.finditer(tekst):
        interpunkcija = m.group(0).rstrip()
        zadnja_rijec = tekst[pocetak:m.start()].split(" ")[-1].lstrip("(\"“‘[").lower()
        if interpunkcija.startswith("."):
            if zadnja_rijec in KRATICE:
                continue
            if len(zadnja_rijec) == 1 and zadnja_rijec.isalpha():        # inicijal "J."
                continue
            if "." in zadnja_rijec and not any(z.isdigit() for z in zadnja_rijec):
                continue                                                 # "S.p.A.", "U.S."
            if zadnja_rijec.isdigit() and len(zadnja_rijec) <= 2:        # nabrajanje "1."
                continue
        kraj = m.start() + len(interpunkcija)
        granice.append((pocetak, kraj))
        pocetak = m.end()
    if pocetak < len(tekst):
        granice.append((pocetak, len(tekst)))

    # Odluka I: dodatno dijeljenje na natuknicama unutar rečenice.
    podijeljene = []
    for p, k in granice:
        rezovi = [m.start() for m in NATUKNICA_UNUTAR.finditer(tekst, p, k) if m.start() > p]
        tocke = [p] + rezovi + [k]
        for a, b in zip(tocke, tocke[1:]):
            if tekst[a:b].strip():
                podijeljene.append((a, b))
    return podijeljene


# Odluka J (24. 11. 2026.): rečenica koja završava jednom od ovih riječi ili kosom crtom
# je prekinuta i spaja se sa sljedećom.
NEDOVRSENI_KRAJ = {
    "a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "with", "from", "into",
    "and", "or", "but", "than", "as", "that", "which", "who", "whose", "its", "their",
    "our", "his", "her", "is", "are", "was", "were", "be", "been", "has", "have", "had",
}


def je_prekinuta(tekst):
    tekst = tekst.rstrip()
    if tekst.endswith("/"):
        return True
    if not tekst or not tekst[-1].isalpha():
        return False
    return tekst.split(" ")[-1].lower() in NEDOVRSENI_KRAJ


def spoji_prekinute_recenice(recenice):
    """Odluka J: spaja prekinutu rečenicu sa sljedećom (i preko bloka ili stranice).

    Spojena rečenica zadržava stranicu na kojoj počinje. Vraća (nove rečenice, broj spajanja).
    Ne spaja se kad sljedeća rečenica počinje oznakom natuknice, jer bi se time poništila
    odluka I ("...sustainability; and" + "• implementing digital robo-advisor..." ostaju odvojene).
    """
    rezultat = []
    broj = 0
    for rec in recenice:
        if (rezultat and je_prekinuta(rezultat[-1]["text"])
                and not NATUKNICA.match(rec["text"].lstrip())):
            prethodna = rezultat[-1]
            prethodna["text"] = prethodna["text"].rstrip() + " " + rec["text"].lstrip()
            prethodna["hits"] = prethodna["hits"] + rec["hits"]
            prethodna["spojen"] = prethodna["spojen"] or rec["spojen"]
            prethodna["prekinuta_spojena"] = True
            broj += 1
            continue
        rezultat.append(dict(rec))
    return rezultat, broj


# ---------------------------------------------------------------------------
# Obrada jednog dokumenta
# ---------------------------------------------------------------------------

def opis_pogodaka(pogoci):
    """Jedinstveni izrazi pogođeni u rečenici, npr. 'AI; machine learning'."""
    izrazi = []
    for _, _, naziv, pronadjeno in pogoci:
        oznaka = pronadjeno if naziv == "AI" else naziv
        if oznaka not in izrazi:
            izrazi.append(oznaka)
    return "; ".join(izrazi)


def izdvoji_dokument(putanja_pdf, ocr=False):
    """Čita jedan PDF.

    ocr: True za dokumente očitane OCR-om (OCR_DOKUMENTI); tada se samostalno "Al"
         vraća u "AI" prije svega ostalog.

    Vraća rječnik:
      stranica       broj stranica
      recenice       sve rečenice: {"page", "text", "hits", "spojen"}
      odbaceni       odbačeni pogoci: {"page", "line_text", "keyword_hit", "reason"}
      dva_stupca     stranice koje izgledaju kao slog u dva stupca: {broj: tekst stranice}
      pojmovi        broj stranica na kojima se spominju pojmovi vezani uz održivost
      spajanja       broj spojenih prelomljenih odlomaka
      prekinute      broj spojenih prekinutih rečenica (odluka J)
      ocr_zamjene    broj zamjena "Al" -> "AI" (0 ako dokument nije očitan OCR-om)
    """
    dokument = fitz.open(putanja_pdf)
    recenice, odbaceni, dva_stupca = [], [], {}
    pojmovi = {"ESRS": 0, "non-financial": 0, "sustainability statement": 0}
    spajanja = 0
    ocr_zamjene = 0

    for indeks, stranica in enumerate(dokument):
        broj_stranice = indeks + 1
        sirina = stranica.rect.width
        sirovi_blokovi = []
        for b in stranica.get_text("blocks"):
            if b[6] != 0:
                continue
            tekst_bloka = b[4]
            if ocr:
                tekst_bloka, broj = OCR_AL.subn(r"\1AI", tekst_bloka)
                ocr_zamjene += broj
            sirovi_blokovi.append({"x0": b[0], "tekst": tekst_bloka})

        tekst_stranice_malo = " ".join(b["tekst"] for b in sirovi_blokovi).lower()
        for pojam in pojmovi:
            if pojam.lower() in tekst_stranice_malo:
                pojmovi[pojam] += 1

        blokovi = spoji_prelomljene_blokove(sirovi_blokovi)
        spajanja += sum(1 for b in blokovi if b["spojen"])

        lijevo = desno = 0
        tekstovi_odlomaka = []
        for blok in blokovi:
            tekst, odbaceni_polozaji, odbaceni_retci = slozi_odlomak(blok["tekst"])
            if not tekst:
                continue
            tekstovi_odlomaka.append(tekst)

            if len(tekst.split()) < NAJMANJE_RIJECI_U_ODLOMKU:
                pogoci = nadji_pogotke(tekst)
                if pogoci:
                    odbaceni.append({
                        "page": broj_stranice, "line_text": tekst,
                        "keyword_hit": opis_pogodaka(pogoci),
                        "reason": "odlomak kraći od 6 riječi",
                    })
                continue

            if blok["x0"] < 0.30 * sirina:
                lijevo += 1
            elif blok["x0"] > 0.48 * sirina:
                desno += 1

            for redak in odbaceni_retci:
                odbaceni.append({
                    "page": broj_stranice, "line_text": redak, "keyword_hit": "AI",
                    "reason": "AI u retku velikim slovima",
                })

            svi_pogoci = nadji_pogotke(tekst)
            for pocetak, kraj in podijeli_na_recenice(tekst):
                recenica = tekst[pocetak:kraj].strip()
                if not recenica:
                    continue
                pogoci = [
                    p for p in svi_pogoci
                    if pocetak <= p[0] < kraj
                    and not (p[2] == "AI" and (p[0], p[1]) in odbaceni_polozaji)
                ]
                recenice.append({
                    "page": broj_stranice, "text": recenica, "hits": pogoci,
                    "spojen": blok["spojen"],
                })

        if lijevo >= 2 and desno >= 2:
            dva_stupca[broj_stranice] = "\n\n".join(tekstovi_odlomaka)

    recenice, prekinute = spoji_prekinute_recenice(recenice)

    broj_stranica = len(dokument)
    dokument.close()
    return {
        "stranica": broj_stranica, "recenice": recenice, "odbaceni": odbaceni,
        "dva_stupca": dva_stupca, "pojmovi": pojmovi, "spajanja": spajanja,
        "prekinute": prekinute, "ocr_zamjene": ocr_zamjene,
    }


def kljuc_duplikata(recenica):
    return re.sub(r"\s+", " ", recenica).strip().lower()


# ---------------------------------------------------------------------------
# Obrada svih dokumenata i ispis sažetka
# ---------------------------------------------------------------------------

def ucitaj_csv(putanja):
    with open(putanja, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def spremi_csv(putanja, stupci, retci):
    with open(putanja, "w", newline="", encoding="utf-8") as f:
        pisac = csv.DictWriter(f, fieldnames=stupci)
        pisac.writeheader()
        pisac.writerows(retci)


def odluka_iz_tablice(prosjek):
    if prosjek >= 8:
        return "8 ili više: nastavi s godišnjim izvješćima, 100 do 150 izvješća."
    if prosjek >= 3:
        return "3 do manje od 8: uzimamo svih 150 izvješća."
    return "manje od 3: izvor postaju priopćenja za medije 15 institucija."


def main():
    institucije = {r["institution_id"]: r for r in ucitaj_csv(DATA / "institutions.csv")}
    izvjesca = ucitaj_csv(DATA / "reports.csv")
    stupci_reports = list(izvjesca[0].keys())

    putanja_sentences = DATA / "sentences.csv"
    if putanja_sentences.exists():
        if any(r.get("label_vrsta", "").strip() for r in ucitaj_csv(putanja_sentences)):
            raise SystemExit(
                "data/sentences.csv već sadrži oznake. Skripta ga neće prepisati.\n"
                "Javi asistentu prije nego što išta mijenjaš."
            )

    print(f"Verzija popisa: {VERZIJA_KLJUCNIH_RIJECI}")
    print(f"Verzija dijeljenja: {VERZIJA_DIJELJENJA}")
    print(f"OCR: {VERZIJA_OCR}")
    print()

    retci_sentences, retci_rejected = [], []
    vidjeno = defaultdict(set)              # (institucija, godina) -> viđene rečenice
    po_izvjescu = defaultdict(int)          # (institucija, godina) -> broj kandidata
    sirovo = {}                             # report_id -> broj kandidata prije brisanja duplikata
    primjeri_stupaca = []                   # (report_id, stranica, tekst)
    primjeri_spajanja = []                  # (report_id, stranica, rečenica)
    primjeri_prekinutih = []                # (report_id, stranica, rečenica) - odluka J
    ocr_ispis = []                          # (report_id, broj zamjena "Al" -> "AI")
    ukupno_spajanja = 0
    ukupno_prekinutih = 0
    kandidati_iz_spojenih = 0
    kandidati_iz_prekinutih = 0
    nedostaju = []

    zaglavlje = f"{'dokument':<20}{'str.':>6}{'rečenica':>10}{'kand. sirovo':>14}{'kand.':>7}{'spojeno':>9}{'prekin.':>9}   održivost (stranica s pojmom)"
    print(zaglavlje)
    print("-" * len(zaglavlje))

    for izvjesce in izvjesca:
        report_id = izvjesce["report_id"]
        putanja = PDF_MAPA / f"{report_id}.pdf"
        if not putanja.exists():
            nedostaju.append(report_id)
            continue
        rezultat = izdvoji_dokument(putanja, ocr=report_id in OCR_DOKUMENTI)
        if report_id in OCR_DOKUMENTI:
            ocr_ispis.append((report_id, rezultat["ocr_zamjene"]))
        inst = institucije[izvjesce["institution_id"]]
        kljuc = (izvjesce["institution_id"], izvjesce["year"])
        recenice = rezultat["recenice"]
        ukupno_spajanja += rezultat["spajanja"]
        ukupno_prekinutih += rezultat["prekinute"]

        brojac_po_stranici = defaultdict(int)
        broj_sirovo = broj_kandidata = 0
        stranice_s_kandidatima = set()
        primjer_iz_dokumenta = False
        for i, rec in enumerate(recenice):
            brojac_po_stranici[rec["page"]] += 1
            if not rec["hits"]:
                continue
            broj_sirovo += 1
            duplikat = kljuc_duplikata(rec["text"])
            if duplikat in vidjeno[kljuc]:
                continue
            vidjeno[kljuc].add(duplikat)
            broj_kandidata += 1
            stranice_s_kandidatima.add(rec["page"])
            if rec["spojen"]:
                kandidati_iz_spojenih += 1
                if not primjer_iz_dokumenta:
                    primjeri_spajanja.append((report_id, rec["page"], rec["text"]))
                    primjer_iz_dokumenta = True
            if rec.get("prekinuta_spojena"):
                kandidati_iz_prekinutih += 1
                primjeri_prekinutih.append((report_id, rec["page"], rec["text"]))
            retci_sentences.append({
                "sentence_id": f"{report_id}_p{rec['page']:04d}_s{brojac_po_stranici[rec['page']]:03d}",
                "report_id": report_id,
                "institution_id": izvjesce["institution_id"],
                "sector": inst["sector"],
                "country": inst["country"],
                "year": izvjesce["year"],
                "page": rec["page"],
                "prev_sentence": recenice[i - 1]["text"] if i > 0 else "",
                "sentence": rec["text"],
                "next_sentence": recenice[i + 1]["text"] if i + 1 < len(recenice) else "",
                "keyword_hit": opis_pogodaka(rec["hits"]),
                "label_vrsta": "", "label_podrucje": "", "upravljanje_konkretno": "",
                "split": "", "label_vrsta_pass2": "", "note": "",
            })

        for odb in rezultat["odbaceni"]:
            retci_rejected.append({"report_id": report_id, **odb})

        izvjesce["pages"] = rezultat["stranica"]
        izvjesce["n_sentences"] = len(recenice)
        izvjesce["n_candidates"] = broj_kandidata
        po_izvjescu[kljuc] += broj_kandidata
        sirovo[report_id] = broj_sirovo

        for stranica in sorted(stranice_s_kandidatima):
            if stranica in rezultat["dva_stupca"]:
                primjeri_stupaca.append((report_id, stranica, rezultat["dva_stupca"][stranica]))
                break

        p = rezultat["pojmovi"]
        odrzivost = f"ESRS {p['ESRS']}, non-financial {p['non-financial']}, sustainability statement {p['sustainability statement']}"
        print(f"{report_id:<20}{rezultat['stranica']:>6}{len(recenice):>10}{broj_sirovo:>14}{broj_kandidata:>7}{rezultat['spajanja']:>9}{rezultat['prekinute']:>9}   {odrzivost}")

    # --- spremanje -----------------------------------------------------------
    spremi_csv(putanja_sentences, STUPCI_SENTENCES, retci_sentences)
    spremi_csv(DATA / "rejected_hits.csv", STUPCI_REJECTED, retci_rejected)
    spremi_csv(DATA / "reports.csv", stupci_reports, izvjesca)

    # --- sažetak po izvješću (institucija i godina) --------------------------
    print()
    print("Kandidati po izvješću (institucija i godina, svi dokumenti te godine zajedno):")
    godine = sorted({g for _, g in po_izvjescu})
    print(f"{'institucija':<14}" + "".join(f"{g:>8}" for g in godine))
    for inst_id in sorted({i for i, _ in po_izvjescu}):
        print(f"{inst_id:<14}" + "".join(f"{po_izvjescu.get((inst_id, g), 0):>8}" for g in godine))

    if po_izvjescu:
        prosjek = sum(po_izvjescu.values()) / len(po_izvjescu)
        print()
        print(f"Broj izvješća: {len(po_izvjescu)}")
        print(f"Ukupno kandidata: {sum(po_izvjescu.values())}")
        print(f"Prosjek kandidata po izvješću: {prosjek:.1f}")
        print(f"Tablica iz odjeljka 5 upute -> {odluka_iz_tablice(prosjek)}")

    # --- spajanje prelomljenih odlomaka --------------------------------------
    print()
    print(f"Spojeno prelomljenih odlomaka (svi dokumenti): {ukupno_spajanja}")
    print(f"Kandidata iz spojenih odlomaka: {kandidati_iz_spojenih}")
    print("Primjeri (jedan po dokumentu, najviše 10):")
    for report_id, stranica, tekst in primjeri_spajanja[:10]:
        print(f"  {report_id} str. {stranica}: {tekst[:250]}")

    # --- odluka J: spojene prekinute rečenice ---------------------------------
    print()
    print(f"Spojeno prekinutih rečenica, odluka J (svi dokumenti): {ukupno_prekinutih}")
    print(f"Kandidata iz spojenih prekinutih rečenica: {kandidati_iz_prekinutih}")
    print("Primjeri kandidata (najviše 15):")
    for report_id, stranica, tekst in primjeri_prekinutih[:15]:
        print(f"  {report_id} str. {stranica}: {tekst[:300]}")

    # --- dokumenti očitani OCR-om --------------------------------------------
    if ocr_ispis:
        print()
        print("Dokumenti očitani OCR-om (zamjena \"Al\" -> \"AI\"):")
        for report_id, broj in ocr_ispis:
            print(f"  {report_id:<20} zamjena: {broj}")

    # --- provjera brojki iz studije izvedivosti ------------------------------
    print()
    print("Provjera brojki iz studije izvedivosti (naš popis riječi, jedan dokument):")
    for report_id, iz_studije in PROVJERA_STUDIJE.items():
        if report_id in DODATNI_DOKUMENTI:
            putanja = PDF_MAPA / f"{report_id}.pdf"
            if not putanja.exists():
                print(f"  {report_id:<20} PDF nedostaje")
                continue
            rezultat = izdvoji_dokument(putanja)
            kandidati = [r for r in rezultat["recenice"] if r["hits"]]
            jedinstveni = {kljuc_duplikata(r["text"]) for r in kandidati}
            print(f"  {report_id:<20} studija {iz_studije:>4}   mi sirovo {len(kandidati):>4}   bez duplikata {len(jedinstveni):>4}")
        elif report_id in sirovo:
            izv = next(r for r in izvjesca if r["report_id"] == report_id)
            print(f"  {report_id:<20} studija {iz_studije:>4}   mi sirovo {sirovo[report_id]:>4}   bez duplikata {izv['n_candidates']:>4}")

    # --- primjeri stranica u dva stupca za ručnu provjeru --------------------
    REZULTATI.mkdir(parents=True, exist_ok=True)
    odabrani, vec_institucije = [], set()
    for report_id, stranica, tekst in primjeri_stupaca:
        inst_id = report_id.split("_")[0]
        if inst_id not in vec_institucije:
            odabrani.append((report_id, stranica, tekst))
            vec_institucije.add(inst_id)
        if len(odabrani) == 3:
            break
    with open(REZULTATI / "provjera_stupaca.txt", "w", encoding="utf-8") as f:
        for report_id, stranica, tekst in odabrani:
            f.write(f"{'=' * 70}\nDOKUMENT: {report_id}.pdf   STRANICA: {stranica}\n{'=' * 70}\n\n{tekst}\n\n")

    print()
    print(f"Spremljeno: data/sentences.csv ({len(retci_sentences)} rečenica kandidata)")
    print(f"Spremljeno: data/rejected_hits.csv ({len(retci_rejected)} odbačenih pogodaka)")
    print("Spremljeno: data/reports.csv (stupci pages, n_sentences, n_candidates)")
    print(f"Spremljeno: results/proba/provjera_stupaca.txt ({len(odabrani)} stranice za ručnu provjeru)")
    if nedostaju:
        print()
        print("Nedostaju PDF-ovi za: " + ", ".join(nedostaju))


if __name__ == "__main__":
    main()
