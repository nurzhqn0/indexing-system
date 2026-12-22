import psycopg
import pytest
from fastapi.testclient import TestClient

from app.main import DSN, app
from app.title_match import LISTED_SQL, REMOVED, SWAPPED_CELLS, find_journal, has_issn, title_names

client = TestClient(app)


@pytest.mark.parametrize("title,current,other", [
    ("Gumilyov Journal of History (бұрыңғы атауы - Л.Н. Гумилев хабаршысы. Тарих сериясы)",
     {"gumilyov journal of history", "gumilyov journal of history бурынгы атауы л н гумилев хабаршысы тарих сериясы"},
     {"л н гумилев хабаршысы тарих сериясы"}),
    ("Eurasian Journal of Economic and Business Studies (EJEBS)",
     {"eurasian journal of economic and business studies", "eurasian journal of economic and business studies ejebs"}, set()),
    ("Педагогикалық өлшемдер – Педагогические измерения",
     {"педагогикалык олшемдер педагогические измерения"}, {"педагогикалык олшемдер", "педагогические измерения"}),
    ("Bulletin of the Karaganda university - Mathematics",
     {"bulletin of the karaganda university mathematics"}, {"bulletin of the karaganda university"}),
    ("ҚР ҰҒА Хабаршысы (алынып тасталды, 41-жолға ауыстырылды)", set(), set()),
    ("«Тұран» университеті", {"eurasian scientific journal of law"}, set()),
])
def test_title_names(title, current, other):
    assert title_names(title) == (current, other)


@pytest.mark.parametrize("query,expected", [
    ("2707-9031", True), ("27079031", True), ("2707–9031", True), ("ISSN 2707 9031", True), ("ISSN 27079031", True),
    ("2021-2026 2707-9031", True), ("1234-5678", False), ("127079031", False), ("Nature 2024", False), ("Nature", False),
])
def test_has_issn(query, expected):
    assert has_issn(query) == expected


LISTED = [
    (1, "2", "Education Today"),
    (2, "1", "Education Today"),
    (3, "2", "Steppe Botany (бұрыңғы атауы - Ғылым және білім)"),
    (4, "2", "Steppe Zoology (бұрыңғы атауы - Ғылым және білім)"),
    (5, "3", "Дала геологиясы – Геология степи"),
]


@pytest.mark.parametrize("query,expected", [
    ("education TODAY!", 2),
    ("Steppe Botany", 3),
    ("Ғылым және білім", None),
    ("Геология степи", 5),
    ("Education", None),
    ("Education Today Letters", None),
    ("...", None),
])
def test_find_journal(query, expected):
    assert find_journal(LISTED, query) == expected


@pytest.mark.db
@pytest.mark.parametrize("q", [
    "Nature", "asdfgh qwerty", "Quantum Gastronomy Letters", "Mathematics", "Вестник", "«Тұран» университеті"])
def test_status_rejects_a_name_outside_the_list(q):
    r = client.get("/api/status", params={"q": q}).json()
    assert (r["found"], r["recommended"]) == (False, False)
    assert len(r["suggestions"]) == 5


@pytest.mark.db
def test_status_finds_listed_titles():
    r = client.get("/api/status", params={"q": "gumilyov journal of history"}).json()
    assert (r["recommended"], r["title"], r["level"]) == (True, "Gumilyov Journal of History", "1")
    r = client.get("/api/status", params={"q": "Applied Agro Engineering"}).json()
    assert (r["recommended"], r["title"].split(" (")[0]) == (True, "Applied Agro Engineering")
    assert client.get("/api/status", params={"q": r["title"]}).json()["journal_id"] == r["journal_id"]


@pytest.mark.db
@pytest.mark.parametrize("q", ["2707-9031", "ISSN 2707-9031", "2707–9031", "27079031"])
def test_status_does_not_answer_an_issn_from_titles(q):
    assert client.get("/api/status", params={"q": q}).status_code == 501


@pytest.mark.db
@pytest.mark.parametrize("q,level", [
    ("Экономика: стратегия және практика", "1"),
    ("Горный журнал Казахстана", "2"),
    ("Вестник НЯЦ РК", "2"),
    ("Государственный аудит", "2"),
    ("Медицина және экология", "2"),
    ("Халел Досмухамедов атындағы Атырау университетінің Хабаршысы", "2"),
    ("Қазақстан-Британ техникалық университетінің хабаршысы журналы", "2"),
    ("Academic Scientific Journal of Computer Science", "2"),
    ("Мемлекеттік басқару және мемлекеттік қызмет", "2"),
    ("Eurasian scientific journal of law", "2"),
])
def test_status_finds_journals_from_irregular_registry_cells(q, level):
    r = client.get("/api/status", params={"q": q}).json()
    assert (r["recommended"], r.get("level")) == (True, level)


@pytest.mark.db
def test_removed_entries_are_neither_recommended_nor_suggested():
    r = client.get("/api/status", params={"q": "ҚР ҰҒА Хабаршысы"}).json()
    assert not r["recommended"]
    assert len(r["suggestions"]) == 5
    assert not [s["title"] for s in r["suggestions"] if REMOVED.search(s["title"])]


@pytest.mark.db
def test_status_uses_the_new_entry_of_a_removed_and_relisted_journal():
    r = client.get("/api/status", params={"q": "Қазақстан фармациясы"}).json()
    assert (r["recommended"], r["level"]) == (True, "3")


@pytest.mark.db
def test_every_listed_title_finds_a_journal_with_that_name():
    with psycopg.connect(DSN) as conn:
        listed = conn.execute(LISTED_SQL).fetchall()
    titles = {journal_id: title for journal_id, _, title in listed}
    kept = {j: t for j, t in titles.items() if not REMOVED.search(t)}
    assert (len(titles), len(kept)) == (243, 241)
    assert set(SWAPPED_CELLS) <= set(kept.values())
    for title in kept.values():
        for name in title_names(title)[0]:
            assert name in title_names(titles[find_journal(listed, name)])[0]
    assert all(client.get("/api/status", params={"q": t}).status_code == 200 for t in kept.values() if len(t) > 200)
    assert {find_journal(listed, t) for t in titles.values() if REMOVED.search(t)} == {None}
