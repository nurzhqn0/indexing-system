"""Repairs for harvested metadata: Cyrillic/Latin homoglyphs and Kazakh OCR damage (S1).

Every function returns (fixed_text, fixes) where fixes is a list of short labels, one per
applied repair, so the importer can count them.
"""
import re

CYR_TO_LAT = {
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P",
    "С": "C", "Т": "T", "Х": "X", "а": "a", "е": "e", "о": "o", "р": "p", "с": "c",
    "у": "y", "х": "x", "Ь": "b", "і": "i", "І": "I",
}
# Ы is two letters in Latin and only replaced when the word is Latin ("proЫem").
_CYR_TO_LAT_MULTI = {"Ы": "bl"}
LAT_TO_CYR = {
    "A": "А", "B": "В", "E": "Е", "K": "К", "M": "М", "H": "Н", "O": "О", "P": "Р",
    "C": "С", "T": "Т", "X": "Х", "a": "а", "e": "е", "o": "о", "p": "р", "c": "с",
    "y": "у", "x": "х", "I": "І",
}
_KK_LOWER = "әіңғүұқөһ"
_LETTER_RUN = re.compile(r"[^\W\d_]+", re.UNICODE)


def _script(ch: str):
    if "a" <= ch.lower() <= "z":
        return "lat"
    if "Ѐ" <= ch <= "ӿ":
        return "cyr"
    return None


def _counts(s: str):
    lat = sum(_script(c) == "lat" for c in s)
    cyr = sum(_script(c) == "cyr" for c in s)
    return lat, cyr


def dominant_script(text: str):
    lat, cyr = _counts(text)
    if lat == cyr:
        return None
    return "lat" if lat > cyr else "cyr"


def _to_lat(run: str) -> str:
    return "".join(CYR_TO_LAT.get(c) or _CYR_TO_LAT_MULTI.get(c) or c for c in run)


def _to_cyr(run: str) -> str:
    return "".join(LAT_TO_CYR.get(c, c) for c in run)


_LATIN_WORD = re.compile(r"[A-Z]{2,}|[A-Za-z][a-z]{3,}")   # acronym (IV, PhD) or word (Python)
# Boundaries inside a glued token: cyr-lower|Lat-Upper, Lat-lower|Cyr-Upper+lower, LAT-LAT|cyr-lower.
_SPLIT = re.compile(r"(?<=[а-яәіңғүұқөһ])(?=[A-Z])"
                    r"|(?<=[a-z])(?=[А-ЯӘІҢҒҮҰҚӨҺ][а-яәіңғүұқөһ])"
                    r"|(?<=[A-Z]{2})(?=[а-яәіңғүұқөһ])")


def _convert(run: str, target: str):
    """Move look-alikes of a mixed-script run into `target`. Accepted only if the result is
    single-script (Latin `i` may stay in Cyrillic: the OCR step turns it into `і`) and, when
    moving to Cyrillic, the Latin part is not a Latin word or acronym."""
    lat, cyr = _counts(run)
    if not lat or not cyr:
        return run, []
    if target == "lat":
        new = _to_lat(run)
        ok = _counts(new)[1] == 0
    else:
        if any(_LATIN_WORD.fullmatch(w) for w in re.findall(r"[A-Za-z]+", run)):
            return run, []
        new = _to_cyr(run)
        ok = all(c == "i" for c in new if _script(c) == "lat")
    return (new, ["homoglyph"]) if ok and new != run else (run, [])


def fix_homoglyphs(token: str, context=None):
    """Fix a word whose letters mix both scripts. The minority look-alikes move to the
    majority script; on a tie `context` ('lat' or 'cyr') decides. Single-script tokens
    are returned untouched, and so are glued tokens such as `инструментовPython`
    (callers split at script boundaries first, see fix_text_homoglyphs)."""
    lat, cyr = _counts(token)
    target = "lat" if lat > cyr else "cyr" if cyr > lat else context
    return _convert(token, target) if target else (token, [])


def fix_text_homoglyphs(text: str):
    """Apply fix_homoglyphs to every word of a text (tie-break: script of the text).
    Words glued from two scripts are split at the boundary first; both parts keep their script."""
    ctx = dominant_script(text)
    fixes = []

    def sub(m):
        out = []
        for part in _SPLIT.split(m.group(0)):
            if len(part) <= 3 and ctx:      # too short for a majority vote: follow the text
                new, f = _convert(part, ctx)
            else:
                new, f = fix_homoglyphs(part, ctx)
            out.append(new)
            fixes.extend(f)
        return "".join(out)
    return _LETTER_RUN.sub(sub, text), fixes


_RE_KQ = re.compile(r"([кК]);(?=[^\W\d_])")
_RE_KN = re.compile(r"([нН]);(?=[^\W\d_])")
_RE_KQ_END = re.compile(r"(?<=[а-яәіңғүұқөһ])([кн]);(?=\s|$)")
_RE_ZH = re.compile(r":(?=[жЖ])")
_RE_F = re.compile(r"(?<=[а-яәіңғүұқөһ])F(?=[а-яәіңғүұқөһ])")


def fix_kazakh_ocr(text: str, lang=None):
    """`к;`->қ, `н;`->ң, `:ж`->ж, Latin `F`->ғ and Latin `i`->і inside Cyrillic words.
    A `к;`/`н;` at the end of a word is ambiguous with punctuation, so it is repaired
    only for Kazakh text (lang == 'kk')."""
    fixes = []

    def count(pattern, repl, label):
        nonlocal text
        text, n = pattern.subn(repl, text)
        fixes.extend([label] * n)

    def latin_i(m):
        run = m.group(0)
        if "i" in run and _counts(run)[1] > 0:
            fixes.append("ocr_latin_i")
            return run.replace("i", "і")
        return run
    text = _LETTER_RUN.sub(latin_i, text)

    count(_RE_KQ, lambda m: "қ" if m.group(1) == "к" else "Қ", "ocr_k_semicolon")
    count(_RE_KN, lambda m: "ң" if m.group(1) == "н" else "Ң", "ocr_n_semicolon")
    if lang == "kk":
        count(_RE_KQ_END, lambda m: "қ" if m.group(1) == "к" else "ң", "ocr_k_semicolon")
    count(_RE_ZH, "", "ocr_colon_zh")
    count(_RE_F, "ғ", "ocr_F_gh")

    return text, fixes


def fix_text(text: str, lang=None):
    """Homoglyphs first, then Kazakh OCR repairs. Returns (text, fixes)."""
    text, f1 = fix_text_homoglyphs(text)
    text, f2 = fix_kazakh_ocr(text, lang)
    return text, f1 + f2


def fix_name(name: str):
    """Fix homoglyphs in a personal name. The script of the longest word sets the target,
    so a Cyrillic `О.А.` next to a Latin family name becomes Latin. Words that contain a
    letter without a look-alike are not touched."""
    runs = _LETTER_RUN.findall(name)
    if not runs:
        return name, []
    target = dominant_script(max(runs, key=len))
    fixes = []

    def sub(m):
        run = m.group(0)
        lat, cyr = _counts(run)
        if target == "lat" and cyr:
            new = _to_lat(run)
            if _counts(new)[1] == 0:
                fixes.append("homoglyph")
                return new
            out, f = fix_homoglyphs(run, target)
            fixes.extend(f)
            return out
        if target == "cyr" and lat:
            new = _to_cyr(run)
            if _counts(new)[0] == 0:
                fixes.append("homoglyph")
                return new
        return run
    return _LETTER_RUN.sub(sub, name), fixes


def clean_spaces(s: str) -> str:
    s = re.sub(r"\s+([,;])", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()
