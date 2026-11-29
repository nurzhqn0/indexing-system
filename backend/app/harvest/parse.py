"""Parse OAI-PMH oai_dc pages into ArticleRecord objects (S1).

Years: `source_year` is the issue year parsed from dc:source, `date_year` the first four digits
of dc:date. `year` = source_year if present, else date_year, because Scopus-style PUBYEAR
refers to the issue year, which can differ from the online date.
"""
import difflib
import hashlib
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date

from app.normalize import detect_lang
from app.textfix import clean_spaces, dominant_script, fix_name, fix_text, fix_text_homoglyphs

NS = {"oai": "http://www.openarchives.org/OAI/2.0/",
      "dc": "http://purl.org/dc/elements/1.1/"}
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
_LANG_MAP = {"en": "en", "ru": "ru", "kk": "kk", "kz": "kk"}
_DC_LANG = {"eng": "en", "rus": "ru", "kaz": "kk"}
_ISSN = re.compile(r"^\d{4}-\d{3}[\dXx]$")

_TR = {"а": "a", "ә": "a", "б": "b", "в": "v", "г": "g", "ғ": "g", "д": "d", "е": "e", "ё": "e",
       "ж": "zh", "з": "z", "и": "i", "і": "i", "й": "i", "к": "k", "қ": "k", "л": "l", "м": "m",
       "н": "n", "ң": "n", "о": "o", "ө": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
       "ұ": "u", "ү": "u", "ф": "f", "х": "h", "һ": "h", "ц": "c", "ч": "c", "ш": "s", "щ": "s",
       "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "u", "я": "a"}


@dataclass
class TextItem:
    lang: str
    field: str            # 'title' | 'abstract'
    text: str
    text_raw: str
    fixes: list = field(default_factory=list)


@dataclass
class AuthorRef:
    raw_name: str
    clean_name: str
    script: str
    family: str
    given: str
    initials: str
    match_key: str
    fixes: list = field(default_factory=list)


@dataclass
class ArticleRecord:
    source_key: str
    oai_identifier: str
    datestamp: str
    deleted: bool = False
    status: str = "active"
    url: str | None = None
    doi: str | None = None
    pub_date: date | None = None
    year: int | None = None
    source_year: int | None = None
    date_year: int | None = None
    volume: str | None = None
    issue: str | None = None
    source_raw: str | None = None
    primary_lang: str | None = None
    raw_sha256: str | None = None
    texts: list = field(default_factory=list)
    keywords: list = field(default_factory=list)   # (lang, keyword, keyword_norm-source text)
    authors: list = field(default_factory=list)
    fixes: list = field(default_factory=list)


def translit(s: str) -> str:
    return "".join(_TR.get(c, c) for c in s.lower())


def loose_key(s: str) -> str:
    """Script-independent key for comparing names: transliterate, fold spelling variants."""
    t = translit(s)
    for a, b in (("dzh", "j"), ("zh", "j"), ("kh", "h"), ("sh", "s"), ("ch", "c"),
                 ("ts", "c"), ("yu", "u"), ("ya", "a"), ("y", "i"), ("w", "v"), ("x", "ks")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z]", "", t)


def parse_name(raw: str) -> AuthorRef:
    fixed, fixes = fix_name(raw.strip())
    clean = clean_spaces(fixed)
    if "," in clean:
        family, given = (p.strip() for p in clean.split(",", 1))
    elif (m := re.match(r"^((?:[^\W\d_]\.\s*)+)(\S.*)$", clean)):      # "A.Boranbayev", "N. Temirgaliyev"
        given, family = m.group(1).strip(), m.group(2).strip()
    elif (m := re.match(r"^(.+?)\s+((?:[^\W\d_]\.\s*)+)$", clean)):    # "Темірғалиев Н."
        family, given = m.group(1).strip(), m.group(2).strip()
    else:
        parts = clean.split(" ")
        family, given = (parts[-1], " ".join(parts[:-1])) if len(parts) > 1 else (clean, "")
    initials = "".join(m[0].upper() for m in re.findall(r"[^\W\d_]+", given))
    if re.fullmatch(r"(?:[^\W\d_]\.\s*)+", given):       # "О.А." -> one letter each
        initials = "".join(re.findall(r"[^\W\d_]", given)).upper()
    letters = re.findall(r"[^\W\d_]", clean)
    cyr = sum("Ѐ" <= c <= "ӿ" for c in letters)
    lat = len(letters) - cyr
    script = "mixed" if cyr and lat else "cyrillic" if cyr else "latin"
    match_key = (loose_key(family) + " " + loose_key(initials[:1])).strip()
    return AuthorRef(raw.strip(), clean, script, family, given, initials, match_key, fixes)


_INITIAL = re.compile(r"^(?:[^\W\d_]\.)+$")


def strip_author_prefix(title: str, authors: list):
    """Drop leading `initials family` / `family initials` tokens that match a creator."""
    toks = title.split()
    changed = True
    while changed and toks:
        changed = False
        for a in authors:
            n = _match_prefix(toks, a)
            if n:
                toks = toks[n:]
                changed = True
                break
    return " ".join(toks)


def _initial_letters(tok: str) -> str:
    return translit(tok.replace(".", ""))


def _match_prefix(toks, a: AuthorRef) -> int:
    fam = loose_key(a.family)
    want = "".join(loose_key(c) for c in a.initials)

    def family_ok(t):
        k = loose_key(t)
        return len(k) >= 3 and difflib.SequenceMatcher(None, k, fam).ratio() >= 0.75

    def initials_ok(ts):
        got = "".join(loose_key(t.replace(".", "")) for t in ts)
        return bool(got) and (got == want or want.startswith(got) or got.startswith(want))

    # initials first: "О.А. Jurakhonov", "Н. Темиргалиев", "Л. Н. Иванов"
    i = 0
    while i < len(toks) and _INITIAL.match(toks[i]):
        i += 1
    if i and i < len(toks) and initials_ok(toks[:i]) and family_ok(toks[i]):
        return i + 1
    # full given name: "Dinh Dung", "Динь Зунг" (either order)
    if a.given and not _INITIAL.match(a.given.replace(" ", "")) and len(toks) >= 2:
        both = loose_key("".join(toks[:2]))
        for ref in (fam + loose_key(a.given), loose_key(a.given) + fam):
            if len(both) >= 4 and difflib.SequenceMatcher(None, both, ref).ratio() >= 0.8:
                return 2
    # family first: "Temirgaliyev N."
    if toks and family_ok(toks[0]):
        j = 1
        while j < len(toks) and _INITIAL.match(toks[j]):
            j += 1
        if j > 1 and initials_ok(toks[1:j]):
            return j
    return 0


def _lang_of(el, text, default):
    """(lang, from_tag). A tag is overridden only when Cyrillic is the majority script of the
    homoglyph-fixed text (OJS tags some Russian/Kazakh text en-US); one stray Cyrillic or
    Kazakh letter in English text does not count. Untagged text is detected."""
    raw = (el.get(XML_LANG) or "")[:2].lower()
    if raw in _LANG_MAP:
        if raw == "en" and dominant_script(fix_text_homoglyphs(text)[0]) == "cyr":
            return detect_lang(fix_text_homoglyphs(text)[0]), False
        return _LANG_MAP[raw], True
    d = detect_lang(text)
    return (d if d != "unknown" else default), False


def split_keywords(text: str):
    parts = re.split(r"[;,]", text)
    return [p.strip(" \t\r\n.,;:") for p in parts if p.strip(" \t\r\n.,;:")]


def parse_source(source_raw: str):
    """Best-effort (year, volume, issue) from the OJS dc:source string."""
    year = volume = issue = None
    m = re.search(r"\((\d{4})\)", source_raw) or re.search(r"\b(\d{4}):", source_raw)
    if m:
        year = int(m.group(1))
    m = re.search(r"\bVol(?:ume)?\.?\s*(\d+)", source_raw, re.I)
    if m:
        volume = m.group(1)
    m = re.search(r"\bNo\.?\s*(\d+)", source_raw, re.I)
    if m:
        issue = m.group(1)
    return year, volume, issue


def _parse_date(s: str):
    m = re.match(r"(\d{4})(?:-(\d{2})-(\d{2}))?", s.strip())
    if not m:
        return None, None
    year = int(m.group(1))
    try:
        return (date(year, int(m.group(2)), int(m.group(3))) if m.group(2) else None), year
    except ValueError:
        return None, year


_BAD_CHARS = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


def _root(xml_bytes: bytes):
    """Parse a page; OJS sometimes emits control characters that are illegal in XML 1.0."""
    text = _BAD_CHARS.sub("", xml_bytes.decode("utf-8", errors="replace"))
    return ET.fromstring(text.encode("utf-8"))


def resumption_info(xml_bytes: bytes):
    """(token or None, completeListSize or None) from a ListRecords page."""
    root = _root(xml_bytes)
    tok = root.find(".//oai:resumptionToken", NS)
    if tok is None:
        return None, None
    size = tok.get("completeListSize")
    return (tok.text or "").strip() or None, int(size) if size else None


def _parse_record(rec, source_key) -> ArticleRecord:
    hdr = rec.find("oai:header", NS)
    out = ArticleRecord(source_key, hdr.findtext("oai:identifier", "", NS).strip(),
                        hdr.findtext("oai:datestamp", "", NS).strip())
    if hdr.get("status") == "deleted":
        out.deleted = True
        return out
    out.raw_sha256 = hashlib.sha256(ET.tostring(rec, encoding="utf-8")).hexdigest()
    dc = rec.find("oai:metadata/{http://www.openarchives.org/OAI/2.0/oai_dc/}dc", NS)
    if dc is None:
        out.deleted = True      # nothing to import
        return out
    g = lambda name: dc.findall(f"dc:{name}", NS)
    txt = lambda el: re.sub(r"\s+", " ", (el.text or "").replace("\xad", "")).strip()

    for el in g("identifier"):
        v = txt(el)
        m = re.search(r"(10\.\d{4,9}/\S+)", v)
        if v.startswith("http") and "/article/view/" in v and not out.url:
            out.url = v
        elif m and not out.doi:
            out.doi = m.group(1)
    for el in g("date"):
        out.pub_date, out.date_year = _parse_date(txt(el))
        break
    sources = [txt(el) for el in g("source") if txt(el) and not _ISSN.match(txt(el))]
    if sources:
        out.source_raw = sources[0]
        out.source_year, out.volume, out.issue = parse_source(out.source_raw)
    out.year = out.source_year or out.date_year
    dcl = [txt(el) for el in g("language")]
    out.primary_lang = _DC_LANG.get(dcl[0][:3].lower()) if dcl else None

    out.authors = [parse_name(txt(el)) for el in g("creator") if txt(el)]
    for a in out.authors:
        out.fixes += a.fixes

    # Texts whose language comes from a real xml:lang tag take their slot first; relabelled or
    # untagged texts only fill slots that are still free.
    cands = []
    for fld, tag in (("title", "title"), ("abstract", "description")):
        for el in g(tag):
            raw = txt(el)
            if raw:
                lang, tagged = _lang_of(el, raw, out.primary_lang or "en")
                cands.append((not tagged, fld, lang, raw))
    seen = set()
    for _, fld, lang, raw in sorted(cands, key=lambda c: c[0]):
        if (lang, fld) in seen:
            continue
        seen.add((lang, fld))
        fixed, fx = fix_text(raw, lang)
        if fld == "title":
            fixed = strip_author_prefix(fixed, out.authors) or fixed
        out.texts.append(TextItem(lang, fld, fixed, raw, fx))
        out.fixes += fx

    kseen = set()
    for el in g("subject"):
        raw = txt(el)
        lang, _ = _lang_of(el, raw, out.primary_lang or "en")
        for kw in split_keywords(raw):
            fixed, fx = fix_text(kw, lang)
            if fixed.lower() == "removed" and lang == "en":
                out.status = "removed"
                continue
            if (lang, fixed.lower()) in kseen:
                continue
            kseen.add((lang, fixed.lower()))
            out.keywords.append((lang, fixed))
            out.fixes += fx
    if any("this article has been removed" in t.text_raw.lower() for t in out.texts if t.field == "title"):
        out.status = "removed"
    if not out.primary_lang and out.texts:
        out.primary_lang = out.texts[0].lang
    return out


def parse_page(xml_bytes: bytes, source_key: str) -> list:
    root = _root(xml_bytes)
    return [_parse_record(r, source_key) for r in root.findall(".//oai:record", NS)]
