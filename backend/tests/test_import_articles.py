"""Needs the database from docker compose with migrations through 004 applied.
Every test runs in a transaction that is rolled back. The registry re-import test TRUNCATEs
`journals` (inside that transaction) and therefore runs only against a scratch database:
set DATABASE_URL to a database whose name is not `registry`."""
import re
import shutil
from pathlib import Path

import psycopg
import pytest

from app.importer import run as registry_run
from app.importer_articles import DSN, lookup_journal_ids, relink_journals, run

pytestmark = pytest.mark.db
FIX = Path(__file__).parent / "fixtures"
XLSX = Path(__file__).resolve().parents[2] / "supplementary" / "KOKSNVO_list_2026-09-15.xlsx"
COUNT_SQL = {t: f"SELECT count(*) FROM {t}" for t in (
    "articles", "article_texts", "article_keywords", "article_authors", "article_chunks",
    "author_variants")}


def write_raw(root, aitu=None, enu=None):
    for key, body in (("aitu", aitu), ("enu", enu)):
        (root / key).mkdir(exist_ok=True)
        (root / key / "page_001.xml").write_bytes(body or (FIX / f"oai_{key}_page1.xml").read_bytes())
    return root


@pytest.fixture
def raw_dir(tmp_path):
    return write_raw(tmp_path)


@pytest.fixture
def conn():
    with psycopg.connect(DSN) as c:
        have = c.execute("""SELECT count(*) FROM information_schema.columns
                            WHERE table_name = 'articles' AND column_name = 'source_year'""").fetchone()[0]
        if not have:
            pytest.skip("migration 004 not applied to this database")
        yield c
        c.rollback()          # the test never commits: shared data stays untouched


def counts(conn):
    return {t: conn.execute(q).fetchone()[0] for t, q in COUNT_SQL.items()}


def chunk_state(conn):
    return conn.execute("SELECT chunk_id, article_id, lang, text, text_hash FROM article_chunks "
                        "ORDER BY chunk_id").fetchall()


def test_import_twice_same_counts_and_chunks(conn, raw_dir):
    ids = {"aitu": None, "enu": None}
    first = run(conn, ["aitu", "enu"], offline=True, raw_dir=raw_dir, journal_ids=ids)
    c1, ch1 = counts(conn), chunk_state(conn)
    assert ch1
    second = run(conn, ["aitu", "enu"], offline=True, raw_dir=raw_dir, journal_ids=ids)
    assert counts(conn) == c1
    assert chunk_state(conn) == ch1            # same chunk_ids and same text: embeddings stay valid
    assert first["sources"] == second["sources"]
    by = {s["source"]: s for s in first["sources"]}
    assert by["aitu"]["records"] == 100 and by["aitu"]["deleted_skipped"] == 3
    assert by["aitu"]["removed"] == 2 and by["aitu"]["active_without_title"] == 0
    assert by["aitu"]["full_harvest"] is False     # fixture is page 1 of 4


def test_removed_status_and_chunks(conn, raw_dir):
    run(conn, ["aitu"], offline=True, raw_dir=raw_dir, journal_ids={"aitu": None})
    assert conn.execute("SELECT count(*) FROM articles WHERE source_key='aitu' AND status='removed'"
                        ).fetchone()[0] >= 2
    assert conn.execute("""SELECT count(*) FROM articles a JOIN article_chunks c USING (article_id)
                           WHERE a.status='removed'""").fetchone()[0] == 0
    bad = conn.execute("""
        SELECT count(*) FROM articles a WHERE a.status='active' AND a.source_key='aitu' AND (
          NOT EXISTS (SELECT 1 FROM article_texts t WHERE t.article_id=a.article_id AND t.field='title')
          OR EXISTS (SELECT 1 FROM article_texts t WHERE t.article_id=a.article_id
                     AND NOT EXISTS (SELECT 1 FROM article_chunks c
                                     WHERE c.article_id=a.article_id AND c.lang=t.lang)))""").fetchone()[0]
    assert bad == 0


def test_year_is_issue_year_with_date_year_kept(conn, raw_dir):
    run(conn, ["aitu"], offline=True, raw_dir=raw_dir, journal_ids={"aitu": None})
    y, sy, dy = conn.execute("SELECT year, source_year, date_year FROM articles "
                             "WHERE source_key = 'aitu' AND oai_identifier LIKE %s",
                             ("%article/20",)).fetchone()
    assert (y, sy, dy) == (2022, 2022, 2022)
    assert conn.execute("SELECT count(*) FROM articles WHERE year IS DISTINCT FROM "
                        "COALESCE(source_year, date_year)").fetchone()[0] == 0


def _full_page(body: bytes, drop_id=None, delete_id=None) -> bytes:
    """Fixture page turned into a complete harvest (no resumption token), optionally dropping a
    record or turning its header into a deleted one."""
    text = body.decode("utf-8")
    text = re.sub(r"<resumptionToken.*?</resumptionToken>", "", text, flags=re.S)
    recs = re.findall(r"<record>.*?</record>", text, flags=re.S)
    for r in recs:
        if drop_id and f"article/{drop_id}<" in r:
            text = text.replace(r, "")
        if delete_id and f"article/{delete_id}<" in r:
            text = text.replace(r, r.split("<metadata>")[0].replace("<header>", '<header status="deleted">')
                                + "</record>")
    return text.encode("utf-8")


def test_vanished_and_deleted_articles_become_removed(conn, tmp_path):
    base = (FIX / "oai_aitu_page1.xml").read_bytes()
    ids = {"aitu": None}
    run(conn, ["aitu"], offline=True, raw_dir=write_raw(tmp_path, aitu=_full_page(base)), journal_ids=ids)
    active = {r[0]: r[1] for r in conn.execute(
        "SELECT oai_identifier, article_id FROM articles WHERE status='active' AND source_key='aitu' "
        "ORDER BY 1 LIMIT 2")}
    (vanish, v_id), (gone, g_id) = list(active.items())
    vanish_n, gone_n = vanish.rsplit("/", 1)[1], gone.rsplit("/", 1)[1]
    assert conn.execute("SELECT count(*) FROM article_chunks WHERE article_id = ANY(%s)", ([v_id, g_id],)
                        ).fetchone()[0] > 0
    page = _full_page(base, drop_id=vanish_n, delete_id=gone_n)
    s = run(conn, ["aitu"], offline=True, raw_dir=write_raw(tmp_path, aitu=page), journal_ids=ids)["sources"][0]
    assert s["full_harvest"] and s["marked_removed"] == 2
    for aid in (v_id, g_id):
        assert conn.execute("SELECT status FROM articles WHERE article_id = %s", (aid,)).fetchone()[0] == "removed"
        assert conn.execute("SELECT count(*) FROM article_chunks WHERE article_id = %s", (aid,)).fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM article_texts WHERE article_id = %s", (aid,)).fetchone()[0] > 0


def test_relabel_regression_keeps_real_kk_abstract(conn, tmp_path):
    """English abstract with a stray Kazakh letter must stay en, and the kk-KZ abstract is kept."""
    rec = """<record><header><identifier>oai:x:article/900001</identifier><datestamp>2024-01-01T00:00:00Z</datestamp></header>
<metadata><oai_dc:dc xmlns:oai_dc="http://www.openarchives.org/OAI/2.0/oai_dc/" xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:title xml:lang="en-US">A title</dc:title>
<dc:description xml:lang="en-US">Іn this article we study graphs and trees in the field of mathematics.</dc:description>
<dc:description xml:lang="kk-KZ">Бұл мақалада графтар мен ағаштар зерттеледі, қазақ тілінде жазылған.</dc:description>
<dc:date>2024-05-01</dc:date></oai_dc:dc></metadata></record>"""
    page = ('<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords>' + rec +
            '<resumptionToken completeListSize="1" cursor="0"/></ListRecords></OAI-PMH>').encode()
    run(conn, ["aitu"], offline=True, raw_dir=write_raw(tmp_path, aitu=page), journal_ids={"aitu": None})
    rows = dict(conn.execute("""SELECT t.lang, t.text FROM article_texts t JOIN articles a USING (article_id)
                                WHERE a.oai_identifier = 'oai:x:article/900001' AND t.field='abstract'"""))
    assert set(rows) == {"en", "kk"}
    assert rows["en"].startswith("In this article") and rows["kk"].startswith("Бұл мақалада")


def test_lookup_sanity_check_rejects_wrong_journal(conn, monkeypatch):
    if conn.execute("SELECT count(*) FROM journals").fetchone()[0] == 0:
        pytest.skip("registry not loaded")
    from app.harvest import sources
    from dataclasses import replace
    monkeypatch.setitem(sources.SOURCES, "aitu",
                        replace(sources.SOURCES["aitu"], registry_title="zzzz qqqq xxxx unrelated"))
    with pytest.raises(RuntimeError):
        lookup_journal_ids(conn, ["aitu"])


def test_registry_reimport_keeps_articles_and_relinks(conn, raw_dir):
    if conn.execute("SELECT current_database()").fetchone()[0] == "registry":
        pytest.skip("TRUNCATE test: set DATABASE_URL to a scratch database")
    if not XLSX.exists():
        pytest.skip("registry xlsx missing")
    run(conn, ["aitu", "enu"], offline=True, raw_dir=raw_dir, journal_ids={"aitu": None, "enu": None})
    before = counts(conn)
    registry_run(XLSX, DSN, conn=conn)         # TRUNCATE journals ... CASCADE, re-insert, relink
    assert counts(conn) == before               # article index intact
    linked = dict(conn.execute("SELECT source_key, journal_id FROM articles GROUP BY 1, 2").fetchall())
    expect = lookup_journal_ids(conn, ["aitu", "enu"])
    assert linked == expect and None not in linked.values()
    assert relink_journals(conn) == expect
