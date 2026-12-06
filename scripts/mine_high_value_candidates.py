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
    "αντινοου", "επιφανουσ", "ευσεβουσ", "ευτυχουσ", "μαρτιου", "μαυρικιου", "τιβεριου",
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

def dates_compatible(h1, h2):
    nb1, na1 = h1.get("nb"), h1.get("na")
    nb2, na2 = h2.get("nb"), h2.get("na")
    if nb1 is None or na1 is None or nb2 is None or na2 is None:
        return True
    return not (na1 + 35 < nb2 or na2 + 35 < nb1)

def main():
    t0 = time.time()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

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

    cur.execute("SELECT doc_id, tm_id, collection, edition_title, raw_diplomatic, norm_greek, word_count FROM texts WHERE word_count >= 8")
    docs = {}
    doc_pns = {}
    doc_4grams = {}
    doc_bigrams = {}
    pn_df = Counter()
    fg_df = Counter()
    bg_df = Counter()

    for doc_id, tm_id, col, ed_title, raw_dip, norm_g, wc in cur.fetchall():
        if not tm_id:
            continue
        docs[doc_id] = {"tm": tm_id, "col": col, "title": ed_title, "wc": wc}
        pns = extract_true_proper_nouns(raw_dip)
        doc_pns[doc_id] = pns
        for p in pns:
            pn_df[p] += 1

        words = norm_g.split()
        fgs = set()
        for i in range(len(words) - 3):
            w = words[i:i+4]
            if sum(len(x) for x in w) >= 16 and not all(x in STOPLIST for x in w):
                fgs.add("_".join(w))
        doc_4grams[doc_id] = fgs
        for fg in fgs:
            fg_df[fg] += 1

        bgs = set()
        for i in range(len(words) - 1):
            w1, w2 = words[i], words[i+1]
            if len(w1) >= 4 and len(w2) >= 4 and not (w1 in STOPLIST and w2 in STOPLIST):
                bgs.add(f"{w1}_{w2}")
        doc_bigrams[doc_id] = bgs
        for bg in bgs:
            bg_df[bg] += 1

    N = len(docs)
    print(f"Loaded {N} texts in {time.time()-t0:.1f}s")

    def valid_pair(da, db):
        if da >= db: return False
        ta, tb = docs[da]["tm"], docs[db]["tm"]
        if ta == tb or docs[da]["col"] == docs[db]["col"]: return False
        if (min(ta, tb), max(ta, tb)) in known_pairs: return False
        ha, hb = hgv_info.get(ta, {}), hgv_info.get(tb, {})
        if not dates_compatible(ha, hb): return False
        # Exclude if either mentions the other's edition title or Archive in HGV commentary
        ed_a = docs[da]["title"].lower()
        ed_b = docs[db]["title"].lower()
        if ed_a and ed_a in (hb.get("comm", "") + hb.get("opubs", "")).lower(): return False
        if ed_b and ed_b in (ha.get("comm", "") + ha.get("opubs", "")).lower(): return False
        return True

    # BUCKET A: Rare 4-grams (df 2..5) -> Joins, Duplicates, Parallel Copies
    fg_inv = defaultdict(list)
    for d in docs:
        for fg in doc_4grams[d]:
            if 2 <= fg_df[fg] <= 5:
                fg_inv[fg].append(d)

    pair_fgs = defaultdict(list)
    for fg, dlist in fg_inv.items():
        for i in range(len(dlist)):
            for j in range(i + 1, len(dlist)):
                da, db = dlist[i], dlist[j]
                if da > db: da, db = db, da
                pair_fgs[(da, db)].append(fg)

    bucket_a = []
    for (da, db), fgs in pair_fgs.items():
        if len(fgs) < 3:
            continue
        if not valid_pair(da, db):
            continue
        ta, tb = docs[da]["tm"], docs[db]["tm"]
        ha, hb = hgv_info.get(ta, {}), hgv_info.get(tb, {})
        shared_pns = doc_pns[da] & doc_pns[db]
        score = sum(math.log(N / fg_df[fg]) for fg in fgs) + 3.0 * len(shared_pns)
        bucket_a.append({
            "bucket": "A_JoinOrDuplicate", "score": round(score, 2),
            "tm_a": ta, "title_a": docs[da]["title"], "wc_a": docs[da]["wc"], "date_a": ha.get("odate", ""), "prov_a": ha.get("prov", ""),
            "tm_b": tb, "title_b": docs[db]["title"], "wc_b": docs[db]["wc"], "date_b": hb.get("odate", ""), "prov_b": hb.get("prov", ""),
            "shared_pns": sorted(shared_pns)[:10],
            "shared_4grams": fgs[:6],
            "n_4grams": len(fgs)
        })
    bucket_a.sort(key=lambda x: x["score"], reverse=True)

    # BUCKET B: High-Precision Re-Dating / Re-Provenancing (one vague/undated/unprovenanced, one precise)
    pn_inv = defaultdict(list)
    for d in docs:
        for p in doc_pns[d]:
            if 2 <= pn_df[p] <= 20:
                pn_inv[p].append(d)

    pair_pns = defaultdict(list)
    for p, dlist in pn_inv.items():
        for i in range(len(dlist)):
            for j in range(i + 1, len(dlist)):
                da, db = dlist[i], dlist[j]
                if da > db: da, db = db, da
                pair_pns[(da, db)].append(p)

    bucket_b = []
    for (da, db), pns in pair_pns.items():
        if len(pns) < 2:
            continue
        if not valid_pair(da, db):
            continue
        ta, tb = docs[da]["tm"], docs[db]["tm"]
        ha, hb = hgv_info.get(ta, {}), hgv_info.get(tb, {})
        # Check if one is vague/undated/unprovenanced and the other is precise
        a_vague = ha.get("nb") is None or (ha.get("span") is not None and ha.get("span") >= 75) or "unbekannt" in ha.get("prov", "").lower() or not ha.get("prov")
        b_vague = hb.get("nb") is None or (hb.get("span") is not None and hb.get("span") >= 75) or "unbekannt" in hb.get("prov", "").lower() or not hb.get("prov")
        a_prec = ha.get("span") is not None and ha.get("span") <= 15 and ha.get("prov") and "unbekannt" not in ha.get("prov", "").lower()
        b_prec = hb.get("span") is not None and hb.get("span") <= 15 and hb.get("prov") and "unbekannt" not in hb.get("prov", "").lower()
        if not ((a_vague and b_prec) or (b_vague and a_prec)):
            continue
        # Require either >=3 rare PNs or 2 rare PNs (min df <= 8) + >=1 shared rare bigram
        shared_bgs = [bg for bg in (doc_bigrams[da] & doc_bigrams[db]) if bg_df[bg] <= 25]
        min_df = min(pn_df[p] for p in pns)
        if len(pns) == 2 and (min_df > 8 or len(shared_bgs) == 0):
            continue
        # Prefer cases where neither has "Archiv" already in HGV commentary
        if "archiv" in (ha.get("comm", "") + hb.get("comm", "")).lower():
            continue
        score = sum(math.log(N / pn_df[p]) for p in pns) + 2.0 * len(shared_bgs)
        bucket_b.append({
            "bucket": "B_RedatingOrReprov", "score": round(score, 2),
            "tm_a": ta, "title_a": docs[da]["title"], "wc_a": docs[da]["wc"], "date_a": ha.get("odate", ""), "prov_a": ha.get("prov", ""),
            "tm_b": tb, "title_b": docs[db]["title"], "wc_b": docs[db]["wc"], "date_b": hb.get("odate", ""), "prov_b": hb.get("prov", ""),
            "shared_pns": [f"{p}(df={pn_df[p]})" for p in pns],
            "shared_bgs": shared_bgs[:5]
        })
    bucket_b.sort(key=lambda x: x["score"], reverse=True)

    # BUCKET C: Unlinked Archive Clusters (connected components of >=3 texts across >=2 collections, no 'archiv' in HGV)
    adj = defaultdict(set)
    for (da, db), pns in pair_pns.items():
        if len(pns) >= 3 and valid_pair(da, db):
            ta, tb = docs[da]["tm"], docs[db]["tm"]
            ha, hb = hgv_info.get(ta, {}), hgv_info.get(tb, {})
            if "archiv" not in (ha.get("comm", "") + hb.get("comm", "")).lower():
                adj[da].add(db)
                adj[db].add(da)

    visited = set()
    bucket_c = []
    for node in adj:
        if node in visited:
            continue
        comp = []
        q = [node]
        visited.add(node)
        while q:
            u = q.pop()
            comp.append(u)
            for v in adj[u]:
                if v not in visited:
                    visited.add(v)
                    q.append(v)
        cols = {docs[u]["col"] for u in comp}
        if len(comp) >= 3 and len(cols) >= 2:
            bucket_c.append({
                "bucket": "C_ArchiveCluster",
                "size": len(comp),
                "n_collections": len(cols),
                "members": [
                    {
                        "tm": docs[u]["tm"], "title": docs[u]["title"],
                        "date": hgv_info.get(docs[u]["tm"], {}).get("odate", ""),
                        "prov": hgv_info.get(docs[u]["tm"], {}).get("prov", "")
                    } for u in comp[:12]
                ]
            })
    bucket_c.sort(key=lambda x: x["n_collections"] * x["size"], reverse=True)

    out = {
        "bucket_a_top50": bucket_a[:50],
        "bucket_b_top50": bucket_b[:50],
        "bucket_c_top30": bucket_c[:30],
    }
    with open(rf"{BASE_DIR}\HIGH_VALUE_CANDIDATES.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"Bucket A (Joins/Duplicates): {len(bucket_a)} found, saved top 50")
    print(f"Bucket B (Re-dating/Re-prov): {len(bucket_b)} found, saved top 50")
    print(f"Bucket C (Archive Clusters): {len(bucket_c)} found, saved top 30")
    print(f"Done in {time.time()-t0:.1f}s")

if __name__ == "__main__":
    main()
