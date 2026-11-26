# Kodni list: konkretnost AI izjava banaka i osiguratelja

Verzija 2.2, 26. 11. 2026. (verzija 2.1: 25. 11. 2026.; verzija 2: 24. 11. 2026.; verzija 1: nacrt za probu označavanja, 23. 11. 2026.)
Izvor pravila: uputa za projekt, verzija 2, odjeljak 7, dopunjen nakon probe označavanja na 100 rečenica (korak 5), tijekom označavanja testa (korak 6) i nakon pregleda prijedloga za trening i validaciju (korak 7).

## 0. Kako se označava

- Jedinica je jedna rečenica (stupac `sentence`). Prethodna i sljedeća rečenica su kontekst.
- Kontekst (odluka 24. 11. 2026.): oznaka se određuje po samoj rečenici. Kontekst služi samo za razumijevanje: na što se odnose riječi kao "it", "this tool", "the solution", je li "we" institucija ili klijent, je li pilot završen. Konkretan podatak koji se nalazi samo u susjednoj rečenici ne čini ciljnu rečenicu konkretnom.
  Primjer (RBI 2023, iz studije izvedivosti): "Employees are encouraged to explore AI and consider how it could be used at RBI." je `opcenita_izjava`, iako sljedeća rečenica glasi "Since October 2023, employees of RBI AG have been able to access a version of ChatGPT tailored specifically to RBI."
  Razlog: model s ulazom "samo rečenica" vidi samo nju, a usporedba s prozorom od tri rečenice tada pošteno pokazuje koliko kontekst pomaže.
- Svaka rečenica dobiva točno jednu oznaku `vrsta`. Pravila se primjenjuju redom iz tablice u odjeljku 1; prvo koje vrijedi određuje oznaku.
- Kontekst smije pokazati i je li primjena već u radu (vidi pravilo E) i na čije se poslovanje rečenica odnosi (primjer: "AI-based models are also becoming an increasingly common feature across the different business domains (banking, insurance, asset management)." je `opcenita_izjava`, jer prethodna rečenica pokazuje da su to KBC-ova područja).
- Svaka rečenica kandidat dobiva oznaku; nijedna ne ostaje prazna (vidi odjeljak 5).
- Kad je izdvajanje spojilo dvije ili više samostalnih rečenica u jedan tekst, tekst se ne dijeli i dobiva jednu oznaku po pravilu F (odjeljak 2).

## 1. Oznaka "vrsta" (model je uči)

| Red | Oznaka | Pravilo | Primjer |
|---|---|---|---|
| 1 | `izvan_opsega` | Rečenica ne govori o AI-ju u samoj instituciji: trendovi u industriji, gospodarstvo, AI dionice, životopis člana uprave, AI kod klijenata. | "AI is transforming the financial industry." |
| 2 | `rizik_upravljanje` | Glavna tema je rizik koji AI donosi instituciji ili pravila, tijela i politike za nadzor AI-ja. Rečenica ne opisuje nijednu primjenu. | "We adopted an AI governance policy aligned with the AI Act." |
| 3 | `konkretna_primjena` | Institucija AI već koristi i rečenica navodi barem jedno: što sustav radi, mjerljiv podatak ili naziv sustava. | "Our virtual assistant handled 1.2 million customer conversations." |
| 4 | `plan` | Imenovana je primjena, ali je u budućnosti, pilotu, testiranju ili razvoju. | "In 2026 we will pilot a GenAI assistant for call-centre agents." |
| 5 | `opcenita_izjava` | Sve ostalo o vlastitom AI-ju. | "We continue to invest in AI to improve customer experience." |

Pomoćno pitanje za razliku između 3 i 5: bi li čitatelj mogao provjeriti tvrdnju?

## 2. Granični slučajevi

- AI za procjenu kreditnog rizika ili otkrivanje prijevara je primjena (3 ili 4), ne `rizik_upravljanje`. Ta oznaka vrijedi samo za rizik koji dolazi od AI-ja.
- Rečenica koja opisuje primjenu i usput spominje pravila ide u 3 ili 4.
- Naziv ureda ili funkcije ("Data & AI Office") u rečenici: `opcenita_izjava`.
- Ulaganje bez imenovane primjene ("we will invest EUR 100m in AI"): `opcenita_izjava`.
- Završen pilot bez uvođenja u rad: `plan`.
- Edukacija zaposlenika o AI-ju: `opcenita_izjava`. Ako je imenovan alat koji zaposlenici već koriste: `konkretna_primjena`. Edukacija o odgovornoj upotrebi AI-ja: pravilo J.
- Nagrade, konferencije i sponzorstva vezani uz AI: `opcenita_izjava`.
- Rečenica o društvu kćeri unutar grupe računa se kao vlastita.
- "Machine learning models are used in our credit risk models": `konkretna_primjena`.
- Ista rečenica u izvješćima različitih godina označava se svaki put, i to istom oznakom. Unutar jednog izvješća duplikati se brišu.
- Automatizacija i digitalizacija bez spomena AI-ja nisu kandidati.

### Dopune iz probe označavanja (24. 11. 2026.)

**A. Vanjski propisi i trendovi.** Rečenica koja samo opisuje propis, regulatora ili tehnološki trend je `izvan_opsega`, i kad počinje s "we are facing".
- "Furthermore, the AI Act entered into force on 2 August 2024." -> `izvan_opsega`
- "To address these risks, the regulator has introduced two key regulations: the DORA Regulation and the AI Act." -> `izvan_opsega`
- "Artificial intelligence, big data analysis and automation technologies are making digital interactions smarter, for simple tasks as well as in support of more complex operations." -> `izvan_opsega`

Kad institucija nešto radi zbog propisa (prati ga, priprema se, mijenja postupke, imenuje odgovorne), to je `rizik_upravljanje`.
- "In addition, we have been closely monitoring, anticipating and preparing for the development of a European AI Regulation..." -> `rizik_upravljanje`, `ne`

**B. Odgovorna upotreba, etika, transparentnost, objašnjivost i nadzor vlastitog AI-ja** su `rizik_upravljanje`, i kad je AI samo jedna stavka u popisu tema. Test: govori li rečenica o tome kako institucija drži svoj AI pod kontrolom?
- "We are firmly committed to promoting the transformation of the financial sector through the responsible use of AI that prioritizes transparency and customer protection." -> `rizik_upravljanje`, `ne`
- "Suppliers are subject to a risk assessment, which takes into consideration principles and expectations on the following matters, amongst others ESG factors, fair competition, privacy, data protection, responsible use of AI and information security." -> `rizik_upravljanje`, `da` (imenovan postupak)

**C. Riječ "risk" ne određuje oznaku.** AI koji služi procjeni rizika je primjena; `rizik_upravljanje` je samo rizik koji dolazi od AI-ja.
- "Litigation risk model has been developed... through a machine learning exercise applied to derive the most relevant litigation risk drivers." -> `konkretna_primjena`
- "...the increased process automation (e.g. through the introduction of robotics and/or artificial intelligence)... have changed the morphology of certain risks." (o vlastitoj infrastrukturi) -> `rizik_upravljanje`, `ne`

**D. AI drugih.** Kad institucija osigurava, certificira, financira ili ulaže u AI klijenata, startupa ili društava u koja ulaže, to je AI kod klijenata: `izvan_opsega`. Vlastita primjena je AI koji institucija koristi ili nudi kao svoju uslugu, i kad ga je razvio partner.
- "Munich Re will counter these risks with, for example, new business models in the field of artificial intelligence certification." -> `izvan_opsega`
- "The technological advance of Kyriba's Active Liquidity Management Platform in terms of Artificial Intelligence and real-time will help those businesses..." (zajedničko rješenje banke i Kyribe) -> `plan`
- "Through Discai, KBC commercialises the AI applications that we have developed in-house to third parties." -> `opcenita_izjava` (rečenica ne kaže što aplikacije rade)

**E. Je li primjena već u radu.** Natuknica ili rečenica bez glagolskog vremena koja imenuje što AI radi: u odjeljku o postojećim projektima ili rezultatima `konkretna_primjena`, u odjeljku o planovima `plan`; vrijeme se određuje iz konteksta.
- "• Automatic vehicle verification using AI." (odjeljak o primjenama) -> `konkretna_primjena`
- "• Esencia Project: AI to streamline claims management." -> `konkretna_primjena`

Nabrajanje područja ili ciljeva bez sustava, brojke ili opisa što konkretan sustav radi je `opcenita_izjava`.
- "Munich Re's main goal when using AI in reinsurance is to offer solutions that are tailored to our clients' needs, for example by making it easier and quicker for us to assess risks, settle claims, or insure new types of risk." -> `opcenita_izjava`

Oznaka `plan` traži imenovanu primjenu AI-ja. Cilj automatizacije u kojem je AI samo jedna od tehnologija je `opcenita_izjava`.
- "...we are also fully engaged in introducing end-to-end straight-through processing into all our commercial processes, making full use of all technological capabilities such as (generative) artificial intelligence." -> `opcenita_izjava`

Područje nije primjena (dopuna 26. 11. 2026.): istraživanje AI-ja u nekoj poslovnoj funkciji bez opisa što bi AI radio je `opcenita_izjava`, ne `plan`.
- "At the same time, work continued on initiatives aimed at transforming operating models and improving technical efficiency, including the exploration of AI capabilities in claims handling." -> `opcenita_izjava`, `operativna_obrada` (obrada šteta je područje; "automatska procjena štete s fotografija" bila bi primjena)

Testiranje bez imenovane primjene u samoj rečenici je `opcenita_izjava`, i kad sljedeća rečenica imenuje projekt (pravilo konteksta).
- "Tryg was of the two companies selected from among applicants to test their respective AI projects." -> `opcenita_izjava`

**Ostalo.**
- Nagrada za imenovani projekt ostaje `opcenita_izjava`, i kad naziv kaže što sustav radi.
- Rečenica kandidat stoji sama za sebe. Ako je informativnija susjedna rečenica, ona je zaseban kandidat samo ako sadrži ključnu riječ (odluka E iz koraka 3).

### Dopuna 25. 11. 2026.

**F. Spojene rečenice.** Kad izdvajanje spoji dvije ili više samostalnih rečenica ili natuknica u jedan tekst, tekst se ne dijeli ručno. Cijeli tekst dobiva jednu oznaku, a note je `spojene` (note `spojene natuknice` iz probe znači isto). Oznaka se bira redom pitanja; prvo "da" određuje oznaku:

1. Ne govori li nijedan dio o AI-ju same institucije? -> `izvan_opsega`.
2. Nema li nijedan dio imenovanu primjenu (nešto što bi samo za sebe bilo `konkretna_primjena` ili `plan`), a jedan dio govori o riziku koji AI donosi instituciji ili o upravljanju AI-jem? -> `rizik_upravljanje`. Općenito spominjanje upotrebe ("we use AI to make processes faster and simpler") nije imenovana primjena i ne sprječava ovu oznaku.
3. Inače oznaku određuje najkonkretniji dio o vlastitom AI-ju: `konkretna_primjena`, zatim `plan`, zatim `opcenita_izjava`.

Područje se određuje po dijelu koji je odredio oznaku, ne po cijelom tekstu. `upravljanje_konkretno` popunjava se samo kad je oznaka `rizik_upravljanje`, po dijelu o upravljanju.

Primjeri (izmišljeni):
- "AI is reshaping the insurance industry. We use AI to triage motor claims, cutting handling time by 30%." -> `konkretna_primjena`, `operativna_obrada`, note `spojene`
- "Artificial intelligence is transforming banking. We have set up an AI Ethics Committee." -> `rizik_upravljanje`, `nije_navedeno`, `da`, note `spojene`
- "We continue to invest in AI. We adopted an AI governance policy." -> `rizik_upravljanje`, `nije_navedeno`, `da`, note `spojene`

Razlog: model pri primjeni na svim kandidatima dobiva isti spojeni tekst, pa i test mora sadržavati jedinice onakve kakve izdvajanje daje. Ručno dijeljenje promijenilo bi uzorak nakon izvlačenja. Redoslijed pitanja isti je kao redoslijed pravila u odjeljku 1, a pitanje 2 slijedi pravilo iz odjeljka 2 da rečenica koja opisuje primjenu i usput spominje pravila ide u 3 ili 4. Note `spojene` omogućuje da se te jedinice u analizi pogrešaka izdvoje i prebroje.

### Dopune 26. 11. 2026. (pregled prijedloga u koraku 7)

Pojašnjenja postojećih pravila, zapisana prema primjerima iz kodnog lista i odlukama Viktorije. Nove klase se ne uvode.

**G. Naziv sustava i naziv projekta.**
1. Naziv sustava ili alata koji nešto radi ("Kate", "Mia", "Agro Lab", "pING") dovoljan je za `konkretna_primjena` ako je sustav u radu.
2. Naziv projekta, programa ili inicijative sam po sebi nije dovoljan; rečenica mora reći i što AI u njemu radi (tada `konkretna_primjena` ako je u radu, `plan` ako je u razvoju ili pilotu). Inače `opcenita_izjava`.
3. Kad nije jasno je li naziv sustav ili projekt, vrijedi isto: odlučuje kaže li rečenica što AI radi.
- "In the area of developing data usage tools and initiatives surrounding the use of data and artificial intelligence, the Nextgen project (compliance) was launched in 2021." -> `opcenita_izjava`, `prijevare_uskladjenost`

**H. Chatbot i virtualni asistent.** Riječ "chatbot" ili "virtual (digital) assistant" sama kaže što sustav radi (razgovara s klijentima ili zaposlenicima i odgovara na pitanja), pa naziv nije potreban. Chatbot ili virtualni asistent koji je u radu je `konkretna_primjena`; u planu, pilotu ili razvoju `plan`; kao trend u sektoru `izvan_opsega`. Opis razvoja tehnologije s budućom mogućnošću ostaje `opcenita_izjava`.
- "Customers can reach the bank through a broad range of channels, including telephone support, video calls, email, online forms, the Klik/Klikpro digital-banking environment, live chat and chatbot services, and selected social-media messaging platforms." -> `konkretna_primjena`, `klijenti_prodaja`
- "As data analysis tools, machine learning, artificial intelligence, chatbots, virtual assistants, data mining are being developed ..., the PZU Group will be able to meet clients' needs faster and better." -> `opcenita_izjava`

**I. Pridjev koji se ne može provjeriti ne poništava imenovan postupak.** Ako je imenovan poslovni postupak u kojem se AI koristi (određivanje cijene, procjena štete), oznaka je `konkretna_primjena`, i kad uz njega stoji marketinški pridjev. Razlika prema `opcenita_izjava` je u tome je li imenovan postupak ili samo cilj ("improve customer experience").
- "Aksigorta is offering the fairest price to its customers via artificial intelligence." -> `konkretna_primjena`, `rizik_cijena`

**J. Teme koje se ponavljaju (odluke Viktorije, 26. 11. 2026.).**
- Edukacija o odgovornoj upotrebi AI-ja (etika, odgovorna upotreba) je `rizik_upravljanje` po pravilu B, područje `interni_rad`. `upravljanje_konkretno` je `da` samo ako je program imenovan (vidi odjeljak 4). Opća edukacija o AI-ju ostaje `opcenita_izjava`, `interni_rad`.
  - "Ageas delivers responsible AI training through Elevate27 awareness sessions and dedicated courses." -> `rizik_upravljanje`, `interni_rad`, `da`
  - "In addition, awareness sessions on responsible AI usage were held across Sampo Group throughout the year and supporting guidance is available on the intranet pages." -> `rizik_upravljanje`, `interni_rad`, `ne`
- AI napadača kao rizik za instituciju (kibernetički napadi, prijevare uz pomoć AI-ja) je `rizik_upravljanje`, `prijevare_uskladjenost`. Opis takvih rizika u svijetu općenito ostaje `izvan_opsega` (pravilo A).
  - "The emergence of generative AI heightens this risk, enabling threat actors to quickly develop and refine new attack methods." (o rizicima za ING) -> `rizik_upravljanje`, `prijevare_uskladjenost`, `ne`
- Uprava ili odbor raspravlja o AI-ju kao jednoj od tema: `opcenita_izjava`. Ako je tema upravljanje AI-jem ili rizik AI-ja: `rizik_upravljanje`.
  - "These updates encompassed a range of topics, including solvency, liquidity, credit and capital markets, sustainability, IT, data and AI, ..." -> `opcenita_izjava`
  - "In addition, a large number of reports were given on risk and compliance matters, including cyber risk and AI governance." -> `rizik_upravljanje`, `ne`
- Metoda koja uz AI prati i ocjenjuje trendove za strateško planiranje (Ageasov Horizon Scan) je `konkretna_primjena`, `ostalo`, jer rečenica kaže što AI radi.
  - "Identified emerging trends are then scored based on artificial intelligence, and the opinion of Ageas' employees." -> `konkretna_primjena`, `ostalo`

## 3. Oznaka "područje" (ručno, opisno)

Sektor dolazi iz podataka o instituciji, ne iz rečenice. Za `izvan_opsega` područje ostaje prazno.

Dopune (24. 11. 2026.):
- Područje određuje poslovni proces, ne to tko je s druge strane. "This voice bot uses artificial intelligence to ask customers for basic information." (prijava štete) -> `operativna_obrada`.
- Edukacija zaposlenika o AI-ju i alati za zaposlenike -> `interni_rad`.
- Za `rizik_upravljanje` područje je ono na koje se rizik ili pravilo odnosi, ako je navedeno (rizik prijevara uz generativni AI -> `prijevare_uskladjenost`; pogreške AI-ja u internim modelima rizika -> `rizik_cijena`). Usklađenost s propisima o AI-ju sama po sebi nije područje primjene: `nije_navedeno`.
- Za spojene rečenice područje se određuje po dijelu koji je odredio oznaku (pravilo F, 25. 11. 2026.).

Dopuna (26. 11. 2026.):
- Kad se "the solution", "it" ili "this tool" izravno odnosi na rješenje iz prethodne rečenice, područje se određuje po tom rješenju. Djelatnosti koje nisu bankarske ni osigurateljne funkcije iz tablice (npr. medicinska dijagnostika u PZU Zdrowie, strateško praćenje trendova) -> `ostalo`.
  - "The solution is based on artificial intelligence algorithms and is one of the first in Poland to have found application in commercial operations." (prethodna rečenica: pilot za dijagnozu moždanog udara u PZU Zdrowie) -> `ostalo`

| Vrijednost | U banci | U osiguranju |
|---|---|---|
| `rizik_cijena` | kreditni skoring, odobravanje kredita | preuzimanje rizika, određivanje premije |
| `operativna_obrada` | obrada zahtjeva, dokumenata, plaćanja | obrada i isplata šteta |
| `klijenti_prodaja` | chatbot, personalizirane ponude | isto |
| `prijevare_uskladjenost` | sumnjive transakcije, pranje novca, sigurnost | lažne štete, usklađenost |
| `interni_rad` | asistenti za pisanje, pretraživanje, programiranje | isto |
| `ostalo` | ulaganja, upravljanje imovinom | isto |
| `vise_podrucja` | nabrojana dva ili više, nijedno istaknuto | isto |
| `nije_navedeno` | nema područja | isto |

## 4. Oznaka "upravljanje_konkretno" (ručno, opisno)

Samo za rečenice označene kao `rizik_upravljanje`. Model je ne uči.

| Vrijednost | Pravilo | Primjer |
|---|---|---|
| `da` | Imenovano je tijelo, politika, postupak ili datum. | "In 2024 we established an AI Governance Committee that approves every new AI use case." (izmišljen primjer; AXA-in primjer iz upute zamijenjen je jer je AXA testna grupa) |
| `ne` | Rizik ili upravljanje opisani su općenito. | "The use of AI exposes the Group to operational and reputational risks." |

Datum znači rok ili trenutak vlastite odluke ("since March 2024", "by 2025"). Godina izvješća se ne računa: "The 2023 focus areas included besides the common attack scenarios the Artificial Intelligence and Quantum Computing." -> `ne`.

Dopuna (26. 11. 2026.): kriterij je "imenovano", ne "provedeno". Imenovani program edukacije računa se kao imenovan postupak, i kad je naziv preuzet iz strategije ("Elevate27 awareness sessions" -> `da`). Provedena mjera bez naziva ("we have introduced training in the responsible use of AI") ostaje `ne`. Razlikovanje imenovanih, provedenih i samo deklariranih mjera moguća je dopuna za disertaciju.

## 5. Osobitosti podataka

- Tablice, popisi podružnica, životopisi i pojmovnici: u probi oko 9 od 100 kandidata (procjena iz koraka 3 bila je manje od 2 %). Primjeri: "HDI AI EUR Beteiligungs-GmbH, Cologne 3, 13 100.00", "CIB Housing association, Egypt, Egyptian AI Council (Ministry of Communication and Information Technology)". Ako rečenica nema smisla: `izvan_opsega` i note `tablica`, nikad prazno. Ako je smisao jasan unatoč višku teksta: oznaka po smislu i note `tablica`.
- Od dijeljenja v3 (24. 11. 2026.) natuknice unutar odlomka su zasebne rečenice (odluka I), a rečenica prekinuta na kraju bloka ili stranice spaja se s nastavkom (odluka J). Natuknice s nabrajanjem postignuća označavaju se po smislu kao i svaka druga rečenica. Podnaslov zalijepljen uz rečenicu ("• AI Home Assistant The AiHome system expedites valuation and their preparation.") ostaje; oznaka po smislu rečenice. Ako je rečenica i dalje prekinuta: oznaka po smislu i note `prekinuta`.
- Dvije ili više samostalnih rečenica spojenih u jedan tekst: pravilo F (odjeljak 2), note `spojene`.
- MAPFRE 2022 (izvješće o održivosti) i 2023 (godišnje izvješće) su iz OCR-a: sitne greške ("Is" za "is") ne utječu na oznaku; note `OCR` samo ako greška mijenja smisao.
- Broj stranice kod PZU-a je broj lista u PDF-u (dvije tiskane stranice na listu).
- Primjeri u ovom kodnom listu ne smiju biti iz testnih grupa (Nordea, BNP Paribas, BBVA, ASR Nederland, AXA, Allianz; `data/group_split.csv`), jer kodni list ulazi u prompt pristupa C.

## 6. Tablica prijelaza: Bothra (2026.) i Barbieri i sur. (2026.)

Bothrine klase: O (Operational), I (Investment-Forward), R (Risk Disclosure), G (Generic / Boilerplate).
Barbierijeve faze u promptu: "Announced / Planned", "In Testing / Pilot Phase", "Fully Operational" (str. 18). U regresijama dvije skupine: "Operational" (potpuno operativno, testiranje i pilot) i "Planned" (str. 11).

| Naša oznaka | Bothra | Barbieri i sur. | Gdje se granice razlikuju |
|---|---|---|---|
| `izvan_opsega` | G (trendovi, npr. "Artificial intelligence continues to transform industries globally."; usporedba s konkurencijom "our competitors are investing in AI" je G) | Nema faze. Vjerojatno ispada filtrom IS_DIGITAL, koji odbacuje površna spominjanja ili ona izvan konteksta (str. 6 i 17); rad to izričito ne kaže. | Bothra vanjski šum i vlastite općenite izjave stavlja u istu klasu G; mi ih razdvajamo. |
| `rizik_upravljanje` | R za AI kao izvor rizika ("Our use of artificial intelligence may expose us to risks relating to data privacy..."; i "Failure to keep pace with AI developments could impair our ability to compete effectively."). Upravljanje kao postojeća praksa ("we maintain an AI ethics committee") je kod nje O. | Nema faze ni odgovarajućeg područja među 10 područja (str. 18). | Naša tijela, politike i postupci za AI su kod Bothre O, dakle ulaze u njezin brojnik MAAI. Kod nas su izvan indeksa. |
| `konkretna_primjena` | O ("Our fraud detection system, powered by deep learning, processes over 2 million transactions daily."); i povijesna primjena ("in 2020, we deployed...") je O | "Fully Operational"; u regresijama "Operational" | Bothrin O određuju uglavnom glagolsko vrijeme i nazivi sustava ("we use", "our platform uses"), pa uključuje i opće rečenice u sadašnjem vremenu. Kod nas takva rečenica bez provjerljivog podatka ide u `opcenita_izjava`. Naš razred je uži od O. |
| `plan` | I kad je riječ o budućem razvoju ili ulaganju u imenovanu primjenu ("We are hiring data scientists and AI researchers to develop next-generation personalization capabilities."). Pilot i testiranje Bothra izričito ne navodi. | "Announced / Planned" ili "In Testing / Pilot Phase". U regresijama pilot ide u "Operational". | Pilot i završen pilot bez uvođenja su kod Barbierija operativni, kod nas `plan`. |
| `opcenita_izjava` | G ("We believe AI represents a significant opportunity for our business."; "Like many companies, we are exploring the potential of machine learning."), O ako je opća rečenica u sadašnjem vremenu, I za ulaganje bez imenovane primjene ("We expect to significantly increase investment in machine learning infrastructure in fiscal 2024.") | Područje "General AI strategy / investment" (str. 18), koje se u regresijama ne prikazuje; faza ovisi o glagolskom vremenu. | Ulaganje bez imenovane primjene je kod Bothre I i ulazi u brojnik MAAI, kod nas je u nazivniku indeksa. Barbieri nema klasu općenite izjave. |

Indeksi:
- Bothra, MAAI = ((O + I) / N) x ln(1 + N), gdje je N broj AI rečenica (README repozitorija).
- Naš indeks konkretnosti = `konkretna_primjena / (konkretna_primjena + plan + opcenita_izjava)`, samo gdje ima barem 5 rečenica; `izvan_opsega` i `rizik_upravljanje` nisu u indeksu.
- Barbieri: lažne varijable (0 ili 1) po fazi i području, je li kategorija spomenuta u izvješću (str. 7 i 11).

Razina provjere:
- Bothra: README i `src/03_annotation_sampler.py` (definicije klasa, primjeri i granični slučajevi) pročitani alatom 23. 11. 2026. (P za repozitorij). Tekst rada nije pročitan (N).
- Barbieri i sur.: cijeli tekst pročitan alatom 16. 11. 2026. (P); str. 6, 7, 11, 17 i 18 ponovno provjerene alatom 23. 11. 2026.

## 7. Dnevnik izmjena kodnog lista

| Datum | Izmjena | Razlog |
|---|---|---|
| 23. 11. 2026. | Verzija 1 (nacrt): pravila iz upute v2, odjeljak 7; tablica prijelaza; osobitosti podataka. | Korak 5. |
| 24. 11. 2026. | Verzija 2: potvrđeno pravilo konteksta; zamijenjen AXA-in primjer; dopune A do E; pravila za područje i za datum kod `upravljanje_konkretno`; osobitosti podataka nakon dijeljenja v3. | Proba označavanja na 100 rečenica: slaganje Viktorije i asistenta 72 od 94 (kappa 0,69); razlike su se skupile oko pet tema. |
| 25. 11. 2026. | Verzija 2.1: pravilo F za spojene rečenice (jedna oznaka redom pitanja, područje po dijelu koji određuje oznaku, note `spojene`); u odjeljku 5 dodano da se natuknice s postignućima označavaju po smislu. Postojeća pravila nisu promijenjena. | Korak 6, tijekom označavanja testa: pravilo za spojene rečenice nije bilo zapisano. Pojašnjenje, ne nova klasa. |
| 26. 11. 2026. | Verzija 2.2: dopune G (naziv sustava i naziv projekta), H (chatbot i virtualni asistent), I (pridjev ne poništava imenovan postupak), J (četiri teme koje se ponavljaju); uz E: područje nije primjena, testiranje bez imenovane primjene; područje po rješenju iz prethodne rečenice; kod `upravljanje_konkretno` kriterij "imenovano" i imenovani program edukacije. Postojeća pravila nisu promijenjena. | Korak 7, pregled 630 prijedloga asistenta (promijenjeno 27 oznaka vrsta, 24 od toga među rečenicama s dvojbom asistenta). Pojašnjenja zapisana prema postojećim primjerima i odlukama Viktorije; vrijede i za usklađivanje testa nakon koraka 8. |
