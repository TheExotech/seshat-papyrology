# Methodology and Calibration Notes

## 1. Indexing (`scripts/build_corpus_db.py`)
All XML files in `DDB_EpiDoc_XML`, `HGV_meta_EpiDoc`, `HGV_trans_EpiDoc`, and `APIS` were parsed using `lxml` into a local SQLite database (`corpus_index.sqlite`, 281 MB). Each document stores:
- A diplomatic transcription preserving line breaks (`[n]`), lacuna markers (`[gap:Nc]`), and editorial supplements (`[...]`), skipping `<reg>` inside `<choice>` so variant spellings are not counted twice.
- A normalized Greek string (NFD-stripped diacritics, lowercased, final sigma normalized) plus an iotacism-folded phonetic form (`ει/ι`, `αι/ε`, `οι/υ`) for fuzzy matching.
- Pre-existing relations extracted from HGV (`<relation>`, shared inventory numbers, archive labels, and commentary cross-references).

## 2. Calibration on Masked Known Links (`scripts/calibrate_v2.py`)
Before screening unlinked pairs, matching weights were tuned on 40 randomly sampled cross-collection pairs already linked in HGV (`known_links`), with those links hidden during retrieval:
- **Baseline (rare unigrams + proper nouns, `df <= 150`):** Recall@Top5 = 5.0%, Recall@Top20 = 30.0%, Recall@Top100 = 47.5%, MRR = 0.055.
- **Tuned (adding rare word bigrams + phonetic normalization + compatible regnal/century bounds):** Recall@Top5 = 15.0%, Recall@Top20 = 37.5%, Recall@Top100 = 52.5%, MRR = 0.069.

## 3. Screening and Manual Verification
High-scoring pairs across different editions (`collection_A != collection_B`) and distinct `TM` IDs were filtered to remove any pair mentioning the partner edition in HGV `commentary` or `other_pubs`. Surviving shortlists were then audited manually:
1. Full diplomatic Greek texts were read side by side to verify syntax, family roles (`X son of Y` vs `Y son of X`), and lacuna lengths.
2. Each candidate pair was checked against Trismegistos, HGV, PapPal, BerlPap, and published literature (*ZPE*, *BASP*, *BL*). Candidates already noted in print or mismatched chronologically were moved to [Excluded Parallels](excluded_parallels.md).
