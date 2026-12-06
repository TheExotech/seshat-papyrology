import os
import math
import random
import re
import sqlite3
import time
import unicodedata
from collections import Counter, defaultdict

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "corpus_index.sqlite")

STOPLIST = {
    "ετουσ", "υπερ", "επι", "καισαροσ", "αυτοκρατοροσ", "σεβαστου", "σεβαστων",
    "αντωνινου", "αδριανου", "αυρηλιου", "αυρηλιοσ", "αυρηλια", "φλαουιοσ", "φλαουιου",
    "ιουλιου", "κλαυδιου", "τιβεριου", "νερωνοσ", "τραϊανου", "τραιανου", "σεουηρου",
    "κομμοδου", "διοκλητιανου", "μαξιμιανου", "κωνσταντινου", "θεοδοσιου", "ιουστινιανου",
    "μεσορη", "παυνι", "επειφ", "θωθ", "φαωφι", "αθυρ", "χοιακ", "τυβι", "μεχειρ",
    "φαμενωθ", "φαρμουθι", "παχων", "ινδικτιονοσ", "υπατειασ", "μετα", "κατα", "προσ",
    "παρα", "απο", "δια", "εισ", "εκ", "εν", "συν", "περι", "αντι", "υπο",
    "αυτου", "αυτησ", "αυτων", "αυτω", "αυτον", "τουτου", "ταυτησ", "τουτων",
    "ομοιωσ", "χαιρειν", "ομολογω", "ομολογει", "διεγραψεν", "εγραψα", "ερρωσο", "ερρωσθαι",
    "κυριου", "θεου", "βασιλεων", "βασιλεωσ", "πτολεμαιου", "κλεοπατρασ",
    "δραχμασ", "δραχμαι", "αρταβασ", "αρταβαι", "αργυριου", "χαλκου", "πυρου", "κριθησ",
    "μηνοσ", "ημερασ", "γενομενοσ", "υιοσ", "θυγατηρ", "μητροσ", "πατροσ", "αδελφοσ",
}

def strip_diacritics(s: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")

def norm_tok(s: str) -> str:
    s = strip_diacritics(s).lower().replace("ς", "σ")
    return re.sub(r"[^a-z\u0370-\u03ff\u1f00-\u1fff0-9]", "", s)

def extract_true_proper_nouns(raw_dip: str):
    cleaned = re.sub(r"\[\d+[a-zA-Z]?\]", " ", raw_dip)
    cleaned = re.sub(r"\[gap[^\]]*\]", " ", cleaned)
    cleaned = cleaned.replace("[", "").replace("]", "").replace("(", "").replace(")", "")
    out = set()
    for word in cleaned.split():
        w = word.strip(".,;·:!?\"'—-")
        if len(w) >= 3 and w[0].isupper():
            nw = norm_tok(w)
            if len(nw) >= 4 and nw not in STOPLIST and not nw.isdigit():
                out.add(nw)
    return out

def dates_compatible(d1, d2):
    nb1, na1 = d1
    nb2, na2 = d2
    if nb1 is None or na1 is None or nb2 is None or na2 is None:
        return True
    # Allow 30-year paleographic/life-span buffer
    return not (na1 + 30 < nb2 or na2 + 30 < nb1)

def main():
    t0 = time.time()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Load HGV dates by tm_id
    tm_dates = {}
    cur.execute("SELECT tm_id, MIN(date_not_before), MAX(date_not_after) FROM hgv_meta WHERE tm_id != '' GROUP BY tm_id")
    for tm, nb, na in cur.fetchall():
        tm_dates[tm] = (nb, na)

    cur.execute("SELECT doc_id, tm_id, collection, raw_diplomatic, norm_greek, word_count FROM texts WHERE word_count >= 8")
    docs = {}
    tm_to_docs = defaultdict(list)
    doc_pns = {}
    doc_toks = {}
    doc_bigrams = {}
    pn_df = Counter()
    tok_df = Counter()
    bg_df = Counter()

    for doc_id, tm_id, col, raw_dip, norm_g, wc in cur.fetchall():
        docs[doc_id] = (tm_id, col, wc, tm_dates.get(tm_id, (None, None)))
        if tm_id:
            tm_to_docs[tm_id].append(doc_id)
        pns = extract_true_proper_nouns(raw_dip)
        doc_pns[doc_id] = pns
        for p in pns:
            pn_df[p] += 1
        words = norm_g.split()
        toks = set(t for t in words if len(t) >= 5 and t not in STOPLIST and not t.isdigit())
        doc_toks[doc_id] = toks
        for t in toks:
            tok_df[t] += 1
        bgs = set()
        for i in range(len(words) - 1):
            w1, w2 = words[i], words[i+1]
            if len(w1) >= 4 and len(w2) >= 4 and not (w1 in STOPLIST and w2 in STOPLIST):
                bgs.add(w1 + "_" + w2)
        doc_bigrams[doc_id] = bgs
        for bg in bgs:
            bg_df[bg] += 1

    N = len(docs)
    pn_inv = defaultdict(list)
    tok_inv = defaultdict(list)
    bg_inv = defaultdict(list)
    for doc_id in docs:
        for p in doc_pns[doc_id]:
            if 2 <= pn_df[p] <= 300:
                pn_inv[p].append(doc_id)
        for t in doc_toks[doc_id]:
            if 2 <= tok_df[t] <= 120:
                tok_inv[t].append(doc_id)
        for bg in doc_bigrams[doc_id]:
            if 2 <= bg_df[bg] <= 80:
                bg_inv[bg].append(doc_id)

    cur.execute("SELECT tm_a, tm_b, link_type FROM known_links")
    cross_pairs = []
    for tm_a, tm_b, ltype in cur.fetchall():
        da_list = tm_to_docs.get(tm_a, [])
        db_list = tm_to_docs.get(tm_b, [])
        if not da_list or not db_list:
            continue
        da, db = da_list[0], db_list[0]
        if docs[da][1] != docs[db][1] and docs[da][2] >= 12 and docs[db][2] >= 12:
            cross_pairs.append((da, db, ltype))

    random.seed(42)
    sample_pairs = random.sample(cross_pairs, min(40, len(cross_pairs)))
    # Also test specifically on same_inv_no / hgv_tm_ref if available
    join_pairs = [p for p in cross_pairs if p[2] != "same_archive_hgv"][:20]

    def eval_set(pairs, label):
        h5 = h20 = h100 = 0
        rr = 0.0
        for da, db, _ in pairs:
            col_a = docs[da][1]
            d_a = docs[da][3]
            scores = Counter()
            for p in doc_pns[da]:
                if p in pn_inv:
                    idf = math.log(N / pn_df[p])
                    for cand in pn_inv[p]:
                        if cand != da and docs[cand][1] != col_a and dates_compatible(d_a, docs[cand][3]):
                            scores[cand] += idf * 2.0
            for t in doc_toks[da]:
                if t in tok_inv:
                    idf = math.log(N / tok_df[t])
                    for cand in tok_inv[t]:
                        if cand != da and docs[cand][1] != col_a and dates_compatible(d_a, docs[cand][3]):
                            scores[cand] += idf
            for bg in doc_bigrams[da]:
                if bg in bg_inv:
                    idf = math.log(N / bg_df[bg])
                    for cand in bg_inv[bg]:
                        if cand != da and docs[cand][1] != col_a and dates_compatible(d_a, docs[cand][3]):
                            scores[cand] += idf * 2.5
            ranked = [c for c, _ in scores.most_common(100)]
            if db in ranked:
                r = ranked.index(db) + 1
                h100 += 1
                if r <= 20: h20 += 1
                if r <= 5: h5 += 1
                rr += 1.0 / r
        n = len(pairs)
        print(f"{label} (n={n}): R@5={h5}/{n} ({100*h5/n:.1f}%), R@20={h20}/{n} ({100*h20/n:.1f}%), R@100={h100}/{n} ({100*h100/n:.1f}%), MRR={rr/n:.3f}")

    eval_set(sample_pairs, "CALIBRATION v2 (Random Cross-Collection)")
    if join_pairs:
        eval_set(join_pairs, "CALIBRATION v2 (Physical/Textual Ref Pairs)")
    print(f"Elapsed: {time.time()-t0:.1f}s")

if __name__ == "__main__":
    main()
