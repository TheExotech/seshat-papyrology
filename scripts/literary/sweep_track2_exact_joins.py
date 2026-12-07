import os
import sqlite3, json, math, re
from collections import defaultdict, Counter

conn = sqlite3.connect(r'.\dclp_lit_index.sqlite')
tok_df = dict(conn.execute("SELECT token, df FROM lit_token_df").fetchall())
N_CHUNKS = 1348117

def skel(w):
    w = w.replace('ει', 'ι').replace('η', 'ι').replace('υ', 'ι').replace('οι', 'ι').replace('υι', 'ι')
    w = w.replace('αι', 'ε').replace('ω', 'ο').replace('ου', 'υ')
    w = re.sub(r'([αεοικλμνπρστ])\1+', r'\1', w)
    return w

rows = conn.execute("""
    SELECT dclp_id, tm_id, ldab_id, dclp_hybrid, title, authors, orig_date_text, inv_no,
           ink_word_count, keywords, diplomatic_text, norm_greek, related_tms, biblio_refs
    FROM dclp_texts
    WHERE edition_lang='grc' AND ink_word_count BETWEEN 10 AND 950
      AND lower(coalesce(dclp_hybrid,'') || ' ' || coalesce(title,'') || ' ' || coalesce(authors,'')) NOT LIKE '%herc%'
      AND lower(coalesce(title,'') || ' ' || coalesce(keywords,'')) NOT LIKE '%bibl%'
      AND lower(coalesce(authors,'')) NOT LIKE '%testament%'
      AND lower(coalesce(authors,'')) NOT LIKE '%homer%'
      AND lower(coalesce(title,'')) NOT LIKE '%iliad%'
      AND lower(coalesce(title,'')) NOT LIKE '%odysse%'
      AND lower(coalesce(title,'')) NOT LIKE '%multiplic%'
      AND lower(coalesce(title,'')) NOT LIKE '%fraction%'
""").fetchall()

print(f"Track 2 Exact Rare-Phrase Pool: {len(rows)} fragments (10-950 words, excl Homer/Bible/Herc)")

# Build inverted index of RARE phonetic 2-grams (non-boilerplate) and RARE content tokens (IDF >= 8.5, len >= 5)
STOP_BOILER = {'δραχμ', 'οβολ', 'κοτυλ', 'τριψ', 'μελι', 'υδατ', 'οινου', 'κροκ', 'ζμυρν', 'σμυρν',
               'αβλανα', 'αβρασαξ', 'επακουσ', 'ελεησ', 'κυριε', 'αγιοσ', 'πατηρ', 'αμην', 'ηδι', 'ταχυ',
               'αλλο', 'προσ', 'μετα', 'ουτωσ', 'χρωι', 'κολλυρ', 'απο', 'επι'}

def is_boiler(w):
    return any(b in w for b in STOP_BOILER)

bg_inv = defaultdict(list)
tok_inv = defaultdict(list)
docs = {}

for r in rows:
    did, tm, ldab, hyb, title, auth, dt, inv, wc, kw, dip, ng, rel, bib = r
    if not ng: continue
    words = [w for w in ng.split() if len(w) >= 3]
    skels = [skel(w) for w in words]
    # Rare bigrams (at least one word >= 5 chars, neither boiler)
    doc_bgs = set()
    for i in range(len(skels) - 1):
        a, b = skels[i], skels[i+1]
        if (len(a) >= 5 or len(b) >= 5) and not is_boiler(words[i]) and not is_boiler(words[i+1]):
            doc_bgs.add((a, b))
    for bg in doc_bgs:
        bg_inv[bg].append(did)
    # Rare words (df <= 180 in lit_chunks & len >= 6 & not boiler)
    doc_rtoks = set()
    for w, sw in zip(words, skels):
        if len(w) >= 6 and not is_boiler(w) and tok_df.get(w, 0) <= 180:
            doc_rtoks.add(sw)
    for rt in doc_rtoks:
        tok_inv[rt].append(did)

    docs[did] = {
        'tm': tm, 'ldab': ldab, 'hyb': hyb, 'title': title, 'auth': auth,
        'dt': dt, 'inv': inv or '', 'wc': wc, 'dip': dip or '', 'ng': ng,
        'rel': set(x.strip() for x in (rel or '').split(';') if x.strip()),
        'bgs': doc_bgs, 'rtoks': doc_rtoks
    }

# Filter out ngrams/tokens occurring in > 18 DCLP docs
pair_scores = defaultdict(lambda: {'bgs': [], 'toks': []})
for bg, dids in bg_inv.items():
    if 2 <= len(dids) <= 18:
        for i in range(len(dids)):
            for j in range(i+1, len(dids)):
                a, b = dids[i], dids[j]
                if a > b: a, b = b, a
                pair_scores[(a, b)]['bgs'].append(bg)

for rt, dids in tok_inv.items():
    if 2 <= len(dids) <= 15:
        for i in range(len(dids)):
            for j in range(i+1, len(dids)):
                a, b = dids[i], dids[j]
                if a > b: a, b = b, a
                pair_scores[(a, b)]['toks'].append(rt)

results = []
for (da, db), ev in pair_scores.items():
    A, B = docs[da], docs[db]
    if A['tm'] and B['tm'] and A['tm'] == B['tm']: continue
    if A['ldab'] and B['ldab'] and A['ldab'] == B['ldab']: continue
    if (B['tm'] and B['tm'] in A['rel']) or (A['tm'] and A['tm'] in B['rel']): continue
    if len(ev['bgs']) == 0 and len(ev['toks']) < 3: continue
    score = len(ev['bgs']) * 15.0 + len(ev['toks']) * 6.0
    # Boost if both share museum/collection differences (true cross-museum)
    xmus = A['inv'].split(',')[0].strip() != B['inv'].split(',')[0].strip()
    if xmus: score += 5.0
    if score < 24.0: continue
    results.append({
        'score': round(score, 1), 'xmus': xmus,
        'da': da, 'hyb_a': A['hyb'], 'title_a': A['title'], 'dt_a': A['dt'], 'inv_a': A['inv'][:80], 'wc_a': A['wc'],
        'db': db, 'hyb_b': B['hyb'], 'title_b': B['title'], 'dt_b': B['dt'], 'inv_b': B['inv'][:80], 'wc_b': B['wc'],
        'bgs': [' '.join(x) for x in ev['bgs'][:10]],
        'toks': ev['toks'][:12],
        'dip_a': A['dip'].replace('\n', ' | ')[:220],
        'dip_b': B['dip'].replace('\n', ' | ')[:220],
    })

results.sort(key=lambda x: x['score'], reverse=True)
with open(r'.\CANDIDATES_TRACK2_RARE_JOINS.json', 'w', encoding='utf-8') as f:
    json.dump(results[:200], f, ensure_ascii=False, indent=2)

with open(r'.\scratch\audit_t2_rare_joins.txt', 'w', encoding='utf-8') as f:
    f.write(f"Total Rare-Join pairs: {len(results)}\n\n")
    for idx, c in enumerate(results[:100], 1):
        f.write(f"[R2 #{idx} sc={c['score']} xmus={c['xmus']}] {c['da']} ({c['hyb_a']} | {c['title_a']} | {c['dt_a']} | w={c['wc_a']}) <-> {c['db']} ({c['hyb_b']} | {c['title_b']} | {c['dt_b']} | w={c['wc_b']})\n")
        f.write(f"   invA: {c['inv_a']} | invB: {c['inv_b']}\n")
        f.write(f"   bgs={c['bgs']} | toks={c['toks']}\n")
        f.write(f"   DIPA: {c['dip_a']}\n   DIPB: {c['dip_b']}\n\n")

print(f"DONE Track 2 Rare Joins: {len(results)} pairs")
