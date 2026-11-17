# Kodni list

Zadnja izmjena: 16. 11. 2026. (verzija 2 upute projekta; dorađuje se u koraku 5)


## Oznaka "vrsta" (model je uči)

Pravila se primjenjuju ovim redom. Prvo koje vrijedi određuje oznaku.

| Red | Oznaka | Pravilo | Primjer |
|---|---|---|---|
| 1 | `izvan_opsega` | Rečenica ne govori o AI-ju u samoj instituciji: trendovi u industriji, gospodarstvo, AI dionice, životopis člana uprave, AI kod klijenata. | "AI is transforming the financial industry." |
| 2 | `rizik_upravljanje` | Glavna tema je rizik koji AI donosi instituciji ili pravila, tijela i politike za nadzor AI-ja. Rečenica ne opisuje nijednu primjenu. | "We adopted an AI governance policy aligned with the AI Act." |
| 3 | `konkretna_primjena` | Institucija AI već koristi i rečenica navodi barem jedno: što sustav radi, mjerljiv podatak ili naziv sustava. | "Our virtual assistant handled 1.2 million customer conversations." |
| 4 | `plan` | Imenovana je primjena, ali je u budućnosti, pilotu, testiranju ili razvoju. | "In 2026 we will pilot a GenAI assistant for call-centre agents." |
| 5 | `opcenita_izjava` | Sve ostalo o vlastitom AI-ju. | "We continue to invest in AI to improve customer experience." |

Pomoćno pitanje za razliku između 3 i 5: bi li čitatelj mogao provjeriti tvrdnju?

## Granični slučajevi

- AI za procjenu kreditnog rizika ili otkrivanje prijevara je primjena (3 ili 4), ne `rizik_upravljanje`. Ta oznaka vrijedi samo za rizik koji dolazi od AI-ja.
- Rečenica koja opisuje primjenu i usput spominje pravila ide u 3 ili 4.
- Naziv ureda ili funkcije ("Data & AI Office") u rečenici: `opcenita_izjava`.
- Ulaganje bez imenovane primjene ("we will invest EUR 100m in AI"): `opcenita_izjava`.
- Završen pilot bez uvođenja u rad: `plan`.
- Edukacija zaposlenika o AI-ju: `opcenita_izjava`. Ako je imenovan alat koji zaposlenici već koriste: `konkretna_primjena`.
- Nagrade, konferencije i sponzorstva vezani uz AI: `opcenita_izjava`.
- Rečenica o društvu kćeri unutar grupe računa se kao vlastita.
- "Machine learning models are used in our credit risk models": `konkretna_primjena`.
- Ista rečenica u izvješćima različitih godina označava se svaki put. Unutar jednog izvješća duplikati se brišu.
- Automatizacija i digitalizacija bez spomena AI-ja nisu kandidati.

## Oznaka "područje" (ručno, opisno)

Sektor (banka ili osiguratelj) dolazi iz podataka o instituciji, ne iz rečenice. Zato su područja poslovne funkcije koje postoje u oba sektora.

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

Za `izvan_opsega` područje ostaje prazno.

## Oznaka "upravljanje_konkretno" (ručno, opisno)

Popunjava se samo za rečenice označene kao `rizik_upravljanje`. Model je ne uči.

| Vrijednost | Pravilo | Primjer |
|---|---|---|
| `da` | Imenovano je tijelo, politika, postupak ili datum. | "To ensure the implementation and adoption of AI principles and policies across entities, AXA established the AI Governance Forum." |
| `ne` | Rizik ili upravljanje opisani su općenito. | "The use of AI exposes the Group to operational and reputational risks." |
