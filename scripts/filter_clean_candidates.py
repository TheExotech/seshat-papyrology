import os
import json
import re
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = rf"{BASE_DIR}\corpus_index.sqlite"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

hgv = {}
cur.execute("SELECT tm_id, hgv_id, orig_date_text, date_not_before, date_not_after, date_span, provenance, orig_place, commentary, other_pubs, bl_notes FROM hgv_meta WHERE tm_id != ''")
for row in cur.fetchall():
    tm = row[0]
    hgv.setdefault(tm, []).append({
        "hgv_id": row[1], "odate": row[2], "nb": row[3], "na": row[4],
        "span": row[5], "prov": row[6], "oplace": row[7], "comm": row[8],
        "opubs": row[9], "bl": row[10]
    })

with open(rf"{BASE_DIR}\HIGH_VALUE_CANDIDATES.json", encoding="utf-8") as f:
    data = json.load(f)

print("=== CLEAN BUCKET B (GENUINE VAGUE/UNDATED/UNPROV AFTER MULTI-TM CHECK) ===")
clean_b = []
for c in data["bucket_b_top50"]:
    # Skip frXX artifacts
    pns = [p for p in c["shared_pns"] if not re.match(r"^fr\d+\(", p)]
    if len(pns) < 2:
        continue
    tms_a = c["tm_a"].split()
    tms_b = c["tm_b"].split()
    ha = [x for t in tms_a for x in hgv.get(t, [])]
    hb = [x for t in tms_b for x in hgv.get(t, [])]
    if not ha or not hb:
        continue
    # Check if one side is genuinely vague (span >= 75 or nb is None) or unprovenanced
    def is_vague(hlist):
        return all(h["nb"] is None or (h["span"] is not None and h["span"] >= 75) for h in hlist)
    def is_unprov(hlist):
        return all((not h["prov"] or "unbekannt" in h["prov"].lower()) and (not h["oplace"] or "unbekannt" in h["oplace"].lower()) for h in hlist)
    def is_prec(hlist):
        return any(h["span"] is not None and h["span"] <= 15 for h in hlist)

    if (is_vague(ha) and is_prec(hb)) or (is_vague(hb) and is_prec(ha)) or (is_unprov(ha) and not is_unprov(hb)) or (is_unprov(hb) and not is_unprov(ha)):
        # Check no commentary/other_pubs cross-ref
        comm_all = " ".join(x["comm"] + " " + x["opubs"] for x in ha + hb).lower()
        if "archiv" in comm_all:
            continue
        clean_b.append((c, pns, ha[0], hb[0]))

for i, (c, pns, ha0, hb0) in enumerate(clean_b[:20], 1):
    print(f"{i}. score={c['score']} | {c['title_a']} (TM {c['tm_a']} | {ha0['odate']} | {ha0['prov'] or ha0['oplace']}) <-> {c['title_b']} (TM {c['tm_b']} | {hb0['odate']} | {hb0['prov'] or hb0['oplace']})")
    print(f"   PNs: {pns[:8]} | BGs: {c['shared_bgs'][:4]}")

print("\n=== CLEAN BUCKET A (CROSS-EDITION JOINS/DUPLICATES, EXCLUDING TAX ROLLS & SAME-COLLECTION) ===")
clean_a = []
for c in data["bucket_a_top50"]:
    col_a = c["title_a"].split()[0].lower()
    col_b = c["title_b"].split()[0].lower()
    if col_a == col_b:
        continue
    if c["wc_a"] > 2000 or c["wc_b"] > 2000:
        continue
    tms_a = c["tm_a"].split()
    tms_b = c["tm_b"].split()
    ha = [x for t in tms_a for x in hgv.get(t, [])]
    hb = [x for t in tms_b for x in hgv.get(t, [])]
    if not ha or not hb:
        continue
    clean_a.append((c, ha[0], hb[0]))

for i, (c, ha0, hb0) in enumerate(clean_a[:20], 1):
    print(f"{i}. score={c['score']} n4g={c['n_4grams']} | {c['title_a']} (TM {c['tm_a']}, wc={c['wc_a']}, {ha0['odate']}, {ha0['prov']}) <-> {c['title_b']} (TM {c['tm_b']}, wc={c['wc_b']}, {hb0['odate']}, {hb0['prov']})")
    print(f"   4grams: {c['shared_4grams'][:3]}")
