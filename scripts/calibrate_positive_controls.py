import os
import json
import math
import random
import re
import sqlite3
import time
import unicodedata
from collections import Counter, defaultdict

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "corpus_index.sqlite")

# Standard Greek papyrological stoplist (months, imperial titles, boilerplate, ultra-common names)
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
    "διονυσιοσ", "διονυσιου", "σαραπιων", "σαραπιωνοσ", "ισιδωροσ", "ισιδωρου",
    "ηρακλειδησ", "ηρακλειδου", "ηρων", "ηρωνοσ", "ωροσ", "ωρου", "διδυμοσ", "διδυμου",
    "κρονιων", "κρονιωνοσ", "απολλωνιοσ", "απολλωνιου", "θεων", "θεωνοσ", "αρποκρατιων",
    "πανεφρεμμι", "πετεσουχοσ", "ονησιμοσ", "αρτεμιδωροσ", "ερμειασ", "ερμιου",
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
        # Strip leading/trailing punctuation
        w = word.strip(".,;·:!?\"'—-")
        if len(w) >= 3 and w[0].isupper():
            nw = norm_tok(w)
            if len(nw) >= 4 and nw not in STOPLIST and not nw.isdigit():
                out.add(nw)
    return out

def main():
    t0 = time.time()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Load all texts
    print("Loading corpus...")
    cur.execute("SELECT doc_id, tm_id, collection, raw_diplomatic, norm_greek, word_count FROM texts WHERE word_count >= 8")
    docs = {}
    tm_to_docs = defaultdict(list)
    doc_pns = {}
    doc_rare_toks = {}
    pn_inv = defaultdict(list)
    tok_inv = defaultdict(list)
    tok_df = Counter()

    rows = cur.fetchall()
    for doc_id, tm_id, col, raw_dip, norm_g, wc in rows:
        docs[doc_id] = (tm_id, col, wc)
        if tm_id:
            tm_to_docs[tm_id].append(doc_id)
        pns = extract_true_proper_nouns(raw_dip)
        doc_pns[doc_id] = pns
        for p in pns:
            pn_inv[p].append(doc_id)
        toks = set(t for t in norm_g.split() if len(t) >= 5 and t not in STOPLIST and not t.isdigit())
        doc_rare_toks[doc_id] = toks
        for t in toks:
            tok_df[t] += 1

    N = len(docs)
    print(f"Loaded {N} texts with wc>=8 in {time.time()-t0:.1f}s")

    # Build inverted index for rare tokens (df <= 150)
    for doc_id, toks in doc_rare_toks.items():
        for t in toks:
            if 2 <= tok_df[t] <= 150:
                tok_inv[t].append(doc_id)

    # Sample 40 known cross-collection pairs from known_links
    cur.execute("SELECT tm_a, tm_b, link_type, evidence FROM known_links")
    all_links = cur.fetchall()
    cross_pairs = []
    for tm_a, tm_b, ltype, ev in all_links:
        da_list = tm_to_docs.get(tm_a, [])
        db_list = tm_to_docs.get(tm_b, [])
        if not da_list or not db_list:
            continue
        da, db = da_list[0], db_list[0]
        if docs[da][1] != docs[db][1] and docs[da][2] >= 12 and docs[db][2] >= 12:
            cross_pairs.append((da, db, tm_a, tm_b, ltype))

    random.seed(42)
    sample_pairs = random.sample(cross_pairs, min(40, len(cross_pairs)))
    print(f"Sampled {len(sample_pairs)} cross-collection positive control pairs (from {len(cross_pairs)} available).")

    hits_top100 = 0
    hits_top20 = 0
    hits_top5 = 0
    rr_sum = 0.0

    for da, db, tm_a, tm_b, ltype in sample_pairs:
        col_a = docs[da][1]
        scores = Counter()
        # Score by shared rare proper nouns (df <= 150) + shared rare tokens (df <= 150)
        for p in doc_pns[da]:
            df = len(pn_inv[p])
            if 2 <= df <= 150:
                idf = math.log(N / df)
                for cand in pn_inv[p]:
                    if cand != da and docs[cand][1] != col_a:
                        scores[cand] += idf * 2.0  # Weight proper nouns 2x
        for t in doc_rare_toks[da]:
            df = tok_df[t]
            if 2 <= df <= 150:
                idf = math.log(N / df)
                for cand in tok_inv[t]:
                    if cand != da and docs[cand][1] != col_a:
                        scores[cand] += idf

        ranked = [c for c, _ in scores.most_common(100)]
        if db in ranked:
            rank = ranked.index(db) + 1
            hits_top100 += 1
            if rank <= 20:
                hits_top20 += 1
            if rank <= 5:
                hits_top5 += 1
            rr_sum += 1.0 / rank

    n_s = len(sample_pairs)
    print(f"CALIBRATION RESULTS (n={n_s}):")
    print(f"  Recall@Top5:   {hits_top5}/{n_s} ({100*hits_top5/n_s:.1f}%)")
    print(f"  Recall@Top20:  {hits_top20}/{n_s} ({100*hits_top20/n_s:.1f}%)")
    print(f"  Recall@Top100: {hits_top100}/{n_s} ({100*hits_top100/n_s:.1f}%)")
    print(f"  MRR@100:       {rr_sum/n_s:.3f}")

if __name__ == "__main__":
    main()
