import os
import json
import sqlite3
import time
from collections import defaultdict
from scripts.calibrate_track1_v3 import (
    STOPWORDS,
    build_token_cache,
    phonetic_norm,
    resolve_torn_token,
    spelling_variants,
)

DB_PATH = r".\dclp_lit_index.sqlite"
OUT_JSON = r".\CANDIDATES_TRACK1.json"


def score_window_fast(conn, ink_gapped: str, tok_df, tok_idf, sub_idx, top_k_works=10):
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

    trigrams, bigrams = [], []
    for r in runs:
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

    def run_fts(q_str, limit=50):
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
    for _, q in trigrams[:10]:
        if q not in seen_q:
            seen_q.add(q)
            run_fts(q, 45)
    for _, q in bigrams[:10]:
        if q not in seen_q:
            seen_q.add(q)
            run_fts(q, 40)

    for idf, w, vs in intact_anchors[:8]:
        for v in vs[:2]:
            if tok_df.get(v, 999999) <= 500:
                run_fts(v, 50)

    combined_anc = intact_anchors[:10] + torn_anchors[:6]
    pq = 0
    for i in range(len(combined_anc)):
        for j in range(i + 1, len(combined_anc)):
            if pq >= 25:
                break
            idf1, _, vs1 = combined_anc[i]
            idf2, _, vs2 = combined_anc[j]
            if idf1 + idf2 < 9.0 and len(combined_anc) > 4:
                continue
            q1 = "(" + " OR ".join(vs1) + ")" if len(vs1) > 1 else vs1[0]
            q2 = "(" + " OR ".join(vs2) + ")" if len(vs2) > 1 else vs2[0]
            run_fts(f"{q1} AND {q2}", 35)
            pq += 1

    # Cap prefix wildcards to >=6 chars and max 6 queries!
    if len(cand_chunks) < 120:
        px = 0
        for r in runs:
            if r and len(r[-1]) >= 6 and r[-1] not in STOPWORDS:
                pr = r[-1].replace("ωι", "ω").replace("ηι", "η")
                run_fts(f"{pr}*", 35)
                px += 1
                if px >= 6:
                    break

    if not cand_chunks:
        return []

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


def split_gapped_windows(ink_gapped: str, max_words=110, stride=60):
    tokens = ink_gapped.split()
    if len(tokens) <= max_words:
        return [ink_gapped]
    wins = []
    for start in range(0, len(tokens), stride):
        sub = " ".join(tokens[start : start + max_words]).strip(" |")
        if sub:
            wins.append(sub)
        if start + max_words >= len(tokens):
            break
    return wins[:12]  # cap very huge >1500 word rolls at first 12 windows (~750 words)


def is_trivial_expected(dclp_row, lit_hit):
    title = (dclp_row["title"] or "").lower()
    authors = (dclp_row["authors"] or "").lower()
    works = (dclp_row["works"] or "").lower()
    lit_auth = (lit_hit["author"] or "").lower()
    lit_work = (lit_hit["work_title"] or "").lower()
    uncertain = any(k in (title + " " + authors + " " + works) for k in [
        "?", "adespot", "unidentified", "unknown", "uncertain", "anonymous", "incert", "dubium"
    ])
    if not uncertain and authors:
        a_tok = lit_auth.split(",")[0].split()[0] if lit_auth.split() else ""
        if a_tok and len(a_tok) >= 4 and a_tok in authors:
            return True
    if not uncertain:
        for kw in ["iliad", "odyssey", "ilias", "odyssea", "homer", "gospel", "psalm", "genesis", "exodus", "septuagint", "matthew", "luke", "john", "acts", "romans"]:
            if kw in title and (kw in lit_auth or kw in lit_work):
                return True
    return False


def main():
    t0 = time.time()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    tok_df, tok_idf, sub_idx = build_token_cache(conn)

    rows = conn.execute("""
        SELECT dclp_id, tm_id, ldab_id, mp3_id, dclp_hybrid, title, authors, works,
               keywords, overview, orig_date_text, orig_place, inv_no, image_urls,
               biblio_refs, ink_gapped, diplomatic_text, ink_word_count, gap_count
        FROM dclp_texts
        WHERE edition_lang = 'grc' AND ink_word_count >= 10
          AND (
              has_ancient_ed = 0
              OR authors LIKE '%Anonymous%' OR authors LIKE '%Anonymus%'
              OR works LIKE '%Opus incertum%' OR works LIKE '%incert%'
              OR title LIKE '%?%' OR lower(title) LIKE '%adespot%'
              OR lower(title) LIKE '%unidentified%' OR lower(title) LIKE '%unknown%'
              OR lower(title) LIKE '%uncertain%' OR lower(title) LIKE '%treatise%'
              OR lower(title) LIKE '%medical%' OR lower(title) LIKE '%commentary%'
              OR lower(title) LIKE '%scholi%' OR lower(title) LIKE '%fragment%'
              OR lower(title) LIKE '%antholog%' OR lower(title) LIKE '%lexic%'
          )
        ORDER BY ink_word_count DESC
    """).fetchall()

    print(f"Scanning {len(rows)} target DCLP texts (windowed fast mode)...", flush=True)
    candidates = []
    for idx, r in enumerate(rows):
        wins = split_gapped_windows(r["ink_gapped"])
        agg_by_aw = {}
        for w_str in wins:
            hits = score_window_fast(conn, w_str, tok_df, tok_idf, sub_idx, top_k_works=10)
            for h in hits:
                if is_trivial_expected(r, h):
                    continue
                aw = (h["author"], h["work_title"])
                if aw not in agg_by_aw or h["score"] > agg_by_aw[aw]["score"]:
                    h["matched_dclp_window"] = w_str[:300]
                    agg_by_aw[aw] = h

        if not agg_by_aw:
            continue
        sorted_hits = sorted(agg_by_aw.values(), key=lambda x: x["score"], reverse=True)[:3]
        for h in sorted_hits:
            h["is_homer_bible"] = any(
                k in (h["author"] + " " + h["work_title"]).lower()
                for k in ["homer", "iliad", "odyssey", "septuagint", "novum testamentum", "catenae"]
            )
        best = sorted_hits[0]
        if best["tok_hits"] < 3 and best["tg_hits"] == 0 and best["bg_hits"] < 2:
            continue

        rank_score = best["score"] * (0.55 if (best["is_homer_bible"] and best["tg_hits"] < 2) else 1.0)
        candidates.append({
            "rank_score": round(rank_score, 2),
            "raw_score": best["score"],
            "dclp_id": r["dclp_id"],
            "tm_id": r["tm_id"],
            "ldab_id": r["ldab_id"],
            "mp3_id": r["mp3_id"],
            "dclp_hybrid": r["dclp_hybrid"],
            "dclp_title": r["title"],
            "dclp_authors": r["authors"],
            "dclp_works": r["works"],
            "keywords": r["keywords"],
            "orig_date": r["orig_date_text"],
            "orig_place": r["orig_place"],
            "inv_no": r["inv_no"],
            "ink_word_count": r["ink_word_count"],
            "gap_count": r["gap_count"],
            "has_image": bool(r["image_urls"]),
            "biblio_refs": r["biblio_refs"][:300],
            "ink_gapped": r["ink_gapped"][:600],
            "diplomatic_preview": r["diplomatic_text"][:600],
            "best_author": best["author"],
            "best_work": best["work_title"],
            "best_urn": best["work_urn"],
            "best_ref": best["ref_cite"],
            "best_lit_snippet": best["lit_snippet"],
            "tok_hits": best["tok_hits"],
            "bg_hits": best["bg_hits"],
            "tg_hits": best["tg_hits"],
            "lcs": best["lcs"],
            "is_homer_bible": best["is_homer_bible"],
            "top3_hits": sorted_hits,
        })

        if (idx + 1) % 150 == 0:
            print(f"  Processed {idx+1}/{len(rows)} in {time.time()-t0:.1f}s ({len(candidates)} cands)...", flush=True)

    candidates.sort(key=lambda x: x["rank_score"], reverse=True)
    top_out = candidates[:300]
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(top_out, f, ensure_ascii=False, indent=2)

    non_hb = [c for c in top_out if not c["is_homer_bible"]]
    print(f"Track 1 Fast Sweep done in {time.time()-t0:.1f}s. Total={len(candidates)}, saved top {len(top_out)} ({len(non_hb)} non-Homer/Bible).", flush=True)
    for c in non_hb[:25]:
        print(f"  [{c['rank_score']:5.1f}] DCLP {c['dclp_id']} ({c['dclp_hybrid']} | {c['dclp_title'][:36]}) -> {c['best_author']}: {c['best_work'][:32]} (tok={c['tok_hits']}, bg={c['bg_hits']}, tg={c['tg_hits']})", flush=True)
    conn.close()


if __name__ == "__main__":
    main()
