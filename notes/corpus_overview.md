# Corpus Overview and Baseline Statistics

## 1. Documentary Corpus (`DDbDP` / `HGV` / `APIS`)
- **DDbDP Documentary Texts:** 67,965 (66,281 unique Trismegistos IDs)
- **HGV Metadata Records:** 68,025
- **APIS Records:** 38,522
- **HGV Translations:** 8,000
- **Pre-existing Cross-Links Extracted from Metadata:** 13,837 (`same_archive_hgv`: 13,150; `same_inv_no`: 661; `hgv_tm_ref`: 26)
- **Metadata Gaps:** 2,711 undated HGV records; 24,565 broadly dated (`date_span >= 75` years); 10,816 unprovenanced (`unbekannt`).

## 2. Literary and Paraliterary Corpus (`DCLP` + Greek Literary Editions)
- **DCLP XML Files Indexed:** 14,843
  - Texts with Greek edition text (`ink_word_count > 0`): 2,196
  - Texts with `>= 10` ink words: 2,070
  - Texts without `ancientEdition` tag and `>= 10` ink words: 901 (893 marked unidentified)
  - `LDAB` IDs: 14,741 | `MP3` IDs: 6,745
- **Greek Literary Editions (`First1KGreek` + `canonical-greekLit`):**
  - `First1KGreek`: 1,126 works (23,181,425 words)
  - `canonical-greekLit`: 814 works (10,545,954 words)
  - **Combined:** 1,940 editions, 33,727,379 words, indexed as 1,348,117 overlapping 50-word sliding chunks (stride 25) with FTS5 full-text search.
- **Stoplist Calibration:** Tokens exceeding 124,000 chunk occurrences across the 1.35M literary chunks (`καί`, `δέ`, `τό`, `τῶν`, `τοῦ`, `τήν`, `ἤ`, `γάρ`, `μέν`, `ἐν`, etc.) and common documentary boilerplate/names were excluded before similarity scoring.
