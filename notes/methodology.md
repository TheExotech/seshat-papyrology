# Methodology and Calibration Notes

## 1. Documentary Cross-Indexing (`scripts/build_corpus_db.py`)
All XML files in `DDB_EpiDoc_XML`, `HGV_meta_EpiDoc`, `HGV_trans_EpiDoc`, and `APIS` were parsed with `lxml` into a local SQLite database (`corpus_index.sqlite`), preserving both diplomatic line readings (`[gap:Nc]`, `[...]`) and normalized/iotacism-folded Greek forms (`ει/ι`, `αι/ε`, `οι/υ`), while skipping `<reg>` inside `<choice>`.
- **Calibration (`scripts/calibrate_v2.py`):** Tuned on 40 randomly sampled known cross-collection links with labels hidden: adding rare word bigrams, phonetic folding, and regnal/century bounds raised Recall@Top5 from 5.0% to 15.0% and Recall@Top100 from 47.5% to 52.5%.

## 2. Literary and Astronomical Indexing (`scripts/literary/`)
All 14,843 `DCLP` XMLs and 1,940 editions from `First1KGreek` + `canonical-greekLit` were indexed into `dclp_lit_index.sqlite` with FTS5 (`lit_chunks_fts`), separating actual ink characters from editorial `<supplied>` supplements (`ink_word_count`).
- **Literary Calibration (`scripts/literary/calibrate_track1_v3.py`):** On 44 known surviving-work `DCLP` fragments (22 to 220 ink words, `<supplied>` stripped), Recall@1 = 33/44 (75.0%, or 33/42 = 78.6% single-work), Recall@5 = 35/44 (79.5%), Recall@10 = 36/44 (81.8%).
- **DCLP Cross-Join Calibration (`scripts/literary/calibrate_track2_and_4_v2.py`):** Recall@1 = 24/25 (96.0%) on synthetic torn splits; Recall@10 = 11/20 (55.0%) on real overlapping `DCLP` fragments.
- **Horoscope Solver Calibration (`scripts/literary/calibrate_track4_v3.py`):** `pyephem` configured with `epoch=dt` (true ecliptic of date) recovered the exact historical year on 9/14 known dated benchmark horoscopes.

## 3. Manual Verification Protocol
Every automated lead was audited manually side by side against diplomatic XML text, printed *P.Oxy.* volumes on Archive.org, *Berichtigungsliste* concordances, `MP3`, `CPP`, `LDAB`, Marganne (1981), Trismegistos, and BerlPap. Candidates failing prior-art, homonymy, format, or chronological checks are listed in [Excluded Parallels](excluded_parallels.md).
