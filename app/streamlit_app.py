"""Demo (korak 13): profil AI izjava iz jednog PDF izvješća.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave):

    streamlit run app/streamlit_app.py

Otvori se preglednik (http://localhost:8501). Korisnik učita PDF, a aplikacija:
1. izdvoji rečenice kandidate istim kodom kao src/extract.py (izdvoji_dokument, ključne riječi v2,
   dijeljenje v3); isti tekst unutar dokumenta broji se jednom,
2. razvrsta ih konačnim modelom finbert_recenica (3 sjemena, glasanje 2 od 3, inače sjeme 42; isto
   pravilo kao za indeks u koraku 12); ulaz je samo rečenica, najviše 128 tokena,
3. prikaže broj rečenica po klasi, indeks konkretnosti (samo ako je u nazivniku barem 5 rečenica,
   isto pravilo kao results/index.csv), udio rizik_upravljanje i popis rečenica sa stranicom.

Modeli se ne treniraju. Očekuju se u mapama models/finbert_recenica_s42, _s43 i _s44 (preuzete s
Google Drivea: config.json, model.safetensors, tokenizer.json, tokenizer_config.json). Mapa models/
nije u repozitoriju (prevelika); poveznica je u models/README.md. Ako postoji samo dio sjemena,
aplikacija radi s onima koji postoje i to ispiše.
"""

import sys
import tempfile
from collections import Counter
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KORIJEN / "src"))

from extract import izdvoji_dokument, kljuc_duplikata, opis_pogodaka  # noqa: E402

MODELI = KORIJEN / "models"
KONFIGURACIJA = "finbert_recenica"
SJEMENA = [42, 43, 44]
DULJINA = 128
PRAG_NAZIVNIK = 5
OZNAKE = ["izvan_opsega", "rizik_upravljanje", "konkretna_primjena", "plan", "opcenita_izjava"]
NAZIV = {"izvan_opsega": "izvan opsega", "rizik_upravljanje": "rizik i upravljanje",
         "konkretna_primjena": "konkretna primjena", "plan": "plan", "opcenita_izjava": "općenita izjava"}
OPIS = {"izvan_opsega": "ne govori o AI-ju u samoj instituciji (trendovi, propisi, AI kod drugih)",
        "rizik_upravljanje": "rizik koji AI donosi instituciji ili pravila i tijela za nadzor AI-ja",
        "konkretna_primjena": "AI se već koristi, uz opis, brojku ili naziv sustava",
        "plan": "imenovana primjena u budućnosti, pilotu ili razvoju",
        "opcenita_izjava": "ostalo o vlastitom AI-ju, bez provjerljivog podatka"}


# ---------------------------------------------------------------------------
# Logika (bez sučelja; može se pozvati i iz drugih skripti)
# ---------------------------------------------------------------------------

def kandidati_iz_pdf(putanja_pdf, ocr=False):
    """Vraća (broj stranica, popis kandidata) za jedan PDF; isti tekst samo jednom."""
    rezultat = izdvoji_dokument(putanja_pdf, ocr=ocr)
    recenice = rezultat["recenice"]
    vidjeno, kandidati = set(), []
    for i, rec in enumerate(recenice):
        if not rec["hits"]:
            continue
        kljuc = kljuc_duplikata(rec["text"])
        if kljuc in vidjeno:
            continue
        vidjeno.add(kljuc)
        kandidati.append({
            "page": rec["page"],
            "sentence": rec["text"],
            "prev_sentence": recenice[i - 1]["text"] if i > 0 else "",
            "next_sentence": recenice[i + 1]["text"] if i + 1 < len(recenice) else "",
            "keyword_hit": opis_pogodaka(rec["hits"]),
        })
    return rezultat["stranica"], kandidati


def dostupni_modeli():
    return [s for s in SJEMENA if (MODELI / f"{KONFIGURACIJA}_s{s}" / "config.json").exists()]


def ucitaj_modele(sjemena):
    """Vraća {sjeme: (tokenizator, model)}; modeli rade na procesoru (CPU)."""
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    modeli = {}
    for s in sjemena:
        put = MODELI / f"{KONFIGURACIJA}_s{s}"
        tok = AutoTokenizer.from_pretrained(put)
        model = AutoModelForSequenceClassification.from_pretrained(put).eval()
        if model.config.num_labels != len(OZNAKE):
            raise ValueError(f"Model {put.name} ima {model.config.num_labels} oznaka, očekivano {len(OZNAKE)}.")
        modeli[s] = (tok, model)
    return modeli


def predvidi(modeli, recenice, serija=32):
    """Vraća {sjeme: [oznaka, ...]} za popis rečenica (isto kodiranje kao bilježnice 04 i 05)."""
    import torch
    izlaz = {}
    with torch.no_grad():
        for s, (tok, model) in modeli.items():
            pred = []
            for i in range(0, len(recenice), serija):
                enc = tok(recenice[i:i + serija], truncation=True, max_length=DULJINA,
                          padding=True, return_tensors="pt")
                pred += model(**enc).logits.argmax(-1).tolist()
            izlaz[s] = [OZNAKE[k] for k in pred]
    return izlaz


def glasanje(po_sjemenu):
    """2 od 3 sjemena, inače prvo sjeme (42); isto pravilo kao u koracima 10 do 12."""
    sjemena = sorted(po_sjemenu)
    rezultat = []
    for trojka in zip(*[po_sjemenu[s] for s in sjemena]):
        oznaka, broj = Counter(trojka).most_common(1)[0]
        rezultat.append(oznaka if broj >= 2 else trojka[0])
    return rezultat


def profil(oznake):
    """Broj po klasi, indeks konkretnosti i udio rizik_upravljanje (pravila iz koraka 12)."""
    c = Counter(oznake)
    broj = {o: c.get(o, 0) for o in OZNAKE}
    nazivnik = broj["konkretna_primjena"] + broj["plan"] + broj["opcenita_izjava"]
    u_opsegu = len(oznake) - broj["izvan_opsega"]
    return {
        "broj": broj,
        "nazivnik": nazivnik,
        "indeks": broj["konkretna_primjena"] / nazivnik if nazivnik >= PRAG_NAZIVNIK else None,
        "u_opsegu": u_opsegu,
        "udio_rizik": broj["rizik_upravljanje"] / u_opsegu if u_opsegu >= PRAG_NAZIVNIK else None,
    }


def hr(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


def postotak(x):
    return f"{x * 100:.0f} %"


# ---------------------------------------------------------------------------
# Sučelje (Streamlit)
# ---------------------------------------------------------------------------

def main():
    import pandas as pd
    import streamlit as st

    st.set_page_config(page_title="Konkretnost AI izjava", layout="wide")
    st.title("Koliko su konkretne AI izjave u izvješću?")
    st.caption("Završni projekt NLP, AI centar Lipik. Model: FinBERT dotreniran na 634 ručno pregledane "
               "rečenice (finbert_recenica, glasanje 3 sjemena). Makro F1 na testu 0,58; F1 za konkretnu "
               "primjenu 0,62. Indeks za jedan dokument je orijentacijski.")

    sjemena = dostupni_modeli()
    if not sjemena:
        st.error(f"Nema modela u mapi {MODELI}. Očekuju se mape {KONFIGURACIJA}_s42, _s43 i _s44 "
                 "(config.json, model.safetensors, tokenizer.json, tokenizer_config.json).")
        st.stop()
    if len(sjemena) < len(SJEMENA):
        st.warning(f"Pronađena sjemena: {', '.join(map(str, sjemena))}. Bez sva 3 sjemena oznake se mogu "
                   "razlikovati od indeksa u results/index.csv.")

    @st.cache_resource(show_spinner="Učitavam model...")
    def modeli_iz_predmemorije(sj):
        return ucitaj_modele(list(sj))

    pdf = st.file_uploader("Učitaj godišnje izvješće ili izvješće o održivosti (PDF, na engleskom)", type="pdf")
    with st.expander("Što znače klase?"):
        for o in OZNAKE:
            st.markdown(f"**{NAZIV[o]}**: {OPIS[o]}")
        st.markdown(f"**Indeks konkretnosti** = konkretna primjena / (konkretna primjena + plan + općenita "
                    f"izjava). Računa se samo ako je u nazivniku barem {PRAG_NAZIVNIK} rečenica. "
                    "Izjave izvan opsega i o riziku nisu u indeksu.")
    if pdf is None:
        st.info("Kandidati su rečenice s izrazima kao što su \"AI\", \"artificial intelligence\", \"machine learning\", "
                "\"generative\", \"chatbot\" (ključne riječi v2).")
        st.stop()

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(pdf.getbuffer())
        put = Path(f.name)
    try:
        with st.spinner("Izdvajam rečenice iz PDF-a..."):
            stranica, kandidati = kandidati_iz_pdf(put)
    finally:
        put.unlink(missing_ok=True)

    if not kandidati:
        st.warning(f"U dokumentu ({stranica} stranica) nema nijedne rečenice s ključnom riječi o AI-ju.")
        st.stop()

    modeli = modeli_iz_predmemorije(tuple(sjemena))
    with st.spinner(f"Razvrstavam {len(kandidati)} rečenica..."):
        po_sjemenu = predvidi(modeli, [k["sentence"] for k in kandidati])
        oznake = glasanje(po_sjemenu) if len(sjemena) > 1 else po_sjemenu[sjemena[0]]
    p = profil(oznake)

    st.subheader(pdf.name)
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Stranica", stranica)
    s2.metric("Rečenica o AI-ju", len(kandidati))
    s3.metric("Indeks konkretnosti", hr(p["indeks"]) if p["indeks"] is not None else "ne računa se",
              help=f"n = {p['nazivnik']} rečenica u nazivniku")
    s4.metric("Udio rizika i upravljanja", postotak(p["udio_rizik"]) if p["udio_rizik"] is not None else "ne računa se",
              help=f"među {p['u_opsegu']} rečenica o vlastitom AI-ju")
    if p["indeks"] is None:
        st.warning(f"U nazivniku indeksa je {p['nazivnik']} rečenica, manje od {PRAG_NAZIVNIK}, pa se indeks ne računa.")
    else:
        st.caption(f"Indeks iz {p['nazivnik']} rečenica: {p['broj']['konkretna_primjena']} konkretnih, "
                   f"{p['broj']['plan']} plan, {p['broj']['opcenita_izjava']} općenitih. Što je n manji, "
                   "indeks je nesigurniji.")

    lijevo, desno = st.columns([1, 2])
    with lijevo:
        st.markdown("**Rečenice po klasi**")
        tablica = pd.DataFrame({
            "klasa": [NAZIV[o] for o in OZNAKE],
            "broj": [p["broj"][o] for o in OZNAKE],
            "udio": [postotak(p["broj"][o] / len(oznake)) for o in OZNAKE],
        })
        st.dataframe(tablica, hide_index=True, width="stretch")
        st.bar_chart(tablica.set_index("klasa")["broj"], horizontal=True, color="#257de0")

    with desno:
        st.markdown("**Rečenice**")
        odabir = st.multiselect("Prikaži klase", [NAZIV[o] for o in OZNAKE],
                                default=[NAZIV["konkretna_primjena"], NAZIV["plan"]])
        retci = pd.DataFrame({
            "stranica": [k["page"] for k in kandidati],
            "klasa": [NAZIV[o] for o in oznake],
            "rečenica": [k["sentence"] for k in kandidati],
            "ključna riječ": [k["keyword_hit"] for k in kandidati],
            "sjemena": ["/".join(NAZIV[po_sjemenu[s][i]].split()[0] for s in sjemena) for i in range(len(kandidati))],
        })
        prikaz = retci[retci["klasa"].isin(odabir)]
        st.caption(f"{len(prikaz)} od {len(retci)} rečenica. Stupac \"sjemena\" pokazuje oznaku svakog od "
                   "3 modela; kad se ne slažu, oznaka je nesigurnija.")
        st.dataframe(prikaz, hide_index=True, width="stretch", height=520,
                     column_config={"rečenica": st.column_config.TextColumn(width="large")})
        st.download_button("Preuzmi sve rečenice (CSV)", retci.to_csv(index=False).encode("utf-8"),
                           file_name=f"{Path(pdf.name).stem}_ai_izjave.csv", mime="text/csv")


if __name__ == "__main__":
    main()
