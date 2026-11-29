"""Author name unification (S2): clean, parse, transliterate, key, cluster.

Everything except `load_overrides` is pure (no database, no network).

Name keys
---------
translit(): Cyrillic (ru + kk) to Latin, lowercase.
fold(): maps a transliterated word onto a script-neutral spelling. Fixed order:
  0 translit, then Latin extras (ş->sh ğ->g ı->i ñ->n ä->a ö->o ü->u ç->ch), NFKD, drop marks
  1 drop non-letters
  2 dzh -> j          (Cyrillic "дж" and Latin "Dzh" meet at j)
  3 x -> ks, q -> k
  4 kh -> h
  5 ts -> c
  6 word-initial ye -> e   (Yershov / Ершов)
  7 j -> zh           (j and zh are equal in the key: Jurakhonov = Джурахонов = zhurahonov)
  8 y -> i, w -> v
  9 collapse doubled letters (Temirgaziyeva -> temirgaziieva -> temirgazieva)
 10 ie -> e           (Kuzenbayev -> kuzenbaiev -> kuzenbaev = Кузенбаев)
 11 collapse doubled letters again (Темиргазиева and Temirgaziyeva both end at temirgazeva)
Gender suffixes are kept: Omarov and Omarova stay different.
match_key = "<folded family>|<folded first initial>"; family_key = folded family only.
Initials are compared as sets of possible first letters, so K/Kh and Yu/U are compatible.

Clustering evidence: a shared coauthor, or Jaro-Winkler >= 0.92 on the folded given names.
"Same source" is never enough alone. Two full given names (>= 3 letters) with
JW < 0.85 veto a merge, at pair level and at cluster level. Overrides are applied before
and during clustering: merges are unioned first, splits are cannot-link constraints.
"""
import json
import re
import unicodedata
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from app.textfix import clean_spaces, fix_name

OVERRIDES_PATH = Path(__file__).resolve().parents[1] / "data_seed" / "authors_overrides.json"
JW_THRESHOLD = 0.92

_LETTERS = r"[^\W\d_]"

# ---------------------------------------------------------------- clean / parse

def clean_name(raw: str) -> str:
    """NFKC, homoglyph repair (fix_name works per word, the longest word sets the target
    script), collapse spaces, fix ' ,' spacing, strip trailing punctuation."""
    s = unicodedata.normalize("NFKC", raw)
    # stray combining marks ("D˜ung" -> "D ̃ung" after NFKC) are dropped with the space before them
    s = re.sub(r"\s?[\u0300-\u036f]+", "", s)
    s, _ = fix_name(s)
    s = clean_spaces(s)
    return re.sub(r"[\s,;:]+$", "", s)



# Family-name suffixes (compared on the transliterated, lowercase word).
_SURNAME_SUFFIXES = ("ov", "ev", "in", "ova", "eva", "ina", "uly", "kyzy", "ogly", "yev", "yeva")
_INITIAL_TOKEN = re.compile(rf"^{_LETTERS}$|^(?:{_LETTERS}{{1,2}}\.)+(?:{_LETTERS}{{1,2}})?$")
# "A.Boranbayev", "F.M.Ahmadov": initials glued to the family name
_GLUED = re.compile(rf"(?<!{_LETTERS})((?:{_LETTERS}{{1,2}}\.)+)(?={_LETTERS}{{2,}})")


def _is_initial(tok: str) -> bool:
    return bool(_INITIAL_TOKEN.match(tok))


def _looks_like_surname(tok: str) -> bool:
    t = translit(tok)
    return len(t) > 3 and t.endswith(_SURNAME_SUFFIXES)


def _initials_of(given: str) -> str:
    return "".join(p[0].upper() for p in re.split(r"[\s.\-]+", given) if p)


def family_tokens(clean_names) -> frozenset:
    """Folded family names seen in comma-form names ('Family, Given') of the corpus."""
    return frozenset(fold(c.split(",", 1)[0]) for c in clean_names if "," in c and c.split(",", 1)[0].strip())


def parse_name(clean: str, families=frozenset()):
    """-> (family, given, initials). Forms:
      'Family, Given Middle' / 'Family, G.M.'   (comma: left side is the family)
      'G.M. Family' / 'G. Family' / 'G.Family'  (leading initial tokens, also glued)
      'Family G.M.'                             (trailing initial tokens)
      'Family Given' / 'Given Family'           (no comma, no initials)
    For the last form: a token that is a family name in a comma-form variant elsewhere in the
    corpus (`families`, from family_tokens) is the family. If that does not decide it, the last
    token is the family name unless the first token ends in a Kazakh/Russian surname suffix
    (-ov/-ev/-in/-ova/-eva/-ina/-uly/-kyzy/-ogly) and the last one does not.
    Hyphenated family names stay one token."""
    clean = _GLUED.sub(r"\1 ", clean.strip()).strip()
    if "," in clean:
        family, given = (p.strip() for p in clean.split(",", 1))
    else:
        toks = clean.split()
        if not toks:
            return "", "", ""
        if len(toks) == 1:
            family, given = toks[0], ""
        elif _is_initial(toks[0]) and not _is_initial(toks[-1]):
            i = 0
            while i < len(toks) - 1 and _is_initial(toks[i]):
                i += 1
            given, family = " ".join(toks[:i]), " ".join(toks[i:])
        elif _is_initial(toks[-1]) and not _is_initial(toks[0]):
            i = len(toks)
            while i > 1 and _is_initial(toks[i - 1]):
                i -= 1
            family, given = " ".join(toks[:i]), " ".join(toks[i:])
        elif _family_first(toks, families):
            family, given = toks[0], " ".join(toks[1:])
        else:
            family, given = toks[-1], " ".join(toks[:-1])
    return family, given, _initials_of(given)


def _family_first(toks, families) -> bool:
    first_fam, last_fam = fold(toks[0]) in families, fold(toks[-1]) in families
    if first_fam != last_fam:
        return first_fam
    return _looks_like_surname(toks[0]) and not _looks_like_surname(toks[-1])


# ---------------------------------------------------------------- transliteration

_TR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z",
    "и": "i", "й": "i", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh",
    "щ": "shch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "ә": "a", "ғ": "g", "қ": "k", "ң": "n", "ө": "o", "ұ": "u", "ү": "u", "һ": "h", "і": "i",
}
# Kazakh Latin (2021) and Turkish letters, before ASCII folding
_LAT_EXTRA = {"ş": "sh", "ğ": "g", "ı": "i", "ñ": "n", "ä": "a", "ö": "o", "ü": "u", "ç": "ch"}


def translit(text: str) -> str:
    """Cyrillic (ru + kk) to Latin, lowercased; other characters pass through."""
    return "".join(_TR.get(c, c) for c in text.lower())


def _ascii(s: str) -> str:
    s = "".join(_LAT_EXTRA.get(c, c) for c in unicodedata.normalize("NFC", s))
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def fold(word: str) -> str:
    """Script-neutral spelling of one name part (see module docstring for the order)."""
    s = re.sub(r"[^a-z]", "", _ascii(translit(word)))
    s = s.replace("dzh", "j").replace("x", "ks").replace("q", "k").replace("kh", "h")
    s = s.replace("ts", "c")
    if s.startswith("ye"):
        s = "e" + s[2:]
    s = s.replace("j", "zh").replace("y", "i").replace("w", "v")
    s = re.sub(r"(.)\1+", r"\1", s).replace("ie", "e")
    return re.sub(r"(.)\1+", r"\1", s)


def _parts(given: str) -> list:
    return [p for p in re.split(r"[\s.\-]+", given) if fold(p)]


def _initial_sets(given: str) -> list:
    """Per initial: the possible first letters of its folded form (Kh -> {h, k}, Yu -> {i, u})."""
    out = []
    for p in _parts(given):
        s = {fold(p)[0]}
        t = _ascii(translit(p))
        if t.startswith("kh"):
            s.add("k")
        if t.startswith("yu"):
            s.add("u")
        out.append(frozenset(s))
    return out


def _first_initial(given: str) -> str:
    parts = _parts(given)
    return fold(parts[0])[0] if parts else ""


def family_key(name: str, families=frozenset()) -> str:
    """Folded family part only (for queries without initials)."""
    return fold(parse_name(clean_name(name), families)[0])


def match_key(name: str, families=frozenset()) -> str:
    family, given, _ = parse_name(clean_name(name), families)
    return f"{fold(family)}|{_first_initial(given)}"


def query_keys(name: str) -> list:
    """match_keys of a query for both name orders ('Family Given' and 'Given Family'),
    deduplicated, in that order. Comma and initial forms have only one reading."""
    clean = clean_name(name)
    keys = [match_key(clean)]
    toks = _GLUED.sub(r"\1 ", clean).split()
    if "," not in clean and len(toks) >= 2 and not any(_is_initial(t) for t in toks):
        for fam, giv in ((toks[0], " ".join(toks[1:])), (toks[-1], " ".join(toks[:-1]))):
            keys.append(f"{fold(fam)}|{_first_initial(giv)}")
    return [k for i, k in enumerate(keys) if k not in keys[:i] and not k.startswith("|")]

# ---------------------------------------------------------------- Jaro-Winkler

def jaro(a: str, b: str) -> float:
    if a == b:
        return 1.0
    la, lb = len(a), len(b)
    if not la or not lb:
        return 0.0
    window = max(max(la, lb) // 2 - 1, 0)
    ma, mb = [False] * la, [False] * lb
    m = 0
    for i, ca in enumerate(a):
        for j in range(max(0, i - window), min(lb, i + window + 1)):
            if not mb[j] and b[j] == ca:
                ma[i] = mb[j] = True
                m += 1
                break
    if not m:
        return 0.0
    t, k = 0, 0
    for i in range(la):
        if ma[i]:
            while not mb[k]:
                k += 1
            if a[i] != b[k]:
                t += 1
            k += 1
    t //= 2
    return (m / la + m / lb + (m - t) / m) / 3


def jaro_winkler(a: str, b: str, p: float = 0.1) -> float:
    j = jaro(a, b)
    prefix = 0
    for ca, cb in zip(a[:4], b[:4]):
        if ca != cb:
            break
        prefix += 1
    return j + prefix * p * (1 - j)



# ---------------------------------------------------------------- clustering

def analyze(raw: str, families=frozenset()) -> dict:
    """Everything derived from one raw name."""
    clean = clean_name(raw)
    family, given, initials = parse_name(clean, families)
    cyr = bool(re.search(r"[Ѐ-ӿ]", clean))
    lat = bool(re.search(r"[A-Za-z]", clean))
    parts = _parts(given)
    first = fold(parts[0]) if parts else ""
    return {
        "raw_name": raw, "clean_name": clean, "family": family, "given": given, "initials": initials,
        "script": "mixed" if cyr and lat else "cyrillic" if cyr else "latin",
        "family_key": fold(family), "ini": _initial_sets(given),
        "match_key": f"{fold(family)}|{_first_initial(given)}",
        "translit": re.sub(r"\s+", " ", translit(f"{given} {family}")).strip(),
        "given_fold": fold(given),
        "full_given": first if len(first) >= 3 else None,
    }


GIVEN_VETO = 0.85


def _conflict(a, b) -> bool:
    """Two full first given names that are too different to be the same person."""
    return bool(a and b and round(jaro_winkler(a, b), 6) < GIVEN_VETO)


def _compatible(a: list, b: list) -> bool:
    return all(x & y for x, y in zip(a, b))


def load_overrides(path=OVERRIDES_PATH) -> dict:
    p = Path(path)
    data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return {"merge": data.get("merge", []), "split": data.get("split", [])}


def cluster_with_candidates(variants, article_authors, articles, overrides=None):
    """variants: [{variant_id, raw_name}]; article_authors: [(article_id, variant_id, position)];
    articles: {article_id: source_key}. Deterministic.
    -> (clusters, candidates, stats). A cluster is {members: [variant_id], author_key: str}.
    candidate: (a_variant, b_variant, reason)."""
    overrides = overrides or {"merge": [], "split": []}
    fams = family_tokens(clean_name(v["raw_name"]) for v in variants)
    info = {v["variant_id"]: analyze(v["raw_name"], fams) for v in variants}
    by_raw = {i["raw_name"]: vid for vid, i in info.items()}

    sources = defaultdict(set)    # variant -> source_keys
    coauth = defaultdict(set)     # variant -> match_keys of coauthors
    by_article = defaultdict(list)
    for aid, vid, _ in article_authors:
        if aid in articles:
            sources[vid].add(articles[aid])
        by_article[aid].append(vid)
    for vids in by_article.values():
        for v in vids:
            coauth[v].update(info[o]["match_key"] for o in vids if o != v)

    parent = {vid: vid for vid in info}
    members = {vid: {vid} for vid in info}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    cannot = set()    # frozenset pairs that must stay apart
    for a, b in overrides["split"]:
        if a in by_raw and b in by_raw:
            cannot.add(frozenset((by_raw[a], by_raw[b])))
    for vids in by_article.values():      # two variants on one paper are two people
        for x, y in combinations(sorted(set(vids)), 2):
            cannot.add(frozenset((x, y)))

    def blocked(ra, rb, forced):
        if any(frozenset((x, y)) in cannot for x in members[ra] for y in members[rb]):
            return True
        if forced:
            return False
        return any(_conflict(info[x]["full_given"], info[y]["full_given"])
                   for x in members[ra] for y in members[rb])

    def union(a, b, forced=False):
        ra, rb = find(a), find(b)
        if ra == rb or blocked(ra, rb, forced):
            return False
        if rb < ra:
            ra, rb = rb, ra
        parent[rb] = ra
        members[ra] |= members.pop(rb)
        return True

    stats = Counter()
    for a, b in overrides["merge"]:
        if a in by_raw and b in by_raw and union(by_raw[a], by_raw[b], forced=True):
            stats["override_merge"] += 1

    blocks = defaultdict(list)
    for vid, i in info.items():
        if i["family_key"]:
            blocks[i["family_key"]].append(vid)
    candidates = []
    for key in sorted(blocks):
        for x, y in combinations(sorted(blocks[key]), 2):
            ix, iy = info[x], info[y]
            if not (ix["ini"] and iy["ini"] and ix["ini"][0] & iy["ini"][0]):
                continue      # no initial, or different first initial: not a candidate at all
            if frozenset((x, y)) in cannot:
                candidates.append((x, y, "same_article"))
                continue
            if not _compatible(ix["ini"], iy["ini"]):
                candidates.append((x, y, "initials_conflict"))
                continue
            if _conflict(ix["full_given"], iy["full_given"]):
                candidates.append((x, y, "given_conflict"))
                continue
            strong = []
            if coauth[x] & coauth[y]:
                strong.append("coauthor")
            if ix["given_fold"] and iy["given_fold"] and \
                    jaro_winkler(ix["given_fold"], iy["given_fold"]) >= JW_THRESHOLD:
                strong.append("jaro_winkler")
            if not strong:
                candidates.append((x, y, "no_evidence"))
                continue
            if sources[x] & sources[y]:
                strong.append("source")       # supporting only, never evidence alone
            if union(x, y):
                for e in strong:
                    stats[e] += 1
            else:
                candidates.append((x, y, "blocked_by_cluster"))
    final = {}
    for vid in sorted(info):
        final.setdefault(find(vid), []).append(vid)
    clusters = [{"members": m, "author_key": info[m[0]]["match_key"]} for _, m in sorted(final.items())]
    root = {vid: r for r, m in final.items() for vid in m}
    candidates = [c for c in candidates if root[c[0]] != root[c[1]]]   # moot after chain merges
    return clusters, candidates, dict(stats)


def cluster(variants, article_authors, articles, overrides=None):
    return cluster_with_candidates(variants, article_authors, articles, overrides)[0]


def display_names(members, info, freq):
    """(display_name, cyr_display): most frequent Latin / Cyrillic variant; ties go to the
    longest given name, then alphabetical. Without a Latin variant display_name is the Cyrillic one."""
    def best(vs):
        return min(vs, key=lambda v: (-freq.get(v, 0), -len(info[v]["given"]), info[v]["clean_name"]))
    lat = [v for v in members if info[v]["script"] == "latin"]
    cyr = [v for v in members if info[v]["script"] == "cyrillic"]
    cyr_display = info[best(cyr)]["clean_name"] if cyr else None
    pool = lat or cyr or list(members)
    return info[best(pool)]["clean_name"], cyr_display
