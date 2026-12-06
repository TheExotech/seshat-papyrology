import os
import json
import math
import re
import sqlite3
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
    "αντινοου", "επιφανουσ", "ευσεβουσ", "ευτυχουσ", "μαρτιου", "μαυρικιου",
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
            if len(nw) >= 4 and nw not in STOPLIST and not nw.isdigit() and not re.match(r"^fr\d+$", nw):
                out.add(nw)
    return out

def dates_compatible(h1, h2):
    nb1, na1 = h1.get("nb"), h1.get("na")
    nb2, na2 = h2.get("nb"), h2.get("na")
    if nb1 is None or na1 is None or nb2 is None or na2 is None:
        return True
    return not (na1 + 35 < nb2 or na2 + 35 < nb1)

def hgv_mentions_other(ha, hb, title_a, title_b):
    # Check if commentary/other_pubs of A mentions edition number of B or vice versa
    # Also exclude if commentary has "Duplikat" / "Übersetzung" / "Andere Redaktion" / "Dossier" / "Archiv"
    ca = (ha["comm"] + " " + ha["opubs"]).lower()
    cb = (hb["comm"] + " " + hb["opubs"]).lower()
    for kw in ("duplikat", "übersetzung", "andere redaktion", "archiv", "dossier", "gehört zu"):
        if kw in ca or kw in cb:
            return True
    # Extract last number from title_a and title_b
    ma = re.findall(r"\b(\d+)\b", title_a)
    mb = re.findall(r"\b(\d+)\b", title_b)
    col_a = title_a.split()[0].lower().rstrip(".")
    col_b = title_b.split()[0].lower().rstrip(".")
    if ma and col_a in cb and ma[-1] in cb:
        return True
    if mb and col_b in ca and mb[-1] in ca:
        return True
    return False

def main():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    known_pairs = set()
    cur.execute("SELECT tm_a, tm_b FROM known_links")
    for a, b in cur.fetchall():
        known_pairs.add((min(a, b), max(a, b)))

    hgv = {}
    cur.execute("SELECT tm_id, MIN(date_not_before), MAX(date_not_after), MAX(date_span), GROUP_CONCAT(DISTINCT provenance), GROUP_CONCAT(DISTINCT orig_place), GROUP_CONCAT(DISTINCT orig_date_text), GROUP_CONCAT(DISTINCT commentary), GROUP_CONCAT(DISTINCT other_pubs) FROM hgv_meta WHERE tm_id != '' GROUP BY tm_id")
    for tm, nb, na, span, prov, oplace, odate, comm, opubs in cur.fetchall():
        hgv[tm] = {
            "nb": nb, "na": na, "span": span,
            "prov": prov or "", "oplace": oplace or "", "odate": odate or "",
            "comm": comm or "", "opubs": opubs or ""
        }

    cur.execute("SELECT doc_id, tm_id, collection, edition_title, raw_diplomatic, norm_greek, word_count FROM texts WHERE word_count >= 10")
    docs = {}
    doc_pns = {}
    doc_4grams = {}
    doc_bigrams = {}
    pn_df = Counter()
    fg_df = Counter()
    bg_df = Counter()

    for doc_id, tm_id, col, ed_title, raw_dip, norm_g, wc in cur.fetchall():
        if not tm_id: continue
        ptm = tm_id.split()[0]
        if ptm not in hgv: continue
        docs[doc_id] = {"tm": ptm, "col": col, "title": ed_title, "wc": wc}
        pns = extract_true_proper_nouns(raw_dip)
        doc_pns[doc_id] = pns
        for p in pns: pn_df[p] += 1

        words = norm_g.split()
        fgs = set()
        for i in range(len(words) - 3):
            w = words[i:i+4]
            if sum(len(x) for x in w) >= 16 and not all(x in STOPLIST for x in w):
                fgs.add("_".join(w))
        doc_4grams[doc_id] = fgs
        for fg in fgs: fg_df[fg] += 1

        bgs = set()
        for i in range(len(words) - 1):
            w1, w2 = words[i], words[i+1]
            if len(w1) >= 4 and len(w2) >= 4 and not (w1 in STOPLIST and w2 in STOPLIST):
                bgs.add(f"{w1}_{w2}")
        doc_bigrams[doc_id] = bgs
        for bg in bgs: bg_df[bg] += 1

    N = len(docs)

    def valid_pair(da, db):
        if da >= db: return False
        ta, tb = docs[da]["tm"], docs[db]["tm"]
        if ta == tb or docs[da]["col"] == docs[db]["col"]: return False
        if (min(ta, tb), max(ta, tb)) in known_pairs: return False
        ha, hb = hgv[ta], hgv[tb]
        if not dates_compatible(ha, hb): return False
        ed_a = docs[da]["title"].split()[0].lower()
        ed_b = docs[db]["title"].split()[0].lower()
        if ed_a == ed_b: return False
        if hgv_mentions_other(ha, hb, docs[da]["title"], docs[db]["title"]): return False
        return True

    # Mine Bucket B (Re-dating / Re-provenancing) with NO Duplikat/Archiv/Gehört zu in HGV
    pn_inv = defaultdict(list)
    for d in docs:
        for p in doc_pns[d]:
            if 2 <= pn_df[p] <= 25:
                pn_inv[p].append(d)

    pair_pns = defaultdict(list)
    for p, dlist in pn_inv.items():
        for i in range(len(dlist)):
            for j in range(i + 1, len(dlist)):
                da, db = dlist[i], dlist[j]
                if da > db: da, db = db, da
                pair_pns[(da, db)].append(p)

    class_b = []
    for (da, db), pns in pair_pns.items():
        if len(pns) < 2 or not valid_pair(da, db): continue
        ta, tb = docs[da]["tm"], docs[db]["tm"]
        ha, hb = hgv[ta], hgv[tb]
        a_vague = ha["nb"] is None or (ha["span"] is not None and ha["span"] >= 75) or "unbekannt" in (ha["prov"] + ha["oplace"]).lower() or (not ha["prov"] and not ha["oplace"])
        b_vague = hb["nb"] is None or (hb["span"] is not None and hb["span"] >= 75) or "unbekannt" in (hb["prov"] + hb["oplace"]).lower() or (not hb["prov"] and not hb["oplace"])
        a_prec = ha["span"] is not None and ha["span"] <= 20 and bool(ha["prov"] or ha["oplace"]) and "unbekannt" not in (ha["prov"] + ha["oplace"]).lower()
        b_prec = hb["span"] is not None and hb["span"] <= 20 and bool(hb["prov"] or hb["oplace"]) and "unbekannt" not in (hb["prov"] + hb["oplace"]).lower()
        if not ((a_vague and b_prec) or (b_vague and a_prec)): continue
        shared_bgs = [bg for bg in (doc_bigrams[da] & doc_bigrams[db]) if bg_df[bg] <= 20]
        min_df = min(pn_df[p] for p in pns)
        if len(pns) == 2 and (min_df > 10 or len(shared_bgs) == 0): continue
        score = sum(math.log(N / pn_df[p]) for p in pns) + 2.5 * len(shared_bgs)
        class_b.append({
            "score": round(score, 2),
            "da": da, "tm_a": ta, "title_a": docs[da]["title"], "date_a": ha["odate"], "prov_a": ha["prov"] or ha["oplace"],
            "db": db, "tm_b": tb, "title_b": docs[db]["title"], "date_b": hb["odate"], "prov_b": hb["prov"] or hb["oplace"],
            "pns": [f"{p}(df={pn_df[p]})" for p in pns],
            "bgs": shared_bgs[:4]
        })
    class_b.sort(key=lambda x: x["score"], reverse=True)
    seen = set()
    dedup_b = []
    for x in class_b:
        if x["da"] in seen or x["db"] in seen: continue
        seen.add(x["da"]); seen.add(x["db"])
        dedup_b.append(x)
        if len(dedup_b) >= 35: break

    # Mine Bucket A (Joins/Duplicates/Parallels) with NO Duplikat/Archiv in HGV, wc <= 350
    fg_inv = defaultdict(list)
    for d in docs:
        if docs[d]["wc"] <= 350:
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

    class_a = []
    for (da, db), fgs in pair_fgs.items():
        if len(fgs) < 3 or not valid_pair(da, db): continue
        min_fg = min(len(doc_4grams[da]), len(doc_4grams[db]))
        if min_fg == 0: continue
        jacc = len(fgs) / min_fg
        shared_pns = [p for p in (doc_pns[da] & doc_pns[db]) if pn_df[p] <= 30]
        if jacc < 0.15 and len(shared_pns) < 2: continue
        score = jacc * 100.0 + len(fgs) * 1.5 + len(shared_pns) * 4.0
        ta, tb = docs[da]["tm"], docs[db]["tm"]
        class_a.append({
            "score": round(score, 2), "jacc": round(jacc, 3), "n_4g": len(fgs),
            "da": da, "tm_a": ta, "title_a": docs[da]["title"], "date_a": hgv[ta]["odate"], "prov_a": hgv[ta]["prov"] or hgv[ta]["oplace"],
            "db": db, "tm_b": tb, "title_b": docs[db]["title"], "date_b": hgv[tb]["odate"], "prov_b": hgv[tb]["prov"] or hgv[tb]["oplace"],
            "pns": shared_pns[:6], "fgs": fgs[:4]
        })
    class_a.sort(key=lambda x: x["score"], reverse=True)
    seen_a = set()
    dedup_a = []
    for x in class_a:
        if x["da"] in seen_a or x["db"] in seen_a: continue
        seen_a.add(x["da"]); seen_a.add(x["db"])
        dedup_a.append(x)
        if len(dedup_a) >= 35: break

    with open(rf"{BASE_DIR}\data/unlinked_candidates.json", "w", encoding="utf-8") as f:
        json.dump({"class_a": dedup_a, "class_b": dedup_b}, f, ensure_ascii=False, indent=2)

    print(f"Found {len(class_b)} Class B candidates (top 35 saved) and {len(class_a)} Class A candidates (top 35 saved)")
    print("\n=== TOP 20 UNLINKED CLASS B (RE-DATING / RE-PROV) ===")
    for i, x in enumerate(dedup_b[:20], 1):
        print(f"{i}. score={x['score']} | {x['title_a']} (TM {x['tm_a']}, {x['date_a']}, {x['prov_a']}) <-> {x['title_b']} (TM {x['tm_b']}, {x['date_b']}, {x['prov_b']}) | PNs={x['pns'][:5]} | BGs={x['bgs'][:3]}")

    print("\n=== TOP 20 UNLINKED CLASS A (JOINS / DUPLICATES) ===")
    for i, x in enumerate(dedup_a[:20], 1):
        print(f"{i}. score={x['score']} jacc={x['jacc']} n4g={x['n_4g']} | {x['title_a']} (TM {x['tm_a']}, {x['date_a']}, {x['prov_a']}) <-> {x['title_b']} (TM {x['tm_b']}, {x['date_b']}, {x['prov_b']}) | PNs={x['pns'][:4]}")

if __name__ == "__main__":
    main()
