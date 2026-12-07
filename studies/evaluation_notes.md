# Evaluation Notes and Certainty Review

**Author:** Andrei Tsygankov  
**Checked against:** `DCLP`, `HGV_meta_EpiDoc`, `DDB_EpiDoc_XML`, `Biblio`, Trismegistos (`trismegistos.org`), Papyri.info, CEDOPAL `MP3`, `CPP`, Marganne (1981), *P.Oxy.* III (1903) and LIII (1986) on Archive.org, PapPal.info, BerlPap (`berlpap.smb.museum`), and Louvre online collections (`collections.louvre.fr`).

The six findings in this repository carry distinct certainty tiers and editorial scopes.

---

## Part I: Literary, Medical, and Astronomical Studies (`v2.0.0`)

### 1. `P.Oxy. LIII 3703` (`DCLP 64760`) and Demosthenes, *Or.* 8.73-75 (Study 4)
- **Strength:** High philological certainty for source dependence; important classification caveat.
- **Basis:** Lines 3 to 10 preserve seven consecutive clauses matching Demosthenes *On the Chersonese* (*Or.* 8.73-75) in sequence (`ἐδημηγόρησε`, `[Θη]βαῖοι`, `ἔχοντες ἐν νήσωι`, `τὴν θάλατταν τριήρων`, `καθέλκεσθαι τὰς ναῦς`, `ὑμεῖς ἐκ τῶν ἀμφοτέρων`, `ἐπρά[χ]θη`). Across 33.7 million words of surviving Greek literature, `νησω + τριηρων` returns only 6 chunks, with Demosthenes *Or.* 8.74 as the sole Attic orator match.
- **Caveat:** Seven cumulative divergences (`τί χρήσας` vs `τί χρήσεσθε`, omitted vocative, `ἀναστήσεται` vs `ἀναστάντες ... πορεύσεσθ'`, infinitive `καθέλκεσθαι`, `εἶπέν μοι`, `ἐπράθη`) show this is a late-antique rhetorical paraphrase or school declamation (*melete*), not a straight manuscript copy of *Or.* 8. Even so, it resolves Haslam's line 4 crux (`[Θη]βαῖοι` over `[βέ]βαιοι`) and refutes the Sphacteria hypothesis.

### 2. `P.Oxy. III 468` (`DCLP 64017`) and Hippocrates *De natura hominis* 12 (Study 5)
- **Strength:** High certainty for Hippocratic adaptation and Galenic doctrinal link; doctrinal (not verbatim) parallel for Dioscorides.
- **Basis:** `ἄνθρωπος τῇ πρώτῃ τῶν ἡμερῶν θερμότατος` occurs across 1.35 million Greek chunks only in Hippocrates *Nat. hom.* 12 and Galen *In Hipp. De nat. hom.* 2.12. Crucially, the papyrus transfers the pediatric stone argument to dysuria, converts Ionic `-έων` into Attic `-ῶν`, and omits `τῷ ἐμφύτῳ`, directly instantiating the simplified view Galen 2.12 refutes.
- **Caveat:** Lines 9 to 12 on *tethalassomenos* wine share doctrine and contrast (*purging belly vs unsuitability for urination*) with Dioscorides *MM* 5.6.3 and Galen *In Hipp. De victu acut.* 4.1, 4.3, rather than quoting them verbatim.

### 3. `P.Narm. 2006 22` (`DDB 128764`) Ephemeris Audit (Study 6)
- **Strength:** High mathematical certainty inside `100 BCE - 500 CE` and `"II - III"` (`101-300 CE`).
- **Caveat:** A post-dated `527-12-15..16 CE` near-miss (`Jupiter = 328.38 deg` tropical, `1.62 deg` shy of Pisces) passes only under positive sidereal offsets and sits 227+ years after the `"II - III"` script.

---

## Part II: Documentary Concordances (`v1.0.0`)

### 4. `SB I 4905` (TM 33947) and `Stud.Pal. VIII 1110` (TM 38052) (Study 1)
- **Strength:** Near-certain five-line textual match (`Θετουοῖ` `df = 1/67,965`).
- **Caveat:** Neither `Louvre AF 6580` nor `Stud.Pal. VIII 1110` currently has public museum images online, so physical inspection is needed to decide between a duplicate edition of the same sheet or a twin copy.

### 5. Tiberian Dossier of `Ψεμενῶφις Πικῶτος` (Study 2)
- **Strength:** Solid prosopographical and formulaic lock across six ostraca (`Ψεμενῶφις` in 14/67,965 texts total).
- **Caveat:** *Trismegistos People* (`TM_Per`) is login-gated since 2020, so internal person-ID linking cannot be checked publicly; public HGV and Papyri.info metadata still list `O.Camb. 52` and `O.Minor A 2` as `unbekannt` and date `O.Ont.Mus. II 78` to `14-37 CE`.

### 6. `BGU II 533` (`P.Berol. 7105 Ro`, TM 28176) and `P.Petaus` (Study 3)
- **Strength:** Probabilistic village-cluster attribution (`Πιῶλις` `7/67,965`, `Ἀβίλλας` `7/67,965`, `Ἰσχυριαίνη` `25/67,965`), not a physical join.
- **Self-Correction:** An earlier 1:1 person match between `BGU II 533` l. 7 and `P.Petaus 68` l. 15 was retracted due to generational inversion (son vs father).
