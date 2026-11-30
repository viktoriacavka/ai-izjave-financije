"""Korak 12: indeks konkretnosti, grafovi, rezultati po skupinama i izbor pogrešaka za analizu.

Pokretanje (lokalno, VS Code terminal, iz korijena repozitorija, okruženje ai-izjave):

    python -u src/korak12_indeks.py | tee results/ispis_korak12.txt

Samo čita (ništa ne mijenja): data/sentences.csv, data/institutions.csv, data/group_split.csv,
results/predikcije_svi_finbert_recenica.csv, results/predikcije_korak10_test.csv,
results/predikcije_korak11_test.csv, results/predikcije_osnovni_test.csv,
results/korak10_test.json, results/korak11_test.json, results/baselines.json.
Ne trenira ništa i ne zove API. Nema slučajnosti osim izbora pogrešaka (sjeme 42), pa je
rezultat pri svakom pokretanju isti.

Što radi:
0. Provjera: ponovno izračuna makro F1 na testu iz spremljenih predviđanja i usporedi s
   JSON datotekama koraka 9, 10 i 11; provjeri da su testne oznake i glasanje finbert_recenica
   u predikcije_svi isti kao u mjerenju. Kod razlike staje.
1. Rezultati na testu po skupinama (godine 2021.-2022. naspram 2023.-2025.; izvješća s manje od
   10 kandidata naspram 10 i više), uvijek s n, za sve pristupe.
2. Dodatna analiza sa 4 klase (plan spojen s opcenita_izjava), odlučena NAKON testa
   (mogućnost A, 29. 11. 2026.). Iz postojećih predviđanja, bez novog treniranja.
3. Indeks konkretnosti po instituciji i godini iz glasanja 3 sjemena finbert_recenica na svih
   4.265 kandidata: konkretna_primjena / (konkretna_primjena + plan + opcenita_izjava), samo
   ako je nazivnik barem 5. Udio rizik_upravljanje = rizik / (sve osim izvan_opsega), uz isti
   prag. -> results/index.csv
   Agregat po sektoru i godini (sve rečenice zajedno) i opisni udio upravljanje_konkretno = da
   iz ručnih oznaka (po sektoru i godini, s n). -> results/index_sektor_godina.csv
4. Ručni indeks i indeks modela za 6 testnih grupa (po instituciji, sve godine zajedno).
   -> results/korak12_test_indeks.csv
5. Naivno brojanje: Spearmanova korelacija poretka institucija po broju kandidata i po indeksu,
   za svaku godinu. -> results/korak12_naivno.csv
6. Slike u results/figures/.
7. Izbor 20 pogrešaka finbert_recenica (glasanje) na testu: ždrijeb sa sjemenom 42, razmjerno po
   vrsti zamjene (metoda najvećeg ostatka). -> results/korak12_pogreske_20.csv
   (Komentare piše asistent u zasebnu datoteku results/korak12_pogreske_komentari.csv.)
Sve brojke iz ispisa spremaju se i u results/korak12.json.
"""

import json
import sys
from datetime import date
from pathlib import Path

try:
    import numpy as np
    import pandas as pd
    from sklearn.metrics import accuracy_score, f1_score
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError as e:
    raise SystemExit(f"Nedostaje biblioteka ({e.name}). Upiši:  pip install pandas matplotlib scikit-learn")

KORIJEN = Path(__file__).resolve().parent.parent
DATA = KORIJEN / "data"
RESULTS = KORIJEN / "results"
FIG = RESULTS / "figures"

OZNAKE = ["izvan_opsega", "rizik_upravljanje", "konkretna_primjena", "plan", "opcenita_izjava"]
OZNAKE4 = ["izvan_opsega", "rizik_upravljanje", "konkretna_primjena", "opcenita_izjava"]
KRATICE = {"izvan_opsega": "izvan", "rizik_upravljanje": "rizik", "konkretna_primjena": "konkr",
           "plan": "plan", "opcenita_izjava": "opcen"}
PRAG_NAZIVNIK = 5            # indeks samo ako je u nazivniku barem 5 rečenica
PRAG_MALO_IZVJESCE = 10      # odjeljak 11 upute
GODINE = [2021, 2022, 2023, 2024, 2025]
SJEME = 42
BROJ_POGRESAKA = 20
TOLERANCIJA = 0.00051        # JSON-i su zaokruženi na 4 decimale

# Boje (referentna paleta, fiksni redoslijed): banka = plava, osiguratelj = narančasta.
BOJA_SEKTOR = {"banka": "#257de0", "osiguratelj": "#f47230"}
BOJA_KLASA = {"izvan_opsega": "#9c9c9c", "rizik_upravljanje": "#6a4ce2", "konkretna_primjena": "#00b894",
              "plan": "#f2a600", "opcenita_izjava": "#257de0"}
NAZIV_KLASE = {"izvan_opsega": "izvan opsega", "rizik_upravljanje": "rizik i upravljanje",
               "konkretna_primjena": "konkretna primjena", "plan": "plan",
               "opcenita_izjava": "općenita izjava"}
TEKST = "#191919"
TEKST2 = "#666666"
MREZA = "#e5e5e5"

IZLAZ = {"datum": date.today().isoformat(), "korak": 12}

IZVOR = "Izvor: obrada autora pomoću alata Claude (Anthropic, 2026)"
# Redni brojevi grafičkih prikaza (redoslijed izlaganja: modeli, zatim indeks)
BROJ_PRIKAZA = {"makro_f1_pristupi.png": 1, "test_rucno_vs_model.png": 2, "sastav_izjava_godina.png": 3,
                "indeks_sektor_godina.png": 4, "indeks_institucija_godina.png": 5, "naivno_vs_indeks_2025.png": 6}


# ---------------------------------------------------------------------------
# Pomoćne funkcije
# ---------------------------------------------------------------------------

def makro_f1(t, p, oznake=OZNAKE):
    return float(f1_score(t, p, labels=oznake, average="macro", zero_division=0))


def f1_po_klasi(t, p, oznake=OZNAKE):
    v = f1_score(t, p, labels=oznake, average=None, zero_division=0)
    return {o: float(x) for o, x in zip(oznake, v)}


def u4(serija):
    return serija.replace({"plan": "opcenita_izjava"})


def indeks(df, stupac):
    """Vraća (konkr, plan, opcen, nazivnik, indeks ili NaN) za skup rečenica."""
    c = df[stupac].value_counts()
    k, pl, o = int(c.get("konkretna_primjena", 0)), int(c.get("plan", 0)), int(c.get("opcenita_izjava", 0))
    naz = k + pl + o
    return k, pl, o, naz, (k / naz if naz >= PRAG_NAZIVNIK else np.nan)


def hr(x, d=2, predznak=False):
    """Broj s decimalnim zarezom (za slike)."""
    return (f"{x:+.{d}f}" if predznak else f"{x:.{d}f}").replace(".", ",")


def hr_os(ax, os="y", d=1):
    f = matplotlib.ticker.FuncFormatter(lambda v, _: hr(v, d))
    (ax.yaxis if os == "y" else ax.xaxis).set_major_formatter(f)


def postotak(v, d=0):
    """Postotak s razmakom ispred znaka %, npr. '33 %'."""
    return f"{v * 100:.{d}f} %".replace(".", ",")


def zavrsi(fig, ime, napomena="", desno=1.0, suptitle=None):
    """Doda 'Grafički prikaz N.' iznad naslova, napomenu i izvor ispod prikaza, pa spremi sliku."""
    h = fig.get_figheight()
    fig.text(0.01, 1 - 0.08 / h, f"Grafički prikaz {BROJ_PRIKAZA[ime]}.", ha="left", va="top",
             fontsize=9, color=TEKST2)
    vrh = 1 - 0.24 / h
    if suptitle:   # fig.text, ne suptitle: tight_layout ga ne broji, pa nema praznog prostora
        fig.text(0.01, vrh, suptitle, ha="left", va="top", fontsize=12, fontweight="bold", color=TEKST)
        vrh -= 0.30 / h
    tekst = (napomena + "\n" if napomena else "") + IZVOR
    fig.text(0.01, 0.06 / h, tekst, ha="left", va="bottom", fontsize=7, color=TEKST2, linespacing=1.5)
    redaka = tekst.count("\n") + 1
    fig.tight_layout(pad=0.6, rect=(0, (0.12 + 0.15 * redaka) / h, desno, vrh))
    fig.savefig(FIG / ime, dpi=200)
    plt.close(fig)


def stani(poruka):
    print(f"\nGREŠKA: {poruka}\nNišta nije spremljeno. Javi asistentu.")
    sys.exit(1)


def osi(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(MREZA)
    ax.tick_params(colors=TEKST2, labelsize=9)
    ax.yaxis.label.set_color(TEKST2)
    ax.xaxis.label.set_color(TEKST2)


# ---------------------------------------------------------------------------

def main():
    s = pd.read_csv(DATA / "sentences.csv", dtype={"year": int})
    inst = pd.read_csv(DATA / "institutions.csv")
    grupe = pd.read_csv(DATA / "group_split.csv")
    svi = pd.read_csv(RESULTS / "predikcije_svi_finbert_recenica.csv")
    p10 = pd.read_csv(RESULTS / "predikcije_korak10_test.csv")
    p11 = pd.read_csv(RESULTS / "predikcije_korak11_test.csv")
    p9 = pd.read_csv(RESULTS / "predikcije_osnovni_test.csv")
    j10 = json.loads((RESULTS / "korak10_test.json").read_text(encoding="utf-8"))
    j11 = json.loads((RESULTS / "korak11_test.json").read_text(encoding="utf-8"))
    j9 = json.loads((RESULTS / "baselines.json").read_text(encoding="utf-8"))
    print(f"Učitano: sentences.csv {len(s)}, predikcije_svi {len(svi)}, test: korak10 {len(p10)}, "
          f"korak11 {len(p11)}, osnovni {len(p9)}")

    s["vel_izvjesca"] = s.groupby(["institution_id", "year"])["sentence_id"].transform("size")
    test_ids = set(grupe.loc[grupe["split"] == "test", "parent_group"])
    inst["testna_grupa"] = inst["parent_group"].isin(test_ids).map({True: "da", False: "ne"})

    # ---------------------------------------------------------------- 0. Provjera
    print("\n" + "=" * 72 + "\n0. PROVJERA PREMA MJERENJU NA TESTU\n" + "=" * 72)
    test = s[s["split"] == "test"][["sentence_id", "institution_id", "sector", "year", "page", "vel_izvjesca",
                                    "prev_sentence", "sentence", "next_sentence", "label_vrsta"]].copy()
    if len(test) != 250:
        stani(f"u sentences.csv ima {len(test)} testnih rečenica, očekivano 250")
    test = (test.merge(p10.drop(columns=["institution_id", "year", "label_vrsta"]), on="sentence_id", how="left")
                .merge(p11[["sentence_id", "label_vrsta", "b_vecina"]].rename(columns={"label_vrsta": "_l11"}),
                       on="sentence_id", how="left")
                .merge(p9[["sentence_id", "label_vrsta", "pred_vecinska", "pred_pravila"]]
                       .rename(columns={"label_vrsta": "_l9"}), on="sentence_id", how="left")
                .merge(svi[["sentence_id", "pred_glasanje"]], on="sentence_id", how="left"))
    if test.isna()[["finbert_recenica_glasanje", "b_vecina", "pred_pravila", "pred_glasanje"]].any().any():
        stani("neka testna rečenica nema predviđanje u jednoj od datoteka")
    l10 = s.set_index("sentence_id").loc[p10["sentence_id"], "label_vrsta"].values
    if not ((test["label_vrsta"] == test["_l11"]).all() and (test["label_vrsta"] == test["_l9"]).all()
            and (l10 == p10["label_vrsta"].values).all()):
        stani("testne oznake u sentences.csv razlikuju se od oznaka u datotekama predviđanja")
    isti = int((test["pred_glasanje"] == test["finbert_recenica_glasanje"]).sum())
    print(f"  testne oznake iste u sentences.csv i u sve tri datoteke predviđanja: da")
    print(f"  glasanje finbert_recenica u predikcije_svi = glasanje u mjerenju: {isti} od 250")
    if isti != 250:
        stani("glasanje u predikcije_svi razlikuje se od mjerenja")

    t = test["label_vrsta"]
    provjere = []
    for m, d in j10["sazetak"].items():
        po_sj = [makro_f1(t, test[f"{m}_s{x}"]) for x in (42, 43, 44)]
        provjere.append((f"{m} prosjek sjemena", np.mean(po_sj), d["makro_f1_prosjek"]))
        provjere.append((f"{m} glasanje", makro_f1(t, test[f"{m}_glasanje"]), j10["glasanje"][m]["makro_f1"]))
    provjere.append(("LLM b glasanje", makro_f1(t, test["b_vecina"]),
                     j11["nacini"]["b"]["glasanje_vecinom"]["makro_f1"]))
    provjere.append(("pravila v1", makro_f1(t, test["pred_pravila"]), j9["skupovi"]["test"]["pravila"]["makro_f1"]))
    provjere.append(("većinska klasa", makro_f1(t, test["pred_vecinska"]),
                     j9["skupovi"]["test"]["vecinska_klasa"]["makro_f1"]))
    for ime, nase, zapisano in provjere:
        ok = abs(nase - zapisano) <= TOLERANCIJA
        print(f"  {ime:<36} izračunato {nase:.4f}, zapisano {zapisano:.4f}  {'u redu' if ok else 'RAZLIKA'}")
        if not ok:
            stani(f"{ime}: izračunato {nase:.4f}, zapisano {zapisano:.4f}")

    # ---------------------------------------------------------------- 1. i 2. Rezultati po skupinama, 4 klase
    print("\n" + "=" * 72 + "\n1. REZULTATI NA TESTU PO SKUPINAMA (5 klasa, glavni rezultat)\n" + "=" * 72)
    pristupi = [("većinska klasa", ["pred_vecinska"]), ("pravila v1", ["pred_pravila"]),
                ("distilroberta_recenica", [f"distilroberta_recenica_s{x}" for x in (42, 43, 44)]),
                ("finbert_recenica (konačni)", [f"finbert_recenica_s{x}" for x in (42, 43, 44)]),
                ("finbert_prozor", [f"finbert_prozor_s{x}" for x in (42, 43, 44)]),
                ("LLM Sonnet 5.5 (b, glasanje)", ["b_vecina"])]
    skupine = {"svi": test.index == test.index,
               "2021-2022": test["year"] <= 2022, "2023-2025": test["year"] >= 2023,
               f"izvješća < {PRAG_MALO_IZVJESCE}": test["vel_izvjesca"] < PRAG_MALO_IZVJESCE,
               f"izvješća >= {PRAG_MALO_IZVJESCE}": test["vel_izvjesca"] >= PRAG_MALO_IZVJESCE}
    retci = []
    for ime, stupci in pristupi:
        for sk, maska in skupine.items():
            tt = t[maska]
            f5 = [makro_f1(tt, test.loc[maska, c]) for c in stupci]
            f4 = [makro_f1(u4(tt), u4(test.loc[maska, c]), OZNAKE4) for c in stupci]
            acc = [accuracy_score(tt, test.loc[maska, c]) for c in stupci]
            retci.append({"pristup": ime, "skupina": sk, "n": int(maska.sum()),
                          "makro_f1_5": round(float(np.mean(f5)), 4),
                          "makro_f1_5_sd": round(float(np.std(f5, ddof=1)), 4) if len(f5) > 1 else "",
                          "tocnost": round(float(np.mean(acc)), 4),
                          "makro_f1_4": round(float(np.mean(f4)), 4),
                          "makro_f1_4_sd": round(float(np.std(f4, ddof=1)), 4) if len(f4) > 1 else ""})
    rez = pd.DataFrame(retci)
    rez.to_csv(RESULTS / "korak12_rezultati_skupine.csv", index=False)
    IZLAZ["rezultati_skupine"] = retci
    print("  makro F1 (transformeri: prosjek 3 sjemena); n = broj testnih rečenica u skupini")
    sirina = 30
    print(f"  {'pristup':<{sirina}}" + "".join(f"{sk:>15}" for sk in skupine))
    print(f"  {'n':<{sirina}}" + "".join(f"{int(m.sum()):>15}" for m in skupine.values()))
    for ime, _ in pristupi:
        r = rez[rez["pristup"] == ime].set_index("skupina")
        print(f"  {ime:<{sirina}}" + "".join(f"{r.loc[sk, 'makro_f1_5']:>15.3f}" for sk in skupine))
    print(f"  Napomena: izvješća < {PRAG_MALO_IZVJESCE} imaju samo "
          f"{int(skupine[f'izvješća < {PRAG_MALO_IZVJESCE}'].sum())} testnih rečenica; premalo za zaključak.")

    print("\n" + "=" * 72 + "\n2. DODATNA ANALIZA SA 4 KLASE (plan + opcenita_izjava), odlučena nakon testa\n" + "=" * 72)
    print(f"  {'pristup':<{sirina}}{'5 klasa':>10}{'4 klase':>10}{'razlika':>10}")
    for ime, stupci in pristupi:
        r = rez[(rez["pristup"] == ime) & (rez["skupina"] == "svi")].iloc[0]
        print(f"  {ime:<{sirina}}{r['makro_f1_5']:>10.3f}{r['makro_f1_4']:>10.3f}{r['makro_f1_4'] - r['makro_f1_5']:>+10.3f}")
    # F1 po klasi sa 4 klase za konačni model i LLM
    for ime, stupci in [("finbert_recenica (konačni)", [f"finbert_recenica_s{x}" for x in (42, 43, 44)]),
                        ("LLM Sonnet 5.5 (b, glasanje)", ["b_vecina"])]:
        pk = [f1_po_klasi(u4(t), u4(test[c]), OZNAKE4) for c in stupci]
        sred = {o: np.mean([d[o] for d in pk]) for o in OZNAKE4}
        print(f"  F1 po klasi, 4 klase, {ime}: "
              + ", ".join(f"{KRATICE[o]} {v:.3f}" for o, v in sred.items())
              + f" (n {', '.join(str(int((u4(t) == o).sum())) for o in OZNAKE4)})")
    print("  Indeks konkretnosti ne ovisi o spajanju: plan i opcenita_izjava oba su u nazivniku.")

    # ---------------------------------------------------------------- 3. Indeks
    print("\n" + "=" * 72 + "\n3. INDEKS KONKRETNOSTI PO INSTITUCIJI I GODINI (finbert_recenica, glasanje)\n" + "=" * 72)
    sv = svi.merge(s[["sentence_id", "sector", "label_vrsta", "upravljanje_konkretno"]], on="sentence_id", how="left")
    if len(sv) != len(s) or sv["sector"].isna().any():
        stani("predikcije_svi i sentences.csv nemaju iste rečenice")
    raspodjela = sv["pred_glasanje"].value_counts()
    print("  glasanje na svih kandidatima: " + ", ".join(f"{KRATICE[o]} {int(raspodjela.get(o, 0))}" for o in OZNAKE))
    redovi = []
    for (iid, god), g in sv.groupby(["institution_id", "year"]):
        c = g["pred_glasanje"].value_counts()
        k, pl, o, naz, ind = indeks(g, "pred_glasanje")
        riz = int(c.get("rizik_upravljanje", 0))
        u_opsegu = len(g) - int(c.get("izvan_opsega", 0))
        redovi.append({"institution_id": iid, "year": god, "n_kandidata": len(g),
                       "n_izvan_opsega": int(c.get("izvan_opsega", 0)), "n_rizik_upravljanje": riz,
                       "n_konkretna_primjena": k, "n_plan": pl, "n_opcenita_izjava": o,
                       "nazivnik": naz, "indeks": round(ind, 4) if not np.isnan(ind) else np.nan,
                       "n_u_opsegu": u_opsegu,
                       "udio_rizik": round(riz / u_opsegu, 4) if u_opsegu >= PRAG_NAZIVNIK else np.nan})
    ix = pd.DataFrame(redovi)
    # izvješća bez ijednog kandidata (npr. danske 2021 ar ima 0, ali sr ima 1) nema; dodaj prazne kombinacije
    sve_komb = pd.MultiIndex.from_product([inst["institution_id"], GODINE], names=["institution_id", "year"])
    ix = ix.set_index(["institution_id", "year"]).reindex(sve_komb).reset_index()
    for c in ["n_kandidata", "n_izvan_opsega", "n_rizik_upravljanje", "n_konkretna_primjena", "n_plan",
              "n_opcenita_izjava", "nazivnik", "n_u_opsegu"]:
        ix[c] = ix[c].fillna(0).astype(int)
    ix = inst[["institution_id", "name", "sector", "country", "testna_grupa"]].merge(ix, on="institution_id")
    ix.to_csv(RESULTS / "index.csv", index=False)
    s_ind = int(ix["indeks"].notna().sum())
    print(f"  results/index.csv: {len(ix)} kombinacija institucija x godina, indeks izračunat za {s_ind} "
          f"(nazivnik barem {PRAG_NAZIVNIK}), bez indeksa {len(ix) - s_ind}")
    print(f"  bez indeksa po godinama: " + ", ".join(
        f"{g} {int(ix[(ix['year'] == g)]['indeks'].isna().sum())}" for g in GODINE))

    tab = ix.pivot(index="name", columns="year", values="indeks")
    tab = tab.loc[inst.sort_values(["sector", "name"])["name"]]
    print("\n  Indeks (udio konkretnih među izjavama o vlastitom AI-ju, bez rizika); '.' = manje od "
          f"{PRAG_NAZIVNIK} rečenica u nazivniku; u zagradi nazivnik 2025.")
    print(f"  {'institucija':<32}" + "".join(f"{g:>7}" for g in GODINE))
    for ime, red in tab.iterrows():
        n25 = int(ix[(ix["name"] == ime) & (ix["year"] == 2025)]["nazivnik"].iloc[0])
        print(f"  {ime:<32}" + "".join(f"{v:>7.2f}" if not np.isnan(v) else f"{'.':>7}" for v in red.values)
              + f"   ({n25})")

    # Agregat po sektoru i godini (sve rečenice zajedno, ne prosjek institucija)
    agr = []
    for (sek, god), g in sv.groupby(["sector", "year"]):
        k, pl, o, naz, ind = indeks(g, "pred_glasanje")
        c = g["pred_glasanje"].value_counts()
        u_ops = len(g) - int(c.get("izvan_opsega", 0))
        ruc = g[(g["label_vrsta"] == "rizik_upravljanje") & g["upravljanje_konkretno"].isin(["da", "ne"])]
        agr.append({"sector": sek, "year": god, "n_kandidata": len(g), "nazivnik": naz,
                    "indeks": round(ind, 4), "n_u_opsegu": u_ops,
                    "udio_rizik": round(int(c.get("rizik_upravljanje", 0)) / u_ops, 4),
                    "rucno_rizik_n": len(ruc), "rucno_upravljanje_da": int((ruc["upravljanje_konkretno"] == "da").sum()),
                    "rucno_udio_upravljanje_da": round(float((ruc["upravljanje_konkretno"] == "da").mean()), 4)
                    if len(ruc) else np.nan,
                    "medijan_indeksa_institucija": round(float(ix[(ix["sector"] == sek) & (ix["year"] == god)]
                                                               ["indeks"].median()), 4),
                    "institucija_s_indeksom": int(ix[(ix["sector"] == sek) & (ix["year"] == god)]["indeks"].notna().sum())})
    agr = pd.DataFrame(agr)
    agr.to_csv(RESULTS / "index_sektor_godina.csv", index=False)
    IZLAZ["sektor_godina"] = agr.to_dict(orient="records")
    print("\n  Po sektoru i godini (sve rečenice sektora zajedno; medijan = srednja institucija):")
    print(f"  {'sektor':<12}{'godina':>7}{'kandid.':>9}{'nazivnik':>9}{'indeks':>8}{'medijan':>9}"
          f"{'ud. rizik':>10}{'ručno: upr. da / rizik':>25}")
    for _, r in agr.iterrows():
        print(f"  {r['sector']:<12}{r['year']:>7}{r['n_kandidata']:>9}{r['nazivnik']:>9}{r['indeks']:>8.3f}"
              f"{r['medijan_indeksa_institucija']:>9.3f}{r['udio_rizik']:>10.3f}"
              f"{r['rucno_upravljanje_da']:>14} / {r['rucno_rizik_n']:<3}"
              + (f" ({postotak(r['rucno_udio_upravljanje_da'])})" if r['rucno_rizik_n'] else ""))
    ruc_svi = sv[(sv["label_vrsta"] == "rizik_upravljanje")]
    print(f"  Ručno ukupno: upravljanje_konkretno = da u {int((ruc_svi['upravljanje_konkretno'] == 'da').sum())} od "
          f"{len(ruc_svi)} rečenica rizik_upravljanje ({postotak((ruc_svi['upravljanje_konkretno'] == 'da').mean())}).")
    for sek in ["banka", "osiguratelj"]:
        rr = ruc_svi[ruc_svi["sector"] == sek]
        print(f"    {sek}: {int((rr['upravljanje_konkretno'] == 'da').sum())} od {len(rr)} "
              f"({postotak((rr['upravljanje_konkretno'] == 'da').mean())})")

    # ---------------------------------------------------------------- 4. Ručno naspram modela na testnim grupama
    print("\n" + "=" * 72 + "\n4. RUČNI INDEKS I INDEKS MODELA ZA TESTNE GRUPE (sve godine zajedno)\n" + "=" * 72)
    ti = []
    test_inst = inst[inst["testna_grupa"] == "da"].sort_values(["sector", "name"])
    for _, ins in test_inst.iterrows():
        tg = test[test["institution_id"] == ins["institution_id"]]
        sg = sv[sv["institution_id"] == ins["institution_id"]]
        a = indeks(tg, "label_vrsta")
        b = indeks(tg, "pred_glasanje")
        c = indeks(sg, "pred_glasanje")
        ti.append({"institution_id": ins["institution_id"], "name": ins["name"], "sector": ins["sector"],
                   "n_test": len(tg),
                   "rucno_nazivnik": a[3], "rucno_indeks": round(a[4], 4),
                   "model_isti_nazivnik": b[3], "model_isti_indeks": round(b[4], 4),
                   "model_svi_kandidati": len(sg), "model_svi_nazivnik": c[3], "model_svi_indeks": round(c[4], 4)})
    for ime, maska_t, maska_s in [("svih 6 grupa", test.index == test.index,
                                   sv["institution_id"].isin(test_inst["institution_id"]))]:
        a, b, c = indeks(test, "label_vrsta"), indeks(test, "pred_glasanje"), indeks(sv[maska_s], "pred_glasanje")
        ti.append({"institution_id": "", "name": ime, "sector": "", "n_test": len(test),
                   "rucno_nazivnik": a[3], "rucno_indeks": round(a[4], 4),
                   "model_isti_nazivnik": b[3], "model_isti_indeks": round(b[4], 4),
                   "model_svi_kandidati": int(maska_s.sum()), "model_svi_nazivnik": c[3],
                   "model_svi_indeks": round(c[4], 4)})
    ti = pd.DataFrame(ti)
    ti.to_csv(RESULTS / "korak12_test_indeks.csv", index=False)
    IZLAZ["test_indeks"] = ti.to_dict(orient="records")
    print(f"  {'institucija':<16}{'ručno (n)':>16}{'model, iste (n)':>18}{'model, svi kand. (n)':>24}")
    for _, r in ti.iterrows():
        print(f"  {r['name']:<16}{r['rucno_indeks']:>9.3f} ({r['rucno_nazivnik']:>3})"
              f"{r['model_isti_indeks']:>11.3f} ({r['model_isti_nazivnik']:>3})"
              f"{r['model_svi_indeks']:>15.3f} ({r['model_svi_nazivnik']:>4})")
    # isto i s LLM-om na testnim rečenicama
    a, b = indeks(test, "label_vrsta"), indeks(test, "b_vecina")
    print(f"  Za usporedbu, LLM na istim testnim rečenicama: indeks {b[4]:.3f} (nazivnik {b[3]}), ručno {a[4]:.3f} ({a[3]}).")
    # koliko rečenica ulazi u nazivnik ručno i po modelu
    ul_r = test["label_vrsta"].isin(["konkretna_primjena", "plan", "opcenita_izjava"])
    ul_m = test["pred_glasanje"].isin(["konkretna_primjena", "plan", "opcenita_izjava"])
    print(f"  Nazivnik: ručno {int(ul_r.sum())}, model {int(ul_m.sum())}, u oba {int((ul_r & ul_m).sum())}.")

    # ---------------------------------------------------------------- 5. Naivno brojanje
    print("\n" + "=" * 72 + "\n5. NAIVNO BROJANJE: POREDAK PO BROJU KANDIDATA I PO INDEKSU\n" + "=" * 72)
    nv = []
    for god in GODINE:
        g = ix[(ix["year"] == god) & ix["indeks"].notna()]
        rho = g["n_kandidata"].corr(g["indeks"], method="spearman")
        rho_r = g["n_kandidata"].corr(g["udio_rizik"], method="spearman")
        nv.append({"year": god, "n_institucija": len(g), "spearman_kandidati_indeks": round(float(rho), 3),
                   "spearman_kandidati_udio_rizik": round(float(rho_r), 3)})
    sve_g = ix[ix["indeks"].notna()]
    nv.append({"year": "sve godine (institucija x godina)", "n_institucija": len(sve_g),
               "spearman_kandidati_indeks": round(float(sve_g["n_kandidata"].corr(sve_g["indeks"], method="spearman")), 3),
               "spearman_kandidati_udio_rizik": round(float(sve_g["n_kandidata"].corr(sve_g["udio_rizik"],
                                                                                      method="spearman")), 3)})
    nv = pd.DataFrame(nv)
    nv.to_csv(RESULTS / "korak12_naivno.csv", index=False)
    IZLAZ["naivno"] = nv.to_dict(orient="records")
    print("  Spearmanova korelacija poretka (1 = isti poredak, 0 = nepovezano, -1 = obrnut):")
    for _, r in nv.iterrows():
        print(f"    {str(r['year']):<36} n = {r['n_institucija']:>3}: broj kandidata i indeks "
              f"{r['spearman_kandidati_indeks']:+.3f}; broj kandidata i udio rizika {r['spearman_kandidati_udio_rizik']:+.3f}")
    g25 = ix[(ix["year"] == 2025) & ix["indeks"].notna()].copy()
    g25["mjesto_kandidati"] = g25["n_kandidata"].rank(ascending=False, method="min").astype(int)
    g25["mjesto_indeks"] = g25["indeks"].rank(ascending=False, method="min").astype(int)
    g25 = g25.sort_values("mjesto_kandidati")
    g25[["name", "sector", "n_kandidata", "mjesto_kandidati", "indeks", "mjesto_indeks", "nazivnik"]].to_csv(
        RESULTS / "korak12_poredak_2025.csv", index=False)
    print(f"\n  Poredak 2025. ({len(g25)} institucija s indeksom):")
    print(f"  {'institucija':<32}{'kandidata':>10}{'mjesto':>8}{'indeks':>8}{'mjesto':>8}")
    for _, r in g25.iterrows():
        print(f"  {r['name']:<32}{r['n_kandidata']:>10}{r['mjesto_kandidati']:>8}{r['indeks']:>8.3f}{r['mjesto_indeks']:>8}")

    # ---------------------------------------------------------------- 6. Slike
    FIG.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans", "axes.titlesize": 12,
                         "axes.titleweight": "bold", "axes.titlecolor": TEKST, "axes.titlelocation": "left"})
    slike = []

    # 6.1 Indeks po godini i sektoru
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for sek in ["banka", "osiguratelj"]:
        a = agr[agr["sector"] == sek]
        ax.plot(a["year"], a["indeks"], color=BOJA_SEKTOR[sek], lw=2, marker="o", ms=7,
                markeredgecolor="white", markeredgewidth=2, zorder=3, label="Banke" if sek == "banka" else "Osiguratelji")
        zadnji = a.iloc[-1]
        ax.annotate(("Banke" if sek == "banka" else "Osiguratelji") + f" {hr(zadnji['indeks'])}",
                    (zadnji["year"], zadnji["indeks"]), xytext=(8, 0), textcoords="offset points",
                    va="center", color=TEKST, fontsize=9)
        for _, r in a.iterrows():
            ax.annotate(f"n={r['nazivnik']}", (r["year"], r["indeks"]), xytext=(0, -15 if sek == "banka" else 10),
                        textcoords="offset points", ha="center", color=TEKST2, fontsize=7.5)
    ax.set_xticks(GODINE)
    ax.set_xlim(2020.6, 2025.9)
    ax.set_ylim(0, max(agr["indeks"]) * 1.35)
    ax.yaxis.grid(True, color=MREZA, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_ylabel("indeks konkretnosti")
    hr_os(ax)
    ax.set_title("Indeks konkretnosti po sektoru i godini")
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    osi(ax)
    zavrsi(fig, "indeks_sektor_godina.png",
           "Indeks = konkretna primjena / (konkretna primjena + plan + općenita izjava), sve rečenice sektora "
           "zajedno.\nn = rečenice u nazivniku. Oznake modela finbert_recenica (glasanje 3 sjemena) na svim kandidatima.")
    slike.append("indeks_sektor_godina.png")

    # 6.2 Toplinska karta institucija x godina
    fig, ax = plt.subplots(figsize=(7.5, 10))
    redoslijed = inst.sort_values(["sector", "name"])
    mat = ix.pivot(index="institution_id", columns="year", values="indeks").loc[redoslijed["institution_id"]]
    nazn = ix.pivot(index="institution_id", columns="year", values="nazivnik").loc[redoslijed["institution_id"]]
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("plava", ["#cce3fd", "#6aabf1", "#2370cd", "#0e3d7e"])
    cmap.set_bad("#d9d9d9")
    im = ax.imshow(np.ma.masked_invalid(mat.values.astype(float)), cmap=cmap, vmin=0, vmax=0.6, aspect="auto")
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat.values[i, j]
            if np.isnan(v):
                ax.text(j, i, f"n={int(nazn.values[i, j])}", ha="center", va="center", fontsize=7, color=TEKST2)
            else:
                boja = "white" if v > 0.33 else TEKST
                ax.text(j, i - 0.12, hr(v), ha="center", va="center", fontsize=8, color=boja)
                ax.text(j, i + 0.25, f"n={int(nazn.values[i, j])}", ha="center", va="center", fontsize=6,
                        color=boja, alpha=0.85)
    ax.set_xticks(range(len(GODINE)), GODINE)
    imena = [f"{r['name']}{' (test)' if r['testna_grupa'] == 'da' else ''}" for _, r in redoslijed.iterrows()]
    ax.set_yticks(range(len(imena)), imena, fontsize=8.5)
    granica = int((redoslijed["sector"] == "banka").sum()) - 0.5
    ax.tick_params(length=0, colors=TEKST)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(GODINE)), minor=True)
    ax.set_yticks(np.arange(-0.5, mat.shape[0]), minor=True)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="minor", length=0)
    ax.axhline(granica, color=TEKST, lw=2.5, zorder=5)
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.12)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8, colors=TEKST2)
    hr_os(cb.ax)
    ax.set_title("Indeks konkretnosti, institucija x godina")
    zavrsi(fig, "indeks_institucija_godina.png",
           f"Iznad crne crte banke, ispod osiguratelji. n = rečenice u nazivniku; siva ćelija: manje od {PRAG_NAZIVNIK}, "
           "indeks se ne računa.\nŠto je n manji, indeks je nesigurniji: pri n = 10 jedna rečenica mijenja indeks za 0,10. "
           "(test) = grupa koju model nije vidio.")
    slike.append("indeks_institucija_godina.png")

    # 6.3 Naivno brojanje naspram indeksa, 2025.
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for sek in ["banka", "osiguratelj"]:
        a = g25[g25["sector"] == sek]
        ax.scatter(a["n_kandidata"], a["indeks"], s=55, color=BOJA_SEKTOR[sek], edgecolor="white", linewidth=2,
                   zorder=3, label="Banke" if sek == "banka" else "Osiguratelji")
    pomak = {"Allianz": (-6, 6, "right"), "Vienna Insurance Group": (6, 6, "left"),
             "Intesa Sanpaolo": (-6, -11, "right"), "UniCredit": (6, 4, "left"), "Ageas": (6, -10, "left"),
             "Danske Bank": (-7, -3, "right"), "Erste Group": (-6, 4, "right"), "Talanx": (6, -9, "left"),
             "Nordea": (-6, 4, "right"), "Raiffeisen Bank International": (6, -9, "left")}
    for _, r in g25.iterrows():
        dx, dy, ha = pomak.get(r["name"], (5, 3, "left"))
        ax.annotate(r["name"].replace(" Insurance Group", "").replace(" Group", "").replace("Zavarovalnica ", "")
                    .replace("Raiffeisen Bank International", "RBI"),
                    (r["n_kandidata"], r["indeks"]), xytext=(dx, dy), textcoords="offset points", fontsize=7,
                    color=TEKST2, ha=ha)
    rho25 = float(nv[nv["year"] == 2025]["spearman_kandidati_indeks"].iloc[0])
    ax.set_xlabel("broj rečenica kandidata (naivno brojanje spominjanja AI-ja)")
    ax.set_ylabel("indeks konkretnosti")
    hr_os(ax)
    ax.set_title(f"2025.: broj spominjanja i konkretnost (Spearman {hr(rho25, 2, True)}, n = {len(g25)})")
    ax.yaxis.grid(True, color=MREZA, lw=0.8)
    ax.xaxis.grid(True, color=MREZA, lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper right", fontsize=9)
    osi(ax)
    zavrsi(fig, "naivno_vs_indeks_2025.png",
           "Svaka točka je jedna institucija u 2025. (samo one s barem 5 rečenica u nazivniku indeksa).")
    slike.append("naivno_vs_indeks_2025.png")

    # 6.4 Sastav izjava po godini (udjeli klasa, sve institucije)
    fig, axs = plt.subplots(1, 2, figsize=(9.5, 4.4), sharey=True)
    for ax, sek in zip(axs, ["banka", "osiguratelj"]):
        dno = np.zeros(len(GODINE))
        g = sv[sv["sector"] == sek]
        uk = g.groupby("year").size().reindex(GODINE).values
        for o in OZNAKE:
            v = g[g["pred_glasanje"] == o].groupby("year").size().reindex(GODINE, fill_value=0).values / uk
            ax.bar(GODINE, v, bottom=dno, color=BOJA_KLASA[o], width=0.7, edgecolor="white", linewidth=2,
                   label=NAZIV_KLASE[o])
            dno += v
        for x, n in zip(GODINE, uk):
            ax.text(x, 1.02, f"n={n}", ha="center", fontsize=7.5, color=TEKST2)
        ax.set_title("Banke" if sek == "banka" else "Osiguratelji")
        ax.set_xticks(GODINE)
        ax.set_ylim(0, 1.08)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: postotak(v)))
        osi(ax)
    axs[0].set_ylabel("udio rečenica kandidata")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h[::-1], l[::-1], frameon=False, loc="center right", fontsize=8.5)
    zavrsi(fig, "sastav_izjava_godina.png", "n = broj rečenica kandidata u godini. Oznake modela finbert_recenica "
           "(glasanje 3 sjemena).", desno=0.80, suptitle="Sastav AI izjava po godini (oznake modela)")
    slike.append("sastav_izjava_godina.png")

    # 6.5 Ručno naspram modela za testne grupe
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    tt = ti.copy()
    xs = np.arange(len(tt))
    sir = 0.26
    serije = [("rucno_indeks", "rucno_nazivnik", "ručne oznake (testne rečenice)", "#9c9c9c"),
              ("model_isti_indeks", "model_isti_nazivnik", "model, iste rečenice", "#257de0"),
              ("model_svi_indeks", "model_svi_nazivnik", "model, svi kandidati", "#0e3d7e")]
    for k, (st, nst, lab, boja) in enumerate(serije):
        ax.bar(xs + (k - 1) * sir, tt[st], width=sir - 0.03, color=boja, label=lab, zorder=3)
        for x, v, n in zip(xs + (k - 1) * sir, tt[st], tt[nst]):
            ax.text(x, (0 if np.isnan(v) else v) + 0.008, f"{n}", ha="center", fontsize=6.5, color=TEKST2)
            if v == 0:
                ax.text(x, 0.03, "0", ha="center", fontsize=7, color=TEKST)
    ax.set_xticks(xs, tt["name"].str.replace("ASR Nederland", "ASR"), fontsize=8.5)
    ax.yaxis.grid(True, color=MREZA, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_ylabel("indeks konkretnosti")
    hr_os(ax)
    ax.set_title("Testne grupe: indeks iz ručnih oznaka i iz modela")
    ax.set_ylim(0, 0.5)
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    osi(ax)
    zavrsi(fig, "test_rucno_vs_model.png", "Sve godine zajedno. Broj iznad stupca = rečenice u nazivniku.")
    slike.append("test_rucno_vs_model.png")

    # 6.6 Makro F1 po pristupu, 5 i 4 klase
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    r = rez[rez["skupina"] == "svi"].reset_index(drop=True)
    kratko = {"većinska klasa": "većinska\nklasa", "pravila v1": "pravila v1",
              "distilroberta_recenica": "DistilRoBERTa", "finbert_recenica (konačni)": "FinBERT\n(konačni)",
              "finbert_prozor": "FinBERT\nprozor", "LLM Sonnet 5.5 (b, glasanje)": "Sonnet 5.5\n(LLM)"}
    xs = np.arange(len(r))
    ax.bar(xs - 0.18, r["makro_f1_5"], width=0.33, color="#257de0", label="5 klasa (glavni rezultat)", zorder=3)
    ax.bar(xs + 0.18, r["makro_f1_4"], width=0.33, color="#f47230", label="4 klase (plan + općenita, nakon testa)",
           zorder=3)
    for x, a, b in zip(xs, r["makro_f1_5"], r["makro_f1_4"]):
        ax.text(x - 0.18, a + 0.01, hr(a), ha="center", fontsize=7.5, color=TEKST)
        ax.text(x + 0.18, b + 0.01, hr(b), ha="center", fontsize=7.5, color=TEKST)
    ax.set_xticks(xs, [kratko[p] for p in r["pristup"]], fontsize=8.5)
    ax.set_ylim(0, 1)
    ax.yaxis.grid(True, color=MREZA, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_ylabel("makro F1 na testu (n = 250)")
    hr_os(ax)
    ax.set_title("Makro F1 na testu po pristupu")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    osi(ax)
    zavrsi(fig, "makro_f1_pristupi.png",
           "Transformeri: prosjek 3 sjemena. Test: 6 grupa koje model nije vidio, potpuno ručne oznake.")
    slike.append("makro_f1_pristupi.png")
    print("\n" + "=" * 72 + "\n6. SLIKE\n" + "=" * 72)
    for sl in sorted(slike, key=lambda x: BROJ_PRIKAZA[x]):
        print(f"  Grafički prikaz {BROJ_PRIKAZA[sl]}.: results/figures/{sl}")

    # ---------------------------------------------------------------- 7. Pogreške
    print("\n" + "=" * 72 + "\n7. IZBOR 20 POGREŠAKA (finbert_recenica, glasanje, test)\n" + "=" * 72)
    pog = test[test["label_vrsta"] != test["pred_glasanje"]].copy()
    pog["par"] = pog["label_vrsta"].map(KRATICE) + " -> " + pog["pred_glasanje"].map(KRATICE)
    parovi = pog["par"].value_counts().sort_index()
    parovi = parovi.sort_values(ascending=False, kind="stable")
    print(f"  pogrešaka ukupno: {len(pog)} od 250")
    kvota = parovi / parovi.sum() * BROJ_POGRESAKA
    cijeli = np.floor(kvota).astype(int)
    ostatak = (kvota - cijeli).sort_values(ascending=False, kind="stable")
    for par in ostatak.index[: BROJ_POGRESAKA - int(cijeli.sum())]:
        cijeli[par] += 1
    rng = np.random.default_rng(SJEME)
    izbor = []
    for par in parovi.index:
        kand = pog[pog["par"] == par].sort_values("sentence_id")
        n = int(cijeli[par])
        if n:
            idx = rng.choice(len(kand), size=n, replace=False)
            izbor.append(kand.iloc[sorted(idx)])
        print(f"    {par:<16} {int(parovi[par]):>3} pogrešaka, u izboru {n}")
    izbor = pd.concat(izbor)
    izbor["glasovi_finbert"] = (izbor["finbert_recenica_s42"].map(KRATICE) + "/" +
                                izbor["finbert_recenica_s43"].map(KRATICE) + "/" +
                                izbor["finbert_recenica_s44"].map(KRATICE))
    stupci = ["sentence_id", "institution_id", "year", "page", "par", "label_vrsta", "pred_glasanje",
              "glasovi_finbert", "distilroberta_recenica_glasanje", "b_vecina", "prev_sentence", "sentence",
              "next_sentence"]
    izbor[stupci].rename(columns={"label_vrsta": "tocno", "pred_glasanje": "finbert",
                                  "distilroberta_recenica_glasanje": "distilroberta", "b_vecina": "llm"}).to_csv(
        RESULTS / "korak12_pogreske_20.csv", index=False)
    llm_tocno = int((izbor["b_vecina"] == izbor["label_vrsta"]).sum())
    print(f"  results/korak12_pogreske_20.csv: {len(izbor)} rečenica; LLM je točan u {llm_tocno} od njih, "
          f"distilroberta u {int((izbor['distilroberta_recenica_glasanje'] == izbor['label_vrsta']).sum())}")
    IZLAZ["pogreske"] = {"ukupno": len(pog), "po_paru": {k: int(v) for k, v in parovi.items()},
                         "izbor_po_paru": {k: int(v) for k, v in cijeli.items()},
                         "izbor": izbor["sentence_id"].tolist()}

    with open(RESULTS / "korak12.json", "w", encoding="utf-8") as f:
        json.dump(IZLAZ, f, ensure_ascii=False, indent=2, default=lambda x: None if pd.isna(x) else str(x))
    print("\nSpremljeno: results/index.csv, results/index_sektor_godina.csv, results/korak12_rezultati_skupine.csv,\n"
          "  results/korak12_test_indeks.csv, results/korak12_naivno.csv, results/korak12_poredak_2025.csv,\n"
          "  results/korak12_pogreske_20.csv, results/korak12.json i 6 slika u results/figures/")


if __name__ == "__main__":
    main()
