import os
import json
import math
import re
import sqlite3
import time
from collections import Counter, defaultdict

DB_PATH = r".\dclp_lit_index.sqlite"

STOPWORDS = {
    "και", "δε", "το", "των", "του", "την", "η", "γαρ", "μεν", "εν", "ο",
    "τησ", "τα", "τον", "τω", "ωσ", "ου", "τε", "προσ", "τοισ", "εισ", "δ",
    "επι", "μη", "ει", "κατα", "οι", "οτι", "τη", "δια", "τουσ", "ουκ",
    "περι", "τι", "αν", "αλλα", "ουν", "εστιν", "εκ", "ειναι", "εστι",
    "τουτο", "τασ", "αλλ", "ην", "αυτου", "απο", "ταυτα", "τισ", "αυτον",
    "παρα", "υπο", "μετα", "εαν", "ουτε", "μητε", "αυτων", "αυτω", "τοινυν",
    "ουδ", "μηδ", "ειτε", "ετι", "νυν", "ων", "ουκουν", "αυτοσ", "αυτη",
    "ουτοσ", "αυτοι", "ταυτησ", "τουτω", "τοιουτοσ", "πασ", "παν", "παντα",
    "εγω", "συ", "μοι", "σοι", "με", "σε", "εμου", "σου", "ημων", "υμων",
    "τοισδε", "ταυτην", "τουτων", "οισ", "ωντινων", "οσα", "οσον",
    "τωι", "τηι", "οις", "αισ", "ων", "ον", "ην", "α", "τ", "θ", "κ", "μ", "ν", "π", "σ",
}


def phonetic_norm(w: str) -> str:
    return w.replace("ει", "ι").replace("αι", "ε").replace("οι", "υ").replace("ωι", "ω").replace("ηι", "η")


def spelling_variants(w: str):
    """Generate plausible standard spellings for a papyrus token (iotacism + iota adscript)."""
    vars_set = {w}
    # Strip iota adscript
    if "ωι" in w:
        vars_set.add(w.replace("ωι", "ω"))
    if "ηι" in w:
        vars_set.add(w.replace("ηι", "η"))
    if w.endswith("αι") and len(w) > 3:
        vars_set.add(w[:-1])  # rare dative/adscript? keep safe
    base_list = list(vars_set)
    subs = [("ι", "ει"), ("ει", "ι"), ("ε", "αι"), ("αι", "ε"), ("υ", "οι"), ("οι", "υ")]
    for bw in base_list:
        for a, b in subs:
            if a in bw:
                vars_set.add(bw.replace(a, b, 1))
                if bw.count(a) > 1:
                    vars_set.add(bw.replace(a, b))
    return list(vars_set)[:8]


def build_token_cache(conn):
    t0 = time.time()
    tok_df = {}
    tok_idf = {}
    sub_idx = defaultdict(list)
    for tok, df, idf in conn.execute("SELECT token, df, idf FROM lit_token_df"):
        tok_df[tok] = df
        tok_idf[tok] = idf
        if len(tok) >= 5 and df <= 20000:
            seen = set()
            for i in range(len(tok) - 3):
                g = tok[i : i + 4]
                if g not in seen:
                    seen.add(g)
                    sub_idx[g].append(tok)
    print(f"Loaded {len(tok_df)} tokens and {len(sub_idx)} 4-gram keys in {time.time()-t0:.1f}s")
    return tok_df, tok_idf, sub_idx


def resolve_torn_token(tok, is_left_torn, is_right_torn, tok_df, sub_idx):
    if len(tok) < 4:
        return []
    # Try both original and adscript-stripped
    probes = [tok]
    if "ωι" in tok or "ηι" in tok:
        probes.append(tok.replace("ωι", "ω").replace("ηι", "η"))
    matches = []
    seen = set()
    for pr in probes:
        if len(pr) < 4:
            continue
        g = pr[:4] if is_right_torn and not is_left_torn else pr[-4:]
        for c in sub_idx.get(g, []):
            if c in seen:
                continue
            ok = False
            if is_left_torn and is_right_torn:
                ok = pr in c
            elif is_right_torn:
                ok = c.startswith(pr)
            elif is_left_torn:
                ok = c.endswith(pr) or pr in c
            if ok:
                seen.add(c)
                matches.append((tok_df[c], c))
    matches.sort()
    return [c for _, c in matches[:6]]


def score_dclp_v3(conn, ink_gapped: str, tok_df, tok_idf, sub_idx, top_k_works=10):
    raw_runs = [r.strip() for r in ink_gapped.split("|") if r.strip()]
    runs = [r.split() for r in raw_runs if r.split()]
    all_words = [w for r in runs for w in r if len(w) >= 2]
    if len(all_words) < 5:
        return []

    def get_idf(w):
        if w in tok_idf:
            return tok_idf[w]
        for v in spelling_variants(w):
            if v in tok_idf:
                return tok_idf[v]
        return 10.5

    # 1. Separate intact content words vs torn boundary pieces
    intact_anchors = []
    seen_intact = set()
    torn_expansions = {}

    for r_idx, r in enumerate(runs):
        for w_idx, w in enumerate(r):
            if len(w) < 3 or w in STOPWORDS:
                continue
            is_left_torn = (w_idx == 0 and (r_idx > 0 or ink_gapped.startswith("|")))
            is_right_torn = (w_idx == len(r) - 1 and (r_idx < len(runs) - 1 or ink_gapped.endswith("|")))

            valid_vars = [v for v in spelling_variants(w) if v in tok_df and tok_df[v] <= 35000]
            if valid_vars and not (is_left_torn or is_right_torn):
                if w not in seen_intact:
                    seen_intact.add(w)
                    best_v = min(valid_vars, key=lambda x: tok_df[x])
                    intact_anchors.append((tok_idf[best_v], w, valid_vars[:4]))
            elif valid_vars and len(w) >= 5:
                # Long boundary word that actually exists intact
                if w not in seen_intact:
                    seen_intact.add(w)
                    best_v = min(valid_vars, key=lambda x: tok_df[x])
                    intact_anchors.append((tok_idf[best_v] * 0.95, w, valid_vars[:4]))

            if (is_left_torn or is_right_torn) and len(w) >= 4:
                cands = resolve_torn_token(w, is_left_torn, is_right_torn, tok_df, sub_idx)
                if cands:
                    torn_expansions[w] = cands

    intact_anchors.sort(reverse=True)
    torn_anchors = []
    for w, cands in torn_expansions.items():
        if w not in seen_intact:
            min_idf = min(tok_idf[c] for c in cands)
            torn_anchors.append((min_idf * 0.8, w, cands[:5]))
    torn_anchors.sort(reverse=True)

    # 2. Unbroken 3-grams and 2-grams (with adscript-stripped variants too)
    trigrams, bigrams = [], []
    for r in runs:
        # Use adscript-stripped versions of words where applicable
        r_clean = [w.replace("ωι", "ω").replace("ηι", "η") if (w.endswith("ωι") or w.endswith("ηι")) else w for w in r]
        for seq in (r, r_clean):
            for i in range(len(seq) - 2):
                w1, w2, w3 = seq[i], seq[i + 1], seq[i + 2]
                if len(w1) >= 2 and len(w2) >= 2 and len(w3) >= 2 and not (w1 in STOPWORDS and w2 in STOPWORDS and w3 in STOPWORDS):
                    trigrams.append((get_idf(w1) + get_idf(w2) + get_idf(w3), f'"{w1} {w2} {w3}"'))
            for i in range(len(seq) - 1):
                w1, w2 = seq[i], seq[i + 1]
                if len(w1) >= 2 and len(w2) >= 2 and (w1 not in STOPWORDS or w2 not in STOPWORDS):
                    s = get_idf(w1) + get_idf(w2)
                    if s >= 8.5:
                        bigrams.append((s, f'"{w1} {w2}"'))
    trigrams.sort(reverse=True)
    bigrams.sort(reverse=True)

    cand_chunks = {}
    cur = conn.cursor()

    def run_fts(q_str, limit=60):
        try:
            for row in cur.execute(
                """
                SELECT c.chunk_id, c.work_id, c.chunk_idx, c.ref_cite, c.norm_greek
                FROM lit_chunks_fts f
                JOIN lit_chunks c ON c.chunk_id = f.rowid
                WHERE lit_chunks_fts MATCH ?
                LIMIT ?
                """,
                (q_str, limit),
            ):
                cand_chunks[row[0]] = row[1:]
        except sqlite3.OperationalError:
            pass

    seen_q = set()
    for _, q in trigrams[:12]:
        if q not in seen_q:
            seen_q.add(q)
            run_fts(q, 50)
    for _, q in bigrams[:12]:
        if q not in seen_q:
            seen_q.add(q)
            run_fts(q, 45)

    # Always query ultra-rare intact words (df <= 500) directly!
    for idf, w, vs in intact_anchors[:8]:
        for v in vs[:2]:
            if tok_df.get(v, 999999) <= 500:
                run_fts(v, 60)

    # Pairwise queries among top intact anchors, then intact x torn
    combined_anc = intact_anchors[:10] + torn_anchors[:6]
    pq = 0
    for i in range(len(combined_anc)):
        for j in range(i + 1, len(combined_anc)):
            if pq >= 30:
                break
            idf1, _, vs1 = combined_anc[i]
            idf2, _, vs2 = combined_anc[j]
            if idf1 + idf2 < 9.0 and len(combined_anc) > 4:
                continue
            q1 = "(" + " OR ".join(vs1) + ")" if len(vs1) > 1 else vs1[0]
            q2 = "(" + " OR ".join(vs2) + ")" if len(vs2) > 1 else vs2[0]
            run_fts(f"{q1} AND {q2}", 40)
            pq += 1

    # Prefix wildcard for long right-torn tokens
    for r in runs:
        if r and len(r[-1]) >= 5 and r[-1] not in STOPWORDS:
            pr = r[-1].replace("ωι", "ω").replace("ηι", "η")
            run_fts(f"{pr}*", 40)

    if not cand_chunks:
        return []

    # Re-score candidates
    dclp_phon_runs = [[phonetic_norm(w) for w in r] for r in runs]
    dclp_norm_set = set(w for w in all_words if len(w) >= 3 and w not in STOPWORDS)
    dclp_phon_set = set(phonetic_norm(w) for w in dclp_norm_set)
    torn_pieces = [phonetic_norm(w) for w in torn_expansions.keys() if len(w) >= 4]

    dclp_2g, dclp_3g = set(), set()
    for r in dclp_phon_runs:
        for i in range(len(r) - 1):
            if len(r[i]) >= 2 and len(r[i + 1]) >= 2:
                dclp_2g.add((r[i], r[i + 1]))
        for i in range(len(r) - 2):
            dclp_3g.add((r[i], r[i + 1], r[i + 2]))

    by_work = defaultdict(list)
    for cid, (wid, cidx, ref, txt) in cand_chunks.items():
        by_work[wid].append((cid, cidx, ref, txt))

    work_best = {}
    for wid, clist in by_work.items():
        clist.sort(key=lambda x: x[1])
        best_score = -1.0
        best_info = None
        for idx_i, (cid, cidx, ref, txt) in enumerate(clist):
            words_lit = txt.split()
            ref_span = ref
            if idx_i + 1 < len(clist) and clist[idx_i + 1][1] == cidx + 1:
                words_lit = words_lit + clist[idx_i + 1][3].split()[25:]
                ref_span = f"{ref} -> {clist[idx_i + 1][2]}"

            phon_lit = [phonetic_norm(w) for w in words_lit]
            lit_set = set(phon_lit)
            matched_tokens = dclp_phon_set & lit_set

            torn_hits = 0
            for tp in torn_pieces:
                if any(tp in lw for lw in lit_set if len(lw) > len(tp)):
                    torn_hits += 1

            if len(matched_tokens) + torn_hits < 2:
                continue

            tok_score = 0.0
            for t in matched_tokens:
                best_t_idf = max(get_idf(orig) for orig in dclp_norm_set if phonetic_norm(orig) == t)
                tok_score += best_t_idf
            tok_score += 5.5 * torn_hits

            bg_hits, tg_hits = 0, 0
            for k in range(len(phon_lit) - 1):
                if (phon_lit[k], phon_lit[k + 1]) in dclp_2g:
                    bg_hits += 1
                if k < len(phon_lit) - 2 and (phon_lit[k], phon_lit[k + 1], phon_lit[k + 2]) in dclp_3g:
                    tg_hits += 1

            dclp_seq = [phonetic_norm(w) for w in all_words if phonetic_norm(w) in lit_set]
            lit_seq = [w for w in phon_lit if w in dclp_phon_set]
            m = len(lit_seq)
            lcs_len = 0
            if dclp_seq and m:
                dp = [0] * (m + 1)
                for a in dclp_seq:
                    prev = 0
                    for j in range(m):
                        tmp = dp[j + 1]
                        if a == lit_seq[j]:
                            dp[j + 1] = prev + 1
                        elif dp[j] > dp[j + 1]:
                            dp[j + 1] = dp[j]
                        prev = tmp
                lcs_len = dp[m]

            score = tok_score + 4.5 * bg_hits + 9.0 * tg_hits + 2.2 * lcs_len
            if score > best_score:
                best_score = score
                best_info = {
                    "work_id": wid,
                    "score": round(score, 2),
                    "tok_hits": len(matched_tokens) + torn_hits,
                    "bg_hits": bg_hits,
                    "tg_hits": tg_hits,
                    "lcs": lcs_len,
                    "ref_cite": ref_span,
                    "lit_snippet": " ".join(words_lit[:55]),
                }
        if best_info:
            work_best[wid] = best_info

    ranked = sorted(work_best.values(), key=lambda x: x["score"], reverse=True)[:top_k_works]
    if ranked:
        wids = [r["work_id"] for r in ranked]
        ph = ",".join("?" * len(wids))
        meta = {
            row[0]: (row[1], row[2], row[3], row[4])
            for row in cur.execute(
                f"SELECT work_id, author, title, work_urn, repo FROM lit_works WHERE work_id IN ({ph})", wids
            )
        }
        for r in ranked:
            a, t, u, repo = meta[r["work_id"]]
            r["author"] = a
            r["work_title"] = t
            r["work_urn"] = u
            r["repo"] = repo
    return ranked


def run_calibration():
    conn = sqlite3.connect(DB_PATH)
    tok_df, tok_idf, sub_idx = build_token_cache(conn)

    # Use ONLY works confirmed to exist in surviving Greek literature (no lost plays or Philodemus!)
    target_authors = [
        ("Plato", "Plato"),
        ("Thucydides", "Thucydides"),
        ("Herodotus", "Herodotus"),
        ("Xenophon", "Xenophon"),
        ("Demosthenes", "Demosthenes"),
        ("Isocrates", "Isocrates"),
        ("Euripides", "Euripides"),
        ("Galen", "Galen"),
        ("Hippocrates", "Hippocrates"),
        ("Plutarch", "Plutarch"),
        ("Apollonius Rhodius", "Apollonius"),
        ("Theocritus", "Theocritus"),
        ("Aristotle", "Aristotle"),
        ("Philo Judaeus", "Philo"),
        ("Lysias", "Lysias"),
        ("Hesiod", "Hesiod"),
        ("Pindar", "Pindar"),
        ("Sophocles", "Sophocles"),
        ("Aeschylus", "Aeschylus"),
    ]
    # Only include works whose surviving title is not lost/Opus incertum/Agesilaus/Epigonoi
    controls = []
    for dclp_auth, expected in target_authors:
        rows = conn.execute(
            """
            SELECT dclp_id, authors, works, ink_gapped, ink_word_count
            FROM dclp_texts
            WHERE has_ancient_ed=1 AND edition_lang='grc'
              AND ink_word_count BETWEEN 22 AND 220
              AND authors LIKE ?
              AND works != '' AND works NOT LIKE '%Opus incertum%'
              AND works NOT LIKE '%Agesilaus%' AND works NOT LIKE '%Epigonoi%'
              AND works NOT LIKE '%Telephus%' AND works NOT LIKE '%Ino%'
              AND works NOT LIKE '%Phaethon%' AND works NOT LIKE '%Aigeus%'
              AND works NOT LIKE '%Inachus%' AND works NOT LIKE '%Tereus%'
              AND works NOT LIKE '%Myrmidones%' AND works NOT LIKE '%Pyrcaeus%'
            ORDER BY ink_word_count ASC
            LIMIT 3
            """,
            (f"%{dclp_auth}%",),
        ).fetchall()
        for r in rows:
            controls.append((r, expected.lower()))

    t1, t5, t10 = 0, 0, 0
    misses = []
    t0 = time.time()
    for (did, auth, work, ink_gapped, wc), expected in controls:
        hits = score_dclp_v3(conn, ink_gapped, tok_df, tok_idf, sub_idx, top_k_works=10)
        rank_hit = None
        for rk, h in enumerate(hits, 1):
            if expected in (h["author"] + " " + h["work_title"]).lower():
                rank_hit = rk
                break
        if rank_hit == 1:
            t1 += 1
        if rank_hit and rank_hit <= 5:
            t5 += 1
        if rank_hit and rank_hit <= 10:
            t10 += 1
        else:
            misses.append((did, auth, work, wc, hits[0]["author"] if hits else "NONE", hits[0]["score"] if hits else 0))

    n = len(controls)
    print(f"\nTrack 1 v3 Controls ({n} surviving-work fragments, 22-220 ink words) in {time.time()-t0:.1f}s:")
    print(f"  Recall@1 : {t1}/{n} ({100*t1/n:.1f}%)")
    print(f"  Recall@5 : {t5}/{n} ({100*t5/n:.1f}%)")
    print(f"  Recall@10: {t10}/{n} ({100*t10/n:.1f}%)")
    if misses:
        print("  Misses:")
        for m in misses:
            print("   ", m)
    conn.close()


if __name__ == "__main__":
    run_calibration()
