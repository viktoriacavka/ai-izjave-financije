# Podaci

PDF-ovi izvješća nisu u repozitoriju. Spremaju se lokalno u mapu `data/pdf/`, koju Git preskače.
Za 2021. do 2023. uz godišnje izvješće uzima se i zasebno nefinancijsko izvješće iste institucije. Poveznica na svako izvješće nalazi se u stupcu `url` datoteke `reports.csv`.

Oznake u `sentences.csv` su vlastite i ručno označene (vidi `docs/codebook.md` i dnevnik odluka u glavnom README-u).

| Datoteka | Sadržaj |
|---|---|
| `institutions.csv` | `institution_id, name, sector, country, parent_group, listed` |
| `reports.csv` | `report_id, institution_id, year, source_type, has_sustainability, url, pages, n_sentences, n_candidates` |
| `rejected_hits.csv` | `report_id, page, line_text, keyword_hit, reason` (odbačeni pogoci za ručni pregled) |
| `sentences.csv` | `sentence_id, report_id, institution_id, sector, country, year, page, prev_sentence, sentence, next_sentence, keyword_hit, label_vrsta, label_podrucje, upravljanje_konkretno, split, label_vrsta_pass2, note` |

Vrijednosti u `institutions.csv`: `sector` je `banka` ili `osiguratelj`, `country` je dvoslovna oznaka države sjedišta, `parent_group` je vlasnička grupa (za samostalnu instituciju ona sama), `listed` je `da` ili `ne`.

## Izvori izvješća

Stanje poveznica: 17. 11. 2026. Poveznica vodi na arhivu godišnjih izvješća institucije. Oznaka (?) znači da adresa polazne stranice nije potvrđena i treba je provjeriti klikom.

### Banke

| institution_id | Arhiva izvješća | Napomena |
|---|---|---|
| unicredit | https://www.unicreditgroup.eu/en/investors/annual-report.html | Izvješća o održivosti do 2023. zasebno: https://www.unicreditgroup.eu/en/esg-and-sustainability/sustainability-reporting.html |
| intesa | https://group.intesasanpaolo.com/en/investor-relations/financial-reports | Do 2023. zasebna Consolidated Non-financial Statement |
| santander | https://www.santander.com/en/shareholders-and-investors/financial-and-economic-information | Odjeljak Annual Report |
| bbva | https://shareholdersandinvestors.bbva.com/financials/financial-reports/ | |
| bnpparibas | https://invest.bnpparibas/en/search/reports/documents/financial-reports | Dokument se zove Universal Registration Document and Annual Financial Report |
| socgen | https://investors.societegenerale.com/en/financial-and-non-financial-information/regulated-information | Universal Registration Document. Godina u nazivu je godina objave (URD 2022 pokriva poslovnu godinu 2021.) |
| ing | https://www.ing.com/investors/financial-performance/annual-reports | |
| deutschebank | https://investor-relations.db.com/reports-and-events/annual-reports | Zasebni Non-Financial Report za 2021. do 2023. na istoj stranici |
| erste | https://www.erstegroup.com/en/investors/reports | Nefinancijsko izvješće 2021. do 2023. dio je godišnjeg izvješća |
| rbi | https://www.rbinternational.com/en/investors.html | Izbornik Results & Reports, zatim Annual Reports |
| kbc | https://www.kbc.com/en/investor-relations/reports/annual-reports.html | Zasebni Sustainability Report |
| nordea | https://www.nordea.com/en/investors/group-annual-reports | |
| danske | https://danskebank.com/IR | Izbornik Investor Relations, zatim Reports |
| otp | https://www.otpgroup.info/investor-relations/reports/annual | Zasebna izvješća o održivosti u odjeljku Sustainability reports |
| nlb | https://www.nlbgroup.com/int-en/investor-relations/financial-reports | Zasebni Sustainability Report (2021., 2023.) |

### Osiguratelji

| institution_id | Arhiva izvješća | Napomena |
|---|---|---|
| allianz | https://www.allianz.com/en/investor_relations/results-reports/annual-reports.html | Starije godine: https://www.allianz.com/en/investor_relations/results-reports/annual-reports/annual-report-archive.html. Zasebni Sustainability Report |
| axa | https://www.axa.com/en/investor/regulated-information-annual-financial-report | Dokument se zove Universal Registration Document (Annual Report) |
| generali | https://www.generali.com/investors/reports-and-presentations/report-archive | Dokument se zove Annual Integrated Report and Consolidated Financial Statements |
| munichre | https://www.munichre.com/en/company/investors/reports-and-presentations.html | Odjeljak Results & Reports |
| talanx | https://www.talanx.com/en/investor_relations/reporting | Group Annual Report |
| nngroup | https://www.nn-group.com/investors/annual-reports | |
| asr | https://www.asrnl.com/investor-relations/annual-reports | |
| ageas | https://www.ageas.com/en/annual-report-2025 | Svaka godina ima svoju stranicu (annual-report-2024; starije reporting2023.ageas.com) |
| mapfre | https://www.mapfre.com/en/sustainability/annual-reports/ | Dokumenti: Integrated Report te Consolidated Annual Accounts and Management Report |
| vig | https://group.vig/en/investor-relations/ | Odjeljak Downloads. Zasebni Sustainability Report do 2023. |
| uniqa | https://www.uniqagroup.com/grp/investor-relations/publications/reports-presentations.en.html | Dokumenti: Group Report i Annual Financial Report |
| sampo | https://www.sampo.com/investors/financial-information/annual-reports/ | Glavni dokument: Board of Directors' Report and Financial Statements. Zasebni Sustainability Report do 2023. |
| pzu | https://www.pzu.pl/en/investor-relations/reports | Dokument se zove Management Board's report on the activity of the PZU Group and PZU SA. Zasebni Non-financial report do 2023. |
| triglav | https://www.triglav.eu/en/investors/actual/financial-reports | |
| tryg | https://tryg.com/en/downloads | Svaka godina ima svoju stranicu (downloads-2021 do downloads-2025). Zasebni Corporate Responsibility ili Sustainability Report |
