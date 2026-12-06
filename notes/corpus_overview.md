# Corpus Overview and Baseline Statistics

**Source:** `papyri/idp.data` (shallow clone indexed into local SQLite)

## 1. Corpus Inventory
- **DDbDP Documentary Texts:** 67,965 (66,281 unique Trismegistos IDs)
- **HGV Metadata Records:** 68,025
- **APIS Records:** 38,522
- **HGV Translations:** 8,000
- **Pre-existing Cross-Links Extracted from Metadata:** 13,837
  - `same_archive_hgv`: 13,150
  - `same_inv_no`: 661
  - `hgv_tm_ref`: 26

## 2. Metadata Gaps Targeted for Cross-Collection Matching
- **Undated HGV records:** 2,711
- **Broadly dated HGV records (`date_span >= 75` years):** 24,565
- **Unprovenanced (`unbekannt`) HGV records:** 10,816

## 3. Largest Documentary Editions in the Index
| Collection | Texts | Collection | Texts |
|---|---:|---|---:|
| `sb` | 8,840 | `psi` | 1,231 |
| `p.oxy` | 3,385 | `t.mom.louvre` | 1,211 |
| `bgu` | 2,788 | `o.mich` | 1,075 |
| `o.bodl` | 2,417 | `o.trim` | 1,050 |
| `stud.pal` | 2,037 | `p.tebt` | 1,038 |
| `cpr` | 1,944 | `p.stras` | 904 |
| `p.lond` | 1,576 | `o.stras` | 898 |
| `o.wilck` | 1,509 | `o.claud` | 875 |
| `o.abu.mina` | 1,381 | `p.cair.zen` | 824 |

## 4. Lexical Calibration
- **Distinct normalized proper-noun tokens (`len >= 3`):** 128,913
- **Distinct normalized word tokens (`len >= 4`):** 271,531
- Standard regnal formulas, months, and high-frequency Roman/Egyptian names (`ἔτους`, `Καίσαρος`, `Αὐρήλιος`, `Σαραπίων`, `Ἡρακλείδης`, `Ὧρος`, etc.) were placed on a dedicated stoplist to prevent false homonym and boilerplate collisions.
