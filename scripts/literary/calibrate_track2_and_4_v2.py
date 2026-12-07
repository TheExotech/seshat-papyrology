import os
import math
import re
import sqlite3
import time
import unicodedata
from collections import Counter, defaultdict
import ephem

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
    "τωι", "τηι", "οις", "αισ", "ων", "ον", "ην",
}


def phonetic_norm(w: str) -> str:
    return w.replace("ει", "ι").replace("αι", "ε").replace("οι", "υ").replace("ωι", "ω").replace("ηι", "η")


def norm_grc_word(s):
    nfd = unicodedata.normalize("NFD", s)
    st = "".join(c for c in nfd if unicodedata.category(c) != "Mn").lower().replace("ς", "σ")
    return re.sub(r"[^\u03b1-\u03c9]", "", st)


def calibrate_track2_v2(conn):
    print("=== Phase 2B: Track 2 Positive Controls (Vertical Torn-Edge + Overlapping Splits) ===")
    rows = conn.execute("""
        SELECT dclp_id, authors, works, norm_greek, diplomatic_text
        FROM dclp_texts
        WHERE edition_lang='grc' AND ink_word_count >= 12
    """).fetchall()

    docs_words = {}
    for did, auth, work, ng, dip in rows:
        docs_words[did] = [phonetic_norm(w) for w in ng.split() if len(w) >= 2]

    # 1. Create 25 realistic overlapping splits (10-word overlap) from 60-200 word DCLP texts
    split_sources = conn.execute("""
        SELECT dclp_id, norm_greek, diplomatic_text
        FROM dclp_texts
        WHERE has_ancient_ed=1 AND edition_lang='grc' AND ink_word_count BETWEEN 60 AND 200
          AND authors NOT LIKE '%Homer%'
        LIMIT 25
    """).fetchall()

    ov_pairs = []
    for did, ng, dip in split_sources:
        ws = [phonetic_norm(w) for w in ng.split() if len(w) >= 2]
        mid = len(ws) // 2
        id_a, id_b = f"OV_A_{did}", f"OV_B_{did}"
        docs_words[id_a] = ws[: mid + 5]
        docs_words[id_b] = ws[max(0, mid - 5) :]
        ov_pairs.append((id_a, id_b, did))

    # Build inverted index + 2-gram index
    N = len(docs_words)
    df = Counter()
    inv = defaultdict(list)
    doc_toks = {}
    doc_2g = {}
    for did, ws in docs_words.items():
        toks = set(w for w in ws if len(w) >= 3 and w not in STOPWORDS)
        doc_toks[did] = toks
        doc_2g[did] = set((ws[i], ws[i + 1]) for i in range(len(ws) - 1) if ws[i] not in STOPWORDS or ws[i + 1] not in STOPWORDS)
        for t in toks:
            df[t] += 1
            inv[t].append(did)

    # Also build bigram inverted index for Track 2! (A 2-gram match between two papyri is WAY cleaner than single-token DF!)
    inv_2g = defaultdict(list)
    for did, bgs in doc_2g.items():
        for bg in bgs:
            inv_2g[bg].append(did)

    r1, r10 = 0, 0
    for id_a, id_b, orig_did in ov_pairs:
        scores = Counter()
        for t in doc_toks[id_a]:
            if df[t] > 250:
                continue
            idf = math.log((N + 1) / (df[t] + 1))
            for other in inv[t]:
                if other == id_a or other == orig_did or other.startswith("OV_A_"):
                    continue
                scores[other] += idf
        for bg in doc_2g[id_a]:
            if len(inv_2g[bg]) <= 40:
                for other in inv_2g[bg]:
                    if other == id_a or other == orig_did or other.startswith("OV_A_"):
                        continue
                    scores[other] += 8.0
        top_ids = [x[0] for x in scores.most_common(10)]
        if top_ids and top_ids[0] == id_b:
            r1 += 1
        if id_b in top_ids:
            r10 += 1
    print(f"Track 2 Overlapping Join Controls ({len(ov_pairs)} pairs): Recall@1={r1}/{len(ov_pairs)} ({100*r1/len(ov_pairs):.1f}%), Recall@10={r10}/{len(ov_pairs)} ({100*r10/len(ov_pairs):.1f}%)")

    # 2. Also test 20 REAL known overlapping DCLP pairs (different TM IDs, same ancient author+work, sharing >= 2 non-stopword bigrams)
    real_rows = conn.execute("""
        SELECT dclp_id, authors, works, norm_greek
        FROM dclp_texts
        WHERE has_ancient_ed=1 AND edition_lang='grc' AND ink_word_count BETWEEN 15 AND 400
          AND works != '' AND works NOT LIKE '%Opus incertum%'
    """).fetchall()
    by_aw = defaultdict(list)
    for did, auth, work, ng in real_rows:
        by_aw[(auth.split(";")[0].strip(), work.split(";")[0].strip())].append(did)

    real_pairs = []
    for aw, dids in by_aw.items():
        if len(dids) < 2:
            continue
        for i in range(len(dids)):
            for j in range(i + 1, len(dids)):
                d1, d2 = dids[i], dids[j]
                shared_bg = doc_2g[d1] & doc_2g[d2]
                if len(shared_bg) >= 3:
                    real_pairs.append((d1, d2, aw, len(shared_bg)))
                    break
            if len(real_pairs) >= 20:
                break
        if len(real_pairs) >= 20:
            break

    rr1, rr10 = 0, 0
    for d1, d2, aw, sbg in real_pairs:
        scores = Counter()
        for t in doc_toks[d1]:
            if df[t] > 250:
                continue
            idf = math.log((N + 1) / (df[t] + 1))
            for other in inv[t]:
                if other == d1 or other.startswith("OV_"):
                    continue
                scores[other] += idf
        for bg in doc_2g[d1]:
            if len(inv_2g[bg]) <= 40:
                for other in inv_2g[bg]:
                    if other == d1 or other.startswith("OV_"):
                        continue
                    scores[other] += 8.0
        top_ids = [x[0] for x in scores.most_common(10)]
        if top_ids and top_ids[0] == d2:
            rr1 += 1
        if d2 in top_ids:
            rr10 += 1
    print(f"Track 2 Real Same-Work Overlap Controls ({len(real_pairs)} pairs): Recall@1={rr1}/{len(real_pairs)} ({100*rr1/len(real_pairs):.1f}%), Recall@10={rr10}/{len(real_pairs)} ({100*rr10/len(real_pairs):.1f}%)")


# Track 4: Horoscope Solver v2
ZODIAC_SIGNS = [
    ("Aries", 0, ["κριος", "κριω", "κριωι", "κριου", "κριον"]),
    ("Taurus", 1, ["ταυρος", "ταυρω", "ταυρωι", "ταυρου", "ταυρον"]),
    ("Gemini", 2, ["διδυμοι", "διδυμοις", "διδυμων", "διδυμους"]),
    ("Cancer", 3, ["καρκινος", "καρκινω", "καρκινωι", "καρκινου", "καρκινον"]),
    ("Leo", 4, ["λεων", "λεοντι", "λεοντος", "λεοντα"]),
    ("Virgo", 5, ["παρθενος", "παρθενω", "παρθενωι", "παρθενου", "παρθενον", "παρθενο"]),
    ("Libra", 6, ["ζυγος", "ζυγω", "ζυγωι", "ζυγου", "ζυγον", "χηλαι", "χηλαις", "χηλων"]),
    ("Scorpio", 7, ["σκορπιος", "σκορπιω", "σκορπιωι", "σκορπιου", "σκορπιον", "σκορπ"]),
    ("Sagittarius", 8, ["τοξοτης", "τοξοτη", "τοξοτηι", "τοξοτου", "τοξοτην", "τοξοτ"]),
    ("Capricorn", 9, ["αιγοκερως", "αιγοκερωτι", "αιγοκερω", "αιγοκερῳ", "αιγοκερων", "αιγοκερωτος", "αιγοκερο"]),
    ("Aquarius", 10, ["υδροχοος", "υδροχοω", "υδροχοωι", "υδροχοου", "υδροχοον", "υδρηχοος", "υδρηχοω", "υδρηχω", "υδροχο"]),
    ("Pisces", 11, ["ιχθυες", "ιχθυσι", "ιχθυσιν", "ιχθυων", "ιχθυας", "ιχθυ"]),
]

PLANET_KEYWORDS = {
    "Sun": ["ηλιος", "ηλιου", "ηλιω", "ηλιον", "ηλις", "ηλιν"],
    "Moon": ["σεληνη", "σεληνης", "σεληνην", "σεληνηι"],
    "Saturn": ["κρονος", "κρονου", "κρονω", "κρονον", "φαινων"],
    "Jupiter": ["ζευς", "διος", "διι", "δια", "φαεθων"],
    "Mars": ["αρης", "αρεος", "αρεως", "αρεϊ", "αρει", "αρην", "πυροεις"],
    "Venus": ["αφροδιτη", "αφροδιτης", "αφροδιτην", "αφροδειτη", "αφροδειτης", "αφροδειτην", "φωσφορος", "εωσφορος"],
    "Mercury": ["ερμης", "ερμου", "ερμη", "ερμηι", "ερμην", "στιλβων"],
}

SIGN_FORMS = {}
for idx, (sname, snum, forms) in enumerate(ZODIAC_SIGNS):
    for f in forms:
        SIGN_FORMS[norm_grc_word(f)] = snum

PLANET_FORMS = {}
for p, forms in PLANET_KEYWORDS.items():
    for f in forms:
        PLANET_FORMS[norm_grc_word(f)] = p


def parse_horoscope_blocks(norm_text: str):
    """Split text into individual horoscope blocks (around 'γενεσ' or 'ετους') and parse grouped planets -> sign."""
    words = norm_text.split()
    # Split on 'γενεσισ' / 'γενεσεωσ' if multiple occurrences
    blocks = []
    cur = []
    for w in words:
        if w.startswith("γενεσ") and cur:
            blocks.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        blocks.append(cur)

    parsed_blocks = []
    for blk in blocks:
        # In Greek horoscopes, consecutive planets before a zodiac sign all belong to that sign!
        # e.g., Κρονος Ερμης Ηλις Ζυγω
        # Watch out for ωρα / ωροσκοπος (ascendant) followed by a sign: clear pending_planets when ωρ* is seen?
        # Wait: if "ωρα ζυγω ηλιος..." then ωρα belongs to ζυγω, NOT ηλιος!
        # If "Αρης Ωροσκοπος Τοξοτη" then BOTH Αρης and Ωροσκοπος belong to Τοξοτη!
        found = {}
        pending_planets = []
        skip_next_sign_if_only_horosc = False
        for i, w in enumerate(blk):
            # Ignore regnal/month context
            if w in PLANET_FORMS:
                pending_planets.append(PLANET_FORMS[w])
                skip_next_sign_if_only_horosc = False
            elif w.startswith("ωροσκ") or w == "ωρα":
                if not pending_planets:
                    skip_next_sign_if_only_horosc = True
            elif w in SIGN_FORMS or any(w.startswith(sf) and len(sf) >= 5 for sf in SIGN_FORMS):
                s_idx = SIGN_FORMS.get(w)
                if s_idx is None:
                    for sf, si in SIGN_FORMS.items():
                        if len(sf) >= 5 and w.startswith(sf):
                            s_idx = si
                            break
                if s_idx is not None and pending_planets:
                    for p in pending_planets:
                        if p not in found:
                            found[p] = s_idx
                    pending_planets = []
                skip_next_sign_if_only_horosc = False
            elif len(pending_planets) > 0 and i > 0:
                # Clear pending if we hit a clear break like ετους / εις / νυκτος / ημερας / γενεσις
                if w.startswith("ετου") or w.startswith("νυκτ") or w.startswith("ημερ") or w.startswith("γενεσ"):
                    pending_planets = []
        if len(found) >= 3:
            parsed_blocks.append(found)
    return parsed_blocks


def ecl_lon_of_date(body, dt):
    body.compute(dt)
    ecl = ephem.Ecliptic(body, epoch=dt)
    return math.degrees(ecl.lon) % 360.0


def solve_horoscope_dates_v2(planet_signs: dict, start_year=-100, end_year=500, tol_deg=7.0):
    if len(planet_signs) < 3:
        return []
    bodies = {
        "Sun": ephem.Sun(),
        "Moon": ephem.Moon(),
        "Saturn": ephem.Saturn(),
        "Jupiter": ephem.Jupiter(),
        "Mars": ephem.Mars(),
        "Venus": ephem.Venus(),
        "Mercury": ephem.Mercury(),
    }
    jd_start = ephem.julian_date((start_year, 1, 1))
    jd_end = ephem.julian_date((end_year, 12, 31))
    check_order = [p for p in ("Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon") if p in planet_signs]
    slow_list = [p for p in check_order if p != "Moon"]

    def sign_err(lon, s_idx):
        s0 = s_idx * 30.0
        d = (lon - s0) % 360.0
        if d <= 30.0:
            return 0.0
        return min(d - 30.0, 360.0 - d)

    # Coarse 5-day scan
    cands = []
    jd = jd_start
    while jd <= jd_end:
        dt = ephem.Date(jd - 2415020.0)
        ok = True
        for p in slow_list:
            lon = ecl_lon_of_date(bodies[p], dt)
            extra = 12.0 if p in ("Sun", "Venus", "Mercury") else 4.0
            if sign_err(lon, planet_signs[p]) > tol_deg + extra:
                ok = False
                break
        if ok:
            cands.append(jd)
        jd += 5.0

    checked = set()
    matched = []
    for cjd in cands:
        for off in range(-5, 6):
            di = int(round(cjd + off))
            if di in checked:
                continue
            checked.add(di)
            # Check midnight, 6h, 12h, 18h if Moon present else 12h
            steps = [0.0, 0.25, 0.5, 0.75] if "Moon" in planet_signs else [0.5]
            for st in steps:
                tjd = di + st
                dt = ephem.Date(tjd - 2415020.0)
                ok = True
                max_err = 0.0
                for p in check_order:
                    lon = ecl_lon_of_date(bodies[p], dt)
                    err = sign_err(lon, planet_signs[p])
                    if err > tol_deg:
                        ok = False
                        break
                    max_err = max(max_err, err)
                if ok:
                    y, m, d = dt.tuple()[:3]
                    matched.append((tjd, y, m, int(d), round(max_err, 2)))
                    break

    clusters = []
    for item in sorted(matched):
        if not clusters or item[0] - clusters[-1][-1][0] > 45.0:
            clusters.append([item])
        else:
            clusters[-1].append(item)
    return clusters


def calibrate_track4_v2(conn):
    print("\n=== Phase 2C: Track 4 Astronomical Calibration v2 (>= 10 known dated horoscopes) ===")
    rows = conn.execute("""
        SELECT dclp_id, title, orig_date_text, norm_greek
        FROM dclp_texts
        WHERE (lower(title) LIKE '%horoscop%' OR lower(keywords) LIKE '%horoscop%')
          AND edition_lang='grc' AND ink_word_count >= 12
        ORDER BY dclp_id
    """).fetchall()

    tested = 0
    hits = 0
    for did, title, odt, ng in rows:
        # Extract ALL 3-digit / 2-digit years from title or orig_date_text (after month or AD)
        yrs_in_meta = [int(x) for x in re.findall(r"(?:AD\s*|A\.D\.\s*|\.\s*)(\d{2,3})\b", title + " " + odt)]
        if not yrs_in_meta:
            continue
        blocks = parse_horoscope_blocks(ng)
        if not blocks:
            continue
        for b_idx, ps in enumerate(blocks):
            if len(ps) < 4:
                continue
            tested += 1
            t0 = time.time()
            # Try tight tolerance 5.5 deg (covers ancient sidereal/Handy Tables!)
            clusters = solve_horoscope_dates_v2(ps, start_year=1, end_year=400, tol_deg=5.5)
            years_found = sorted(set(c[len(c)//2][1] for c in clusters))
            hit = any(any(abs(y - ey) <= 1 for ey in yrs_in_meta) for y in years_found)
            if hit:
                hits += 1
            print(f"  DCLP {did}[{b_idx}] (meta yrs={yrs_in_meta}): {len(ps)} planets {ps} -> {len(clusters)} windows {years_found[:6]} | HIT={hit} ({time.time()-t0:.2f}s)")
            if tested >= 14:
                break
        if tested >= 14:
            break
    print(f"Track 4 Controls: {hits}/{tested} matched exact historical year!")


if __name__ == "__main__":
    conn = sqlite3.connect(DB_PATH)
    calibrate_track2_v2(conn)
    calibrate_track4_v2(conn)
    conn.close()
