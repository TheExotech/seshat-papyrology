# Excluded Parallels and False Positives

Candidates surfaced by automated scoring that were rejected during manual verification against printed editions, HGV/DCLP metadata, external catalogs, or chronological/format checks.

---

## Part I: Literary, Medical, Torn-Edge, and Astronomical Exclusions

- **`DCLP 68949` (`P.Oxy. LXVIII 4640`):** Excluded (already identified). Although DCLP left `authors` blank, *P.Oxy.* LXVIII (2003) already identified the fragment as the hypothesis of Euripides' *Theseus*.
- **`DCLP 69027` (`TM 69027`, BL Pap. 2768):** Excluded (prior art). Although FTS5 surfaced `σκληρότερα + κανθ*` in Pseudo-Galen *Introductio seu medicus* 16, Isabella Andorlini (2004, *Testi medici su papiro*) and the DCLP overview already cite Galen *Praesag. ex puls.* 3.4, Aetius 7.15, Demosthenes Philalethes, and Luiselli (1997).
- **`DCLP 644804` (`TM 644804`):** Excluded (prior art and generic grammatical overlap). Already published by Bagnall & Tallet and Zellmann-Rohrer in *BASP* 52 / *ZPE* 196.
- **`DCLP 130165, 130167, 130168`:** Excluded (already published). *Sortes* ostraca from Dios published by Helene Cuvigny (2010, *Chiron* 40); overlaps reflect generic oracle diction.
- **`DCLP 65739` (`P.Hib. II 189`), `65559` (`P.Schub. 34`), `63839` (`P.Lond.Lit. 170`), `63402` (`P.Cair.Goodsp. 2`), `65075` (`P.Ant. III 124`), `63491` (`P.Heid. I 194`), `64876` (`P.Köln VII 287`), `63216` (`P.Schub. 33`), `63321` (`P.Fay. 311`), `64265` (`P.Bas. II 3`):** Excluded after targeted FTS5 verification showed topical/nomenclature parallels rather than verbatim source dependence.
- **`DCLP 59145` / `64246`, `64260` / `64598`, `171899` / `59448`, `139883` / `64426`, `59970` / `59973` / `119317`:** Excluded for format/century incompatibility (roll vs miniature codex, 3rd vs 5th c. CE) or already recognized attribution (Heliodorus, Plutarch).
- **424 Torn-Edge Prefix/Suffix Alignments (`DCLP 827769` / `65075`, `63101` / `63369`, etc.):** Excluded as coincidental compound-prefix splits (`κατα+`, `προσ+`, `επι+`) across incompatible hands/centuries.
- **`DCLP 102228` / `DDB 26784` (`P.CtYBR inv. 414 Vo`) and `DCLP 91834` / `DDB 29511` (`P.CtYBR inv. 298 Vo`):** Excluded (already co-published in *StudPap* 12, 1973, pp. 7-14; only EpiDoc `<relation>` tags were absent).
- **`DCLP 382545` (`P.Cair.Mich. II 5 / III 7`) / `DDB 27115` (`P.Mich. VIII 505`):** Excluded (distinct opisthographs from the Karanis Sokrates house lot `inv. 4750`, already studied by van Minnen and Sampson).
- **`DCLP 62580` / `DDB 91671`:** Excluded (Platonic adjective `Σωκρατικός` vs personal name *Sokratikos* in *BGU* XIX 2762v).

## Part II: Documentary Exclusions

- **`P.Stras. IV 264` / `P.Oxy. LXXXVI 5565`:** Excluded (connected by Amin Benaissa, *P.Oxy.* LXXXVI, 2022; *Pylon* 1, 2022).
- **`P.Lond. II 254 Vo` / `P.Mich. IV 223`:** Excluded (*ZPE* 186, 2013, pp. 260-262).
- **`P.Mich. V 290` / `PSI VIII 912`; `P.Mich. V 307` / `PSI VIII 914`; `P.Mich. V 282` / `PSI VIII 917`; `P.Mich. VI 422` / `ZPE 106 p. 206`:** Excluded (marked `Duplikat` in HGV).
- **`P.Berl.Frisk 2` / `P.Lond. II 196`:** Excluded (known Drusilla Lawsuit dossier).
- **`ZRG 32 (1911) p. 378` / `SB VI 9298`:** Excluded (already linked in HGV to *SB* I 1010 / *ChLA* XI 486).
- **`P.Mert. I 37` / `P.Oslo II 38`; `BGU I 225` / `P.Grenf. II 55`; `BGU VI 1268` / `P.Hamb. II 188`:** Excluded (Aurelia Tetoueis dossier; Bagnall & Frier census declarations; Tholthis dossier).
- **`P.Eirene IV 34` / `P.Oxy. LX 4068`:** Excluded (*P.Eirene* IV 34, 2016 already identified it as a Severan rescript).
- **`BGU XIX 2787` / `P.Sorb. II 69`:** Excluded (chronological mismatch: `Ἀβδελμελεχ` places `BGU` XIX 2787 after the Arab conquest).
- **Initial 1:1 person-match hypothesis on `BGU II 533` l. 7 and `P.Petaus 68` l. 15:** Retracted due to generational inversion (`Πιῶλις` is the son in `BGU II 533`, but the father in `P.Petaus 68`); only the village onomastic-cluster note was retained (Study 3).
