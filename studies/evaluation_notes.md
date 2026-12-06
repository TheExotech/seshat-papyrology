# Evaluation Notes and Certainty Review

**Author:** Andrei Tsygankov  
**Checked against:** `HGV_meta_EpiDoc`, `DDB_EpiDoc_XML`, `Biblio`, Trismegistos (`trismegistos.org`), Papyri.info, PapPal.info, BerlPap (`berlpap.smb.museum`), and Louvre online collections (`collections.louvre.fr`).

Not all three items carry the same level of certainty, and it helps editors to separate near-certain textual matches from probabilistic inferences.

---

## 1. `SB I 4905` (TM 33947) and `Stud.Pal. VIII 1110` (TM 38052)

- **Strength:** Strongest item in the set (near-certain textual match).
- **Basis:** All five lines share the exact same sender (`Κοσμᾶς`), recipient (`Θετουοῖ` / `Θ[gap:4c]`), beneficiary (`Γε[ροντίῳ]` / `Γ[gap]`), title (`περιχύτῃ τοῦ βαλανείου`), formula (`ἀπὸ συνηθείας`), indiction (`θ`), quantity (`οἴνου κούρια ϛ μόνα`), and month (`Φαμενώθ`). Across 67,965 DDbDP texts, `Θετουοῖ` appears only in `SB I 4905`.
- **Open Question:** Neither `Paris, Louvre AF 6580` nor `Stud.Pal. VIII 1110` currently has digitized photography available in `collections.louvre.fr` or HGV. Because Carl Wessely published Louvre papyri alongside Vienna papyri in *SPP* VIII, checking the physical inventory of `Stud.Pal. VIII 1110` is needed to confirm whether `TM 38052` is a duplicate edition of `Louvre AF 6580` (`TM 33947`) or a second contemporary copy.

---

## 2. Tiberian Dossier of `Ψεμενῶφις Πικῶτος` (25 to 32 CE)

- **Strength:** Solid prosopographical and formulaic link across six ostraca.
- **Basis:** Searching all 67,965 DDbDP texts turns up only 14 occurrences of `Ψεμενῶφις` in total. Six belong to `Ψεμενῶφις Πικῶτος` under Tiberius (`O.Bodl. II 1978`, `O.Camb. 52`, `O.Bodl. II 1049`, `O.Bodl. II 1050`, `O.Minor A 2`, `O.Ont.Mus. II 78`). Four already have a secure Theban provenance, while `O.Camb. 52` (TM 73531) and `O.Minor A 2` (TM 74985) are still listed as `unbekannt` in HGV, and `O.Ont.Mus. II 78` (TM 75095) carries the full reign span `14-37 CE`.
- **Caveat:** *Trismegistos People* (`trismegistos.org/person`) requires an institutional login, so it could not be checked from public records whether an internal `TM_Per` entry already links these attestations. Even if so, public HGV and Papyri.info metadata have not yet been updated for provenance, date narrowing, or archive grouping.

---

## 3. `BGU II 533` (`P.Berol. 7105 Ro`, TM 28176) and the `P.Petaus` Village Cluster

- **Strength:** Probabilistic provenance and date suggestion rather than a physical join.
- **Basis:** In `BGU II 533`, three uncommon names (`Πιῶλις`, `Ἀβίλλας`, `Ἰσχυριαίνη`) co-occur within eight lines alongside `Πετενοῦπις`. Corpus-wide, `Πιῶλις` (7 texts) and `Ἀβίλλας` (7 texts) each appear four times in `P.Petaus` (Syron Kome / Ptolemais Hormu, 182 to 187 CE) and never appear at Soknopaiou Nesos.
- **Self-Correction:** An earlier automated candidate matched `Πιῶλις υἱὸς μητρὸς Ἰσχυριαίνης` (`BGU II 533`, l. 7) directly to `[....]ρ[..] Πιώλεως μη(τρὸς) Ἰσ[χ]υρια[ί]νης` (`P.Petaus 68`, l. 15) as the same person. Manual reading caught the generational inversion (in `BGU II 533` Piolis is the son; in `P.Petaus 68` Piolis is the father), so that 1:1 personal identification was dropped. What remains is a reasonable village-level onomastic link pointing away from Soknopaiou Nesos toward the Herakleides meris.
