import glob
import json
import math
import os
import re
import sqlite3
import time
import unicodedata
from collections import Counter, defaultdict
from lxml import etree

DB_PATH = r".\dclp_lit_index.sqlite"
DCLP_DIR = r"idp_data\DCLP"
F1K_DIR = r".\greek_lit\First1KGreek\data"
CGL_DIR = r".\greek_lit\canonical-greekLit\data"

NS = {"tei": "http://www.tei-c.org/ns/1.0", "ti": "http://chs.harvard.edu/xmlns/cts"}
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

GREEK_WORD_RE = re.compile(r"[\u03b1-\u03c9]+")
KNOWN_AUTHOR_HINTS = re.compile(
    r"\b(homer|iliad|odyssey|plato|euripides|sophocles|aeschylus|aristophanes|"
    r"menander|demosthenes|isocrates|lysias|aeschines|thucydides|herodotus|"
    r"xenophon|polybius|diodorus|plutarch|strabo|galen|hippocrates|dioscorides|"
    r"hesiod|pindar|callimachus|apollonius|theocritus|aratos|aratus|ptolemy|"
    r"euclid|archimedes|aristotle|theophrastus|epicurus|philodemus|chrysippus|"
    r"philo|josephus|eusebius|origen|athanasius|basil|chrysostom|gregory|"
    r"gospel|matthew|mark|luke|john|acts|romans|corinthians|galatians|ephesians|"
    r"hebrews|revelation|genesis|exodus|leviticus|numbers|deuteronomy|psalm|"
    r"isaiah|jeremiah|daniel|septuagint|shepherd of hermas|didache|testament)\b",
    re.I,
)
UNID_HINTS = re.compile(
    r"(adespot|unidentified|unknown|uncertain|anonymous|dubium|fragment|"
    r"treatise|medical|recipe|magical|magic|astrolog|astronom|horoscop|"
    r"lexicon|glossary|commentary|scholi|antholog|florileg|gramm|school|"
    r"exercise|prose|verse|\?)",
    re.I,
)


def normalize_greek(text: str) -> str:
    if not text:
        return ""
    # Replace final sigma, strip diacritics, keep greek letters + spaces + '|'
    nfd = unicodedata.normalize("NFD", text)
    stripped = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    low = stripped.lower().replace("ς", "σ")
    # Keep Greek lowercase letters, spaces, and '|' gap marker
    out = []
    for ch in low:
        if "\u03b1" <= ch <= "\u03c9" or ch == "|":
            out.append(ch)
        else:
            out.append(" ")
    res = re.sub(r"\s+", " ", "".join(out)).strip()
    # Collapse repeated '|'
    res = re.sub(r"(\s*\|\s*)+", " | ", res).strip(" |")
    return res


def phonetic_greek(norm: str) -> str:
    if not norm:
        return ""
    # Iotacism & common koine vowel equivalences: ει->ι, αι->ε, οι->υ, ωι->ω, ηι->η
    s = norm
    s = s.replace("ει", "ι").replace("αι", "ε").replace("οι", "υ")
    s = s.replace("ωι", "ω").replace("ηι", "η")
    return s


def extract_dclp_edition(ed_root):
    """
    Returns (diplomatic_text, ink_gapped_norm, norm_all_words, phonetic_words,
             gap_count, line_count, line_gap_profile_json)
    """
    ink_chunks = []
    dip_chunks = []
    gap_count = 0
    lines = []
    cur_line_no = ""
    cur_col = ""
    cur_line_ink = []
    cur_line_left_gap = False
    cur_line_right_gap = False
    at_line_start = True

    def flush_line():
        nonlocal cur_line_no, cur_col, cur_line_ink, cur_line_left_gap, cur_line_right_gap, at_line_start
        if cur_line_no or cur_line_ink:
            line_str = normalize_greek("".join(cur_line_ink))
            words = [w for w in line_str.replace("|", " ").split() if w]
            lines.append({
                "col": cur_col,
                "ln": cur_line_no,
                "lgap": cur_line_left_gap,
                "rgap": cur_line_right_gap,
                "w1": words[0] if words else "",
                "wn": words[-1] if words else "",
                "txt": line_str[:120],
            })
        cur_line_ink = []
        cur_line_left_gap = False
        cur_line_right_gap = False
        at_line_start = True

    def add_ink(s):
        nonlocal at_line_start, cur_line_right_gap
        if not s:
            return
        ink_chunks.append(s)
        cur_line_ink.append(s)
        if s.strip():
            at_line_start = False
            cur_line_right_gap = False

    def add_gap():
        nonlocal gap_count, at_line_start, cur_line_left_gap, cur_line_right_gap
        gap_count += 1
        ink_chunks.append(" | ")
        cur_line_ink.append(" | ")
        if at_line_start:
            cur_line_left_gap = True
        cur_line_right_gap = True

    def walk(node, in_supplied=False, in_ex=False, choice_mode=None):
        nonlocal cur_line_no, cur_col, at_line_start
        tag = etree.QName(node).localname if isinstance(node.tag, str) else ""

        # Skip non-edition apparatus/notes/headers
        if tag in ("rdg", "note", "head", "del", "surplus", "fw", "figDesc"):
            if node.tail and not in_supplied:
                add_ink(node.tail)
                dip_chunks.append(node.tail)
            return

        if tag == "div" and node.get("subtype") == "column":
            cur_col = node.get("n", "")

        if tag == "lb":
            brk = node.get("break", "")
            flush_line()
            cur_line_no = node.get("n", "")
            if brk == "no":
                dip_chunks.append("-")
                # Only join ink directly if last token wasn't a gap
                if ink_chunks and ink_chunks[-1].strip() == "|":
                    pass
                # else: do not append space!
            else:
                ink_chunks.append(" ")
                dip_chunks.append("\n")
            if node.tail and not in_supplied:
                add_ink(node.tail)
                dip_chunks.append(node.tail)
            return

        if tag == "gap":
            dip_chunks.append("[...]")
            if not in_supplied:
                add_gap()
            if node.tail and not in_supplied:
                add_ink(node.tail)
                dip_chunks.append(node.tail)
            return

        if tag == "supplied":
            dip_chunks.append("[")
            if not in_supplied:
                add_gap()
            if node.text:
                dip_chunks.append(node.text)
            for ch in node:
                walk(ch, in_supplied=True, in_ex=in_ex, choice_mode=choice_mode)
            dip_chunks.append("]")
            if node.tail and not in_supplied:
                add_ink(node.tail)
                dip_chunks.append(node.tail)
            return

        if tag == "app":
            lem = node.find("tei:lem", namespaces=NS)
            if lem is not None:
                walk(lem, in_supplied=in_supplied, in_ex=in_ex, choice_mode=choice_mode)
            if node.tail and not in_supplied:
                add_ink(node.tail)
                dip_chunks.append(node.tail)
            return

        if tag == "choice":
            # For ink: prefer orig / sic / abbr
            pref = None
            for sub in ("orig", "sic", "abbr"):
                el = node.find(f"tei:{sub}", namespaces=NS)
                if el is not None:
                    pref = el
                    break
            if pref is None:
                for sub in ("reg", "corr", "expan"):
                    el = node.find(f"tei:{sub}", namespaces=NS)
                    if el is not None:
                        pref = el
                        break
            if pref is not None:
                walk(pref, in_supplied=in_supplied, in_ex=in_ex, choice_mode=choice_mode)
            if node.tail and not in_supplied:
                add_ink(node.tail)
                dip_chunks.append(node.tail)
            return

        if tag == "ex":
            dip_chunks.append("(")
            if node.text:
                dip_chunks.append(node.text)
            for ch in node:
                walk(ch, in_supplied=in_supplied, in_ex=True, choice_mode=choice_mode)
            dip_chunks.append(")")
            # Do not add <ex> letters to ink_chunks; emit space boundary if needed? No, <abbr>+<ex> is same word
            if node.tail and not in_supplied:
                add_ink(node.tail)
                dip_chunks.append(node.tail)
            return

        # Default element walk
        if node.text:
            dip_chunks.append(node.text)
            if not in_supplied and not in_ex:
                add_ink(node.text)
        for ch in node:
            walk(ch, in_supplied=in_supplied, in_ex=in_ex, choice_mode=choice_mode)
        if node.tail:
            dip_chunks.append(node.tail)
            if not in_supplied and not in_ex:
                add_ink(node.tail)

    walk(ed_root)
    flush_line()

    dip_text = re.sub(r"[ \t]+", " ", "".join(dip_chunks)).strip()
    ink_gapped = normalize_greek("".join(ink_chunks))
    norm_words_str = re.sub(r"\s*\|\s*", " ", ink_gapped).strip()
    norm_words_str = re.sub(r"\s+", " ", norm_words_str)
    phon = phonetic_greek(norm_words_str)
    return dip_text, ink_gapped, norm_words_str, phon, gap_count, len(lines), json.dumps(lines[:200], ensure_ascii=False)


def ingest_dclp(conn):
    t0 = time.time()
    files = sorted(glob.glob(os.path.join(DCLP_DIR, "**", "*.xml"), recursive=True))
    print(f"Ingesting {len(files)} DCLP XML files...")
    rows = []
    for idx, fp in enumerate(files):
        try:
            root = etree.parse(fp).getroot()
        except Exception:
            continue

        def first_text(xp):
            res = root.xpath(xp, namespaces=NS)
            if not res:
                return ""
            if isinstance(res[0], str):
                return res[0].strip()
            return " ".join("".join(r.itertext()).strip() for r in res if "".join(r.itertext()).strip())

        dclp_id = first_text("//tei:publicationStmt/tei:idno[@type='dclp']") or os.path.splitext(os.path.basename(fp))[0]
        tm_id = first_text("//tei:publicationStmt/tei:idno[@type='TM']")
        ldab_id = first_text("//tei:publicationStmt/tei:idno[@type='LDAB']")
        mp3_id = first_text("//tei:publicationStmt/tei:idno[@type='MP3']")
        dclp_hybrid = first_text("//tei:publicationStmt/tei:idno[@type='dclp-hybrid']")
        title = first_text("//tei:titleStmt/tei:title")

        anc_authors = "; ".join(
            "".join(a.itertext()).strip()
            for a in root.xpath("//tei:div[@subtype='ancientEdition']//tei:author", namespaces=NS)
            if "".join(a.itertext()).strip()
        )
        anc_works = "; ".join(
            "".join(w.itertext()).strip()
            for w in root.xpath("//tei:div[@subtype='ancientEdition']//tei:title", namespaces=NS)
            if "".join(w.itertext()).strip()
        )
        keywords = "; ".join(
            "".join(k.itertext()).strip()
            for k in root.xpath("//tei:profileDesc//tei:term", namespaces=NS)
            if "".join(k.itertext()).strip()
        )
        overview = first_text("//tei:div[@type='commentary']")
        inv_no = "; ".join(
            "".join(i.itertext()).strip()
            for i in root.xpath("//tei:msIdentifier//tei:idno", namespaces=NS)
            if "".join(i.itertext()).strip()
        )
        orig_place = first_text("//tei:history/tei:origin/tei:origPlace")
        provenance = "; ".join(
            "".join(p.itertext()).strip()
            for p in root.xpath("//tei:history/tei:provenance//tei:placeName", namespaces=NS)
            if "".join(p.itertext()).strip()
        )
        orig_date_text = first_text("//tei:history/tei:origin/tei:origDate")
        od_el = root.xpath("//tei:history/tei:origin/tei:origDate", namespaces=NS)
        d_nb = None
        d_na = None
        if od_el:
            try:
                if od_el[0].get("notBefore"):
                    d_nb = int(od_el[0].get("notBefore"))
            except ValueError:
                pass
            try:
                if od_el[0].get("notAfter"):
                    d_na = int(od_el[0].get("notAfter"))
            except ValueError:
                pass

        material = first_text("//tei:supportDesc//tei:material")
        obj_el = root.xpath("//tei:objectDesc", namespaces=NS)
        form = obj_el[0].get("form", "") if obj_el else ""
        lay_el = root.xpath("//tei:layoutDesc/tei:layout", namespaces=NS)
        columns = lay_el[0].get("columns", "") if lay_el else ""
        written_lines = lay_el[0].get("writtenLines", "") if lay_el else ""
        dimensions = first_text("//tei:supportDesc//tei:dimensions")
        if not dimensions:
            dimensions = first_text("//tei:layoutDesc/tei:layout/tei:p")

        img_urls = root.xpath("//tei:facsimile//tei:graphic/@url", namespaces=NS)
        illus = first_text("//tei:div[@subtype='illustrations']")
        image_info = "; ".join(img_urls) + ((" | " + illus) if illus else "")

        bib_ptrs = root.xpath("//tei:div[@type='bibliography']//tei:ptr/@target", namespaces=NS)
        bib_texts = [
            re.sub(r"\s+", " ", "".join(b.itertext()).strip())
            for b in root.xpath("//tei:div[@type='bibliography' and @subtype!='ancientEdition']//tei:bibl", namespaces=NS)
        ]
        biblio_refs = "; ".join(bib_ptrs + [b for b in bib_texts if b])

        rel_tms = set()
        for t in root.xpath("//tei:relation/@passive | //tei:relation/@active | //tei:ref/@target", namespaces=NS):
            for m in re.findall(r"(?:trismegistos\.org/text/|papyri\.info/(?:dclp|hgv|ddbdp)/)(\d+)", str(t)):
                if m != tm_id:
                    rel_tms.add(m)
        related_tms = ",".join(sorted(rel_tms))

        ed_divs = root.xpath("//tei:div[@type='edition']", namespaces=NS)
        edition_lang = ed_divs[0].get(XML_LANG, "") if ed_divs else ""

        dip_parts, ink_gapped_parts, norm_parts, phon_parts = [], [], [], []
        tot_gaps, tot_lines = 0, 0
        line_profiles = []
        for ed in ed_divs:
            d_t, i_g, n_w, p_w, gc, lc, lp = extract_dclp_edition(ed)
            if d_t:
                dip_parts.append(d_t)
            if i_g:
                ink_gapped_parts.append(i_g)
            if n_w:
                norm_parts.append(n_w)
            if p_w:
                phon_parts.append(p_w)
            tot_gaps += gc
            tot_lines += lc
            line_profiles.extend(json.loads(lp))

        dip_text = "\n---\n".join(dip_parts)
        ink_gapped = " | ".join(ink_gapped_parts)
        norm_greek = " ".join(norm_parts).strip()
        phon_greek = " ".join(phon_parts).strip()
        ink_word_count = len(norm_greek.split()) if norm_greek else 0

        has_ancient_ed = 1 if (anc_authors or anc_works) else 0
        title_has_author = 1 if KNOWN_AUTHOR_HINTS.search(title) else 0
        is_unidentified = 1 if (not has_ancient_ed and (not title_has_author or UNID_HINTS.search(title))) else 0
        if has_ancient_ed and UNID_HINTS.search(title + " " + anc_authors + " " + anc_works):
            # Mark uncertain/adespot tagged even with ancientEdition? Keep separate flag
            pass

        rows.append((
            dclp_id, tm_id, ldab_id, mp3_id, dclp_hybrid, fp, title,
            anc_authors, anc_works, keywords, overview,
            has_ancient_ed, title_has_author, is_unidentified,
            inv_no, orig_place, provenance, orig_date_text, d_nb, d_na,
            material, form, columns, written_lines, dimensions,
            image_info, biblio_refs, related_tms, edition_lang,
            dip_text, ink_gapped, norm_greek, phon_greek,
            ink_word_count, tot_gaps, tot_lines, json.dumps(line_profiles[:200], ensure_ascii=False)
        ))

    conn.executemany("""
        INSERT OR REPLACE INTO dclp_texts VALUES (
            ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
        )
    """, rows)
    conn.commit()
    print(f"Inserted {len(rows)} DCLP rows in {time.time()-t0:.1f}s.")


def load_cts_metadata(base_dir):
    groups = {}
    works = {}
    for fp in glob.glob(os.path.join(base_dir, "**", "__cts__.xml"), recursive=True):
        try:
            root = etree.parse(fp).getroot()
        except Exception:
            continue
        tag = etree.QName(root).localname
        if tag == "textgroup":
            urn = root.get("urn", "")
            names = ["".join(n.itertext()).strip() for n in root.xpath(".//ti:groupname", namespaces=NS)]
            if urn and names:
                groups[urn] = names[0]
        elif tag == "work":
            urn = root.get("urn", "")
            g_urn = root.get("groupUrn", "")
            titles = ["".join(t.itertext()).strip() for t in root.xpath(".//ti:title", namespaces=NS)]
            if urn:
                works[urn] = (g_urn, titles[0] if titles else "")
    return groups, works


def extract_lit_segments(xml_path):
    """Extract (ref_cite, raw_text) segments from a literary XML."""
    root = etree.parse(xml_path).getroot()
    body = root.find(".//tei:text/tei:body", namespaces=NS)
    if body is None:
        return []

    segments = []
    # Collect leaf textparts or paragraphs/lines
    def walk_lit(node, path_parts):
        tag = etree.QName(node).localname if isinstance(node.tag, str) else ""
        if tag in ("note", "teiHeader", "rdg", "del", "bibl", "fw"):
            return
        if tag == "div" and node.get("type") == "textpart":
            sub = node.get("subtype", "")
            n = node.get("n", "")
            label = f"{sub} {n}".strip() if n else sub
            new_path = path_parts + ([label] if label else [])
            # Check if this div contains child textpart divs
            child_tp = [c for c in node if isinstance(c.tag, str) and etree.QName(c).localname == "div" and c.get("type") == "textpart"]
            if child_tp:
                for c in node:
                    walk_lit(c, new_path)
            else:
                txt = extract_clean_text(node)
                if txt:
                    segments.append((" / ".join(new_path), txt))
            return
        for c in node:
            walk_lit(c, path_parts)

    def extract_clean_text(node):
        parts = []
        def rec(el):
            t = etree.QName(el).localname if isinstance(el.tag, str) else ""
            if t in ("note", "rdg", "del", "bibl", "fw", "head"):
                if el.tail:
                    parts.append(el.tail)
                return
            if t == "lb":
                if el.get("break") != "no":
                    parts.append(" ")
                if el.tail:
                    parts.append(el.tail)
                return
            if el.text:
                parts.append(el.text)
            for c in el:
                rec(c)
            if el.tail:
                parts.append(el.tail)
        rec(node)
        return "".join(parts)

    walk_lit(body, [])
    if not segments:
        # Fallback: extract entire body
        txt = extract_clean_text(body)
        if txt:
            segments.append(("body", txt))
    return segments


def ingest_literary_corpora(conn):
    t0 = time.time()
    token_df = Counter()
    work_id = 0
    chunk_id = 0
    total_words = 0

    for repo_name, base_dir in [("First1KGreek", F1K_DIR), ("canonical-greekLit", CGL_DIR)]:
        groups, works_cts = load_cts_metadata(base_dir)
        xmls = sorted(glob.glob(os.path.join(base_dir, "**", "*.xml"), recursive=True))
        grc_xmls = [
            fp for fp in xmls
            if os.path.basename(fp) != "__cts__.xml"
            and ("-grc" in os.path.basename(fp) or ".grc" in os.path.basename(fp) or "grc" in os.path.basename(fp).split(".")[-2])
        ]
        print(f"Ingesting {len(grc_xmls)} Greek works from {repo_name}...")

        chunk_batch = []
        work_batch = []
        for fp in grc_xmls:
            bn = os.path.basename(fp)
            parts = bn.split(".")
            work_urn = "urn:cts:greekLit:" + ".".join(parts[:2]) if len(parts) >= 3 else bn
            group_urn = "urn:cts:greekLit:" + parts[0] if parts else ""
            author = groups.get(group_urn, "")
            title = ""
            if work_urn in works_cts:
                g_u, title = works_cts[work_urn]
                if not author:
                    author = groups.get(g_u, "")

            try:
                segs = extract_lit_segments(fp)
            except Exception as e:
                continue

            if not author or not title:
                # Fallback from header
                try:
                    rt = etree.parse(fp).getroot()
                    if not author:
                        a_el = rt.xpath("//tei:titleStmt/tei:author", namespaces=NS)
                        if a_el:
                            author = "".join(a_el[0].itertext()).strip()
                    if not title:
                        t_el = rt.xpath("//tei:titleStmt/tei:title", namespaces=NS)
                        if t_el:
                            title = "".join(t_el[0].itertext()).strip()
                except Exception:
                    pass

            # Build normalized word stream with ref citations
            work_words = []
            work_refs = []
            for ref, raw_txt in segs:
                nw = normalize_greek(raw_txt).replace("|", " ").split()
                for w in nw:
                    if w:
                        work_words.append(w)
                        work_refs.append(ref)

            if not work_words:
                continue

            work_id += 1
            wc = len(work_words)
            total_words += wc
            work_batch.append((work_id, repo_name, work_urn, bn, author, title, wc, fp))

            # Overlapping sliding windows: 50 words, stride 25
            win = 50
            stride = 25
            c_idx = 0
            for start in range(0, wc, stride):
                end = min(start + win, wc)
                sub_words = work_words[start:end]
                if len(sub_words) < 8 and start > 0:
                    continue
                chunk_id += 1
                c_idx += 1
                ref_start = work_refs[start]
                ref_end = work_refs[end - 1]
                ref_cite = ref_start if ref_start == ref_end else f"{ref_start} .. {ref_end}"
                norm_str = " ".join(sub_words)
                chunk_batch.append((chunk_id, work_id, c_idx, ref_cite, norm_str, len(sub_words)))
                for tok in set(sub_words):
                    token_df[tok] += 1
                if end == wc:
                    break

            if len(chunk_batch) >= 20000:
                conn.executemany("INSERT INTO lit_chunks VALUES (?,?,?,?,?,?)", chunk_batch)
                chunk_batch.clear()
            if len(work_batch) >= 200:
                conn.executemany("INSERT INTO lit_works VALUES (?,?,?,?,?,?,?,?)", work_batch)
                work_batch.clear()

        if chunk_batch:
            conn.executemany("INSERT INTO lit_chunks VALUES (?,?,?,?,?,?)", chunk_batch)
        if work_batch:
            conn.executemany("INSERT INTO lit_works VALUES (?,?,?,?,?,?,?,?)", work_batch)
        conn.commit()

    print(f"Inserted {work_id} works, {chunk_id} chunks, {total_words:,} total words in {time.time()-t0:.1f}s.")
    print("Building token_df and FTS5 index...")
    t1 = time.time()
    df_rows = [(tok, df, math.log((chunk_id + 1) / (df + 1))) for tok, df in token_df.items()]
    conn.executemany("INSERT INTO lit_token_df VALUES (?,?,?)", df_rows)
    conn.commit()
    print(f"Inserted {len(df_rows)} unique tokens in {time.time()-t1:.1f}s.")

    t2 = time.time()
    conn.execute("""
        CREATE VIRTUAL TABLE lit_chunks_fts USING fts5(
            norm_greek,
            content='lit_chunks',
            content_rowid='chunk_id',
            tokenize='unicode61'
        );
    """)
    conn.execute("INSERT INTO lit_chunks_fts(lit_chunks_fts) VALUES('rebuild');")
    conn.commit()
    print(f"Built FTS5 index in {time.time()-t2:.1f}s.")


def main():
    for suffix in ("", "-wal", "-shm"):
        p = DB_PATH + suffix
        if os.path.exists(p):
            os.remove(p)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA temp_store=MEMORY;")

    conn.execute("""
        CREATE TABLE dclp_texts (
            dclp_id TEXT PRIMARY KEY,
            tm_id TEXT,
            ldab_id TEXT,
            mp3_id TEXT,
            dclp_hybrid TEXT,
            xml_path TEXT,
            title TEXT,
            authors TEXT,
            works TEXT,
            keywords TEXT,
            overview TEXT,
            has_ancient_ed INTEGER,
            title_has_author INTEGER,
            is_unidentified INTEGER,
            inv_no TEXT,
            orig_place TEXT,
            provenance TEXT,
            orig_date_text TEXT,
            date_not_before INTEGER,
            date_not_after INTEGER,
            material TEXT,
            form TEXT,
            columns TEXT,
            written_lines TEXT,
            dimensions TEXT,
            image_urls TEXT,
            biblio_refs TEXT,
            related_tms TEXT,
            edition_lang TEXT,
            diplomatic_text TEXT,
            ink_gapped TEXT,
            norm_greek TEXT,
            phonetic_greek TEXT,
            ink_word_count INTEGER,
            gap_count INTEGER,
            line_count INTEGER,
            line_gap_profile TEXT
        );
    """)
    conn.execute("CREATE INDEX idx_dclp_tm ON dclp_texts(tm_id);")
    conn.execute("CREATE INDEX idx_dclp_unid ON dclp_texts(is_unidentified, ink_word_count);")

    conn.execute("""
        CREATE TABLE lit_works (
            work_id INTEGER PRIMARY KEY,
            repo TEXT,
            work_urn TEXT,
            filename TEXT,
            author TEXT,
            title TEXT,
            word_count INTEGER,
            xml_path TEXT
        );
    """)
    conn.execute("""
        CREATE TABLE lit_chunks (
            chunk_id INTEGER PRIMARY KEY,
            work_id INTEGER,
            chunk_idx INTEGER,
            ref_cite TEXT,
            norm_greek TEXT,
            word_count INTEGER
        );
    """)
    conn.execute("CREATE INDEX idx_chunks_work ON lit_chunks(work_id);")
    conn.execute("""
        CREATE TABLE lit_token_df (
            token TEXT PRIMARY KEY,
            df INTEGER,
            idf REAL
        );
    """)

    ingest_dclp(conn)
    ingest_literary_corpora(conn)
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    conn.close()
    sz_mb = os.path.getsize(DB_PATH) / (1024 ** 2)
    print(f"Done! Final SQLite DB size: {sz_mb:.1f} MB")


if __name__ == "__main__":
    main()
