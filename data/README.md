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
