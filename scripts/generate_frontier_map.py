import os
import json
import sqlite3
from collections import Counter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "corpus_index.sqlite")
OUT_PATH = os.path.join(BASE_DIR, "notes/corpus_overview.md")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

cur.execute("SELECT COUNT(*) FROM texts")
n_texts = cur.fetchone()[0]

cur.execute("SELECT COUNT(DISTINCT tm_id) FROM texts WHERE tm_id != ''")
n_tm_texts = cur.fetchone()[0]

cur.execute("SELECT COUNT(*) FROM hgv_meta")
n_hgv = cur.fetchone()[0]

cur.execute("SELECT COUNT(*) FROM apis_meta")
n_apis = cur.fetchone()[0]

cur.execute("SELECT COUNT(*) FROM translations")
n_trans = cur.fetchone()[0]

cur.execute("SELECT COUNT(*) FROM known_links")
n_links = cur.fetchone()[0]

cur.execute("SELECT link_type, COUNT(*) FROM known_links GROUP BY link_type")
link_types = cur.fetchall()

cur.execute("SELECT collection, COUNT(*) as c FROM texts GROUP BY collection ORDER BY c DESC LIMIT 25")
top_cols = cur.fetchall()

cur.execute("SELECT COUNT(*) FROM hgv_meta WHERE date_not_before IS NULL OR date_not_after IS NULL")
n_undated = cur.fetchone()[0]

cur.execute("SELECT COUNT(*) FROM hgv_meta WHERE date_span >= 75")
n_vague = cur.fetchone()[0]

cur.execute("SELECT COUNT(*) FROM hgv_meta WHERE provenance = '' OR provenance LIKE '%unbekannt%' OR orig_place LIKE '%unbekannt%' OR orig_place = ''")
n_unprov = cur.fetchone()[0]

# Compute proper noun DF across all texts
pn_df = Counter()
tok_df = Counter()
cur.execute("SELECT proper_nouns, norm_greek FROM texts")
for pn_json, norm in cur.fetchall():
    if pn_json:
        for pn in set(json.loads(pn_json)):
            pn_df[pn] += 1
    if norm:
        for tok in set(norm.split()):
            if len(tok) >= 4:
                tok_df[tok] += 1

# Store token DF in SQLite for fast track scripts!
cur.execute("DROP TABLE IF EXISTS token_df")
cur.execute("CREATE TABLE token_df (token TEXT PRIMARY KEY, df INTEGER, is_proper INTEGER)")
df_rows = []
all_toks = set(tok_df.keys()) | set(pn_df.keys())
for t in all_toks:
    df_rows.append((t, max(tok_df.get(t, 0), pn_df.get(t, 0)), 1 if t in pn_df else 0))
cur.executemany("INSERT INTO token_df VALUES (?,?,?)", df_rows)
cur.execute("CREATE INDEX idx_tok_df ON token_df(df)")
conn.commit()
conn.close()

# Disk usage
total_bytes = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(BASE_DIR) for f in fs)
db_bytes = os.path.getsize(DB_PATH)

lines = [
    "# Seshat Papyrology - Frontier Map",
    "",
    "## 1. Corpus Inventory (`idp.data` -> `corpus_index.sqlite`)",
    f"- **DDbDP Documentary Texts (`texts`):** {n_texts:,} ({n_tm_texts:,} unique TM IDs)",
    f"- **HGV Metadata Records (`hgv_meta`):** {n_hgv:,}",
    f"- **APIS Records (`apis_meta`):** {n_apis:,}",
    f"- **HGV Translations (`translations`):** {n_trans:,}",
    f"- **Extracted Known Links (`known_links`):** {n_links:,}",
    f"- **Database Size:** {db_bytes / 1024**2:.1f} MB | **Total `Seshat/v3` Disk Usage:** {total_bytes / 1024**3:.2f} GB (limit: 8.0 GB)",
    "",
    "### Known Links Breakdown",
]
for lt, cnt in link_types:
    lines.append(f"- `{lt}`: {cnt:,}")

lines += [
    "",
    "## 2. Re-Dating & Re-Provenancing Opportunity Surface",
    f"- **Undated HGV records (`date_not_before` or `date_not_after` NULL):** {n_undated:,}",
    f"- **Vaguely dated HGV records (`date_span >= 75` years):** {n_vague:,}",
    f"- **Unprovenanced / `unbekannt` HGV records:** {n_unprov:,}",
    "",
    "## 3. Top 25 Collections by Document Count",
    "| Collection | Texts |",
    "|---|---:|",
]
for col, cnt in top_cols:
    lines.append(f"| `{col}` | {cnt:,} |")

lines += [
    "",
    "## 4. Baseline Proper-Noun & Token Frequency (Anti-Homonymy Calibration)",
    f"- **Distinct normalized proper nouns (`len >= 3`):** {len(pn_df):,}",
    f"- **Distinct normalized tokens (`len >= 4`):** {len(tok_df):,}",
    "",
    "### Top 25 Most Frequent Proper Nouns (Stoplist Candidates)",
    "| Proper Noun | Doc Freq (DF) |",
    "|---|---:|",
]
for pn, df in pn_df.most_common(25):
    lines.append(f"| `{pn}` | {df:,} |")

with open(OUT_PATH, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("Generated notes/corpus_overview.md successfully!")
