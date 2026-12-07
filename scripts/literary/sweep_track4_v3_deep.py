import os
import sqlite3, re, json, math, datetime
import ephem

conn = sqlite3.connect(r'.\dclp_lit_index.sqlite')
conn3 = sqlite3.connect(r'corpus_index.sqlite')

PLANETS = {
    'Saturn': (ephem.Saturn, [r'κρονο[υσωι]', r'κρον\b', r'φαινων']),
    'Jupiter': (ephem.Jupiter, [r'ζευ[σ]?', r'διο[σ]?', r'διι\b', r'φαεθων']),
    'Mars': (ephem.Mars, [r'αρη[σν]?', r'αρε[ωι]σ?', r'πυροει[σ]']),
    'Sun': (ephem.Sun, [r'ηλιο[υσωιν]?', r'ηλι[ε]?', r'ηλει[νο]', r'ηλισ']),
    'Venus': (ephem.Venus, [r'αφροδ[ε]?ιτ[ησν]?', r'αφροδ\b', r'φωσφορ', r'αρχ?φοδιτ']),
    'Mercury': (ephem.Mercury, [r'ερμη[σν]?', r'ερμου', r'ερμ\b', r'στιλβων']),
    'Moon': (ephem.Moon, [r'σελην[ησν]?', r'σελ\b']),
}
ZODIAC = [
    ('Aries', 0, [r'κρι[ωο]']),
    ('Taurus', 30, [r'ταυρ[ωο]']),
    ('Gemini', 60, [r'διδυμ[οω]']),
    ('Cancer', 90, [r'καρκιν[ωο]']),
    ('Leo', 120, [r'λεοντ', r'λεων']),
    ('Virgo', 150, [r'παρθεν[ωο]']),
    ('Libra', 180, [r'ζυγ[ωο]', r'χηλ[α]']),
    ('Scorpio', 210, [r'σκορπ[ι]?']),
    ('Sagittarius', 240, [r'τοξοτ', r'τοξ[ωο]']),
    ('Capricorn', 270, [r'αιγοκ', r'εγοκ', r'αιγωκ', r'εγωκ', r'ιεγοκ', r'ευοκ']),
    ('Aquarius', 300, [r'υδροχ', r'υδρηχ', r'υδροκ', r'ητροχ']),
    ('Pisces', 330, [r'ιχθυ[σ]?', r'ειχθυ']),
]

MONTHS = {
    'θωθ': 1, 'φαωφι': 2, 'αθυρ': 3, 'χoιακ': 4, 'χοιακ': 4, 'τυβι': 5, 'μεχειρ': 6,
    'φαμενωθ': 7, 'φαρμουθι': 8, 'παχων': 9, 'παυνι': 10, 'επειφ': 11, 'επιφ': 11, 'μεσορη': 12
}

def strip_acc(s):
    import unicodedata
    s = unicodedata.normalize('NFD', s or '')
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower().replace('ς', 'σ')

# Gather ALL astro/horoscope candidates from DCLP & DDB
dclp_rows = conn.execute("""
    SELECT dclp_id, tm_id, dclp_hybrid, title, orig_date_text, date_not_before, date_not_after, diplomatic_text, norm_greek, biblio_refs, overview
    FROM dclp_texts
    WHERE lower(title || ' ' || coalesce(keywords,'') || ' ' || coalesce(dclp_hybrid,'') || ' ' || coalesce(overview,'')) LIKE '%horoscop%'
       OR lower(title || ' ' || coalesce(keywords,'') || ' ' || coalesce(dclp_hybrid,'')) LIKE '%astr%'
       OR norm_greek LIKE '%ωροσκοπ%'
       OR (norm_greek LIKE '%κρονοσ%' AND norm_greek LIKE '%ζευ%');
""").fetchall()

ddb_rows = conn3.execute("""
    SELECT t.tm_id, t.doc_id, t.ddb_hybrid, coalesce(h.title, t.edition_title), h.orig_date_text, h.date_not_before, h.date_not_after, t.raw_diplomatic, t.norm_greek, t.collection
    FROM texts t LEFT JOIN hgv_meta h ON h.tm_id = t.tm_id
    WHERE lower(coalesce(t.edition_title,'')) LIKE '%horos%' OR lower(coalesce(t.edition_title,'')) LIKE '%astr%'
       OR lower(coalesce(h.title,'')) LIKE '%horos%' OR t.norm_greek LIKE '%ωροσκοπ%'
       OR (t.norm_greek LIKE '%κρονοσ%' AND t.norm_greek LIKE '%ζευ%');
""").fetchall()

print(f"Found DCLP astro/horoscope rows: {len(dclp_rows)}, DDB rows: {len(ddb_rows)}")

def check_unpinned(date_str, nb, na):
    ds = (date_str or '').lower()
    if nb is None or na is None:
        return True
    try:
        span = int(na) - int(nb)
    except Exception:
        span = 999
    if span > 10 or '?' in ds or 'nach' in ds or 'unbekannt' in ds or 'undated' in ds or not ds.strip():
        return True
    return False

with open(r'.\scratch\track4_all_inventory.txt', 'w', encoding='utf-8') as f:
    f.write(f"DCLP ({len(dclp_rows)}) & DDB ({len(ddb_rows)}) Astronomical/Horoscope Inventory\n\n")
    for src, rows in [('DCLP', dclp_rows), ('DDB', ddb_rows)]:
        f.write(f"=== {src} ===\n")
        for r in rows:
            did, tm, hyb, title, dt, nb, na, raw, ng, extra1, extra2 = r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10] if len(r)>10 else ''
            unp = check_unpinned(dt, nb, na)
            low_raw = strip_acc(raw)
            # count distinct planets and signs mentioned
            p_found = [p for p, (_, pats) in PLANETS.items() if any(re.search(pat, low_raw) for pat in pats)]
            z_found = [z for z, _, pats in ZODIAC if any(re.search(pat, low_raw) for pat in pats)]
            deg_hits = len(re.findall(r'μοιρ?\(?[α-ω]?\)?\s*[α-λ]?\b', low_raw))
            if unp or len(p_found) >= 2 or 'astr' in (hyb or '').lower():
                prev = (raw or '').replace('\n', ' | ')[:260]
                f.write(f"[{src}] id={did} tm={tm} hyb={hyb} | {title} | date={dt} ({nb}..{na}) | unp={unp} | P={len(p_found)}({','.join(p_found)}) Z={len(z_found)} degs={deg_hits}\n")
                f.write(f"   TEXT: {prev}\n\n")

print("WROTE track4_all_inventory.txt")
