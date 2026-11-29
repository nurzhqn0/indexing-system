"""Query and title normalisation (REPORT section 7.5, step 1)."""
import re
import unicodedata

# Kazakh-specific letters folded to their Russian/Latin-keyboard neighbours so that
# a query typed on a Russian layout still matches.
_KK_FOLD = str.maketrans({
    "ә": "а", "і": "и", "ң": "н", "ғ": "г", "ү": "у", "ұ": "у",
    "қ": "к", "ө": "о", "һ": "х", "ё": "е", "й": "и",
})

_ISSN_RE = re.compile(r"^\s*(\d{4})\s*-?\s*(\d{3}[\dXx])\s*$")


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = text.translate(_KK_FOLD)
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    text = text.replace("_", " ")
    return re.sub(r"\s+", " ", text).strip()


def issn_check_digit_ok(issn: str) -> bool:
    digits = issn.replace("-", "").upper()
    if len(digits) != 8 or not digits[:7].isdigit():
        return False
    total = sum(int(d) * w for d, w in zip(digits[:7], range(8, 1, -1)))
    check = (11 - total % 11) % 11
    expected = "X" if check == 10 else str(check)
    return digits[7] == expected


def parse_issn(query: str):
    """Return 'NNNN-NNNN' if the query is an ISSN with a valid check digit, else None."""
    m = _ISSN_RE.match(query)
    if not m:
        return None
    issn = f"{m.group(1)}-{m.group(2).upper()}"
    return issn if issn_check_digit_ok(issn) else None


def detect_lang(text: str) -> str:
    kk = set("әіңғүұқөһ")
    low = text.lower()
    if any(c in kk for c in low):
        return "kk"
    cyr = sum("а" <= c <= "я" or c == "ё" for c in low)
    lat = sum("a" <= c <= "z" for c in low)
    if cyr > lat:
        return "ru"
    return "en" if lat else "unknown"
