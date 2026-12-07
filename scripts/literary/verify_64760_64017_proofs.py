import os
import sqlite3, re

d4 = sqlite3.connect(r'.\dclp_lit_index.sqlite')
d3 = sqlite3.connect(r'corpus_index.sqlite')

# Compute exact empirical DF across DCLP (14,849), DDB (67,965), LitChunks (1,348,117)
dclp_n = d4.execute("SELECT COUNT(*) FROM dclp_texts").fetchone()[0]
ddb_n = d3.execute("SELECT COUNT(*) FROM texts").fetchone()[0]
lit_n = d4.execute("SELECT COUNT(*) FROM lit_chunks").fetchone()[0]
lit_w = d4.execute("SELECT COUNT(*) FROM lit_works").fetchone()[0]
print(f"CORPUS COUNTS: DCLP={dclp_n}, DDB={ddb_n}, LIT_WORKS={lit_w}, LIT_CHUNKS={lit_n}")

def count_token_df(tok):
    c_dclp = d4.execute("SELECT COUNT(*) FROM dclp_texts WHERE norm_greek LIKE ?", (f"%{tok}%",)).fetchone()[0]
    c_ddb = d3.execute("SELECT COUNT(*) FROM texts WHERE norm_greek LIKE ?", (f"%{tok}%",)).fetchone()[0]
    c_lit = d4.execute("SELECT df FROM lit_token_df WHERE token=?", (tok,)).fetchone()
    c_lit = c_lit[0] if c_lit else 0
    return c_dclp, c_ddb, c_lit

def fts_cnt(q):
    return d4.execute("SELECT COUNT(*) FROM lit_chunks_fts WHERE lit_chunks_fts MATCH ?", (q,)).fetchone()[0]

print("\n=== DCLP 64760 (P.Oxy. 53 3703) EMPIRICAL PROOF ===")
for t in ['εδημηγορησεν', 'καθελκεσθαι', 'αναστησεται', 'τριηρων', 'νησωι', 'αμφοτερων', 'επραθη']:
    print(f"  tok {t}: DCLP/DDB/LIT =", count_token_df(t))
for q in ['"εδημηγορη*" AND "θηβαι*"', '"νησω" AND "τριηρων"', '"καθελ*" AND "τριηρων"', '"αμφοτερων" AND "τριηρων" AND "νησω"']:
    rows = d4.execute("""
        SELECT w.author, w.title, c.ref_cite
        FROM lit_chunks_fts f JOIN lit_chunks c ON c.chunk_id=f.rowid JOIN lit_works w ON w.work_id=c.work_id
        WHERE lit_chunks_fts MATCH ? LIMIT 10
    """, (q,)).fetchall()
    print(f"  FTS [{q}] -> total={fts_cnt(q)} | samples={rows[:4]}")

# Fetch full Demosthenes 8.71-76
print("\n--- Demosthenes Or. 8.70-76 exact text ---")
for r in d4.execute("""
    SELECT c.chunk_idx, c.ref_cite, c.norm_greek
    FROM lit_chunks c JOIN lit_works w ON w.work_id=c.work_id
    WHERE w.author='Demosthenes' AND w.title LIKE '%Cherson%' AND (c.ref_cite LIKE '%71%' OR c.ref_cite LIKE '%73%' OR c.ref_cite LIKE '%74%' OR c.ref_cite LIKE '%75%')
    ORDER BY c.chunk_idx
"""):
    print(f"  [{r[1]}] {r[2]}")

print("\n=== DCLP 64017 (P.Oxy. 3 468) EMPIRICAL PROOF ===")
for t in ['δυσουριαν', 'υποχονδριον', 'θερμοτατοσ', 'τεθαλασσωμενοσ', 'ευκατεργαστοσ', 'βλιτοσ', 'κολοκυντη', 'ατραφαξισ']:
    print(f"  tok {t}: DCLP/DDB/LIT =", count_token_df(t))
for q in ['"πρωτη των ημερων" AND "θερμο*"', '"τεθαλασσωμεν*" AND "δυσουρ*"', '"τεθαλασσωμενο*" AND "οινο*"', '"υδαρη" AND "θερμοτατοσ"']:
    rows = d4.execute("""
        SELECT w.author, w.title, c.ref_cite
        FROM lit_chunks_fts f JOIN lit_chunks c ON c.chunk_id=f.rowid JOIN lit_works w ON w.work_id=c.work_id
        WHERE lit_chunks_fts MATCH ? LIMIT 10
    """, (q,)).fetchall()
    print(f"  FTS [{q}] -> total={fts_cnt(q)} | samples={rows[:4]}")

print("\n--- Hippocrates Nat. hom. 12 & Galen In Hipp. Nat. hom. 2.12 ---")
for r in d4.execute("""
    SELECT w.author, w.title, c.ref_cite, c.norm_greek
    FROM lit_chunks c JOIN lit_works w ON w.work_id=c.work_id
    WHERE (w.author='Hippocrates' AND w.title LIKE '%natura hominis%' AND c.ref_cite LIKE '%12%')
       OR (w.author='Galen' AND w.title LIKE '%natura hominis%' AND c.ref_cite LIKE '%12%')
       OR (w.author LIKE '%Dioscorides%' AND c.ref_cite LIKE '%5 /%' AND c.norm_greek LIKE '%τεθαλασσω%')
    ORDER BY w.author, c.chunk_idx
"""):
    print(f"  {r[0]} | {r[1]} | [{r[2]}] {r[3]}")
