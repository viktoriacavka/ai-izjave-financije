# Koliko su konkretne izjave o umjetnoj inteligenciji u godišnjim izvješćima europskih banaka i osiguratelja

Završni projekt iz obrade prirodnog jezika (NLP), program "Stručnjak za AI", AI centar Lipik.
Autorica: Viktoria Čavka

## Problem

Dosadašnja istraživanja uglavnom broje koliko puta institucija spominje umjetnu inteligenciju (AI). Banka koja 40 puta napiše "pratimo razvoj AI-ja" tada izgleda naprednije od banke koja jednom napiše "chatbot rješava trećinu upita". Ovaj projekt razvrstava rečenice o AI-ju iz godišnjih izvješća po tome koliko su konkretne.

Projekt mjeri samo konkretnost izjava. Ne mjeri stvarna ulaganja u AI i ne tvrdi da neka institucija pretjeruje ("AI washing").

## Podaci

*(popunjava se u koracima 2 do 4)*

## Pristup i modeli

*(popunjava se u koracima 9 do 11)*

## Rezultati

*(popunjava se u koraku 12)*

## Upute za pokretanje

```bash
conda create -n ai-izjave python=3.11 -y
conda activate ai-izjave
pip install -r requirements.txt
```

## Struktura repozitorija

```
data/        popis institucija, izvješća i rečenica (PDF-ovi nisu u repozitoriju)
docs/        kodni list i prezentacija
notebooks/   bilježnice po koracima
src/         izdvajanje rečenica i klasifikacija
app/         demo aplikacija (Streamlit)
models/      model ili poveznica na model
results/     metrike, indeks, grafovi, snimke zaslona
```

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