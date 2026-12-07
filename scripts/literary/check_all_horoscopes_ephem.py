import os
import sqlite3, re

d4 = sqlite3.connect(r'.\dclp_lit_index.sqlite')
d3 = sqlite3.connect(r'corpus_index.sqlite')

print("=== Dioscurides MM τεθαλασσωμένος check ===")
for r in d4.execute("""
    SELECT w.author, w.title, c.ref_cite, c.norm_greek
    FROM lit_chunks c JOIN lit_works w ON w.work_id=c.work_id
    WHERE w.author LIKE '%Dios%' AND c.norm_greek LIKE '%τεθαλασσω%'
"""):
    print(" ", r[0], "|", r[1], "|", r[2], "::", r[3])

# Also check Oribasius/Aetius/Paul/Galen/Athenaeus/Aristotle on τεθαλασσωμένος + δυσουρ/βλιτ
for q in ['"τεθαλασσω*"', '"βλιτο*" AND "κολοκυντ*"', '"υποχονδρι*" AND "δυσουρ*"']:
    rows = d4.execute("""
        SELECT w.author, w.title, c.ref_cite, substr(c.norm_greek,1,240)
        FROM lit_chunks_fts f JOIN lit_chunks c ON c.chunk_id=f.rowid JOIN lit_works w ON w.work_id=c.work_id
        WHERE lit_chunks_fts MATCH ? LIMIT 8
    """, (q,)).fetchall()
    print(f"\nFTS {q} -> {len(rows)}+")
    for r in rows:
        print(" ", r)

# Check ALL horoscopes across DCLP + DDB with broad/missing/uncertain dates
print("\n=== ALL HOROSCOPES / PLANETARY TEXTS IN DCLP + DDB WITH SPAN > 5 OR MISSING/UNCERTAIN DATE ===")
for src, conn, sql in [
    ('DCLP', d4, "SELECT dclp_id, dclp_hybrid, title, orig_date_text, date_not_before, date_not_after, diplomatic_text FROM dclp_texts WHERE norm_greek LIKE '%ωροσκοπ%' OR (norm_greek LIKE '%κρονοσ%' AND norm_greek LIKE '%αρησ%')"),
    ('DDB', d3, "SELECT t.tm_id, t.ddb_hybrid, coalesce(h.title, t.edition_title), h.orig_date_text, h.date_not_before, h.date_not_after, t.raw_diplomatic FROM texts t LEFT JOIN hgv_meta h ON h.tm_id=t.tm_id WHERE t.norm_greek LIKE '%ωροσκοπ%' OR (t.norm_greek LIKE '%κρονοσ%' AND t.norm_greek LIKE '%αρησ%')")
]:
    rows = conn.execute(sql).fetchall()
    print(f"\n{src} total astro/horoscope rows = {len(rows)}")
    for r in rows:
        did, hyb, tit, dt, nb, na, dip = r
        span = 999
        if nb is not None and na is not None:
            try: span = int(na) - int(nb)
            except: pass
        # Print any without exact single-year span or with '?' in date
        if span > 2 or '?' in (dt or '') or not (dt or '').strip():
            prev = (dip or '').replace('\n', ' | ')[:220]
            print(f"  [{src}] {did} ({hyb}) | {tit} | dt='{(dt or '').strip()}' ({nb}..{na}) :: {prev}")
