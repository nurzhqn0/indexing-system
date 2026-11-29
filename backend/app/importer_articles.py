"""Harvest (or re-read saved pages), parse and upsert articles by oai_identifier (S1).
`python -m app.importer_articles [--offline] [--source aitu|enu]`"""
import argparse
import hashlib
import json
import os
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector  # noqa: F401  (search() needs it on the same conn)

from app.embed import text_hash
from app.harvest.client import ROOT
from app.harvest.oai import RAW_DIR, harvest, saved_pages
from app.harvest.parse import parse_page, resumption_info
from app.harvest.sources import SOURCES
from app.normalize import normalize
from app.search import search

DSN = os.environ.get("DATABASE_URL", "postgresql://registry:registry@localhost:5433/registry")
RESULTS_DIR = ROOT / "eval" / "results"

UPSERT_ARTICLE = """
INSERT INTO articles (source_key, oai_identifier, journal_id, doi, url, pub_date, year, source_year,
                      date_year, volume, issue, source_raw, datestamp, status, primary_lang, raw_sha256)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
ON CONFLICT (oai_identifier) DO UPDATE SET
  source_key=EXCLUDED.source_key, journal_id=EXCLUDED.journal_id, doi=EXCLUDED.doi, url=EXCLUDED.url,
  pub_date=EXCLUDED.pub_date, year=EXCLUDED.year, source_year=EXCLUDED.source_year,
  date_year=EXCLUDED.date_year, volume=EXCLUDED.volume, issue=EXCLUDED.issue,
  source_raw=EXCLUDED.source_raw, datestamp=EXCLUDED.datestamp, status=EXCLUDED.status,
  primary_lang=EXCLUDED.primary_lang, raw_sha256=EXCLUDED.raw_sha256
RETURNING article_id"""


MIN_TITLE_SIMILARITY = 0.5


def lookup_journal_ids(conn, keys) -> dict:
    """Registry journal_id per source: top-1 of the hybrid registry search, accepted only if one
    of that journal's titles is similar (pg_trgm >= 0.5) to the expected title. Fails loudly."""
    out = {}
    for k in keys:
        expected = SOURCES[k].registry_title
        hits = search(conn, expected, "hybrid", limit=1)
        if not hits:
            raise RuntimeError(f"no registry journal found for source {k!r}")
        jid = hits[0][0]
        sim = conn.execute("SELECT max(similarity(title_normalized, %s)) FROM journal_titles WHERE journal_id = %s",
                           (normalize(expected), jid)).fetchone()[0] or 0.0
        if sim < MIN_TITLE_SIMILARITY:
            raise RuntimeError(f"registry match for {k!r} (journal_id {jid}) has title similarity "
                               f"{sim:.2f} < {MIN_TITLE_SIMILARITY}")
        out[k] = jid
    return out


def relink_journals(conn, keys=None) -> dict:
    """Re-resolve articles.journal_id per source. Call after the registry was re-imported
    (journal_ids are re-issued by TRUNCATE ... RESTART IDENTITY). Caller commits."""
    ids = lookup_journal_ids(conn, keys or list(SOURCES))
    for k, jid in ids.items():
        conn.execute("UPDATE articles SET journal_id = %s WHERE source_key = %s", (jid, k))
    return ids


def _chunks(rec) -> dict:
    """{lang: chunk text}: title + keywords + abstract of that language."""
    langs = {t.lang for t in rec.texts}
    out = {}
    for lang in sorted(langs):
        parts = [t.text for t in rec.texts if t.lang == lang and t.field == "title"]
        kws = [k for lg, k in rec.keywords if lg == lang]
        if kws:
            parts.append("Keywords: " + "; ".join(kws))
        parts += [t.text for t in rec.texts if t.lang == lang and t.field == "abstract"]
        out[lang] = "\n".join(parts)
    return out


def _store(conn, rec, journal_id) -> int:
    aid = conn.execute(UPSERT_ARTICLE, (
        rec.source_key, rec.oai_identifier, journal_id, rec.doi, rec.url, rec.pub_date, rec.year,
        rec.source_year, rec.date_year, rec.volume, rec.issue, rec.source_raw, rec.datestamp, rec.status, rec.primary_lang,
        rec.raw_sha256)).fetchone()[0]
    for tbl in ("article_texts", "article_keywords", "article_authors"):
        conn.execute(f"DELETE FROM {tbl} WHERE article_id = %s", (aid,))   # fixed table names
    for t in rec.texts:
        conn.execute("""INSERT INTO article_texts (article_id, lang, field, text, text_raw, text_norm)
                        VALUES (%s,%s,%s,%s,%s,%s)""",
                     (aid, t.lang, t.field, t.text, t.text_raw, normalize(t.text)))
    for lang, kw in rec.keywords:
        conn.execute("""INSERT INTO article_keywords (article_id, lang, keyword, keyword_norm)
                        VALUES (%s,%s,%s,%s)""", (aid, lang, kw, normalize(kw)))
    for pos, a in enumerate(rec.authors, start=1):
        # S2's build_authors owns clean_name/family/given/initials/match_key afterwards; this upsert
        # must not overwrite them, so on conflict it changes nothing.
        vid = conn.execute("""INSERT INTO author_variants
                (raw_name, clean_name, script, family, given, initials, match_key)
              VALUES (%s,%s,%s,%s,%s,%s,%s)
              ON CONFLICT (raw_name) DO UPDATE SET raw_name = EXCLUDED.raw_name
              RETURNING variant_id""",
                          (a.raw_name, a.clean_name, a.script, a.family, a.given, a.initials,
                           a.match_key)).fetchone()[0]
        conn.execute("INSERT INTO article_authors (article_id, variant_id, position) VALUES (%s,%s,%s)",
                     (aid, vid, pos))
    _sync_chunks(conn, aid, _chunks(rec) if rec.status == "active" else {})
    return aid


def _sync_chunks(conn, aid, chunks: dict):
    """Keep chunks whose text is unchanged (their embeddings stay valid); replace the rest."""
    have = {lang: (cid, h) for cid, lang, h in conn.execute(
        "SELECT chunk_id, lang, text_hash FROM article_chunks WHERE article_id = %s", (aid,))}
    for lang, (cid, h) in have.items():
        if lang not in chunks or text_hash(chunks[lang]) != h:
            conn.execute("DELETE FROM article_chunks WHERE chunk_id = %s", (cid,))
    for lang, text in chunks.items():
        if lang not in have or text_hash(text) != have[lang][1]:
            conn.execute("INSERT INTO article_chunks (article_id, lang, text, text_hash) VALUES (%s,%s,%s,%s)",
                         (aid, lang, text, text_hash(text)))


def _mark_removed(conn, where, params) -> int:
    """status='removed' for active articles matching `where`; chunks go (their embeddings cascade),
    texts/keywords/authors stay."""
    ids = [r[0] for r in conn.execute(
        f"UPDATE articles SET status = 'removed' WHERE status = 'active' AND {where} RETURNING article_id",  # fixed fragments
        params)]
    if ids:
        conn.execute("DELETE FROM article_chunks WHERE article_id = ANY(%s)", (ids,))
    return len(ids)


def import_source(conn, key, offline=False, raw_dir=RAW_DIR, client=None, journal_id=None) -> dict:
    started = datetime.now(timezone.utc)
    paths = saved_pages(key, raw_dir) if offline else harvest(key, client, raw_dir)
    if not paths:
        raise RuntimeError(f"no saved pages for {key!r} in {raw_dir}; run without --offline first")
    s = {"source": key, "pages": len(paths), "complete_list_size": None, "records": 0, "deleted_skipped": 0,
         "active": 0, "removed": 0, "texts": Counter(), "fixes": Counter(), "active_without_title": 0,
         "journal_id": journal_id, "marked_removed": 0}
    shas, seen, last_body = [], set(), b""
    for i, p in enumerate(paths):
        body = p.read_bytes()
        shas.append(hashlib.sha256(body).hexdigest())
        last_body = body
        if i == 0:
            s["complete_list_size"] = resumption_info(body)[1]
        for rec in parse_page(body, key):
            s["records"] += 1
            if rec.deleted:
                s["deleted_skipped"] += 1
                seen.add(rec.oai_identifier)
                s["marked_removed"] += _mark_removed(conn, "oai_identifier = %s", (rec.oai_identifier,))
                continue
            seen.add(rec.oai_identifier)
            s[rec.status] += 1
            s["fixes"].update(rec.fixes)
            for t in rec.texts:
                s["texts"][f"{t.field}_{t.lang}"] += 1
            if rec.status == "active" and not any(t.field == "title" for t in rec.texts):
                s["active_without_title"] += 1
            _store(conn, rec, journal_id)
    # A finished full harvest (last page has no token, count matches) is authoritative: articles
    # that vanished from it are marked removed.
    full = resumption_info(last_body)[0] is None and s["complete_list_size"] in (None, s["records"])
    s["full_harvest"] = full
    if full:
        s["marked_removed"] += _mark_removed(conn, "source_key = %s AND oai_identifier <> ALL(%s)", (key, list(seen)))
    if not offline:
        conn.execute("""INSERT INTO harvest_runs (source_key, started_at, finished_at, pages, records, sha256_list)
                        VALUES (%s,%s,clock_timestamp(),%s,%s,%s)""",
                     (key, started, len(paths), s["records"], json.dumps(shas)))
    s["texts"], s["fixes"] = dict(sorted(s["texts"].items())), dict(sorted(s["fixes"].items()))
    s["expected_in_db"] = (s["complete_list_size"] or s["records"]) - s["deleted_skipped"]
    return s


def run(conn, keys, offline=False, raw_dir=RAW_DIR, client=None, journal_ids=None) -> dict:
    ids = journal_ids if journal_ids is not None else lookup_journal_ids(conn, keys)
    return {"date": date.today().isoformat(), "offline": offline,
            "sources": [import_source(conn, k, offline, raw_dir, client, ids.get(k)) for k in keys]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="re-parse saved pages, no network")
    ap.add_argument("--source", choices=list(SOURCES))
    args = ap.parse_args()
    keys = [args.source] if args.source else list(SOURCES)
    with psycopg.connect(DSN) as conn:
        summary = run(conn, keys, offline=args.offline)
        conn.commit()
        for s in summary["sources"]:
            s["in_db"] = dict(conn.execute(
                "SELECT status, count(*) FROM articles WHERE source_key=%s GROUP BY 1", (s["source"],)).fetchall())
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"{summary['date']}_import_articles{'_offline' if args.offline else ''}.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("written", out)


if __name__ == "__main__":
    main()
