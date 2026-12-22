"""Which registry journal does a typed title name? Search ranks similar titles; this decides identity."""
import re

from app.normalize import normalize, parse_issn

FORMER = re.compile(r"\(?\s*(?:бұрыңғы|бұрынғы) атауы\s*[:\-–—]?\s*(.+?)\)?\s*$", re.I)
REMOVED = re.compile(r"алынып тасталды", re.I)
PARENTHESES = re.compile(r"\s*\(([^)]*)\)\s*$")
SEPARATOR = re.compile(r"\s+[-–—]\s*|\s*/\s*|\s{2,}|(?<=сериясы)\s+(?=Вестник)")
ISSN = re.compile(r"(?<!\d)(?=(\d{4})\s?[-–—]?\s?(\d{3}[\dXx])(?!\w))")

# Registry cells that no separator rule can split: cell start -> the names written inside it.
MERGED_CELLS = {
    "Экономика: стратегия және практика Қазақстан Республикасы": ("Экономика: стратегия және практика",),
    "Медицина және экология Халел Досмухамедов": (
        "Медицина және экология", "Халел Досмухамедов атындағы Атырау университетінің Хабаршысы"),
    "Қазақстан-Британ техникалық университетінің хабаршысы журналы": (
        "Қазақстан-Британ техникалық университетінің хабаршысы журналы",),
    "Academic Scientific Journal of Computer Science Қазақстан": ("Academic Scientific Journal of Computer Science",),
    "Мемлекеттік басқару және мемлекеттік қызмет Халықаралық": ("Мемлекеттік басқару және мемлекеттік қызмет",),
    "ҚР ҰЯО жаршысы. Вестник НЯЦ РК": ("ҚР ҰЯО жаршысы", "Вестник НЯЦ РК"),
    "Қазақстанның кен журналы. Горный журнал Казахстана": ("Қазақстанның кен журналы", "Горный журнал Казахстана"),
    "Мемлекеттік аудит-Государственный аудит": ("Мемлекеттік аудит", "Государственный аудит"),
}
# Rows whose title and publisher are swapped: cell -> the journal's title.
SWAPPED_CELLS = {"«Тұран» университеті": "Eurasian scientific journal of law"}

LISTED_SQL = """SELECT t.journal_id, s.list_level, t.title
                FROM journal_titles t JOIN journal_status s USING (journal_id)
                WHERE t.alias_type = 'official'"""


def title_names(title: str):
    """(current names, other names) of one registry title, normalised.

    Other names are former titles and single-language parts. Several journals can share one.
    """
    if REMOVED.search(title):
        return set(), set()
    if title in SWAPPED_CELLS:
        return {normalize(SWAPPED_CELLS[title])}, set()
    current, other = {normalize(title)}, set()
    for cell, names in MERGED_CELLS.items():
        if title.startswith(cell):
            current.update(normalize(n) for n in names)
    former = FORMER.search(title)
    if former:
        other.add(normalize(former.group(1)))
        title = title[:former.start()]
    current.add(normalize(title))
    bare = PARENTHESES.sub("", title)
    if bare != title:
        current.add(normalize(bare))
        other.add(normalize(PARENTHESES.search(title).group(1)))
    parts = [normalize(p) for p in SEPARATOR.split(bare)]
    if len(parts) > 1:
        other.update(parts)
    return current, {n for n in other if " " in n} - current


def has_issn(query: str) -> bool:
    return any(parse_issn(f"{a}-{b}") for a, b in ISSN.findall(query))


def find_journal(listed, query: str):
    """journal_id of the (journal_id, level, title) row that the query names, else None."""
    name = normalize(query)
    if not name:
        return None
    current, other = [], []
    for journal_id, level, title in listed:
        names, weaker = title_names(title)
        if name in names:
            current.append((level, journal_id))
        elif name in weaker:
            other.append((level, journal_id))
    if current:
        return min(current)[1]
    return other[0][1] if len(other) == 1 else None
