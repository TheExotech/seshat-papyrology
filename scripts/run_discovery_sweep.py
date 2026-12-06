import os
import csv
import json
import math
import re
import sqlite3
import time
import unicodedata
from collections import Counter, defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = rf"{BASE_DIR}\corpus_index.sqlite"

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
    "πλειστα", "υγιανειν", "ασπαζομαι", "προσκυνημα", "θεοισ", "παρασκευη",
    "πολεωσ", "μητροπολεωσ", "κωμησ", "νομου", "αρσινοιτου", "οξυρυγχιτου", "ερμοπολιτου",
    "μεμνονιων", "συηνησ", "ελεφαντινησ", "θηβων", "αλεξανδρειασ",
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
    nb1, na1, _ = d1
    nb2, na2, _ = d2
    if nb1 is None or na1 is None or nb2 is None or na2 is None:
        return True
    return not (na1 + 35 < nb2 or na2 + 35 < nb1)

def main():
    t0 = time.time()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    print("Loading metadata and known links...")
    known_pairs = set()
    cur.execute("SELECT tm_a, tm_b FROM known_links")
    for a, b in cur.fetchall():
        known_pairs.add((min(a, b), max(a, b)))

    hgv_info = {}
    cur.execute("SELECT tm_id, MIN(date_not_before), MAX(date_not_after), MAX(date_span), GROUP_CONCAT(DISTINCT provenance), GROUP_CONCAT(DISTINCT orig_date_text), GROUP_CONCAT(DISTINCT commentary), GROUP_CONCAT(DISTINCT other_pubs) FROM hgv_meta WHERE tm_id != '' GROUP BY tm_id")
    for tm, nb, na, span, prov, odate, comm, opubs in cur.fetchall():
        hgv_info[tm] = {
            "nb": nb, "na": na, "span": span,
            "prov": prov or "", "odate": odate or "",
            "comm": comm or "", "opubs": opubs or ""
        }

    apis_inv = {}
    cur.execute("SELECT tm_id, inv_no FROM apis_meta WHERE tm_id != '' AND inv_no != ''")
    for tm, inv in cur.fetchall():
        apis_inv[tm] = inv

    print("Loading texts and building inverted indexes...")
    cur.execute("SELECT doc_id, tm_id, collection, edition_title, raw_diplomatic, norm_greek, phonetic_greek, word_count, gap_count FROM texts WHERE word_count >= 6")
    docs = {}
    doc_pns = {}
    doc_trigrams = {}
    doc_bigrams = {}
    pn_df = Counter()
    tg_df = Counter()
    bg_df = Counter()

    for doc_id, tm_id, col, ed_title, raw_dip, norm_g, phon_g, wc, gc in cur.fetchall():
        if not tm_id:
            continue
        docs[doc_id] = {
            "tm": tm_id, "col": col, "title": ed_title, "wc": wc, "gc": gc
        }
        pns = extract_true_proper_nouns(raw_dip)
        doc_pns[doc_id] = pns
        for p in pns:
            pn_df[p] += 1

        words = norm_g.split()
        tgs = set()
        for i in range(len(words) - 2):
            w1, w2, w3 = words[i], words[i+1], words[i+2]
            if len(w1) >= 3 and len(w2) >= 3 and len(w3) >= 3:
                if not (w1 in STOPLIST and w2 in STOPLIST and w3 in STOPLIST):
                    tgs.add(f"{w1}_{w2}_{w3}")
        doc_trigrams[doc_id] = tgs
        for tg in tgs:
            tg_df[tg] += 1

        bgs = set()
        for i in range(len(words) - 1):
            w1, w2 = words[i], words[i+1]
            if len(w1) >= 4 and len(w2) >= 4 and not (w1 in STOPLIST and w2 in STOPLIST):
                bgs.add(f"{w1}_{w2}")
        doc_bigrams[doc_id] = bgs
        for bg in bgs:
            bg_df[bg] += 1

    N = len(docs)
    print(f"Indexed {N} texts in {time.time()-t0:.1f}s")

    # Build inverted indexes
    pn_inv = defaultdict(list)
    tg_inv = defaultdict(list)
    bg_inv = defaultdict(list)
    for d in docs:
        for p in doc_pns[d]:
            if 2 <= pn_df[p] <= 50:
                pn_inv[p].append(d)
        for tg in doc_trigrams[d]:
            if 2 <= tg_df[tg] <= 25:
                tg_inv[tg].append(d)
        for bg in doc_bigrams[d]:
            if 2 <= bg_df[bg] <= 25:
                bg_inv[bg].append(d)

    def valid_pair(da, db):
        if da >= db:
            return False
        ta, tb = docs[da]["tm"], docs[db]["tm"]
        if ta == tb:
            return False
        if docs[da]["col"] == docs[db]["col"]:
            return False
        pair_tm = (min(ta, tb), max(ta, tb))
        if pair_tm in known_pairs:
            return False
        ha = hgv_info.get(ta, {})
        hb = hgv_info.get(tb, {})
        if not dates_compatible((ha.get("nb"), ha.get("na"), ha.get("span")),
                                (hb.get("nb"), hb.get("na"), hb.get("span"))):
            return False
        # Also quick local commentary/other_pubs cross-check
        ed_a = docs[da]["title"].lower()
        ed_b = docs[db]["title"].lower()
        if ed_a and ed_a in (hb.get("comm", "") + hb.get("opubs", "")).lower():
            return False
        if ed_b and ed_b in (ha.get("comm", "") + ha.get("opubs", "")).lower():
            return False
        return True

    # TRACK 1: Rare Prosopographical Chain Matcher (>= 2 rare proper nouns with df<=40)
    print("Running Track 1 (Rare Prosopographical Chains)...")
    t1_pairs = defaultdict(list)
    for p, dlist in pn_inv.items():
        if pn_df[p] <= 40:
            for i in range(len(dlist)):
                for j in range(i + 1, len(dlist)):
                    da, db = dlist[i], dlist[j]
                    if da > db: da, db = db, da
                    t1_pairs[(da, db)].append(p)

    candidates = []
    seen_pairs = set()

    for (da, db), shared_pns in t1_pairs.items():
        if len(shared_pns) < 2:
            continue
        if not valid_pair(da, db):
            continue
        min_df = min(pn_df[p] for p in shared_pns)
        if len(shared_pns) == 2 and min_df > 15:
            continue
        score = sum(math.log(N / pn_df[p]) for p in shared_pns)
        ta, tb = docs[da]["tm"], docs[db]["tm"]
        ha, hb = hgv_info.get(ta, {}), hgv_info.get(tb, {})
        # Bonus for vague/undated/unprovenanced target (Class B)
        vague_bonus = 0.0
        for h in (ha, hb):
            if h.get("nb") is None or (h.get("span") is not None and h.get("span") >= 75) or "unbekannt" in h.get("prov", "").lower():
                vague_bonus += 3.0
        candidates.append({
            "track": "Track1_Prosopography",
            "doc_a": da, "tm_a": ta, "title_a": docs[da]["title"], "col_a": docs[da]["col"],
            "date_a": ha.get("odate", ""), "prov_a": ha.get("prov", ""),
            "doc_b": db, "tm_b": tb, "title_b": docs[db]["title"], "col_b": docs[db]["col"],
            "date_b": hb.get("odate", ""), "prov_b": hb.get("prov", ""),
            "score": round(score + vague_bonus, 2),
            "shared_features": [f"{p}(df={pn_df[p]})" for p in shared_pns],
            "n_shared": len(shared_pns)
        })
        seen_pairs.add((da, db))

    # TRACK 2: Rare Textual Trigram & Torn-Edge Matcher (>= 2 rare trigrams df<=25)
    print("Running Track 2 (Rare Trigrams / Parallel & Torn-Edge)...")
    t2_pairs = defaultdict(list)
    for tg, dlist in tg_inv.items():
        for i in range(len(dlist)):
            for j in range(i + 1, len(dlist)):
                da, db = dlist[i], dlist[j]
                if da > db: da, db = db, da
                t2_pairs[(da, db)].append(tg)

    for (da, db), shared_tgs in t2_pairs.items():
        if len(shared_tgs) < 2:
            continue
        if (da, db) in seen_pairs:
            continue
        if not valid_pair(da, db):
            continue
        score = sum(math.log(N / tg_df[tg]) for tg in shared_tgs) * 1.5
        ta, tb = docs[da]["tm"], docs[db]["tm"]
        ha, hb = hgv_info.get(ta, {}), hgv_info.get(tb, {})
        candidates.append({
            "track": "Track2_TextualTrigrams",
            "doc_a": da, "tm_a": ta, "title_a": docs[da]["title"], "col_a": docs[da]["col"],
            "date_a": ha.get("odate", ""), "prov_a": ha.get("prov", ""),
            "doc_b": db, "tm_b": tb, "title_b": docs[db]["title"], "col_b": docs[db]["col"],
            "date_b": hb.get("odate", ""), "prov_b": hb.get("prov", ""),
            "score": round(score, 2),
            "shared_features": [f"{tg}(df={tg_df[tg]})" for tg in shared_tgs[:8]],
            "n_shared": len(shared_tgs)
        })
        seen_pairs.add((da, db))

    # TRACK 3: Rare Bigrams + Vague/Undated Re-Dating Anchor (>= 3 rare bigrams df<=25, one vague/undated)
    print("Running Track 3 (Rare Bigram + Re-Dating Anchor)...")
    t3_pairs = defaultdict(list)
    for bg, dlist in bg_inv.items():
        for i in range(len(dlist)):
            for j in range(i + 1, len(dlist)):
                da, db = dlist[i], dlist[j]
                if da > db: da, db = db, da
                t3_pairs[(da, db)].append(bg)

    for (da, db), shared_bgs in t3_pairs.items():
        if len(shared_bgs) < 3:
            continue
        if (da, db) in seen_pairs:
            continue
        if not valid_pair(da, db):
            continue
        ta, tb = docs[da]["tm"], docs[db]["tm"]
        ha, hb = hgv_info.get(ta, {}), hgv_info.get(tb, {})
        # Require at least one vague/undated/unprovenanced AND one precisely dated (span<=15)
        is_a_vague = ha.get("nb") is None or (ha.get("span") is not None and ha.get("span") >= 75) or "unbekannt" in ha.get("prov", "").lower()
        is_b_vague = hb.get("nb") is None or (hb.get("span") is not None and hb.get("span") >= 75) or "unbekannt" in hb.get("prov", "").lower()
        is_a_precise = ha.get("span") is not None and ha.get("span") <= 15
        is_b_precise = hb.get("span") is not None and hb.get("span") <= 15
        if not ((is_a_vague and is_b_precise) or (is_b_vague and is_a_precise)):
            continue
        score = sum(math.log(N / bg_df[bg]) for bg in shared_bgs)
        candidates.append({
            "track": "Track3_RedatingAnchor",
            "doc_a": da, "tm_a": ta, "title_a": docs[da]["title"], "col_a": docs[da]["col"],
            "date_a": ha.get("odate", ""), "prov_a": ha.get("prov", ""),
            "doc_b": db, "tm_b": tb, "title_b": docs[db]["title"], "col_b": docs[db]["col"],
            "date_b": hb.get("odate", ""), "prov_b": hb.get("prov", ""),
            "score": round(score, 2),
            "shared_features": [f"{bg}(df={bg_df[bg]})" for bg in shared_bgs[:8]],
            "n_shared": len(shared_bgs)
        })
        seen_pairs.add((da, db))

    # TRACK 4: Short/Fragmentary Text Exact/Near-Duplicate Detector (wc 8..60, >= 2 rare bigrams or >= 2 rare PNs)
    print("Running Track 4 (Fragmentary Duplicate / Orphan Detector)...")
    for (da, db), shared_bgs in t3_pairs.items():
        if len(shared_bgs) < 2 or (da, db) in seen_pairs:
            continue
        if docs[da]["wc"] > 60 or docs[db]["wc"] > 60:
            continue
        if not valid_pair(da, db):
            continue
        score = sum(math.log(N / bg_df[bg]) for bg in shared_bgs) * 1.2
        ta, tb = docs[da]["tm"], docs[db]["tm"]
        ha, hb = hgv_info.get(ta, {}), hgv_info.get(tb, {})
        candidates.append({
            "track": "Track4_FragmentOrphan",
            "doc_a": da, "tm_a": ta, "title_a": docs[da]["title"], "col_a": docs[da]["col"],
            "date_a": ha.get("odate", ""), "prov_a": ha.get("prov", ""),
            "doc_b": db, "tm_b": tb, "title_b": docs[db]["title"], "col_b": docs[db]["col"],
            "date_b": hb.get("odate", ""), "prov_b": hb.get("prov", ""),
            "score": round(score, 2),
            "shared_features": [f"{bg}(df={bg_df[bg]})" for bg in shared_bgs[:8]],
            "n_shared": len(shared_bgs)
        })
        seen_pairs.add((da, db))

    # Sort all candidates by score descending
    candidates.sort(key=lambda x: x["score"], reverse=True)
    for c in candidates:
        c["status"] = "RAW"

    print(f"Total raw candidates across 4 tracks: {len(candidates)} in {time.time()-t0:.1f}s")
    by_track = Counter(c["track"] for c in candidates)
    print("By track:", dict(by_track))

    # Save top 200 to JSON and CSV
    top = candidates[:200]
    with open(rf"{BASE_DIR}\CANDIDATES.json", "w", encoding="utf-8") as f:
        json.dump(top, f, ensure_ascii=False, indent=2)

    with open(rf"{BASE_DIR}\data/raw_candidates.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "track", "score", "n_shared", "tm_a", "title_a", "date_a", "prov_a",
            "tm_b", "title_b", "date_b", "prov_b", "shared_features", "status"
        ])
        writer.writeheader()
        for c in top:
            row = {k: c[k] for k in writer.fieldnames if k != "shared_features"}
            row["shared_features"] = " | ".join(c["shared_features"])
            writer.writerow(row)

    print("Saved top 200 candidates to CANDIDATES.json and data/raw_candidates.csv")

if __name__ == "__main__":
    main()
