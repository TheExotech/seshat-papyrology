import os
import sqlite3, re, json
from collections import defaultdict

d = sqlite3.connect(r'.\dclp_lit_index.sqlite')

# Find torn-edge candidates:
# 1. Extract right-broken edge words (word at end of line before a lost gap or line-break without space)
# 2. Extract left-broken edge words (word fragment right after a lost gap at start of line)
# Wait: better yet, look at ink_gapped / diplomatic_text per line!
# In DCLP diplomatic_text, lost gaps appear as '[...]' or '[...][...]' and hyphenated breaks as '-[\w]' or line ends.
rows = d.execute("""
    SELECT dclp_id, tm_id, ldab_id, dclp_hybrid, title, authors, orig_date_text, orig_place, inv_no, related_tms, biblio_refs, diplomatic_text, norm_greek, ink_word_count
    FROM dclp_texts
    WHERE ink_word_count BETWEEN 8 AND 600
      AND (authors IS NULL OR authors = '')
""").fetchall()

print(f"Loaded {len(rows)} unauthored DCLP fragments (8..600w)")

import unicodedata
def norm(s):
    s = unicodedata.normalize('NFD', s or '')
    out = []
    for c in s:
        if unicodedata.category(c) == 'Mn': continue
        ch = c.lower()
        if ch == 'ς': ch = 'σ'
        if 'α' <= ch <= 'ω':
            out.append(ch)
    return ''.join(out)

# Also load all DCLP lit_token_df or compute DF across DCLP
df = defaultdict(int)
dclp_toks = {}
left_broken = {}   # id -> list of (line_idx, norm_frag, orig_line)
right_broken = {}  # id -> list of (line_idx, norm_frag, orig_line)
meta = {}

for r in rows:
    did, tm, ldab, hyb, title, auth, dt, pl, inv, rel, bib, dip, ng, wc = r
    meta[did] = r
    toks = set((ng or '').split())
    dclp_toks[did] = toks
    for t in toks:
        if len(t) >= 4:
            df[t] += 1
    lines = [ln.strip() for ln in (dip or '').splitlines() if ln.strip()]
    lb, rb = [], []
    for li, ln in enumerate(lines):
        # Right broken: ends with '[...]' preceded immediately by Greek letters (e.g. 'αποδ[...]' or 'απο[...][...]')
        m_r = re.search(r'([\u0370-\u03ff\u1f00-\u1fff]{2,})\[\.\.\.\]$', ln)
        if m_r:
            nf = norm(m_r.group(1))
            if len(nf) >= 3:
                rb.append((li, nf, ln))
        # Left broken: starts with '[...]' followed immediately by Greek letters (e.g. '[...]ομεθα')
        m_l = re.match(r'^\[\.\.\.\]([\u0370-\u03ff\u1f00-\u1fff]{2,})', ln)
        if m_l:
            nf = norm(m_l.group(1))
            if len(nf) >= 3:
                lb.append((li, nf, ln))
    if lb: left_broken[did] = lb
    if rb: right_broken[did] = rb

print(f"Fragments with right-broken edges: {len(right_broken)}, left-broken edges: {len(left_broken)}")

# Check against known Greek lexicon words (any token in lit_token_df with len >= 7 and df_lit <= 500)
vocab = set()
for tok, ldf in d.execute("SELECT token, df FROM lit_token_df WHERE length(token) >= 7 AND df BETWEEN 2 AND 1500"):
    vocab.add(tok)
# Also add DCLP tokens len >= 7
for t, cnt in df.items():
    if len(t) >= 7:
        vocab.add(t)

print(f"Target rare/medium vocabulary (len>=7): {len(vocab)}")

# Build prefix->words and suffix->words maps on vocab (len 3..6)
pref_map = defaultdict(list)
suff_map = defaultdict(list)
for w in vocab:
    for k in range(3, min(7, len(w)-2)):
        pref_map[w[:k]].append(w)
        suff_map[w[-k:]].append(w)

# For each right-broken (da) -> possible completions, and intersect with left-broken (db) across sliding line offset!
# Map suffix -> [(db, li, suff)]
lb_by_suff = defaultdict(list)
for db, lbs in left_broken.items():
    for li, sf, ln in lbs:
        lb_by_suff[sf].append((db, li, ln))

pair_matches = defaultdict(list)
for da, rbs in right_broken.items():
    for li_a, pf, ln_a in rbs:
        if pf not in pref_map: continue
        cand_words = pref_map[pf]
        # only look for exact concatenation pf + sf == w where len(w) >= 8 and pf+sf both >= 3
        for w in cand_words:
            if len(w) < 8: continue
            sf = w[len(pf):]
            if len(sf) >= 3 and sf in lb_by_suff:
                for db, li_b, ln_b in lb_by_suff[sf]:
                    if da == db: continue
                    # skip already linked
                    ma, mb = meta[da], meta[db]
                    if (ma[1] and mb[1] and ma[1] == mb[1]) or (ma[2] and mb[2] and ma[2] == mb[2]):
                        continue
                    rel_a, rel_b = (ma[9] or ''), (mb[9] or '')
                    bib_a, bib_b = (ma[10] or ''), (mb[10] or '')
                    if da in rel_b or db in rel_a or da in bib_b or db in bib_a:
                        continue
                    pair_matches[(da, db)].append((li_a, li_b, f"{pf}+{sf}->{w}", ln_a, ln_b))

# Score pairs that have MULTIPLE aligned line joins at a consistent vertical offset (li_a - li_b) OR same museum/century + rare shared vocabulary!
scored = []
for (da, db), joins in pair_matches.items():
    # find best vertical shift delta = li_a - li_b
    by_delta = defaultdict(list)
    for la, lb, wj, lna, lnb in joins:
        by_delta[la - lb].append((la, lb, wj, lna, lnb))
    best_delta, best_joins = max(by_delta.items(), key=lambda kv: len(kv[1]))
    # require >= 2 aligned broken-word joins at same/adjacent delta (+-1 line), OR 1 rare join (>=10 letters) + shared rare word
    adj_joins = [j for dlt in (best_delta-1, best_delta, best_delta+1) for j in by_delta.get(dlt, [])]
    shared = [t for t in (dclp_toks[da] & dclp_toks[db]) if len(t) >= 5 and df.get(t, 999) <= 25]
    # de-duplicate join words
    u_words = set(j[2] for j in adj_joins)
    if len(u_words) >= 2 or (len(u_words) >= 1 and len(shared) >= 2):
        sc = len(u_words) * 25.0 + sum(10.0 / max(1, df.get(s, 1)) for s in shared)
        ma, mb = meta[da], meta[db]
        scored.append({
            'score': round(sc, 2),
            'da': da, 'hyb_a': ma[3], 'title_a': ma[4], 'dt_a': ma[6], 'inv_a': (ma[8] or '').replace('\n',' '),
            'db': db, 'hyb_b': mb[3], 'title_b': mb[4], 'dt_b': mb[6], 'inv_b': (mb[8] or '').replace('\n',' '),
            'delta': best_delta,
            'joins': [(j[0], j[1], j[2], j[3][:50], j[4][:50]) for j in adj_joins[:8]],
            'shared_rare': shared[:10]
        })

scored.sort(key=lambda x: -x['score'])
json.dump(scored[:200], open(r'.\CANDIDATES_TRACK2_TORN.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
with open(r'.\scratch\audit_t2_torn.txt', 'w', encoding='utf-8') as f:
    f.write(f"TORN-EDGE ALIGNED JOINS FOUND: {len(scored)}\n\n")
    for i, c in enumerate(scored[:80], 1):
        f.write(f"[TORN #{i} sc={c['score']} delta={c['delta']}] {c['da']} ({c['hyb_a']}, {c['dt_a']}) <-> {c['db']} ({c['hyb_b']}, {c['dt_b']})\n")
        f.write(f"   INV: {c['inv_a'][:45]} <> {c['inv_b'][:45]}\n")
        f.write(f"   SHD: {c['shared_rare']}\n")
        for j in c['joins']:
            f.write(f"   L{j[0]}/L{j[1]} {j[2]} :: '{j[3]}' | '{j[4]}'\n")
        f.write("\n")

print(f"DONE torn edges: {len(scored)} hits, saved top 80 to scratch\\audit_t2_torn.txt")
