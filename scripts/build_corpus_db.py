import os
import re
import json
import sqlite3
import time
import unicodedata
from collections import Counter, defaultdict
from lxml import etree

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDP_DIR = os.path.join(BASE_DIR, "idp_data")
DB_PATH = os.path.join(BASE_DIR, "corpus_index.sqlite")

NS = {"tei": "http://www.tei-c.org/ns/1.0"}

def strip_diacritics(s: str) -> str:
    nfd = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")

def normalize_greek(s: str) -> str:
    s = strip_diacritics(s).lower()
    s = s.replace("ς", "σ")
    # Keep Greek, Latin, digits, whitespace
    s = re.sub(r"[^a-z\u0370-\u03ff\u1f00-\u1fff0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def phonetic_greek(norm_s: str) -> str:
    # Standard Greco-Roman Egypt iotacism & vowel-length normalization
    s = norm_s
    s = s.replace("ει", "ι").replace("αι", "ε").replace("οι", "υ")
    return s

def parse_year(val: str):
    if not val:
        return None
    m = re.match(r"^(-?\d{1,4})", val.strip())
    if m:
        return int(m.group(1))
    return None

def extract_ddbdp_text(body_el):
    """Extract raw diplomatic text (with [lb], [gap], [supplied]) and gap_count."""
    if body_el is None:
        return "", 0
    lines = []
    cur_line = []
    gap_count = 0

    def walk(el, in_reg=False):
        nonlocal gap_count
        tag = etree.QName(el).localname if isinstance(el.tag, str) else ""
        # Skip <reg> inside <choice> so we don't duplicate <orig><reg>
        if tag == "reg":
            return
        if tag == "note":
            return

        if tag == "lb":
            if cur_line:
                lines.append("".join(cur_line).strip())
                cur_line.clear()
            n = el.get("n", "?")
            cur_line.append(f"[{n}] ")
        elif tag == "gap":
            gap_count += 1
            qty = el.get("quantity", "")
            unit = el.get("unit", "")
            if qty:
                cur_line.append(f" [gap:{qty}{unit[:1]}] ")
            else:
                cur_line.append(" [gap] ")
        elif tag == "supplied":
            cur_line.append("[")
            if el.text:
                cur_line.append(el.text)
            for child in el:
                walk(child)
                if child.tail:
                    cur_line.append(child.tail)
            cur_line.append("]")
            return
        elif tag == "expan":
            if el.text:
                cur_line.append(el.text)
            for child in el:
                walk(child)
                if child.tail:
                    cur_line.append(child.tail)
            return
        elif tag == "ex":
            cur_line.append("(")
            if el.text:
                cur_line.append(el.text)
            for child in el:
                walk(child)
                if child.tail:
                    cur_line.append(child.tail)
            cur_line.append(")")
            return

        if el.text:
            cur_line.append(el.text)
        for child in el:
            walk(child)
            if child.tail:
                cur_line.append(child.tail)

    walk(body_el)
    if cur_line:
        lines.append("".join(cur_line).strip())
    return "\n".join(l for l in lines if l), gap_count

def extract_proper_nouns(raw_diplomatic: str):
    """Extract capitalized Greek/Latin words (excluding line-start artifacts if needed, though papyri rarely capitalize sentences)."""
    # Remove [n] line markers and [gap:...] markers
    cleaned = re.sub(r"\[\d+[a-zA-Z]?\]", " ", raw_diplomatic)
    cleaned = re.sub(r"\[gap[^\]]*\]", " ", cleaned)
    # Remove brackets but keep supplied letters
    cleaned = cleaned.replace("[", "").replace("]", "").replace("(", "").replace(")", "")
    tokens = re.findall(r"[A-Z\u0391-\u03a9\u1f08-\u1f6f\u1f88-\u1faf][a-zA-Z\u0370-\u03ff\u1f00-\u1fff]+", cleaned)
    out = []
    for t in tokens:
        nt = normalize_greek(t)
        if len(nt) >= 3:
            out.append(nt)
    return out

def create_schema(conn):
    cur = conn.cursor()
    cur.executescript("""
    PRAGMA journal_mode=WAL;
    PRAGMA synchronous=NORMAL;
    DROP TABLE IF EXISTS texts;
    DROP TABLE IF EXISTS hgv_meta;
    DROP TABLE IF EXISTS apis_meta;
    DROP TABLE IF EXISTS translations;
    DROP TABLE IF EXISTS known_links;

    CREATE TABLE texts (
        doc_id TEXT PRIMARY KEY,
        tm_id TEXT,
        hgv_ids TEXT,
        ddb_hybrid TEXT,
        collection TEXT,
        edition_title TEXT,
        lang TEXT,
        raw_diplomatic TEXT,
        norm_greek TEXT,
        phonetic_greek TEXT,
        proper_nouns TEXT,
        word_count INTEGER,
        gap_count INTEGER,
        xml_path TEXT
    );

    CREATE TABLE hgv_meta (
        hgv_id TEXT PRIMARY KEY,
        tm_id TEXT,
        ddb_hybrid TEXT,
        title TEXT,
        material TEXT,
        orig_place TEXT,
        provenance TEXT,
        orig_date_text TEXT,
        date_not_before INTEGER,
        date_not_after INTEGER,
        date_span INTEGER,
        commentary TEXT,
        other_pubs TEXT,
        bl_notes TEXT,
        principal_ed TEXT
    );

    CREATE TABLE apis_meta (
        apis_id TEXT PRIMARY KEY,
        tm_id TEXT,
        hgv_id TEXT,
        ddb_hybrid TEXT,
        inv_no TEXT,
        dimensions TEXT,
        summary TEXT,
        image_urls TEXT
    );

    CREATE TABLE translations (
        hgv_id TEXT PRIMARY KEY,
        tm_id TEXT,
        trans_text TEXT
    );

    CREATE TABLE known_links (
        tm_a TEXT,
        tm_b TEXT,
        link_type TEXT,
        evidence TEXT
    );
    """)
    conn.commit()

def ingest_ddbdp(conn):
    t0 = time.time()
    ddbdp_dir = os.path.join(IDP_DIR, "DDbDP")
    parser = etree.XMLParser(recover=True, huge_tree=True)
    batch = []
    count = 0
    for root_dir, _, files in os.walk(ddbdp_dir):
        for fname in files:
            if not fname.endswith(".xml"):
                continue
            fpath = os.path.join(root_dir, fname)
            try:
                tree = etree.parse(fpath, parser)
                root = tree.getroot()
                doc_id = root.get("{http://www.w3.org/XML/1998/namespace}id") or fname[:-4]
                tm_el = root.find(".//tei:publicationStmt/tei:idno[@type='TM']", NS)
                tm_id = tm_el.text.strip() if tm_el is not None and tm_el.text else ""
                hgv_els = root.findall(".//tei:publicationStmt/tei:idno[@type='HGV']", NS)
                hgv_ids = ",".join(el.text.strip() for el in hgv_els if el.text)
                hyb_el = root.find(".//tei:publicationStmt/tei:idno[@type='ddb-hybrid']", NS)
                ddb_hybrid = hyb_el.text.strip() if hyb_el is not None and hyb_el.text else ""
                collection = ddb_hybrid.split(";")[0] if ddb_hybrid else ""

                head_title = root.find(".//tei:body/tei:head//tei:title", NS)
                if head_title is None:
                    head_title = root.find(".//tei:titleStmt/tei:title", NS)
                edition_title = "".join(head_title.itertext()).strip() if head_title is not None else doc_id

                ed_div = root.find(".//tei:body//tei:div[@type='edition']", NS)
                lang = ed_div.get("{http://www.w3.org/XML/1998/namespace}lang", "") if ed_div is not None else ""
                raw_dip, gap_cnt = extract_ddbdp_text(ed_div if ed_div is not None else root.find(".//tei:body", NS))
                # Clean for norm_greek
                clean_for_norm = re.sub(r"\[\d+[a-zA-Z]?\]", " ", raw_dip)
                clean_for_norm = re.sub(r"\[gap[^\]]*\]", " ", clean_for_norm)
                clean_for_norm = clean_for_norm.replace("[", "").replace("]", "").replace("(", "").replace(")", "")
                norm = normalize_greek(clean_for_norm)
                phon = phonetic_greek(norm)
                pnouns = extract_proper_nouns(raw_dip)
                wcount = len(norm.split()) if norm else 0

                # Ensure unique doc_id if duplicates exist
                rel_path = os.path.relpath(fpath, IDP_DIR)
                batch.append((
                    doc_id, tm_id, hgv_ids, ddb_hybrid, collection, edition_title, lang,
                    raw_dip, norm, phon, json.dumps(pnouns, ensure_ascii=False), wcount, gap_cnt, rel_path
                ))
                count += 1
                if len(batch) >= 2000:
                    conn.executemany(
                        "INSERT OR REPLACE INTO texts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        batch
                    )
                    conn.commit()
                    batch.clear()
            except Exception as e:
                continue
    if batch:
        conn.executemany("INSERT OR REPLACE INTO texts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", batch)
        conn.commit()
    print(f"Ingested {count} DDbDP texts in {time.time()-t0:.1f}s")
    return count

def ingest_hgv(conn):
    t0 = time.time()
    hgv_dir = os.path.join(IDP_DIR, "HGV_meta_EpiDoc")
    parser = etree.XMLParser(recover=True, huge_tree=True)
    batch = []
    count = 0
    for root_dir, _, files in os.walk(hgv_dir):
        for fname in files:
            if not fname.endswith(".xml"):
                continue
            fpath = os.path.join(root_dir, fname)
            try:
                tree = etree.parse(fpath, parser)
                root = tree.getroot()
                fn_el = root.find(".//tei:publicationStmt/tei:idno[@type='filename']", NS)
                hgv_id = fn_el.text.strip() if fn_el is not None and fn_el.text else fname[:-4]
                tm_el = root.find(".//tei:publicationStmt/tei:idno[@type='TM']", NS)
                tm_id = tm_el.text.strip() if tm_el is not None and tm_el.text else ""
                hyb_el = root.find(".//tei:publicationStmt/tei:idno[@type='ddb-hybrid']", NS)
                ddb_hybrid = hyb_el.text.strip() if hyb_el is not None and hyb_el.text else ""
                title_el = root.find(".//tei:titleStmt/tei:title", NS)
                title = "".join(title_el.itertext()).strip() if title_el is not None else ""

                mat_el = root.find(".//tei:material", NS)
                material = "".join(mat_el.itertext()).strip() if mat_el is not None else ""

                op_el = root.find(".//tei:origin/tei:origPlace", NS)
                orig_place = "".join(op_el.itertext()).strip() if op_el is not None else ""

                prov_els = root.findall(".//tei:provenance//tei:placeName", NS)
                provenance = "; ".join("".join(p.itertext()).strip() for p in prov_els if "".join(p.itertext()).strip())

                od_el = root.find(".//tei:origin/tei:origDate", NS)
                orig_date_text = "".join(od_el.itertext()).strip() if od_el is not None else ""
                nb, na = None, None
                if od_el is not None:
                    when = od_el.get("when")
                    if when:
                        nb = na = parse_year(when)
                    else:
                        nb = parse_year(od_el.get("notBefore"))
                        na = parse_year(od_el.get("notAfter"))
                date_span = (na - nb) if (nb is not None and na is not None) else None

                comm_el = root.find(".//tei:div[@type='commentary']", NS)
                commentary = " ".join("".join(comm_el.itertext()).split()) if comm_el is not None else ""

                other_el = root.find(".//tei:div[@type='bibliography'][@subtype='otherPublications']", NS)
                other_pubs = " ".join("".join(other_el.itertext()).split()) if other_el is not None else ""

                bl_els = root.findall(".//tei:div[@type='bibliography'][@subtype='corrections']//tei:bibl[@type='BL']", NS)
                bl_notes = "; ".join(" ".join("".join(b.itertext()).split()) for b in bl_els)

                pe_el = root.find(".//tei:div[@type='bibliography'][@subtype='principalEdition']", NS)
                principal_ed = " ".join("".join(pe_el.itertext()).split()) if pe_el is not None else ""

                batch.append((
                    hgv_id, tm_id, ddb_hybrid, title, material, orig_place, provenance,
                    orig_date_text, nb, na, date_span, commentary, other_pubs, bl_notes, principal_ed
                ))
                count += 1
                if len(batch) >= 2000:
                    conn.executemany("INSERT OR REPLACE INTO hgv_meta VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", batch)
                    conn.commit()
                    batch.clear()
            except Exception:
                continue
    if batch:
        conn.executemany("INSERT OR REPLACE INTO hgv_meta VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", batch)
        conn.commit()
    print(f"Ingested {count} HGV metadata files in {time.time()-t0:.1f}s")
    return count

def ingest_apis(conn):
    t0 = time.time()
    apis_dir = os.path.join(IDP_DIR, "APIS")
    parser = etree.XMLParser(recover=True, huge_tree=True)
    batch = []
    count = 0
    for root_dir, _, files in os.walk(apis_dir):
        for fname in files:
            if not fname.endswith(".xml"):
                continue
            fpath = os.path.join(root_dir, fname)
            try:
                tree = etree.parse(fpath, parser)
                root = tree.getroot()
                ap_el = root.find(".//tei:publicationStmt/tei:idno[@type='apisid']", NS)
                apis_id = ap_el.text.strip() if ap_el is not None and ap_el.text else fname[:-4]
                tm_el = root.find(".//tei:publicationStmt/tei:idno[@type='TM']", NS)
                tm_id = tm_el.text.strip() if tm_el is not None and tm_el.text else ""
                hgv_el = root.find(".//tei:publicationStmt/tei:idno[@type='HGV']", NS)
                hgv_id = hgv_el.text.strip() if hgv_el is not None and hgv_el.text else ""
                hyb_el = root.find(".//tei:publicationStmt/tei:idno[@type='ddb-hybrid']", NS)
                ddb_hybrid = hyb_el.text.strip() if hyb_el is not None and hyb_el.text else ""

                inv_el = root.find(".//tei:msIdentifier/tei:idno[@type='invNo']", NS)
                inv_no = "".join(inv_el.itertext()).strip() if inv_el is not None else ""

                sup_el = root.find(".//tei:supportDesc", NS)
                dimensions = " ".join("".join(sup_el.itertext()).split()) if sup_el is not None else ""

                sum_el = root.find(".//tei:summary", NS)
                summary = " ".join("".join(sum_el.itertext()).split()) if sum_el is not None else ""

                graphics = [g.get("url") for g in root.findall(".//tei:graphic", NS) if g.get("url")]

                batch.append((apis_id, tm_id, hgv_id, ddb_hybrid, inv_no, dimensions, summary, json.dumps(graphics)))
                count += 1
                if len(batch) >= 2000:
                    conn.executemany("INSERT OR REPLACE INTO apis_meta VALUES (?,?,?,?,?,?,?,?)", batch)
                    conn.commit()
                    batch.clear()
            except Exception:
                continue
    if batch:
        conn.executemany("INSERT OR REPLACE INTO apis_meta VALUES (?,?,?,?,?,?,?,?)", batch)
        conn.commit()
    print(f"Ingested {count} APIS files in {time.time()-t0:.1f}s")
    return count

def ingest_translations(conn):
    t0 = time.time()
    tr_dir = os.path.join(IDP_DIR, "Translations")
    parser = etree.XMLParser(recover=True, huge_tree=True)
    batch = []
    count = 0
    for root_dir, _, files in os.walk(tr_dir):
        for fname in files:
            if not fname.endswith(".xml") or fname == "glossary.xml":
                continue
            fpath = os.path.join(root_dir, fname)
            try:
                tree = etree.parse(fpath, parser)
                root = tree.getroot()
                fn_el = root.find(".//tei:publicationStmt/tei:idno[@type='filename']", NS)
                hgv_id = fn_el.text.strip() if fn_el is not None and fn_el.text else fname[:-4]
                tm_el = root.find(".//tei:publicationStmt/tei:idno[@type='TM']", NS)
                tm_id = tm_el.text.strip() if tm_el is not None and tm_el.text else ""
                body_el = root.find(".//tei:body", NS)
                trans_text = " ".join("".join(body_el.itertext()).split()) if body_el is not None else ""
                batch.append((hgv_id, tm_id, trans_text))
                count += 1
                if len(batch) >= 2000:
                    conn.executemany("INSERT OR REPLACE INTO translations VALUES (?,?,?)", batch)
                    conn.commit()
                    batch.clear()
            except Exception:
                continue
    if batch:
        conn.executemany("INSERT OR REPLACE INTO translations VALUES (?,?,?)", batch)
        conn.commit()
    print(f"Ingested {count} Translations in {time.time()-t0:.1f}s")
    return count

def build_known_links_and_indexes(conn):
    t0 = time.time()
    cur = conn.cursor()
    cur.execute("CREATE INDEX IF NOT EXISTS idx_texts_tm ON texts(tm_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_texts_col ON texts(collection)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_hgv_tm ON hgv_meta(tm_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_apis_tm ON apis_meta(tm_id)")
    conn.commit()

    links = set()

    # 1. Shared archive mentions in HGV commentary ("Archiv des ..." or "archive of ...")
    arch_groups = defaultdict(set)
    cur.execute("SELECT tm_id, commentary FROM hgv_meta WHERE tm_id != '' AND commentary != ''")
    for tm_id, comm in cur.fetchall():
        # Extract archive phrase
        m = re.search(r"((?:Archiv|archive)\s+(?:des|der|of)\s+[^.;,]+)", comm, re.IGNORECASE)
        if m:
            arch_name = re.sub(r"\s+", " ", m.group(1).strip().lower())
            arch_groups[arch_name].add(tm_id)

    for arch_name, tms in arch_groups.items():
        if 2 <= len(tms) <= 200:
            tms_list = sorted(tms)
            for i in range(len(tms_list)):
                for j in range(i + 1, len(tms_list)):
                    links.add((tms_list[i], tms_list[j], "same_archive_hgv", arch_name))

    # 2. Direct TM mentions or shared inv_no in APIS
    inv_groups = defaultdict(set)
    cur.execute("SELECT tm_id, inv_no FROM apis_meta WHERE tm_id != '' AND inv_no != ''")
    for tm_id, inv in cur.fetchall():
        norm_inv = re.sub(r"\s+", "", inv.lower())
        if len(norm_inv) >= 5:
            inv_groups[norm_inv].add(tm_id)
    for inv, tms in inv_groups.items():
        if 2 <= len(tms) <= 20:
            tms_list = sorted(tms)
            for i in range(len(tms_list)):
                for j in range(i + 1, len(tms_list)):
                    links.add((tms_list[i], tms_list[j], "same_inv_no", inv))

    # 3. Direct TM numbers mentioned in HGV commentary
    cur.execute("SELECT tm_id, commentary, other_pubs FROM hgv_meta WHERE tm_id != ''")
    for tm_id, comm, other in cur.fetchall():
        for txt in (comm, other):
            if not txt:
                continue
            for m in re.finditer(r"\bTM\s*(\d{1,7})\b", txt):
                other_tm = m.group(1)
                if other_tm != tm_id:
                    a, b = sorted([tm_id, other_tm])
                    links.add((a, b, "hgv_tm_ref", m.group(0)))

    conn.executemany("INSERT INTO known_links VALUES (?,?,?,?)", list(links))
    cur.execute("CREATE INDEX IF NOT EXISTS idx_links_ab ON known_links(tm_a, tm_b)")
    conn.commit()
    print(f"Built {len(links)} known_links and indexes in {time.time()-t0:.1f}s")

if __name__ == "__main__":
    conn = sqlite3.connect(DB_PATH)
    create_schema(conn)
    c_ddb = ingest_ddbdp(conn)
    c_hgv = ingest_hgv(conn)
    c_apis = ingest_apis(conn)
    c_tr = ingest_translations(conn)
    build_known_links_and_indexes(conn)
    conn.close()
    print("DONE!", c_ddb, c_hgv, c_apis, c_tr)
