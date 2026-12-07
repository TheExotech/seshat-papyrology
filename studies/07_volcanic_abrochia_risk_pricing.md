# Study 7: Volcanic Forcing, Regime Shift, and *Abrochia* Risk-Pricing in Ancient Egyptian Land Leases (300 BCE to 650 CE)

## 1. Research Question and Prior Literature

Previous quantitative studies connecting ice-core volcanic eruptions to Nile flood suppression focused primarily on Ptolemaic narrative chronicles, priestly decrees, and state-level instability (`332-30 BCE`; Manning et al. 2017; McConnell et al. 2020), or on localized 2nd- and 3rd-century CE *abrochia* tax declarations in the Fayum (Huebner 2020; Barreiros 2025). By contrast, how private agrarian contracts across Egypt absorbed major stratospheric sulfur injections over the full nine-and-a-half-century span from Ptolemaic to Byzantine rule (`300 BCE - 650 CE`) has not been tested systematically across the complete `papyri/idp.data` documentary corpus.

This study collides the `eVolv2k_v4` ice-core volcanic record (Sigl and Toohey 2024, PANGAEA `10.1594/PANGAEA.971968`) and the Northern Hemisphere summer temperature reconstruction of Buntgen et al. (2021, NOAA Study `33215`) against `24,627` precisely dated Egyptian documents (`date_span <= 2`, `300 BCE - 650 CE`, deduplicated to `66,281` unique Trismegistos `TM` identifiers), including **`881` verified agricultural land leases** (`agr_lease = 1`).

---

## 2. Corpus Deduplication and Strict *Abrochia* Clause Coding

To prevent archive duplication and lexical false positives from inflating econometric estimates, all records follow strict cleaning rules:

1. **`TM` Deduplication:** Multiple HGV/DDbDP entries mapping to the same `TM` identifier are collapsed to a single document (retaining the narrowest `date_span`, then the longest Greek text), excluding non-Egyptian corpora (`Outside_Egypt`, e.g., Dura-Europos, Nessana, Petra).
2. **Strict `abroch_clause` Coding:** Matches explicit Nile flood-risk allocation formulas inside verified agricultural land leases (`agr_lease = 1`, excluding house, workshop, animal, and cancellation texts, as well as state *abrochia* tax-relief petitions). Manual Greek-context inspection confirmed **100% precision** (`12/12` post-`VSSI >= 10 Tg` hits and `30/30` sampled baseline hits). The coding captures both **tenant-abatement clauses** (`τῷ δὲ ἀβρόχῳ ὃ μὴ εἴη τὸ ἥμισυ...`, `8/12` post-eruption hits) and **landlord-rigid clauses** (`ἐν τελείῳ καὶ ἀβροχικῷ` / `ἐπί τε νειλοβρόχου καὶ ἀβρόχου`, `4/12` post-eruption hits).

---

## 3. Macro Regime Shift and Physical Dose-Response

For each historical year `t` (`300 BCE - 650 CE`, skipping astronomical year `0` to match HGV dating), we compute cumulative Northern Hemisphere plus Tropical stratospheric sulfur injection over `[t-2, t]` (`vssi_3yr`) and Southern Hemisphere extratropical injection (`vssi_sh_3yr`) as a physical placebo.

### 3.1 Ptolemaic Volume Contraction vs. Roman/Byzantine Lease Absorption
Measured against a symmetric 17-year flanking baseline (`[-10..-1, +4..+10]`):
- In **Ptolemaic Egypt (`300-31 BCE`, `N = 4` eruptions with `VSSI >= 10 Tg`)**, surviving precisely dated documentary volume contracts sharply following major eruptions (mean log-change `-0.844`, or **`-57.0%`**).
- In **Roman and Byzantine Egypt (`30 BCE - 650 CE`, `N = 8` eruptions with `VSSI >= 10 Tg`)**, aggregate documentary volume remains stable (`-0.060` log units, or **`-5.8%`**), while the share of agricultural land leases among surviving documents nearly doubles from **`38.2` per `1,000`** in baseline years to **`75.6` per `1,000`** in post-eruption `[0..+2]` windows.

### 3.2 Physical Dose-Response and Southern Hemisphere Placebo (`N = 881` Leases)
Across all `881` deduplicated agricultural leases (`300 BCE - 650 CE`), *abrochia* clause prevalence exhibits a threshold response at `VSSI_3yr >= 10 Tg` and zero response to Southern Hemisphere eruptions:

| Volcanic Forcing Bin (`[t-2, t]`) | Leases with *Abrochia* Clause | Total Leases | Share (%) |
| :--- | :---: | :---: | :---: |
| Non-volcanic baseline (`VSSI_3yr < 2.5 Tg`) | `62` | `780` | `7.9%` |
| Moderate NH/Tropical (`2.5 <= VSSI_3yr < 10 Tg`) | `5` | `58` | `8.6%` |
| Large NH/Tropical (`10 <= VSSI_3yr < 20 Tg`) | `6` | `27` | `22.2%` |
| Extreme NH/Tropical (`VSSI_3yr >= 20 Tg`) | `6` | `16` | `37.5%` |
| **Southern Hemisphere Placebo (`SH >= 1.5 Tg`)** | **`0`** | **`40`** | **`0.0%`** |

---

## 4. Fixed-Effects Regressions, Placebos, and Boundary Conditions (`1-650 CE`)

Linear probability models (LPM) on `abroch_clause` over `1-650 CE` (`N = 762` leases) control for `sh_any`, `Nome` fixed effects (grouping nomes with `< 10` leases into `Other`), and either 50-year period or 10-year decade fixed effects, with standard errors clustered by year and by archive:

| Specification (`agr_lease = 1`, `TM`-dedup) | `N` | `beta` (`big10`) | `p` (Year-Clustered) | `p` (Archive-Clustered) |
| :--- | :---: | :---: | :---: | :---: |
| Full `1-650 CE` (`50-yr + Nome FE`) | `762` | `+0.2033` | `0.00386` | `0.00046` |
| Full `1-650 CE` (`Decade + Nome FE`) | `762` | `+0.1805` | `0.01955` | `0.00528` |
| **Byzantine Only (`301-650 CE`, `50-yr + Nome FE`)** | `310` | `+0.3258` | `0.00277` | `0.00517` |
| **Byzantine Only (`301-650 CE`, `Decade + Nome FE`)** | `310` | `+0.3007` | `0.01692` | `0.02516` |
| Exact Single-Year (`date_span = 0`, `50-yr + Nome FE`) | `606` | `+0.2848` | `0.00018` | `0.00004` |
| Drop Dioskoros Archive (`50-yr + Nome FE`) | `717` | `+0.2077` | `0.00457` | `0.00136` |
| Drop `P.Stras.` Collection (`50-yr + Nome FE`) | `729` | `+0.1822` | `0.03023` | `0.00235` |
| Drop `Hermopolites` Nome (`50-yr + Nome FE`) | `577` | `+0.1498` | `0.09399` | `0.00302` |
| *Boundary:* Roman Only (`1-300 CE`) | `452` | `+0.1079` | `0.20966` | `0.05824` |
| *Boundary:* Excl. `536-543 CE` Cluster | `744` | `+0.0996` | `0.20784` | `0.04779` |

- **Byzantine Exact Contrast (`301-650 CE`):** `9/20 (45.0%)` post-`VSSI >= 10 Tg` vs. `26/290 (9.0%)` baseline (one-sided Fisher exact `p = 0.00007`).
- **10,000-Iteration Circular Time-Shift Permutation (`50-yr + Nome FE`):** Preserving the temporal autocorrelation of both the ice-core series and the papyrus corpus yields empirical **`p = 0.0093`** for `big10` and **`p = 0.0066`** for continuous `vssi_3yr`.
- **Independent Tree-Ring Validation (Buntgen et al. 2021, `1-650 CE`):** Leases containing *abrochia* clauses occur in significantly colder Northern Hemisphere summers (`Rmean = -0.450 C`, `N = 64`) than leases without (`-0.349 C`, `N = 698`, Welch `t = -2.17`, `p = 0.0332`).
- **Scope and Boundary Conditions:** The effect is concentrated in **Byzantine Egypt (`301-650 CE`)**, especially around the `536/540 CE` eruptions (`8` of the `9` Byzantine post-eruption hits). Roman Egypt alone (`1-300 CE`) is statistically non-significant (`p = 0.210` year-clustered), and excluding `536-543 CE` leaves `beta = +0.100` (`p = 0.208` year-clustered; `p = 0.048` archive-clustered).

---

## 5. All 12 Verified Post-`VSSI >= 10 Tg` Leases (`1-650 CE`)

1. **`TM 17425`** (`SB X 10533`, `20 Sept 171 CE`, `[169 CE, 14.8 Tg]`): *"ἐὰν δὲ αἴτιόν τι συμβῇ ἢ ἀβροχήσῃ ἀπὸ μέρους παραδεχθῆναί μοι"*
2. **`TM 21969`** (`P.Oxy. XIV 1689`, `24 Sept 266 CE`, Oxyrhynchites, `[266 CE, 21.9 Tg]`): *"ἐὰν δέ τις ὃ μὴ εἴη ἄβροχος γένηται παραδεχθήσεται τοῖς μεμισθωμένοις"*
3. **`TM 23002`** (`29 Nov 266 CE`, Hermopolites, `[266 CE, 21.9 Tg]`): *"ἐὰν δὲ ὃ μὴ γείνοιτο ἀβροχία γένηται ἀπὸ τοῦ ἑξῆς ἔτους ἐπάναγκες ἐπαντλήσω"*
4. **`TM 19776`** (`P.Lond. V 1841`, `10 Sept 536 CE`, Antaiopolites, `[536 CE, 18.8 Tg]`): *"εἰ δὲ ὃ μὴ εἴη ἄβροχος..."*
5. **`TM 22620`** (`P.Grenf. I 56`, `20 Apr 537 CE`, Hermopolites, `[536 CE]`): *"τῷ συμβρόχῳ σίτου ἀρταβῶν εἴκοσι τῷ δὲ ἀβρόχῳ ὃ μὴ εἴη παρέξω ἥμισυ τοῦ προκειμένου φόρου"*
6. **`TM 786141`** (`537 CE`, Oxyrhynchites, `[536 CE]`): *"ἐπί τε νειλοβρόχου καὶ ἀβρόχου"*
7. **`TM 17962`** (`P.Ross.Georg. III 36`, `7 Oct 537 CE`, Antaiopolites, `[536 CE]`): *"ἐπ' ἀποτάκτῳ ἐν τελείῳ καὶ ἀβροχικῷ"*
8. **`TM 36280`** (`8 Oct 538 CE`, Hermopolites, `[536 CE]`): *"τῷ δὲ ἀβρόχῳ τὸ μὴ εἴη ἀλλότριός εἰμι τῆς γεωργίας καὶ τοῦ φόρου"*
9. **`TM 20023`** (`PSI III 188`, `Jan-Apr 540 CE`, Hermopolites, `[536/540 CE]`): *"ἀποτάκτου ἐν τῷ συμβρόχῳ καὶ ἀβρόχῳ"*
10. **`TM 16810`** (`P.Stras. VI 598`, `10 Sept 541 CE`, Hermopolites; HGV notes alternative date `526 CE`, `[540 CE, 31.9 Tg]`): *"καὶ τῷ ἀβρόχῳ τὸ μὴ εἴη τὸ ἥμισυ τοῦ προκειμένου φόρου"*
11. **`TM 18810`** (`P.Stras. V 482`, `Nov-Dec 542 CE`, Hermopolites, `[540 CE]`): *"τῷ δὲ ἀβρόχῳ τὸ μὴ εἴη παρέξω τὸ τρίτον τοῦ προκειμένου φόρου"*
12. **`TM 17287`** (`P.Berl.Zill. 7`, `5 Aug 574 CE`, Oxyrhynchites, `[574 CE, 24.1 Tg]`): *"ἐπί τε νειλοβρόχου καὶ ἀβρόχου"*

---

## 6. Visual Evidence and Reproducibility

- Summary figure: [`plates/plate_volcanic_abrochia_risk_pricing.png`](../plates/plate_volcanic_abrochia_risk_pricing.png)
- Portable verification script: [`scripts/climate/verify_volcanic_abrochia.py`](../scripts/climate/verify_volcanic_abrochia.py)
- Input datasets: [`data/agr_leases_clean.csv`](../data/agr_leases_clean.csv), [`data/annual_doc_counts_clean.csv`](../data/annual_doc_counts_clean.csv), [`data/evolv2k_v4_events.csv`](../data/evolv2k_v4_events.csv), [`data/buentgen2021_rmean.csv`](../data/buentgen2021_rmean.csv)
