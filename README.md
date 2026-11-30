# Koliko su konkretne izjave o umjetnoj inteligenciji u godišnjim izvješćima europskih banaka i osiguratelja

Završni projekt iz obrade prirodnog jezika (NLP), program "Stručnjak za AI", AI centar Lipik.
Autorica: Viktoria Čavka. Obrana: 5. 12. 2026.

## Sažetak

Klasifikator razvrstava rečenice o umjetnoj inteligenciji (AI) iz godišnjih izvješća i izvješća o održivosti 30 europskih banaka i osiguratelja (2021. do 2025.) u pet vrsta, od izjava izvan opsega do konkretne primjene. Ručno je označeno 1.000 rečenica; testni skup od 250 rečenica čini 6 vlasničkih grupa koje nijedan model nije vidio, a označila ga je isključivo autorica, ručno. Uspoređena su tri pristupa: pravila s ključnim riječima (makro F1 na testu 0,333), dotrenirani transformer (FinBERT 0,577, DistilRoBERTa 0,583) i veliki jezični model bez treniranja (Claude Sonnet 5.5, 0,825). Iz predviđanja FinBERT-a na svih 4.265 rečenica kandidata izračunat je indeks konkretnosti po instituciji i godini. Broj AI rečenica od 2021. do 2025. raste oko četiri puta, a indeks konkretnosti pada u oba sektora. Broj spominjanja AI-ja ne prati konkretnost (Spearman za sve godine -0,21).

## Problem

Dosadašnja istraživanja uglavnom broje koliko puta institucija spominje umjetnu inteligenciju (AI). Banka koja 40 puta napiše "pratimo razvoj AI-ja" tada izgleda naprednije od banke koja jednom napiše "chatbot rješava trećinu upita". Ovaj projekt razvrstava rečenice o AI-ju iz godišnjih izvješća po tome koliko su konkretne.

Projekt mjeri samo konkretnost izjava. Ne mjeri stvarna ulaganja u AI ni stvarnu primjenu i ne tvrdi da neka institucija pretjeruje ("AI washing").

Rezultati projekta: (1) ručno označeni skup rečenica i kodni list, (2) istrenirani model, (3) tablica institucija x godina s indeksom konkretnosti, (4) demo aplikacija.

## Podaci

### Izvor

- **Institucije** (`data/institutions.csv`): 30 samostalnih vlasničkih grupa iz EU-a, 15 banaka i 15 osiguratelja. Samo EU zbog zajedničkog pravila o izvještavanju o održivosti (CSRD). Popis i razlozi izbora su u dnevniku odluka.
- **Dokumenti** (`data/reports.csv`): javna godišnja izvješća na engleskom za 2021. do 2025., ukupno 150 izvješća (institucija i godina) i 197 dokumenata (150 godišnjih izvješća i 47 zasebnih izvješća o održivosti). Od 2024. izvještaj o održivosti (CSRD) nalazi se unutar godišnjeg izvješća, pa se za 2021. do 2023. uzima i zasebno nefinancijsko izvješće iste institucije, ako postoji. Tako rast broja rečenica ne dolazi od promjene oblika dokumenta.
- **PDF-ovi nisu u repozitoriju.** Poveznica na svaki dokument je u stupcu `url` u `data/reports.csv`, a poveznice na arhive izvješća u `data/README.md`. Četiri dokumenta nisu sa stranice institucije (dnevnik odluka, 23. 11.).

### Priprema

1. **Izdvajanje rečenica** (`src/extract.py`, PyMuPDF): tekst po stranicama i blokovima, spajanje prelomljenih odlomaka, vlastito dijeljenje na rečenice (verzija v3), odbacivanje odlomaka kraćih od 6 riječi. Uz svaku rečenicu spremaju se stranica, prethodna i sljedeća rečenica iz istog dokumenta. Potpuno isti duplikati brišu se unutar institucije i godine.
2. **Rečenice kandidati**: rečenica je kandidat ako sadrži barem jedan izraz s popisa (ključne riječi v2), npr. "artificial intelligence", "AI", "GenAI", "machine learning", "generative", "LLM", "chatbot", "virtual assistant", "ChatGPT", "Copilot". "AI" u retku pisanom samo velikim slovima ne računa se bez drugog izraza (talijanski pravni izrazi "AI SENSI"); odbačeni pogoci su u `data/rejected_hits.csv`.
3. **Dva MAPFRE-ova dokumenta** (2022 sr i 2023 ar) imala su pokvareno kodiranje znakova, pa je tekst očitan OCR-om (`ocrmypdf --force-ocr -l eng`).
4. **Rezultat**: 4.265 kandidata u 150 izvješća (prosjek 28,4). Po godinama 395 (2021.), 438 (2022.), 785 (2023.), 999 (2024.) i 1.648 (2025.).

Proba na 15 izvješća prije svega ostalog potvrdila je brojke iz studije izvedivosti (UniCredit 2025: 81, naše 81; Erste Group 2025: 60, naše 57) i pokazala da popis riječi propušta oko 2 od 100 rečenica s konkretnom primjenom (dnevnik odluka, 18. 11.).

### Oznake (ručno označeni podaci)

Kodni list je u `docs/codebook.md` (verzija 2.2, s primjerima, graničnim slučajevima i tablicom prijelaza na sheme Bothre i Barbierija i sur.). Model uči samo oznaku **vrsta**. Pravila se primjenjuju redom, prvo koje vrijedi određuje oznaku:

| Oznaka | Kada | Primjer (ilustrativan) |
|---|---|---|
| `izvan_opsega` | ne govori o AI-ju u samoj instituciji (trendovi, propisi, AI kod klijenata, tablice) | "AI is transforming the financial industry." |
| `rizik_upravljanje` | rizik koji AI donosi instituciji ili pravila, tijela i politike za nadzor AI-ja, bez opisa primjene | "We adopted an AI governance policy aligned with the AI Act." |
| `konkretna_primjena` | AI se već koristi i navodi se što sustav radi, mjerljiv podatak ili naziv sustava | "Our virtual assistant handled 1.2 million customer conversations." |
| `plan` | imenovana primjena u budućnosti, pilotu, testiranju ili razvoju | "In 2026 we will pilot a GenAI assistant for call-centre agents." |
| `opcenita_izjava` | sve ostalo o vlastitom AI-ju | "We continue to invest in AI to improve customer experience." |

Oznake **područje** (poslovna funkcija) i **upravljanje_konkretno** (da ili ne, samo za `rizik_upravljanje`) upisane su ručno i prikazuju se samo opisno; model ih ne uči.

**Tko je označio što:**

- **Testni skup (250 rečenica) označila je isključivo autorica, ručno**, bez prijedloga asistenta ili LLM-a, prije nego što ga je vidio ijedan model.
- **Trening i validacija (750 rečenica)**: prijedloge oznaka za 630 rečenica dao je AI asistent (Claude Opus 5.5, Anthropic) po kodnom listu, a autorica ih je sve pregledala i promijenila 27 oznaka vrsta (4,3 %). Ostalih 120 rečenica autorica je označila u probi označavanja i usklađivala s kodnim listom uz prijedloge asistenta. Prijedlozi su spremljeni (`data/oznacavanje/korak7_prijedlozi_asistenta.csv`).
- **Dosljednost**: autorica je 150 testnih rečenica ponovno označila 4 dana nakon prvog označavanja, bez uvida u prve oznake. Cohenov kappa 0,823 (95 % bootstrap interval 0,745 do 0,897), iste oznake u 131 od 150. To je dosljednost jedne označivačice, ne slaganje dvaju označivača.

### Podjela skupova

Podjela ide po vlasničkim grupama, jer se iste rečenice ponavljaju iz godine u godinu. Model se tako mjeri na institucijama koje nije vidio.

| Skup | Grupe | Rečenica | izvan | rizik | konkr | plan | opcen |
|---|---|---|---|---|---|---|---|
| trening | 20 grupa | 634 | 120 | 110 | 120 | 28 | 256 |
| validacija | ING Group, UniCredit, Talanx, Zavarovalnica Triglav | 116 | 22 | 21 | 22 | 5 | 46 |
| test | Nordea, BNP Paribas, BBVA, ASR Nederland, AXA, Allianz | 250 | 56 | 65 | 14 | 10 | 105 |

Testne grupe izvučene su nasumično (sjeme 42) prije ikakvog označavanja. Testni uzorak je slučajan i razmjeran po godinama (961 kandidat testnih grupa). Za trening su rane godine (2021. i 2022.) imale dvostruku težinu, s najviše 30 označenih rečenica po izvješću.

### Datoteke

| Datoteka | Sadržaj |
|---|---|
| `data/institutions.csv` | 30 institucija: sektor, država, vlasnička grupa, uvrštenje |
| `data/reports.csv` | 197 dokumenata: poveznica, broj stranica, broj rečenica i kandidata, `has_sustainability` |
| `data/sentences.csv` | 4.265 kandidata s kontekstom i stranicom; 1.000 s oznakama (`split` = train, val ili test), `label_vrsta_pass2` za ponovno označavanje |
| `data/rejected_hits.csv` | odbačeni pogoci ključnih riječi |
| `data/group_split.csv` | testne grupe |
| `data/oznacavanje/` | tablice za označavanje i prijedlozi asistenta (koraci 5 do 8) |
| `data/korak10_*.csv` | izvozi za Google Colab (trening i validacija, test, svi kandidati) |
| `docs/codebook.md` | kodni list v2.2 |

Rečenice u `data/sentences.csv` doslovni su izvaci iz javno objavljenih izvješća; prava na tekst pripadaju institucijama, a ovdje se koriste za istraživanje. Oznake su vlastite.

## Pristup i modeli

Glavna metrika je **makro F1**: F1 se izračuna za svaku od pet klasa i uzme prosjek. Rijetke klase (`plan`, `konkretna_primjena`) tako vrijede jednako kao česte. Sve postavke i izbori modela određeni su na treningu i validaciji; test je izmjeren jednom, 29. 11. 2026.

**Pristup A, osnovni** (`src/korak9_osnovni.py`)
- Većinska klasa: uvijek `opcenita_izjava`.
- Pravila v1, zapisana iz kodnog lista prije pokretanja i nikad prilagođena: tablica (puno brojki) ili rečenica bez "we/our" i naziva institucije -> `izvan_opsega`; riječi o riziku ili upravljanju -> `rizik_upravljanje`; "will", "plan", "pilot", buduća godina -> `plan`; brojka, chatbot, ChatGPT/Copilot, naziv u navodnicima -> `konkretna_primjena`; ostalo -> `opcenita_izjava`.

**Pristup B, dotrenirani transformer** (`notebooks/04_dotreniranje_colab.ipynb`, Google Colab T4)
- Modeli `distilbert/distilroberta-base` (opći) i `ProsusAI/finbert` (financijski).
- Stopa učenja 2e-5, 6 epoha, serija 16, najviše 128 tokena, težine klasa zbog neravnoteže, AdamW, najbolja epoha po makro F1 na validaciji, sjemena 42, 43 i 44.
- Za bolji model uspoređen je ulaz "samo rečenica" s prozorom od tri rečenice (prethodna, `[TARGET]` rečenica `[/TARGET]`, sljedeća; 256 tokena).
- Pravilo izbora zapisano unaprijed: bolji model i ulaz po prosječnom makro F1 na validaciji. Odabran je **FinBERT, ulaz samo rečenica** (validacija 0,698 prema 0,695 za DistilRoBERTu; razlika je manja od rasipanja među sjemenima, pa se na testu prikazuju oba). Prozor nije pomogao (0,651).
- Konačna oznaka za indeks i demo: glasanje tri sjemena (2 od 3, inače sjeme 42).

**Pristup C, LLM bez treniranja** (`src/korak11_llm.py`)
- Claude Sonnet 5.5 (`claude-sonnet-5-5`, Anthropic), preko plaćenog API-ja, 29. 11. 2026.
- Prompt je kodni list v2.2 (odjeljci 0, 1, 2 i 5), spremljen u `results/korak11_prompt.txt` (sha256 532ee3dd7037...). Model vidi naziv institucije, godinu, prethodnu, ciljnu i sljedeću rečenicu. Izlaz je ograničen JSON shemom na pet oznaka.
- Temperatura 0 nije moguća (API vraća pogrešku 400), pa su dva načina (a bez razmišljanja unaprijed, b s prilagodljivim razmišljanjem) pokrenuta po 3 puta, s glasanjem većinom. Na test je po pravilu zapisanom unaprijed otišao način b (validacija 0,914, jednako kao a).
- Prije pokretanja na testu skripta provjerava da nijedna testna rečenica nije u promptu. Trošak: validacija oko 1 €, test 1,23 € (bez PDV-a).

## Rezultati

Svi rezultati su na testu (n = 250, 6 grupa koje model nije vidio, potpuno ručne oznake), osim gdje piše drukčije. Transformeri: prosjek 3 sjemena.

### Usporedba pristupa

| Pristup | Makro F1 (5 klasa) | sd | Točnost | Makro F1 (4 klase)* | Makro F1 na validaciji |
|---|---|---|---|---|---|
| Većinska klasa | 0,118 | | 0,420 | 0,158 | 0,114 |
| Pravila v1 | 0,333 | | 0,408 | 0,403 | 0,494 |
| DistilRoBERTa, rečenica | 0,583 | 0,031 | 0,709 | 0,664 | 0,695 |
| **FinBERT, rečenica (konačni model)** | **0,577** | 0,026 | 0,691 | 0,684 | 0,698 |
| FinBERT, prozor od 3 rečenice | 0,554 | 0,043 | 0,664 | 0,655 | 0,651 |
| Claude Sonnet 5.5, način b, glasanje 3 pokretanja | **0,825** | 0,002 | 0,900 | 0,903 | 0,914 |

\* Dodatna analiza odlučena **nakon** testa: `plan` spojen s `opcenita_izjava`, iz postojećih predviđanja, bez novog treniranja. Spajanje predviđaju odjeljci 5 i 16 upute za slučaj neravnomjernih klasa. Petoklasni rezultat je glavni, jer je jedini određen prije testa. Indeks se spajanjem ne mijenja (obje klase su u nazivniku).

![Grafički prikaz 1](results/figures/makro_f1_pristupi.png)

**F1 po klasi** (n: izvan 56, rizik 65, konkr 14, plan 10, opcen 105):

| Pristup | izvan_opsega | rizik_upravljanje | konkretna_primjena | plan | opcenita_izjava |
|---|---|---|---|---|---|
| Pravila v1 | 0,508 | 0,474 | 0,167 | 0,171 | 0,343 |
| DistilRoBERTa | 0,678 | 0,752 | 0,444 | 0,264 | 0,776 |
| FinBERT (konačni) | 0,621 | 0,740 | 0,619 | 0,167 | 0,738 |
| FinBERT, prozor | 0,639 | 0,669 | 0,566 | 0,172 | 0,725 |
| Claude Sonnet 5.5 | 0,935 | 0,892 | 0,846 | 0,533 | 0,920 |

**Tumačenje.**
- Svi pristupi su daleko iznad većinske klase i pravila. LLM s kodnim listom u promptu najbolji je u svakoj klasi.
- Transformeri na testu padaju oko 0,12 u odnosu na validaciju: epoha je birana na validaciji (optimistično), test ima malo rečenica `konkretna_primjena` (14) i `plan` (10), a `plan` ima samo 28 primjera u treningu. Klasa `plan` najviše ruši makro F1 (FinBERT pogađa 1 od 10).
- Konačni model ostaje FinBERT, odabran po validaciji. DistilRoBERTa je na testu bolja za 0,006, što je manje od rasipanja među sjemenima, a promjena modela po testu bila bi odabir na testu.
- Najčešće zamjene FinBERT-a (sjeme 42): `opcenita_izjava` -> `rizik_upravljanje` 17, `opcenita_izjava` -> `izvan_opsega` 12, `izvan_opsega` -> `rizik_upravljanje` 11.
- Za usporedbu, Bothra (2026.) s FinBERT-om postiže makro F1 0,809, ali sa 4 klase, nasumičnom podjelom rečenica i na izvješćima 10-K, pa rezultati nisu izravno usporedivi.

**Po skupinama** (makro F1, n = broj rečenica):

| Skupina | FinBERT | Claude Sonnet 5.5 |
|---|---|---|
| 2021. i 2022. (n = 33) | 0,568 | 0,698 |
| 2023. do 2025. (n = 217) | 0,575 | 0,840 |
| izvješća s manje od 10 kandidata (n = 4) | 0,311 | 0,360 |

Na 4 rečenice iz malih izvješća ne može se ništa zaključiti. DistilRoBERTa na 2021. i 2022. postiže 0,692 (n = 33).

### Indeks konkretnosti

Indeks = `konkretna_primjena / (konkretna_primjena + plan + opcenita_izjava)`, iz predviđanja konačnog modela na svih 4.265 kandidata. Računa se samo ako je u nazivniku barem 5 rečenica: tako je izračunat za 109 od 150 kombinacija institucija i godina, od kojih 26 ima nazivnik 10 ili manje. Uz svaki indeks zato se navodi n: pri n = 10 jedna rečenica mijenja indeks za 0,10. Podaci: `results/index.csv`, `results/index_sektor_godina.csv`.

| Sektor | 2021. | 2022. | 2023. | 2024. | 2025. |
|---|---|---|---|---|---|
| Banke: indeks | 0,275 | 0,333 | 0,205 | 0,195 | 0,131 |
| Banke: kandidata | 173 | 177 | 356 | 477 | 937 |
| Osiguratelji: indeks | 0,470 | 0,426 | 0,304 | 0,229 | 0,179 |
| Osiguratelji: kandidata | 222 | 261 | 429 | 522 | 711 |

![Grafički prikaz 4](results/figures/indeks_sektor_godina.png)

- Broj AI rečenica raste oko četiri puta, a indeks pada u oba sektora. Na uravnoteženom panelu 13 institucija s indeksom u svih pet godina pad je isti (banke 0,23 -> 0,11, osiguratelji 0,46 -> 0,15), a broj konkretnih rečenica ostaje sličan (banke 21 -> 33, osiguratelji 45 -> 26). Raste dakle broj općenitih izjava, a ne pada broj konkretnih. Pad pokazuje i svako sjeme zasebno.
- Rani podaci osiguratelja jako ovise o PZU-u (50 od 117 rečenica u nazivniku 2021.).
- Udio `rizik_upravljanje` (u svim rečenicama osim `izvan_opsega`): banke 0,18 -> 0,28, osiguratelji 0,34 -> 0,36.
- Iz ručnih oznaka: od 196 rečenica `rizik_upravljanje` 92 (47 %) imenuje tijelo, politiku, postupak ili datum (`upravljanje_konkretno` = da); banke 29 od 76 (38 %), osiguratelji 63 od 120 (52 %).

![Grafički prikaz 3](results/figures/sastav_izjava_godina.png)

![Grafički prikaz 5](results/figures/indeks_institucija_godina.png)

### Ručni indeks i indeks modela za testne grupe

Sve godine zajedno, n = rečenice u nazivniku (`results/korak12_test_indeks.csv`):

| | Ručne oznake | Model, iste rečenice | Model, svi kandidati |
|---|---|---|---|
| svih 6 testnih grupa | 0,108 (129) | 0,114 (114) | 0,143 (461) |
| Nordea | 0,429 (7) | 0,167 (6) | 0,171 (41) |
| AXA | 0,094 (32) | 0,174 (23) | 0,148 (108) |

Zbrojeno po sektoru i godini indeks modela dobro pogađa ručni indeks (LLM na istim testnim rečenicama: 0,096, n = 125). Za pojedinu instituciju indeks nije provjeren (7 do 32 testne rečenice po grupi) i s FinBERT-om je vjerojatno nedovoljno precizan. Indeks kao mjera radi; slabija karika je instrument (FinBERT, F1 za `konkretna_primjena` 0,62).

![Grafički prikaz 2](results/figures/test_rucno_vs_model.png)

### Usporedba s naivnim brojanjem

Spearmanova korelacija broja kandidata (koliko puta se AI spominje) i indeksa konkretnosti: 2021. +0,29 (n = 14), 2022. -0,37 (16), 2023. -0,05 (23), 2024. +0,11 (27), 2025. -0,25 (29), sve godine -0,21 (109). Broj spominjanja povezan je s udjelom rizika i upravljanja (+0,42), ne s konkretnošću. Primjer iz 2025.: Banco Santander ima najviše kandidata (136, 1. mjesto), a po indeksu je 25.; Tryg ima 12 kandidata (28. mjesto), a po indeksu je 1. (n = 10).

![Grafički prikaz 6](results/figures/naivno_vs_indeks_2025.png)

### Analiza pogrešaka

FinBERT (glasanje 3 sjemena) griješi u 80 od 250 testnih rečenica: `opcenita_izjava` -> `rizik_upravljanje` 19, `izvan_opsega` -> `rizik_upravljanje` 13, `izvan_opsega` -> `opcenita_izjava` 10, `opcenita_izjava` -> `izvan_opsega` 10, `plan` -> `opcenita_izjava` 6. Za analizu je izvučeno 20 pogrešaka (sjeme 42, razmjerno po vrsti zamjene), s komentarom u `results/korak12_pogreske_komentari.csv`. Uzroci: razlika vlastitog i vanjskog AI-ja 6, fragment teksta iz PDF-a 4, granična ručna oznaka 3, riječi o upravljanju u rečenici koja nije o upravljanju 2, nedostaje kontekst 2, rijedak oblik rečenice 1, brojke bez primjene 1, mala klasa `plan` 1. LLM je točan u 15 od tih 20, DistilRoBERTa u 9.

Tri od tih pogrešaka su pogreške ručnog označavanja koje je autorica potvrdila nakon analize (dnevnik odluka, 30. 11.). Oznake se ne mijenjaju jer je test izmjeren. S ispravljenim oznakama makro F1 bio bi: FinBERT 0,584, DistilRoBERTa 0,590, LLM 0,833.

### Datoteke s rezultatima

`results/baselines.json`, `results/korak10_test.json`, `results/korak11_test.json` (metrike, matrice zabune, rezultati po skupinama); `results/predikcije_*.csv` (predviđanja za validaciju i test, `predikcije_svi_finbert_recenica.csv` za svih 4.265 kandidata); `results/korak8_kappa.json`; `results/korak12*.csv` i `results/korak12.json`; ispisi svih pokretanja `results/ispis_*.txt`; slike `results/figures/`; snimke zaslona demoa `results/screenshots/`.

## Demo

`app/streamlit_app.py` radi lokalno, na procesoru: korisnik učita PDF izvješća, aplikacija izdvoji rečenice kandidate istim kodom kao `src/extract.py`, razvrsta ih konačnim modelom (FinBERT, 3 sjemena, glasanje) i prikaže broj stranica, broj AI rečenica po klasi, indeks konkretnosti s n, udio rizika i upravljanja te popis rečenica sa stranicom (filtar po klasi, preuzimanje CSV-a). Snimke zaslona i kratki video su u `results/screenshots/`.

Demo koristi FinBERT, a ne LLM, jer radi bez interneta i troška, ponovljiv je, tekst ne napušta računalo i daje iste oznake kao indeks.

## Upute za pokretanje

### Okruženje

```bash
git clone https://github.com/viktoriacavka/ai-izjave-financije.git
cd ai-izjave-financije
conda create -n ai-izjave python=3.11 -y
conda activate ai-izjave
pip install -r requirements.txt
```

### Demo

1. Preuzmi modele `finbert_recenica_s42`, `finbert_recenica_s43` i `finbert_recenica_s44` s poveznice ispod i raspakiraj ih u `models/` (svaka mapa sadrži `config.json`, `model.safetensors`, `tokenizer.json` i `tokenizer_config.json`; detalji u `models/README.md`).
2. Pokreni:
   ```bash
   streamlit run app/streamlit_app.py
   ```
3. Otvori http://localhost:8501 i učitaj PDF. Provjera: godišnje izvješće Nordee za 2025. (poveznica u `data/reports.csv`, `report_id` = `nordea_2025_ar`) daje 378 stranica, 28 AI rečenica, indeks 0,17 (n = 18) i udio rizika 22 %.

### Modeli

Modeli nisu u repozitoriju (oko 420 MB po modelu). Poveznica (Google Drive): https://drive.google.com/drive/folders/18TuOF7xQfbkjJBvMEYvy4QaaBI6tvIyl?usp=sharing

Mapa sadrži svih 9 modela iz koraka 10 (`distilroberta_recenica`, `finbert_recenica` i `finbert_prozor`, svaki sa sjemenima 42, 43 i 44). Za demo su potrebni samo `finbert_recenica_s42`, `_s43` i `_s44`.

Dotrenirani modeli izvedeni su iz `ProsusAI/finbert` (licenca CC BY-NC-SA 4.0), pa se smiju koristiti samo nekomercijalno i pod istom licencom. `distilbert/distilroberta-base` ima licencu Apache 2.0.

### Ponavljanje cijelog postupka

Naredbe se pokreću iz korijena repozitorija. Ispisi pokretanja su u `results/ispis_*.txt`.

1. Preuzimanje PDF-ova u `data/pdf/` prema `data/reports.csv`; skripta ispisuje dokumente koje treba preuzeti ručno:
   ```bash
   python src/download.py
   ```
   MAPFRE 2022 sr i 2023 ar treba očitati OCR-om u zasebnom okruženju (`conda create -n ocr -c conda-forge ocrmypdf`, zatim `ocrmypdf --force-ocr -l eng`), izvornik spremiti u `data/pdf/izvorno/`.
2. Izdvajanje kandidata (`data/sentences.csv`, `data/rejected_hits.csv`). Skripta ne prepisuje `sentences.csv` ako već ima oznake:
   ```bash
   python -u src/extract.py
   ```
3. Uzorci i označavanje (koraci 5 do 8): oznake su već u `data/sentences.csv`. Skripte `src/korak5_*.py` do `src/korak8_*.py` dokumentiraju postupak (svi uzorci imaju sjeme 42).
4. Pristup A:
   ```bash
   python -u src/korak9_osnovni.py
   python -u src/korak9_osnovni.py --test
   ```
5. Pristup B: izvoz za Colab, zatim bilježnice u Google Colabu (T4 GPU; podaci i modeli u `My Drive/ai-izjave-colab/`). `04_dotreniranje_colab.ipynb` trenira na treningu i validaciji, `05_test_transformeri_colab.ipynb` mjeri na testu i razvrstava sve kandidate.
   ```bash
   python src/korak10_izvoz.py
   python src/korak10_izvoz.py --test
   python src/korak10_izvoz.py --sve
   ```
6. Pristup C: potreban je vlastiti plaćeni ključ, u datoteci `.env` u korijenu redak `ANTHROPIC_API_KEY=...` (`.env` je u `.gitignore`). Jedno pokretanje na 250 testnih rečenica stajalo je oko 0,41 €.
   ```bash
   python -u src/korak11_llm.py --nacin b
   python -u src/korak11_llm.py --ocijeni
   python -u src/korak11_llm.py --test
   python -u src/korak11_llm.py --ocijeni --test
   ```
7. Indeks, usporedbe, analiza pogrešaka i slike:
   ```bash
   python -u src/korak12_indeks.py
   ```

## Ograničenja

**Podaci i izdvajanje**
- Kandidate određuje popis ključnih riječi: rečenica s konkretnom primjenom bez ijedne AI riječi nije kandidat (oko 2 od 100 u probi).
- Tekst iz PDF-a nije savršen: ponekad se u rečenicu uvuče zaglavlje stranice ili drugi stupac, oko 9 % kandidata su tablice i popisi (označeni kao `izvan_opsega`), ligature ostaju, dva MAPFRE-ova dokumenta očitana su OCR-om.
- Rane godine su tanke (2021.: 395 kandidata, 16 izvješća bez indeksa), pa je usporedba kroz godine nesigurnija na početku razdoblja.

**Oznake**
- Sve ručne oznake dala je jedna označivačica. Kappa 0,82 mjeri njezinu dosljednost, uz razmak od 4 dana umjesto tjedan dana (rok); kraći razmak može povisiti kappa. Drugi, neovisni označivač nije uključen.
- Oznake za trening i validaciju predložio je Claude Opus 5.5, model iste obitelji kao Sonnet 5.5 u pristupu C, pa je validacijski rezultat pristupa C vjerojatno optimističan. Uz to su 3 validacijske rečenice doslovno primjeri u kodnom listu (curenje; bez njih rezultat 0,913 umjesto 0,914), a pravila G do J nastala su i pregledom validacijskih rečenica. Mjerodavan je test, koji je potpuno ručni i nije u promptu.
- Tri testne oznake su pogreške ručnog označavanja potvrđene nakon analize; ostavljene su (osjetljivost u rezultatima).

**Modeli i mjerenje**
- Test je mali za rijetke klase (`konkretna_primjena` 14, `plan` 10), pa je F1 tih klasa nestabilan.
- Validacijski F1 transformera optimističan je zbog odabira epohe na validaciji.
- LLM vidi kontekst (prethodnu i sljedeću rečenicu), a odabrani transformer samo rečenicu.
- Pristup C koristi plaćeni model kojem se ne može postaviti temperatura 0; rezultat ovisi o verziji modela koju pružatelj može promijeniti ili povući. To odstupa od upute (odjeljak 15: samo besplatni modeli; odjeljak 10: temperatura 0).

**Indeks**
- Indeks mjeri konkretnost izjava, ne stvarnu primjenu AI-ja ni "AI washing".
- Indeks za pojedinu instituciju i godinu nesiguran je kad je n malen i nije provjeren prema ručnim oznakama po instituciji.

**Što unaprijediti**
- Drugi, neovisni označivač na dijelu testa.
- Više primjera klasa `konkretna_primjena` i `plan` u treningu (ciljano uzorkovanje) ili LLM kao označivač za indeks, uz provjeru prema ručnom testu.
- Primjeri u promptu samo iz trening grupa i ponovno pokretanje validacije.
- Intervali pouzdanosti (bootstrap) uz indeks.
- Popis (natuknice pod AI naslovom) kao jedinica umjesto rečenice.
- Više institucija i hrvatski korpus (nastavak u disertaciji).

## Povezani radovi

Razina provjere: P pročitan cijeli tekst ili repozitorij.

- Barbieri, P. N., Bettocchi, A., Fabrizi, A. i Romeo, R. (2026). *Artificial Intelligence and Bank Profitability: What Really Matters?* 22. konferencija EUROFRAME, Den Haag, 12. 6. 2026. https://www.euroframe.org/files/user_upload/euroframe/docs/2026/Conference/Session1/EUROF26_Barbieri_etal.pdf (P). Faze primjene AI-ja u izvješćima banaka određene GPT-4o bez treniranja i bez ručne provjere. Razlikovanje plana i provedene primjene preuzeto je kao ideja; naš pristup C provjerava takav postupak prema ručnim oznakama.
- Bothra, S. (2026). *The AI Washing Problem: A Text-Based Measure of Corporate Attention, Meaningful Adoption, and the Gap Between Them*. Magistarski rad, Erasmus School of Economics. Repozitorij: https://github.com/saumyabothra/ai-washing-problem (P za repozitorij). FinBERT, 4 klase, izvješća 10-K, nasumična podjela rečenica.

Tablica prijelaza naših klasa na Bothrine klase i Barbierijeve faze je u `docs/codebook.md`. U pregledanim bazama i repozitorijima do studenoga 2026. nismo pronašli klasifikator koji AI izjave europskih banaka i osiguratelja razvrstava po konkretnosti i čija je točnost izmjerena prema ručnim oznakama, na institucijama koje model nije vidio tijekom treniranja. Kod Bothre (2026.) rečenice iste tvrtke mogu biti i u treningu i u testu, jer je podjela nasumična po rečenicama, a Barbieri i sur. (2026.) oznake jezičnog modela nisu provjeravali prema ručnim oznakama.

## Korištenje AI alata

Kod, tekstove (uključujući ovaj README) i grafičke prikaze izradio je AI asistent Claude (Anthropic) pod vodstvom i uz provjeru autorice. Prijedloge oznaka za trening i validaciju dao je Claude Opus 5.5, a autorica ih je pregledala. Testne oznake su isključivo ručne. Sve odluke donijela je autorica i zapisane su u dnevniku odluka.

## Struktura repozitorija

```
README.md, requirements.txt
data/        institutions.csv, reports.csv, sentences.csv, rejected_hits.csv, group_split.csv,
             README.md (poveznice na arhive), oznacavanje/ (tablice za označavanje),
             korak10_*.csv (izvozi za Colab); PDF-ovi nisu u repozitoriju
docs/        codebook.md (kodni list v2.2), prezentacija.pdf
notebooks/   04_dotreniranje_colab.ipynb, 05_test_transformeri_colab.ipynb (Google Colab)
src/         download.py, extract.py, provjera_proba.py, korak5_* do korak12_* (skripte po koracima)
app/         streamlit_app.py (demo)
models/      README.md (upute za preuzimanje modela)
results/     metrike (*.json), predviđanja (predikcije_*.csv), index.csv, korak12_*.csv,
             ispisi pokretanja (ispis_*.txt), korak11/ (odgovori LLM-a), figures/, screenshots/
```

Kod se pokreće kao skripte iz terminala, osim treniranja i mjerenja transformera u Colabu.

## Dnevnik odluka

| Datum | Odluka | Razlog |
|---|---|---|
| 16. 11. 2026. | Rad počinje prije službenog odobrenja teme. | Obrana je 5. 12. 2026., prijedlog teme je poslan voditelju i odobrenje se očekuje. |
| 16. 11. 2026. | U tablici odluke nakon probe drugi red znači "3 do manje od 8" kandidata po izvješću. | Granica 8 pojavljivala se u dva reda. |
| 16. 11. 2026. | LLM smije predložiti oznake samo za trening skup, a Viktoria ih pregledava i ispravlja. Testni skup označava se isključivo ručno. | Ušteda vremena uz očuvanu neovisnost testnog skupa. |
| 16. 11. 2026. | 150 rečenica za ponovno označavanje (Cohenov kappa) uzima se iz testnog skupa. | Testne oznake su potpuno ručne, pa kappa mjeri dosljednost same autorice, a ne slaganje s prijedlozima LLM-a. |
| 16. 11. 2026. | Za 2021. do 2023. uz godišnje izvješće uzima se i zasebno nefinancijsko izvješće iste institucije. Novi stupac `has_sustainability`. "Izvješće" u brojanju znači instituciju i godinu. U tablici probe srednji red glasi "3 do manje od 8: uzimamo svih 150 izvješća". | Od 2024. izvještaj o održivosti (CSRD) je unutar godišnjeg izvješća, pa bi usporedba godina inače mjerila promjenu oblika dokumenta, a ne izjava. |
| 16. 11. 2026. | Proba: UniCredit, Erste Group, dva osiguratelja i jedna institucija srednje veličine, godine 2021., 2023. i 2025. Provjera brojki iz studije izvedivosti na istim dokumentima (UniCredit 2025, Erste Group 2025, PBZ 2025), dvama popisima riječi, uz dopušteno odstupanje od petine. PBZ ne ulazi u prosjek probe. | Prosjek ne smije biti precijenjen ni podcijenjen, a brojke iz studije treba potvrditi prije nego što se na njih oslonimo. |
| 16. 11. 2026. | U probi se za 100 kandidata provjerava opisuje li sljedeća rečenica konkretnu primjenu AI-ja bez ijednog izraza s popisa. Odluka o dodavanju takvih rečenica donosi se nakon probe. | Uvodna rečenica s riječju "AI" često je općenita, a konkretan podatak dolazi u sljedećoj. To bi indeks guralo prema općenitom. |
| 16. 11. 2026. | Popisu ključnih riječi dodani su "ChatGPT", "GPT" (cijela riječ), "Copilot", "foundation model" i "language model". "AI" u retku pisanom velikim slovima ne računa se bez drugog izraza s popisa u istom retku. Odbačeni pogoci spremaju se u `data/rejected_hits.csv`. Popis se zamrzava prije probe, a verzija se zapisuje u ovaj dnevnik. | Konkretne rečenice često imenuju alat bez riječi "AI". Talijanski pravni izrazi ("AI SENSI", "AI SOCI") daju lažne pogotke. |
| 16. 11. 2026. | Podjela na test, trening i validaciju ide po vlasničkim grupama (`parent_group`). Samostalna institucija je vlastita grupa. Test: 6 grupa izdvojenih s fiksnim sjemenom, slučajni uzorak razmjeran po godinama, najviše oko 250 rečenica. | Podružnice preuzimaju tekst matice, a iste rečenice ponavljaju se kroz godine. Gornja granica testa čuva vrijeme za ručno označavanje. |
| 16. 11. 2026. | Uzorkovanje za trening: rane godine smiju imati prednost, najviše 30 označenih rečenica po instituciji i godini. Indeks se računa iz predviđanja modela na svim kandidatima. | Rane godine su tanke, a jedna velika grupa ne smije prevladati. |
| 16. 11. 2026. | Usporedba ulaza "rečenica" i "prozor od tri rečenice" radi se samo za bolji od dva transformera. Srednja rečenica se u prozoru označava, a susjedne su samo iz istog dokumenta. | Ušteda vremena u Colabu uz odgovor na pitanje pomaže li kontekst. |
| 16. 11. 2026. | Rezultati na testu prikazuju se i po skupinama godina (2021. i 2022. naspram ostalih) i veličini izvješća, uvijek uz broj rečenica. | Većina označenih rečenica dolazi iz 2024. i 2025. i iz velikih grupa. |
| 16. 11. 2026. | Novi ručni opisni stupac `upravljanje_konkretno` (da/ne) za rečenice `rizik_upravljanje`. Model ga ne uči. | Klasa spaja konkretno upravljanje i općenito nabrajanje rizika, a nova klasa se ne dodaje. |
| 16. 11. 2026. | Procjena sati nakon izmjena: 43 do 60. Ako nakon koraka 4 vrijeme prelazi plan, broj grupa smanjuje se na 20. | Opseg mora ostati do 60 sati. |
| 16. 11. 2026. | Tvrdnje o doprinosu: tekstni klasifikator nije jedini ispravan način mjerenja; piše se "nismo pronašli", a ne "nitko nije"; razlikovanje plana i provedene primjene nije novost (Barbieri i sur., 2026.). | Točnost i obranjivost tvrdnji. |
| 16. 11. 2026. | U koraku 5 kodni list dobiva tablicu prijelaza naših klasa na klase Bothre (2026.) i faze Barbierija i sur. (2026.). | Sheme su usporedive, ali ne jedna prema jedna. Tablica omogućuje usporedbu rezultata i pokazuje gdje se granice razlikuju. |
| 17. 11. 2026. | Uzorak: 30 samostalnih grupa iz EU-a, 15 banaka i 15 osiguratelja | Pravilo o CSRD-u vrijedi za EU. Jedna institucija po vlasničkoj grupi. |
| 17. 11. 2026. | Commerzbank nije u uzorku, umjesto njega Danske Bank | Preuzimanje UniCredita je u tijeku, vlasnička grupa nije jasna. |
| 17. 11. 2026. | KBC se vodi kao banka, PZU kao osiguratelj | Sektor prema pretežnoj djelatnosti grupe. |
| 17. 11. 2026. | Poveznice na izvore su u data/README.md | Struktura institutions.csv ostaje kao u uputi. |
| 17. 11. 2026. | Proba: UniCredit, Erste Group, AXA, UNIQA, NLB za 2021., 2023. i 2025. | Dvije velike banke, dva osiguratelja i jedna institucija srednje veličine, da prosjek ne bude precijenjen (uputa, odjeljak 5). |
| 17. 11. 2026. | Popis ključnih riječi i filtar zamrznuti kao "ključne riječi v1" prije probe. | Uputa, odjeljak 8. |
| 17. 11. 2026. | Dokumenti: za UNIQA-u Group Report kao godišnje izvješće (tako UNIQA naziva godišnje izvješće grupe); za UniCredit 2021. i 2023. "Annual Reports and Accounts, General Meeting Draft", za 2025. konačna verzija. | Verzija za glavnu skupštinu bila je izravno dostupna na stranici skupštine. Nije provjereno razlikuje li se od konačne verzije; to se provjerava pri preuzimanju u koraku 4. |
| 17. 11. 2026. | Dijeljenje na rečenice vlastitim pravilima (src/extract.py). | Pravila za kratice ("e.g.", "S.p.A.", "U.S.") i brojeve nabrajanja vidljiva su u kodu; spaCy i NLTK traže dodatno preuzimanje jezičnog modela ili paketa podataka. Usporedba sa spaCyjem nije rađena. |
| 18. 11. 2026. | Provjera 1: kod studije izvedivosti daje točno 81, 60 i 3; naše brojke 80, 57 i 5. Brojkama studije vjerujemo. | Odstupanja unutar petine; razlika kod PBZ-a dolazi samo od šireg popisa riječi. |
| 18. 11. 2026. | Provjera 2: 2 od 100 sljedećih rečenica opisuju konkretnu primjenu bez ključne riječi. Ne dodajemo ih kao kandidate. | Mali udio; kontekst je spremljen, prozor od tri rečenice u pristupu B. Ograničenje. |
| 18. 11. 2026. | Provjera 3: odbačeni pogoci (naslovi i oznake) ostaju odbačeni. | Nijedan nije prava rečenica. |
| 18. 11. 2026. | Ključne riječi v2: dodani "genAI" i "gen AI"; "generative" se ne računa u "cash generative" i "capital-generative". | Proba je pokazala propuštene rečenice i lažne pogotke. |
| 18. 11. 2026. | Spajanje odlomaka prelomljenih u dva bloka i spajanje riječi prelomljenih mekom crticom. | Odrezani kandidati 20 -> 2 (npr. AXA 2021 "TechOut" bez naziva sustava). Nuspojava: oko 9 od 100 u probi (korak 5) |
| 18. 11. 2026. | Ligature ("eff ective") ostaju. | Ne utječu na ključne riječi. Ograničenje. |
| 18. 11. 2026. | has_sustainability provjeren na sadržaju PDF-ova; UNIQA Group Report 2021. i 2023. = da. UNIQA-ini zasebni izvještaji o održivosti ostaju. | Duplikati se brišu unutar institucije i godine; kandidati se ne preklapaju. |
| 18. 11. 2026. | Gotovo isti parovi rečenica ostaju (8 u probi, svi unutar istog dokumenta). | Brišu se samo potpuno isti duplikati. Ograničenje. |
| 18. 11. 2026. | Odluka iz tablice: prosjek 34,0 kandidata po izvješću; uzimamo svih 150 izvješća. | Rane godine su tanke (2021.: 4,4 po izvješću). |
| 18. 11. 2026. | Dijeljenje rečenica kod "(i)", "(iv)" i sl. nakon točke uvodi se na početku koraka 4. | Izbjegava se dodatno pokretanje probe; ne utječe na odluku iz tablice. |
| 21. 11. 2026. | Odluka: dijeljenje na rečenice (odluka G). Rečenica se dijeli i kad nakon točke dolazi oznaka nabrajanja malim slovima u zagradi, na primjer "(i)", "(iv)" ili "(d)". Popis ključnih riječi ostaje v2. | Razlog: u probi je 5 kandidata sadržavalo dvije spojene rečenice. Primjer AXA 2025, str. 7: "...healthcare costs. (iv) Gen AI, and even predictive AI...". Provjera na probi: 511 kandidata umjesto 510, provjera studije nepromijenjena (80, 57, 5). |
| 23. 11. 2026. | Korak 4.2: data/reports.csv ima 30 institucija, 150 izvješća (institucija i godina) i 197 dokumenata (150 `annual_report`, 47 `sustainability_report`). Svi dokumenti su preuzeti. | Uzorak iz koraka 2, pravilo o zasebnim nefinancijskim izvješćima od 16. 11. |
| 23. 11. 2026. | UniCredit 2021. i 2023.: umjesto "General Meeting Draft" uzimaju se konačne engleske verzije "Annual Reports and Accounts". Draftovi su u data/pdf/stari_draft/ (extract.py podmape ne čita). | Provjera najavljena 17. 11.: konačne verzije postoje. Brojke probe za ta dva dokumenta mijenjaju se u 4.3. |
| 23. 11. 2026. | AXA 2025: poveznica vodi izravno na PDF, a ne na stranicu arhive. | Preuzimanje skriptom. |
| 23. 11. 2026. | Santander: uzima se "Consolidated Annual Financial Report", ne Individual. Zasebnog nefinancijskog izvješća nema. | Santander od 2018. uključuje izvješće o održivosti u konsolidirano izvješće uprave. |
| 23. 11. 2026. | Société Générale: godina u nazivu URD-a je godina objave (URD 2022 je za poslovnu 2021.). URD Crédit du Nord i ESEF paketi se ne uzimaju. | Dokument mora odgovarati poslovnoj godini; Crédit du Nord je podružnica. |
| 23. 11. 2026. | Bez zasebnog nefinancijskog izvješća: BBVA, ING, BNP Paribas, Erste, AXA, Generali, Nordea, NN Group, a.s.r., Ageas, Triglav. | Nefinancijska izjava je u godišnjem izvješću (Nordea: "Sustainability notes", 2021. str. 313-337, 2022. str. 317-359, 2023. str. 329-380; Generali: Consolidated Non-Financial Statement po talijanskom zakonu 254/2016 dio je Annual Integrated Report). |
| 23. 11. 2026. | Zasebno nefinancijsko izvješće 2021. do 2023.: Intesa (Consolidated Non-financial Statement), Deutsche Bank (Non-Financial Report), RBI (Sustainability Report). Od 2024. u godišnjem izvješću. | RBI-jev Sustainability Report odgovara nefinancijskom izvješću po austrijskom trgovačkom zakonu. |
| 23. 11. 2026. | KBC, Munich Re, Talanx i Allianz: uzimaju se i godišnje izvješće i zasebni Sustainability Report 2021. do 2023. Talanx Sustainability Report 2023 ima "nachhaltigkeitsbericht" u imenu datoteke, ali je engleska verzija (_ed_en). | Godišnje izvješće sadrži obvezne nefinancijske izjave (Allianz: odjeljak "Non-Financial Statement" u Group Management Reportu 2021. do 2023.), a zasebno izvješće postoji; isto kao UNIQA (18. 11.). |
| 23. 11. 2026. | Danske Bank i Tryg: zasebni izvještaji 2021. i 2022., pa godišnja izvješća za te godine imaju `has_sustainability` = ne. Danske od 2023., Tryg od 2024. sve u godišnjem izvješću. Tryg 2023.: samo godišnje izvješće (`has_sustainability` = da, provjera u 4.3). | Zakonska izjava po danskim propisima je u zasebnom izvješću. Tryg za 2023. nema englesko izvješće o održivosti (samo "Årsprofil" na danskom, norveškom i švedskom). |
| 23. 11. 2026. | OTP: zasebni Sustainability Report samo za 2021.; 2022. i 2023. Integrated Annual Report. | Od 2022. nefinancijska izjava je u integriranom izvješću. |
| 23. 11. 2026. | MAPFRE: 2021. do 2023. glavni dokument je "Consolidated Annual Accounts and Management Report" (`has_sustainability` = ne), a zasebni "Integrated Report" je nefinancijska izjava. Od 2024. sve u konsolidiranom izvješću uprave. | Nefinancijska izjava po španjolskom Zakonu 11/2018 do 2023. objavljuje se zasebno. |
| 23. 11. 2026. | VIG: uzima se "Group Annual Report", ne "Annual Financial Report"; 2021. do 2023. i zasebni Sustainability Report. | Godišnje izvješće 2022: "VIG Holding is publishing a separate consolidated nonfinancial report". |
| 23. 11. 2026. | Sampo: glavni dokument je Board of Directors' Report and Financial Statements; 2021. do 2023. i zasebni Sustainability Report. | BoD Report 2022: "A separate report, Sustainability Report 2022, will be published". |
| 23. 11. 2026. | PZU: glavni dokument je Management Board's report on the activity of the PZU Group and PZU SA; 2021. do 2023. i zasebni Report on non-financial information, uključujući 2023. | Nefinancijska izjava po čl. 49b poljskog Zakona o računovodstvu pripremljena je zasebno i za 2023., iako se izvješće uprave naziva integriranim. |
| 23. 11. 2026. | Triglav: uzima se "unofficial version (PDF)" (službena verzija je ESEF). Za 2025. ta je verzija priložena ad-hoc objavi o revidiranom godišnjem izvješću na triglav.eu, a ne stranici financijskih izvješća. | PDF izvezen iz ESEF preglednika imao je samo 38 stranica i 35 rečenica (provjera u 4.3); priloženi PDF ima 379 stranica. |
| 23. 11. 2026. | Dokumenti koji nisu sa stranice institucije: RBI Sustainability Report 2022 (BankTrack), Munich Re Sustainability Report 2021. i 2022. (ResponsibilityReports) i 2023. (UNEP FI). | Službene poveznice nisu pronađene ili nisu radile. Ograničenje. |
| 23. 11. 2026. | MAPFRE 2022 sr i 2023 ar: tekst je ponovno očitan OCR-om (ocrmypdf, engleski, zasebno conda okruženje `ocr`); izvornici su u data/pdf/izvorno/. extract.py u ta dva dokumenta samostalno "Al" vraća u "AI". | PDF-ovi s mapfre.com imaju pokvareno kodiranje znakova (2022 sr: 207 od 224 stranice, 2023 ar: 171 od 200), a druge engleske verzije nema. OCR "AI" čita kao "Al" (npr. "Although Al has great potential"). Ograničenje. |
| 23. 11. 2026. | PZU 2023. i 2024.: poveznice na pzu.pl vodile su samo na poglavlje 7 izvješća uprave (korporativno upravljanje, 93 i 80 stranica). Zamijenjene su cijelim izvješćima s PZU-ovih stranica godišnjih izvješća (raportroczny2023.pzu.pl, raportroczny2024.pzu.pl), po 430 stranica. | Provjera u 4.3: premalo stranica i kandidata, a 2024. bez ijednog spomena ESRS-a. |
| 23. 11. 2026. | PZU-ovi PDF-ovi imaju dvije tiskane stranice na jednom listu; broj stranice u sentences.csv je broj lista u PDF-u. | Izdvajanje teksta radi po blokovima, pa nije pogođeno. Ograničenje. |
| 23. 11. 2026. | has_sustainability provjeren na svim dokumentima prema broju stranica s pojmovima ESRS, "non-financial" i "sustainability statement". Allianz 2021. do 2023. ar i Tryg 2023. ar = da potvrđeni. | Brojač ne prepoznaje "non-financial" napisan posebnom spojnicom (BNP Paribas i AXA 2024. i 2025.), ali ESRS je u tim dokumentima prisutan. |
| 23. 11. 2026. | Korak 4.3: 4.242 kandidata u 150 izvješća, prosjek 28,3. Po godinama 13,2 (2021.), 14,5 (2022.), 26,2 (2023.), 33,0 (2024.), 54,5 (2025.). Provjera studije nepromijenjena (80, 57, 5). | Rane godine su tanke: 8 izvješća iz 2021. ima 2 ili manje kandidata. Uzorkovanje za trening daje im prednost (odluka od 16. 11.). |
| 23. 11. 2026. | Zadržava se 30 grupa. Korak 4 trajao je oko 6,5 do 7,5 sati (plan 5 do 7). | Preuzimanje je gotovo, a količinu označavanja određuje broj rečenica, ne broj grupa. |
| 23. 11. 2026. | Testne grupe izvučene na početku koraka 5, prije uzorka za probu označavanja: 3 bankarske i 3 osigurateljne grupe, sjeme 42 (`src/korak5_uzorak.py`, `data/group_split.csv`): Nordea, BNP Paribas, BBVA, ASR Nederland, AXA, Allianz; zajedno 949 kandidata. | Rečenice za probu i primjeri u kodnom listu ne smiju biti iz testnih grupa. |
| 23. 11. 2026. | Uzorak za probu: 100 rečenica (10 po godini i sektoru) i 20 za završnu provjeru (2 po godini i sektoru), samo iz 24 netestne grupe, najviše 2 po izvješću, sjeme 42. | Raznolikost primjera; rane godine namjerno zastupljenije nego u podacima. Oznake probe kasnije ulaze u trening ili validaciju. |
| 24. 11. 2026. | Proba označavanja: Viktoria i asistent neovisno su označili 100 rečenica. Slaganje na 94 rečenice koje su oboje označili: 72 (77 %), Cohenov kappa 0,69. Razlike su se skupile oko pet tema; kodni list dopunjen u verziju 2 (`docs/codebook.md`): pravila A (vanjski propisi i trendovi), B (odgovorna upotreba i nadzor AI-ja), C (riječ "risk" ne određuje oznaku), D (AI klijenata i AI kao predmet osiguranja), E (je li primjena već u radu), pravila za područje i za datum kod `upravljanje_konkretno`. | Nejasnoće u kodnom listu v1. Kappa je ovdje slaganje dvaju označivača, a ne ponovljeno označavanje iz koraka 8. |
| 24. 11. 2026. | Pravilo konteksta: oznaka se određuje po samoj rečenici; prethodna i sljedeća rečenica služe samo za razumijevanje. | Model s ulazom "samo rečenica" vidi samo nju; usporedba s prozorom od tri rečenice tako pošteno mjeri koliko kontekst pomaže. |
| 24. 11. 2026. | Primjer za `upravljanje_konkretno = da` iz upute (AXA) zamijenjen izmišljenim primjerom. | AXA je testna grupa, a kodni list ulazi u prompt pristupa C. |
| 24. 11. 2026. | Dijeljenje na rečenice v3 (`src/extract.py`, ključne riječi ostaju v2): odluka I, dijeljenje na oznaci natuknice unutar odlomka; odluka J, rečenica koja završava veznikom, prijedlogom, članom ili kosom crtom spaja se sa sljedećom (ne preko oznake natuknice). Ponovno izdvajanje: 4.265 kandidata (prije 4.242), prosjek 28,4; provjera studije nepromijenjena (UniCredit 81, Erste 57, PBZ 5). Ispis: `results/ispis_korak5_v3.txt`. | U probi su 4 od 100 kandidata bila spojene natuknice, a 2 ciljne i 4 susjedne rečenice prekinute. Ograničenje: pri spajanju se u malom broju slučajeva uvuče zaglavlje stranice ili tekst drugog stupca (spajanje je promijenilo 25 kandidata). |
| 24. 11. 2026. | Tablice, popisi podružnica, životopisi i pojmovnici: u probi oko 9 od 100 kandidata (procjena iz koraka 3 bila je manje od 2 %). Označavaju se kao `izvan_opsega` s note `tablica` (ili po smislu, ako je smisao jasan); kod se ne mijenja. | U indeks ionako ne ulaze; filtriranje bi tražilo prepoznavanje tablica. |
| 24. 11. 2026. | Oznake probe prenesene na novo izdvajanje (`src/korak5_prijenos.py`) i usklađene s kodnim listom v2 prema prijedlozima asistenta, koje je Viktoria pregledala (`data/oznacavanje/korak5_proba_v2.xlsx`; oznake prvog kruga ostaju u `korak5_proba_100.xlsx`). | Oznake probe ulaze u trening; nedosljedne oznake bile bi šum. Prijedlozi su dopušteni jer su to trening grupe (odjeljak 10 upute). |
| 25. 11. 2026. | Završna provjera: Viktoria je samostalno označila 20 novih rečenica bez ijedne dvojbe (`data/oznacavanje/korak5_provjera_20_v2.xlsx`). Korak 5 završen. | Uvjet "gotovo kad" iz upute. |
| 25. 11. 2026. | Tablica prijelaza na Bothru (2026.) i Barbierija i sur. (2026.) u kodnom listu. Ispravak za uputu v3: kod Bothre je upravljanje AI-jem kao postojeća praksa ("we maintain an AI ethics committee") klasa O, ne R. | Pročitane Bothrine upute za označavanje (`src/03_annotation_sampler.py`, 23. 11. 2026.). |
| 25. 11. 2026. | Testni uzorak (korak 6): 250 rečenica iz 6 testnih grupa (961 kandidat), razmjerno po godinama (metoda najvećeg ostatka), sjeme 42, `src/korak6_uzorak.py`. Kontrolni znakovi iz PDF-a uklonjeni su samo u tablici za označavanje (3 polja); `data/sentences.csv` nije mijenjan. | Odjeljak 10 upute. Broj 960 iz koraka 5 bio je pogrešno zbrojen: AXA ima 284 kandidata, ne 283 (`data/sentences.csv` nepromijenjen od zadnjeg commita). |
| 25. 11. 2026. | Testni skup označila je isključivo Viktoria, ručno, bez prijedloga asistenta ili LLM-a. Oznake su upisane u `data/sentences.csv` (split = test) skriptom `src/korak6_upis.py`; tablica je `data/oznacavanje/korak6_test_250.xlsx`. | Odjeljci 4 i 10 upute: test mora biti neovisno ljudsko mjerilo za sva tri pristupa. |
| 25. 11. 2026. | Kodni list v2.1: pravilo F za spojene rečenice (jedna oznaka redom pitanja, područje po dijelu koji određuje oznaku, note `spojene`). | Pravilo nije bilo zapisano; pojašnjenje tijekom označavanja testa, postojeća pravila nisu promijenjena. |
| 25. 11. 2026. | Ponovno označavanje 150 testnih rečenica (korak 8) radi se nakon 6 dana umjesto 7. | Rok: obrana je 5. 12. 2026. |
| 26. 11. 2026. | Korak 7: ukupno 1.000 označenih rečenica (250 test, 120 iz koraka 5, 630 novih). | Gornja granica cilja iz upute (800 do 1.000). |
| 26. 11. 2026. | Uzorak 630 rečenica (src/korak7_uzorak.py): samo 24 netestne grupe, 2021. i 2022. s dvostrukom težinom, najviše 30 označenih po izvješću, bez istog teksta dvaput, sjeme 42. | Odjeljak 10 upute; rane godine su tanke, a model mora raditi i na njima. |
| 26. 11. 2026. | Prijedloge oznaka za trening i validaciju dao je asistent (Claude Opus 5.5) po kodnom listu v2.1. Viktoria je pregledala svih 630 i promijenila 27 oznaka vrsta (4,3 %), od toga 24 među 82 rečenice uz koje je asistent naveo dvojbu. Testni skup označen je isključivo ručno. | Ušteda vremena (odjeljak 10 upute). Prijedlozi su spremljeni u data/oznacavanje/korak7_prijedlozi_asistenta.csv radi provjerljivosti. |
| 26. 11. 2026. | Podjela na trening i validaciju po grupama (src/korak7_upis.py): validacija ING Group, UniCredit, Talanx, Zavarovalnica Triglav (116 rečenica, 15,5 %), trening 634. Od svih 4.356 kombinacija (2 banke i 2 osiguratelja) odabrana je ona s udjelima oznaka najbližim cijelom skupu. | Odjeljak 10 upute: podjela po vlasničkim grupama, što bliže slojevitosti po oznaci; bez slučajnosti, ponovljivo. |
| 26. 11. 2026. | Kodni list v2.2: pojašnjenja G (naziv sustava i projekta), H (chatbot), I (pridjev ne poništava imenovan postupak), J (četiri teme koje se ponavljaju). | Pregled prijedloga u koraku 7. Pojašnjenja postojećih pravila, ne nove klase. |
| 26. 11. 2026. | Pristup C (korak 11): Claude Sonnet 5.5 preko plaćenog API-ja. | Odluka Viktorije; odstupanje od odjeljka 15 upute. Test je označen ručno, pa model iste obitelji kao asistent ne dobiva prednost; to se navodi otvoreno. |
| 26. 11. 2026. | Testne oznake usklađuju se nakon koraka 8 (kappa se računa prije usklađivanja), a prije nego što ijedan model vidi test. | Moguće nedosljednosti koje je Viktoria primijetila ispravljaju se tek nakon mjerenja dosljednosti. |
| 27. 11. 2026. | Korak 9 (pristup A: većinska klasa i pravila) pokreće se samo na treningu i validaciji; test se mjeri istom skriptom (`--test`) tek nakon koraka 8 i usklađivanja testnih oznaka. | Odluka od 26. 11.: nijedan model ne vidi test prije koraka 8. |
| 27. 11. 2026. | Pravila v1 zapisana su iz kodnog lista v2.2 prije pokretanja na podacima i ne prilagođavaju se prema rezultatima. Gledaju samo samu rečenicu. | Prilagodba prema validaciji bila bi skriveno treniranje; osnovni model mora ostati jednostavan i ponovljiv. |
| 28. 11. 2026. | Rezultat na treningu i validaciji: većinska klasa (opcenita_izjava) makro F1 0,115 i 0,114; pravila 0,372 i 0,494 (n = 634 i 116). | Donja granica za korake 10 i 11. Glavna slabost: pravilo "nema we/our ni naziva institucije" odlučilo je u 325 od 634 rečenica treninga, pa izvan_opsega ima preciznost 0,30. |
| 28. 11. 2026. | Korak 10 u Google Colabu (T4): `distilbert/distilroberta-base` i `ProsusAI/finbert`, postavke iz odjeljka 10 upute (2e-5, 6 epoha, serija 16, duljina 128 ili 256 za prozor, težine klasa, najbolja epoha po makro F1 na validaciji), sjemena 42, 43 i 44. U Colab je izvezen samo trening i validacija (src/korak10_izvoz.py). Pravilo izbora zapisano unaprijed: bolji model i bolji ulaz po prosječnom makro F1 na validaciji. | Odluka 26. 11.: test tek nakon koraka 8. Izbor unaprijed sprječava naknadno biranje. |
| 29. 11. 2026. | Rezultat na validaciji (n = 116, prosjek 3 sjemena): distilroberta 0,695 (sd 0,009), FinBERT 0,698 (sd 0,020), FinBERT s prozorom 0,651 (sd 0,033); pravila 0,494. Po pravilu odabran FinBERT, ulaz samo rečenica. Na testu se prikazuju oba modela. | Razlika između modela manja je od rasipanja među sjemenima i dolazi gotovo cijela od klase plan (5 rečenica). Prozor nije pomogao, u skladu s pravilom konteksta (oznaka po samoj rečenici). Validacijski F1 je optimističan zbog odabira epohe. |
| 29. 11. 2026. | Pristup C: Claude Sonnet 5.5 (`claude-sonnet-5-5`) preko plaćenog API-ja, bez temperature 0. | API za temperature, top_p i top_k vraća pogrešku 400; paket anthropic 2.14.0 nema argument temperature (`results/korak11/provjera.json`). Odstupanje od upute (odjeljak 10: temperatura 0). |
| 29. 11. 2026. | Dva načina, svaki 3 pokretanja: a bez razmišljanja unaprijed (thinking between_tools, effort low), b prilagodljivo razmišljanje (thinking adaptive, effort high). Konačna oznaka glasanjem većinom (2 od 3, inače pokretanje 1). Na test ide način s višim makro F1 glasanja na validaciji, kod jednakosti viši prosjek 3 pokretanja. Pravilo zapisano prije pokretanja. | Bez temperature 0 isti upit može dati drukčiju oznaku; 3 pokretanja kao 3 sjemena u koraku 10; razmišljanje bi moglo pomoći kod pravila koja se primjenjuju redom. |
| 29. 11. 2026. | Prompt: kodni list v2.2, odjeljci 0, 1, 2 i 5 (`results/korak11_prompt.txt`, sha256 532ee3dd7037...). Model vidi naziv institucije, godinu izvješća, prethodnu, ciljnu i sljedeću rečenicu; izlaz je JSON shema s pet oznaka. | Isti podaci kao pri ručnom označavanju, s pravilom konteksta iz kodnog lista. Transformeri u koraku 10 (odabrani ulaz) vide samo rečenicu. |
| 29. 11. 2026. | Validacija (n = 116), makro F1 glasanja većinom: a 0,914 (prosjek pokretanja 0,912, sd 0,004), b 0,914 (0,910, sd 0,009). Po pravilu odabran b (0,9142 prema 0,9141); razlika je zanemariva. Sve tri oznake iste: a 115 od 116, b 113 od 116. Trošak validacije oko 1 € bez PDV-a. | Pravilo izbora iz prethodnog zapisa. Razmišljanje nije poboljšalo rezultat; b je prosječno imao 47 izlaznih tokena po rečenici. |
| 29. 11. 2026. | Curenje u validaciji: 3 validacijske rečenice doslovno su primjeri u kodnom listu (ING 2024, Talanx 2022, Talanx 2024). Bez njih makro F1: a 0,912, b 0,913 (n = 113); izbor nepromijenjen. Pravila G do J nastala su i pregledom validacijskih rečenica (korak 7). Kodni list se ne mijenja. | Primjeri su birani prije podjele na trening i validaciju (korak 7.3); provjeravane su samo testne grupe. Ograničenje: validacijski rezultat pristupa C je optimističan, mjerodavan je test. Od 29. 11. `korak11_llm.py --test` odbija pokretanje ako je ijedna testna rečenica u promptu. |
| 29. 11. 2026. | Ograničenje: oznake treninga i validacije predložio je Claude Opus 5.5 (korak 7), model iste obitelji kao Sonnet 5.5. | Slaganje pristupa C s validacijskim oznakama može biti djelomično slaganje modela iste obitelji. Testne oznake su potpuno ručne. |
| 29. 11. 2026. | Nedosljedna validacijska oznaka se ne ispravlja: ista Talanxova rečenica („This applies even though data are the foundation of the ... business ...“) označena je kao opcenita_izjava (2022 ar, 2023 ar) i kao izvan_opsega (2022 sr). | Ispravak nakon gledanja rezultata bio bi promjena validacije i utjecao bi na korake 9 i 10. Primjer za analizu pogrešaka (korak 12). |
| 29. 11. 2026. | Korak 8: ponovno označeno 150 od 250 testnih rečenica (sjeme 42, razmjerno po godinama, novi redoslijed, bez prvih oznaka i bez prijedloga), 4 dana nakon prvog označavanja. Cohenov kappa 0,823 (95 % bootstrap interval 0,745 do 0,897), iste oznake u 131 od 150. | Dosljednost ručnih testnih oznaka (odjeljak 11 upute). Razmak 4 dana umjesto tjedan dana zbog roka; kraći razmak može povisiti kappa zbog pamćenja prvih oznaka. |
| 29. 11. 2026. | Usklađivanje testa nakon izračuna kappe: od 19 rečenica s različitom prvom i drugom oznakom zadržana je prva u 12, druga u 7. Promijenjeno 7 od 250 oznaka vrsta; u 4 rečenice promijenjeno je područje, upravljanje ili napomena. Razlozi su u results/korak8_uskladivanje.csv. Konačni test: izvan_opsega 56, rizik_upravljanje 65 (da 35, ne 30), konkretna_primjena 14, plan 10, opcenita_izjava 105. | Ispravak nedosljednosti prije mjerenja na testu (odluka 26. 11.). Kappa je izračunat na oznakama prije usklađivanja. |
| 29. 11. 2026. | Mjerenje na testu (n = 250), jednom, nakon koraka 8 i usklađivanja; modeli i postavke odabrani samo po validaciji. Makro F1: većinska klasa 0,118; pravila v1 0,333; distilroberta (rečenica) 0,583 (sd 0,031); FinBERT (rečenica, konačna konfiguracija) 0,577 (sd 0,026); FinBERT (prozor) 0,554 (sd 0,043); Claude Sonnet 5.5, način b, glasanje 3 pokretanja 0,825 (točnost 0,900). | Odjeljak 11 upute. Konačna konfiguracija ostaje finbert_recenica (odabrana po validaciji); razlika prema distilroberti na testu (0,006) manja je od rasipanja među sjemenima, a promjena po testu bila bi odabir na testu. |
| 29. 11. 2026. | Indeks (korak 12) iz predviđanja finbert_recenica na svih 4.265 kandidata, glasanjem 3 sjemena (2 od 3, inače sjeme 42); sva tri sjemena ista u 3.538 rečenica, sva različita u 41. src/korak10_izvoz.py dobio je --sve; nova bilježnica notebooks/05_test_transformeri_colab.ipynb. | Odjeljak 11 upute: indeks iz predviđanja modela na svim kandidatima. Isto pravilo glasanja kao u koraku 11. |
| 29. 11. 2026. | LLM na testu: 3 pokretanja, trošak 1,43 USD (1,23 € bez PDV-a); provjera curenja prošla (nijedna testna rečenica nije u promptu). | Zapis modela, datuma i troška (korak 11). |
| 30. 11. 2026. | Dodatna analiza sa 4 klase (plan spojen s opcenita_izjava) za sve pristupe, iz postojećih predviđanja (mogućnost A). Petoklasni rezultat ostaje glavni. | Odlučeno nakon testa: plan ima 10 testnih i 28 trening rečenica i ruši makro F1. Spajanje predviđaju odjeljci 5 i 16 upute. Bez novog treniranja i bez API troška; indeks se ne mijenja (plan i opcenita_izjava oba su u nazivniku). |
| 30. 11. 2026. | Indeks konkretnosti računa se samo ako je u nazivniku (konkretna_primjena + plan + opcenita_izjava) barem 5 rečenica. | Uputa kaže "barem 5 rečenica", a ne kojih. Indeks postoji za 109 od 150 kombinacija institucija i godina; 26 od njih ima 10 ili manje rečenica u nazivniku, pa se uz svaki indeks navodi n. |
| 30. 11. 2026. | Udio rizik_upravljanje = rizik_upravljanje / (sve osim izvan_opsega), uz isti prag od 5. Udio upravljanje_konkretno = da prikazuje se po sektoru i godini iz ručnih oznaka (196 rečenica). | Po instituciji i godini bilo bi 0 do 5 ručnih rečenica rizik_upravljanje po ćeliji. |
| 30. 11. 2026. | Naivno brojanje = broj rečenica kandidata po instituciji i godini; poredak se uspoređuje s indeksom Spearmanovom korelacijom, za svaku godinu zasebno. Ručni indeks i indeks modela za testne grupe računaju se po instituciji, sve godine zajedno. | Odjeljak 11 upute. Po godini ima premalo testnih rečenica po instituciji. |
| 30. 11. 2026. | 20 pogrešaka za analizu: iz glasanja finbert_recenica na testu (80 pogrešaka), ždrijeb sa sjemenom 42, razmjerno po vrsti zamjene (metoda najvećeg ostatka). | Izbor ne ovisi o asistentu; najčešće zamjene dobivaju najviše primjera. Iste oznake daju i indeks. |
| 30. 11. 2026. | Tri testne oznake (AXA 2023 p201 s010 i s012, BNP Paribas 2022 p665 s036), kod kojih se FinBERT i LLM slažu protiv ručne oznake, pogreške su ručnog označavanja koje je označivačica potvrdila nakon analize pogrešaka. Oznake se ne mijenjaju. Osjetljivost: s ispravljenim oznakama makro F1 bio bi FinBERT 0,584 (umjesto 0,577), DistilRoBERTa 0,590 (0,583), LLM 0,833 (0,825). | Test je izmjeren; promjena oznaka nakon mjerenja bila bi ugađanje prema rezultatu. Osjetljivost se navodi samo kao napomena; glavni rezultati ostaju na izvornim oznakama. |
| 30. 11. 2026. | Demo (app/streamlit_app.py) koristi finbert_recenica s 3 sjemena i glasanjem (2 od 3, inače sjeme 42), ulaz samo rečenica, na procesoru; rečenice izdvaja istim kodom kao src/extract.py; indeks samo uz barem 5 rečenica u nazivniku. | Iste oznake kao indeks u koraku 12: Nordea 2025 daje 28 rečenica i indeks 0,17, isto kao results/index.csv. LLM nije u demu: plaćen je, ovisi o internetu i sporiji je. |
| 30. 11. 2026. | Modeli nisu u repozitoriju (models/*/ u .gitignore); upute za preuzimanje u models/README.md. Lokalno transformers 5.22.1, ista verzija kao u Colabu. | Oko 420 MB po modelu. |
| 1. 12. 2026. | src/classify.py (datoteka iz koraka 1, samo s opisom, bez koda) uklonjen. Razvrstavanje je u app/streamlit_app.py i bilježnicama 04 i 05. requirements.txt s verzijama iz okruženja ai-izjave. | Struktura iz odjeljka 14 upute predviđala je classify.py; razvrstavanje je ostvareno drugdje, a datoteka bez koda zbunjuje. |
