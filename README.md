# Seshat Papyrology: Cross-Collection Concordances in `papyri/idp.data`

**Author:** Andrei Tsygankov  
**Code License:** MIT (`scripts/`)  
**Text, Plates & Data License:** CC BY 4.0 (`studies/`, `notes/`, `submissions/`, `plates/`, `data/`)  
**Source Corpus:** [`papyri/idp.data`](https://github.com/papyri/idp.data) (67,965 documentary texts from DDbDP, HGV, and APIS)

---

## Overview

Digital papyrology already gives us clean EpiDoc XML transcriptions for nearly 68,000 Greek and Latin documentary texts from Egypt, yet cross-references between older editions remain uneven. Duplicate publications still sit under separate Trismegistos numbers, ostraca split across nineteenth- and twentieth-century museum acquisitions lack shared provenance tags, and personal dossiers remain ungrouped outside formal archive lists.

This repository holds a set of Python indexing and lexical-matching tools built to search for unrecorded cross-collection links across all 67,965 texts in `papyri/idp.data`, paired with manual philological and bibliographic verification. Three specific findings survived manual checking against `HGV_meta_EpiDoc`, the *Berichtigungsliste* (BL) concordances, Trismegistos, Papyri.info, PapPal, and BerlPap.

---

## Summary of Findings

1. **Unrecognized Parallel or Duplicate Wine Order (`SB I 4905` / `Stud.Pal. VIII 1110`)**  
   `SB I 4905` (= `SB I 5296`, `Louvre AF 6580`, TM 33947) and `Stud.Pal. VIII 1110` (TM 38052) preserve the exact same five-line Byzantine delivery order from Kosmas for six *kouria* of wine issued to the bath attendant Gerontios. Neither HGV record mentions the other. Comparing the two editions restores `[οἰνοπράτῃ]` in `SB I 4905` line 1 and `Θ[ετουοῖ]` / `Γ[εροντίῳ]` in `Stud.Pal. VIII 1110` lines 1 to 2, while narrowing `SB I 4905` from `IV-VII` to `VI-VII`. See [Study 1](studies/01_sb1_4905_spp8_1110.md).

2. **Tiberian Tax-Collector Dossier of Psemenophis son of Pikos (Thebes, 25 to 32 CE)**  
   Across all 67,965 DDbDP texts, `Ψεμενῶφις Πικῶτος` under Tiberius appears in six ostraca split across Oxford (`O.Bodl. II 1049, 1050, 1978`), Cambridge (`O.Camb. 52`, TM 73531), Toronto (`O.Ont.Mus. II 78`, TM 75095), and Tait's minor ostraca (`O.Minor A 2`, TM 74985). Two of these (`O.Camb. 52` and `O.Minor A 2`) are still listed as `unbekannt` in HGV and can be assigned to Thebes, while `O.Ont.Mus. II 78` can be narrowed from `14-37 CE` to `ca. 29-32 CE`. See [Study 2](studies/02_psemenophis_pikos_dossier.md).

3. **Onomastic-Cluster Provenance Note for `BGU II 533` (`P.Berol. 7105 Ro`, TM 28176)**  
   HGV currently places `BGU II 533` broadly in the `Arsinoites`, `II`, linking it by its verso (`BGU I 175`) to Soknopaiou Nesos. Because `BGU I 175` was copied *ek bibliothekes demosion logon* (the central nome archive, which routinely reused discarded rolls from other districts), the verso does not fix the recto's village. Meanwhile, `BGU II 533` concentrates three rare Arsinoite names (`Πιῶλις`, `Ἀβίλλας`, `Ἰσχυριαίνη`, each in 7 to 25 texts corpus-wide) that cluster strongly in the Syron Kome / Ptolemais Hormu registers of Petaus (`P.Petaus`, 182 to 187 CE) and do not occur at Soknopaiou Nesos. See [Study 3](studies/03_bgu2_533_petaus_cluster.md).

A candid assessment of certainty levels, caveats, and false positives caught during verification is documented in [Evaluation Notes](studies/evaluation_notes.md) and [Excluded Parallels](notes/excluded_parallels.md).

---

## Comparison Figures

### Parallel Text Comparison: `SB I 4905` and `Stud.Pal. VIII 1110`
![Parallel comparison of SB I 4905 and Stud.Pal. VIII 1110](plates/plate1_sb4905_spp1110.png)

### Tiberian Ostraca Timeline and Corpus Document Frequencies
![Tiberian dossier timeline and corpus rarity](plates/plate2_dossier_and_rarity.png)

---

## Repository Contents

```text
seshat-papyrology/
├── README.md
├── CITATION.cff
├── LICENSE
├── requirements.txt
├── studies/              # Detailed philological notes and certainty review
├── notes/                # Corpus stats, methodology, and excluded candidates
├── submissions/          # Draft edits for Papyri.info (Leiden+), HGV email, and TM
├── plates/               # Comparison figures
├── data/                 # Shortlists and filtered candidate tables (CSV/JSON)
└── scripts/              # Indexing, calibration, and search scripts
```

---

## Reproducing the Index and Search

The upstream `papyri/idp.data` repository (~2.1 GB) and the generated `corpus_index.sqlite` database (~281 MB) are omitted from git. To rebuild everything locally:

```bash
pip install -r requirements.txt
git clone --depth 1 https://github.com/papyri/idp.data.git idp_data

python scripts/build_corpus_db.py
python scripts/generate_frontier_map.py
python scripts/calibrate_v2.py
python scripts/run_discovery_sweep.py
python scripts/find_unlinked_parallels.py
python scripts/rank_clean_discoveries.py
```

---

## Citation

```bibtex
@misc{tsygankov2026seshat,
  author       = {Tsygankov, Andrei},
  title        = {Seshat Papyrology: Cross-Collection Concordances and Dossier Notes across papyri/idp.data},
  year         = {2026},
  howpublished = {\url{https://github.com/TheExotech/seshat-papyrology}}
}
```
