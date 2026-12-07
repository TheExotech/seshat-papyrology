# Seshat Papyrology: Cross-Collection Concordances and Literary Identifications in `papyri/idp.data`

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24914266.svg)](https://doi.org/10.5281/zenodo.24914266)

**Author:** Andrei Tsygankov ([ORCID: 0009-0009-5580-494X](https://orcid.org/0009-0009-5580-494X))  
**Archival DOI:** [`10.5281/zenodo.24914266`](https://doi.org/10.5281/zenodo.24914266)  
**Code License:** MIT (`scripts/`)  
**Text, Plates & Data License:** CC BY 4.0 (`studies/`, `notes/`, `submissions/`, `plates/`, `data/`)  
**Upstream Corpora:** [`papyri/idp.data`](https://github.com/papyri/idp.data) (14,843 DCLP literary texts + 67,965 DDbDP documentary texts), [`First1KGreek`](https://github.com/OpenGreekAndLatin/First1KGreek), and [`canonical-greekLit`](https://github.com/PerseusDL/canonical-greekLit)

---

## Overview

Digital papyrology now makes tens of thousands of Greek documentary and paraliterary papyri searchable in EpiDoc XML, yet cross-links between anonymous Oxyrhynchus fragments, classical Greek prose/medical corpora, and scattered museum collections remain incomplete.

This repository brings together computational indexing across **14,843** texts in the Digital Corpus of Literary Papyri (`DCLP`), **67,965** documentary texts in `DDbDP` / `HGV`, and **1,940** surviving Ancient Greek literary editions (**33.7 million words**), followed by manual philological verification against *P.Oxy.* printed editions, *Berichtigungsliste* concordances, Mertens-Pack 3 (`MP3`), LDAB, Trismegistos, and BerlPap.

Six specific findings survived manual verification and falsification checks in the philological and documentary concordance tracks: two previously unattributed Oxyrhynchus literary/medical identifications (`P.Oxy. LIII 3703` and `P.Oxy. III 468`), three cross-collection documentary concordances/dossier reconstructions, and one astronomical verification of an ostracon horoscope from Narmouthis. A seventh cliometric study links `eVolv2k_v4` ice-core volcanic forcing (`300 BCE - 650 CE`) to an institutional regime shift and *abrochia* risk-pricing clauses in Byzantine agricultural land leases.

---

## Summary of Findings

### Part I: Literary and Medical Identifications (`DCLP`)

1. **`P.Oxy. LIII 3703` (`DCLP 64760`, 5th c. CE, `MP3 02548.010`, `CPP 0383`) as a Declamatory Adaptation of Demosthenes, *On the Chersonese* (*Or.* 8.73-75)**  
   Published by M. W. Haslam (1986) solely as *"Rhetorical declamation?"* and linked tentatively by P. J. Parsons to Sphacteria, lines 3 to 10 follow the exact clause sequence of Timotheus' 357 BCE Euboea speech in Demosthenes *Or.* 8.73-75 (`ἐδημηγόρησε`, `[Θη]βαίους ἔχοντες ἐν νήσῳ`, `τὴν θάλατταν τριήρων`, `καθέλκεσθαι τὰς ναῦς`, `ὑμεῖς ἐκ τῶν ἀμφοτέρων`, `ἐπρά[χ]θη`). Seven cumulative wording shifts show that the papyrus is a late-antique rhetorical paraphrase rather than a direct Demosthenes copy (comparable to Hermogenes, *Peri Ideon* 2.7.2), but the alignment settles Haslam's line 4 crux in favor of `[Θη]βαῖοι` (against `[βέ]βαιοι`) and refutes the Sphacteria hypothesis. See [Study 4](studies/04_poxy53_3703_demosthenes.md).

2. **`P.Oxy. III 468` (`DCLP 64017`, 3rd c. CE, `MP3 02360.000`, `Marganne 133`) as an Atticized Adaptation of Hippocrates, *De natura hominis* ch. 12**  
   Cataloged since Grenfell and Hunt (1903) simply as an anonymous medical fragment on dysuria, lines 1 to 6 adapt Hippocrates' pediatric bladder-stone etiology (*Nat. hom.* 12) to pediatric dysuria and render his Ionic maxim into Attic (`ἄνθρωπος τῇ πρώτῃ τῶν ἡμερῶν θερμότατος`). Crucially, the papyrus omits Hippocrates' innate-heat qualifier (`τῷ ἐμφύτῳ`), preserving an independent Roman-period witness to the exact unqualified reading attacked by Galen (*In Hippocratis De natura hominis* 2.12). Lines 9 to 12 on sea-watered wine (`τεθαλασσωμένος`) share the dietetic doctrine of Dioscorides *De materia medica* 5.6.3 and Galen *In Hipp. De victu acut.* 4.1, 4.3. See [Study 5](studies/05_poxy3_468_hippocrates_galen.md).

3. **Ephemeris Falsification of `P.Narm. 2006 22` (`DDB 128764`, 2nd-3rd c. CE)**  
   PyEphem computation across 100 BCE to 500 CE (including the paleographic `101-300 CE` window, minimax error `15.36 deg` on `148-01-01 CE`) yields zero astronomical solutions for `Saturn = Taurus`, `Mars = Leo`, `Mercury = Sagittarius`, and `[Jupiter/Venus/Sun/Moon] = Pisces`, quantitatively confirming Georges Nachtergael's cautious HGV note `Schultext (?)` as a school planetary exercise. See [Study 6](studies/06_pnarm_2006_22_ephemeris.md).

### Part II: Documentary Cross-Collection Concordances (`DDbDP` / `HGV`)

4. **Unrecognized Parallel or Duplicate Wine Order (`SB I 4905` / `Stud.Pal. VIII 1110`)**  
   `SB I 4905` (`Louvre AF 6580`, TM 33947) and `Stud.Pal. VIII 1110` (TM 38052) preserve the same five-line wine-delivery order from Kosmas to Thetouois (`Θετουοῖ`, 1 occurrence in 67,965 texts) for Gerontios *perichytes*. Comparing both restores `οἰν[οπράτῃ]` in `SB I 4905` line 1 and `Θ[ετουοῖ]` / `Γ[εροντίῳ]` in `Stud.Pal. VIII 1110` lines 1 to 2, while narrowing `SB I 4905` from `IV-VII` to `VI-VII`. See [Study 1](studies/01_sb1_4905_spp8_1110.md).

5. **Tiberian Tax-Collector Dossier of Psemenophis son of Pikos (Thebes, 25 to 32 CE)**  
   Collects all six Tiberian ostraca naming `Ψεμενῶφις Πικῶτος` across Oxford (`O.Bodl. II 1049, 1050, 1978`), Cambridge (`O.Camb. 52`, TM 73531), Toronto (`O.Ont.Mus. II 78`, TM 75095), and `O.Minor A 2` (TM 74985), assigning `O.Camb. 52` and `O.Minor A 2` from `unbekannt` to Thebes and narrowing `O.Ont.Mus. II 78` from `14-37 CE` to `ca. 29-32 CE`. See [Study 2](studies/02_psemenophis_pikos_dossier.md).

6. **Onomastic-Cluster Provenance Note for `BGU II 533` (`P.Berol. 7105 Ro`, TM 28176)**  
   Decouples the recto from the Soknopaiou Nesos verso extract (`BGU I 175`, compiled in the central nome *bibliotheke*) and links its rare name cluster (`Πιῶλις`, `Ἀβίλλας`, `Ἰσχυριαίνη`) to Syron Kome / Ptolemais Hormu (`P.Petaus`, `ca. 160-190 CE`). See [Study 3](studies/03_bgu2_533_petaus_cluster.md).

### Part III: Paleoclimate and Cliometrics (`eVolv2k_v4` x `DDbDP` / `HGV`)

7. **Volcanic Forcing, Regime Shift, and *Abrochia* Risk-Pricing in Land Leases (`300 BCE - 650 CE`)**  
   Collides `eVolv2k_v4` stratospheric sulfur injection (`VSSI`) and Buntgen et al. (2021) tree-ring temperatures against `24,627` precisely dated Egyptian documents (`881` `TM`-deduplicated agricultural leases). Whereas major Ptolemaic eruptions (`VSSI >= 10 Tg`) triggered a `-57.0%` drop in surviving papyrus volume, Roman and Byzantine Egypt absorbed major eruptions without volume collapse (`-5.8%`), accompanied by a doubling of agricultural lease shares (`38.2` to `75.6` per `1,000` documents) and a 5.0-fold rise in explicit *abrochia* contingency clauses in Byzantine leases (`9.0%` baseline `26/290` vs. `45.0%` post-eruption `9/20`, Fisher `p = 0.00007`; `Decade + Nome FE` `beta = +0.3007`, `p = 0.01692` year-clustered). Across `1-650 CE` (`N = 762` leases), the effect passes 10,000-iteration circular time-shift permutations (`p = 0.0093` binary; `p = 0.0066` continuous `VSSI`), Southern Hemisphere eruption placebo tests (`0/40 = 0.0%`), and independent tree-ring summer cooling validation (`-0.450 C` vs. `-0.349 C`, `p = 0.0332`). See [Study 7](studies/07_volcanic_abrochia_risk_pricing.md).

For certainty tiers, caveats, and false positives rejected during manual review, see [Evaluation Notes](studies/evaluation_notes.md) and [Excluded Parallels](notes/excluded_parallels.md).

---

## Selected Comparison Plates

### `P.Oxy. LIII 3703` (`DCLP 64760`) and Demosthenes, *Or.* 8.73-75
![P.Oxy. LIII 3703 vs Demosthenes Or. 8.73-75](plates/plate_64760_demosthenes.png)

### `P.Oxy. III 468` (`DCLP 64017`) and Hippocrates / Galen / Dioscorides
![P.Oxy. III 468 vs Hippocrates, Galen, Dioscorides](plates/plate_64017_hippocrates_galen.png)

### `SB I 4905` and `Stud.Pal. VIII 1110`
![Parallel comparison of SB I 4905 and Stud.Pal. VIII 1110](plates/plate1_sb4905_spp1110.png)

### `P.Narm. 2006 22` Ephemeris Audit (1 to 550 CE)
![Ephemeris audit of DDB 128764](plates/plate_128764_ephemeris_refutation.png)

### Volcanic Forcing and *Abrochia* Risk-Pricing in Egyptian Land Leases
![Volcanic forcing and abrochia clauses](plates/plate_volcanic_abrochia_risk_pricing.png)

---

## Repository Contents

```text
seshat-papyrology/
├── README.md
├── CITATION.cff
├── LICENSE
├── requirements.txt
├── studies/              # Seven philological, medical, astronomical, and cliometric studies
├── notes/                # Corpus stats, methodology, and excluded candidates
├── submissions/          # Ready-to-send DCLP, Papyri.info, HGV, TM, and ZPE drafts
├── plates/               # Comparison plates, charts, and Archive.org Plate VI capture
├── data/                 # Shortlists, clean lease/climate tables, and candidate CSV/JSONs
└── scripts/              # Documentary, literary, and paleoclimate verification scripts
```

---

## Reproducing Locally

Large third-party corpora (`papyri/idp.data`, `First1KGreek`, `canonical-greekLit`) and SQLite index files are excluded from git. To rebuild both documentary and literary pipelines locally:

```bash
pip install -r requirements.txt
git clone --depth 1 https://github.com/papyri/idp.data.git idp_data

# Documentary corpus index and search
python scripts/build_corpus_db.py
python scripts/generate_frontier_map.py
python scripts/calibrate_v2.py
python scripts/run_discovery_sweep.py
python scripts/find_unlinked_parallels.py
python scripts/rank_clean_discoveries.py

# Literary DCLP + First1KGreek/Perseus + Horoscope scripts
git clone --depth 1 https://github.com/OpenGreekAndLatin/First1KGreek.git greek_lit/First1KGreek
git clone --depth 1 https://github.com/PerseusDL/canonical-greekLit.git greek_lit/canonical-greekLit
python scripts/literary/build_index.py
python scripts/literary/verify_64760_64017_proofs.py
python scripts/literary/check_all_horoscopes_ephem.py

# Volcanic forcing and abrochia risk-pricing verification (runs directly on data/)
python scripts/climate/verify_volcanic_abrochia.py
```

---

## Citation

```bibtex
@misc{tsygankov2026seshat,
  author       = {Tsygankov, Andrei},
  title        = {Seshat Papyrology: Cross-Collection Concordances and Literary Identifications in papyri/idp.data},
  year         = {2026},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24914266},
  url          = {https://doi.org/10.5281/zenodo.24914266}
}
```
