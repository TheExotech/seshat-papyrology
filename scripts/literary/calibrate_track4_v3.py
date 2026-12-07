import os
import math
import re
import sqlite3
import time
import unicodedata
import ephem

DB_PATH = r".\dclp_lit_index.sqlite"


def pnorm(s):
    nfd = unicodedata.normalize("NFD", s)
    st = "".join(c for c in nfd if unicodedata.category(c) != "Mn").lower().replace("ς", "σ")
    st = re.sub(r"[^\u03b1-\u03c9]", "", st)
    # Apply phonetic folding so αιγοκαιρω == εγοκερω, υδρηχω == υδριχω, αφροδειτη == αφροδιτη
    return st.replace("ει", "ι").replace("αι", "ε").replace("οι", "υ").replace("ωι", "ω").replace("ηι", "η")


# Phonetic stems -> Zodiac index (0..11)
SIGN_STEMS = [
    ("κρι", 0),
    ("ταυρ", 1),
    ("διδυμ", 2),
    ("καρκιν", 3),
    ("λεον", 4),
    ("λεων", 4),
    ("παρθεν", 5),
    ("ζυγ", 6),
    ("χηλ", 6),
    ("σκορπ", 7),
    ("τοξ", 8),
    ("εγοκερ", 9),
    ("υδροχ", 10),
    ("υδρηχ", 10),
    ("ητροχ", 10),
    ("ιχθυ", 11),
]

PLANET_EXACT = {
    pnorm(k): v
    for v, ks in {
        "Sun": ["ηλιος", "ηλιου", "ηλιω", "ηλιον", "ηλις", "ηλιν", "ηλειν"],
        "Moon": ["σεληνη", "σεληνης", "σεληνην", "σεληνηι", "ληνη"],
        "Saturn": ["κρονος", "κρονου", "κρονω", "κρονον", "φαινων"],
        "Jupiter": ["ζευς", "διος", "διι", "δια", "ζεους", "φαεθων"],
        "Mars": ["αρης", "αρεος", "αρεως", "αρει", "αρην", "πυροεις"],
        "Venus": ["αφροδιτη", "αφροδιτης", "αφροδιτην", "αφροδειτη", "αφροδειτης", "αφροδειτην", "φωσφορος", "εωσφορος"],
        "Mercury": ["ερμης", "ερμου", "ερμη", "ερμηι", "ερμην", "ερμου", "στιλβων"],
    }.items()
    for k in ks
}


def match_sign(pw: str):
    if len(pw) < 3:
        return None
    if pw in ("κριοσ", "κριω", "κριωι", "κριου", "κριον"):
        return 0
    for stem, idx in SIGN_STEMS:
        if stem == "κρι":
            continue
        if pw.startswith(stem) and len(pw) >= len(stem):
            return idx
    # Handle truncated αιγο / το / παρθε at gap only if >= 4 chars
    if pw in ("εγο", "εγοκ"):
        return 9
    if pw in ("τοξο", "τοξοτ"):
        return 8
    return None


def parse_horoscope_blocks_v3(dip_text: str):
    """Parse horoscope blocks directly from diplomatic_text (keeping [supplied] brackets resolved where obvious, and splitting on [...] gaps / lines)."""
    # Replace [word] -> word if inside word, but [...] -> __GAP__
    cleaned = re.sub(r"\[\.\.\.\]", " __GAP__ ", dip_text)
    cleaned = re.sub(r"[\[\]\(\)]", "", cleaned)
    # Split blocks on γένεσις
    raw_tokens = re.split(r"\s+", cleaned.strip())
    blocks = []
    cur = []
    for tok in raw_tokens:
        if not tok:
            continue
        pw = pnorm(tok) if tok != "__GAP__" else "__GAP__"
        if pw.startswith("γενεσ") and cur:
            blocks.append(cur)
            cur = [pw]
        else:
            cur.append(pw)
    if cur:
        blocks.append(cur)

    parsed_blocks = []
    for blk in blocks:
        found = {}
        pending = []
        for pw in blk:
            if pw == "__GAP__":
                # Do NOT bleed across a large lacuna if pending already waited > 0
                pending = []
                continue
            if pw in PLANET_EXACT:
                pending.append(PLANET_EXACT[pw])
            else:
                s_idx = match_sign(pw)
                if s_idx is not None and pending:
                    for p in pending:
                        if p not in found:
                            found[p] = s_idx
                    pending = []
                elif pw.startswith("ετου") or pw.startswith("νυκτ") or pw.startswith("ημερ"):
                    pending = []
        if len(found) >= 3:
            parsed_blocks.append(found)
    return parsed_blocks


def ecl_lon_of_date(body, dt):
    body.compute(dt)
    ecl = ephem.Ecliptic(body, epoch=dt)
    return math.degrees(ecl.lon) % 360.0


def solve_horoscope_dates_v3(planet_signs: dict, start_year=-100, end_year=500, tol_deg=5.5):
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


def main():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("""
        SELECT dclp_id, title, orig_date_text, diplomatic_text
        FROM dclp_texts
        WHERE (lower(title) LIKE '%horoscop%' OR lower(keywords) LIKE '%horoscop%')
          AND edition_lang='grc' AND ink_word_count >= 12
        ORDER BY dclp_id
    """).fetchall()

    tested, hits = 0, 0
    for did, title, odt, dip in rows:
        yrs_in_meta = [int(x) for x in re.findall(r"(?:AD\s*|A\.D\.\s*|\.\s*)(\d{2,3})\b", title + " " + odt)]
        if not yrs_in_meta:
            continue
        blocks = parse_horoscope_blocks_v3(dip)
        for b_idx, ps in enumerate(blocks):
            if len(ps) < 4:
                continue
            tested += 1
            clusters = solve_horoscope_dates_v3(ps, start_year=1, end_year=400, tol_deg=5.5)
            years_found = sorted(set(c[len(c)//2][1] for c in clusters))
            hit = any(any(abs(y - ey) <= 1 for ey in yrs_in_meta) for y in years_found)
            if hit:
                hits += 1
            print(f"  DCLP {did}[{b_idx}] (meta={yrs_in_meta}): {len(ps)} planets {ps} -> {len(clusters)} wins {years_found[:6]} | HIT={hit}")
            if tested >= 14:
                break
        if tested >= 14:
            break
    print(f"Track 4 v3 Controls: {hits}/{tested} matched exact historical year!")
    conn.close()


if __name__ == "__main__":
    main()
