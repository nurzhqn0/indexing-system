"""Import the Committee list xlsx (edition 15 Sep 2026) into PostgreSQL.

Handles the irregularities listed in REPORT section 2.6: numbers stored as text or
floats, blank rows, a row split across two lines, titles in several languages in one
cell, a former-title marker. Interim Python importer (ADR-005 fallback B).
"""
import hashlib
import json
import re
import sys
from pathlib import Path

import openpyxl
import psycopg

from app.normalize import detect_lang, normalize

SHEETS = {"Список 1": "1", "Список 2": "2", "Список 3": "3", "список 4 - журналы ВСУЗов": "4"}
ITCS_SHEET = "Choosen journals"
ITCS_KEYWORDS = ("компьютер", "ақпараттық", "информат", "computer", "information")
NUM_RE = re.compile(r"^\s*(\d+)")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clean(v) -> str:
    return re.sub(r"\s+", " ", str(v)).strip() if v is not None else ""


def read_sheet(ws, level: str):
    """Yield dict rows; merge a row without number into the previous one (split rows)."""
    rows, header_seen = [], False
    for r in ws.iter_rows(values_only=True):
        c = [clean(x) for x in r[:6]]
        if not header_seen:
            header_seen = c[0] == "№"
            continue
        if not any(c):
            continue
        m = NUM_RE.match(c[0])
        if m and not (c[2] or c[3]):  # numbered rule notes (WoS/Scopus clauses, monographs), not journals
            continue
        if m and not c[1] and rows:  # numbered fragment without a title: continuation of the previous journal
            for k, i in (("publisher", 2), ("subject", 3), ("inclusion", 4), ("order", 5)):
                if c[i]:
                    rows[-1][k] = (rows[-1][k] + " " + c[i]).strip()
            continue
        if m:
            rows.append({"no": int(m.group(1)), "title": c[1], "publisher": c[2], "subject": c[3],
                         "inclusion": c[4], "order": c[5], "level": level})
        elif rows and c[1]:
            for k, i in (("title", 1), ("publisher", 2), ("subject", 3), ("inclusion", 4), ("order", 5)):
                if c[i]:
                    rows[-1][k] = (rows[-1][k] + " " + c[i]).strip()
    return rows


def split_titles(title: str):
    """Titles often hold several languages ('kk  ru' or 'kk - en'). Return (text, alias_type) list."""
    out = [(title, "official")]
    former = re.search(r"\(?\s*(?:бұрыңғы|бұрынғы) атауы\s*[:\-]?\s*(.+?)\)?$", title, re.I)
    if former:
        out.append((former.group(1).strip(), "former"))
    parts = re.split(r"\s+[-–—]\s+|\s{2,}|(?<=сериясы)\s+(?=Вестник)", title)
    if len(parts) > 1:
        out += [(p.strip(), "translation") for p in parts if len(p.strip()) > 3]
    seen, uniq = set(), []
    for t, a in out:
        if t not in seen:
            seen.add(t)
            uniq.append((t, a))
    return uniq


def load(path: Path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    sheets = {ws.title.strip(): ws for ws in wb.worksheets}  # titles carry trailing spaces
    journals = []
    for name, level in SHEETS.items():
        journals += read_sheet(sheets[name], level)
    itcs_titles = {normalize(clean(r[1])) for r in sheets[ITCS_SHEET].iter_rows(values_only=True)
                   if len(r) > 1 and clean(r[1])}
    for j in journals:
        j["is_itcs"] = normalize(j["title"]) in itcs_titles
    return journals


def run(xlsx: Path, dsn: str, dump: Path | None = None, conn=None):
    """Re-import the registry. With `conn` the caller owns the transaction (tests); otherwise
    this commits. Article journal_ids are re-resolved at the end (journals are re-numbered)."""
    journals = load(xlsx)
    counts = {}
    for j in journals:
        counts[j["level"]] = counts.get(j["level"], 0) + 1
    print("rows per list:", counts, "total:", len(journals))
    print("flagged IT/CS:", sum(j["is_itcs"] for j in journals))
    if dump:
        dump.write_text(json.dumps(journals, ensure_ascii=False, indent=1))
    own = conn is None
    if own:
        conn = psycopg.connect(dsn)
    try:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE journals, import_versions RESTART IDENTITY CASCADE")
            cur.execute(
                "INSERT INTO import_versions(source_ref, source_date, record_count, checksum) "
                "VALUES (%s, '2026-09-15', %s, %s) RETURNING version_id",
                (xlsx.name, len(journals), sha256(xlsx)))
            vid = cur.fetchone()[0]
            for j in journals:
                cur.execute("INSERT INTO journals(publisher, subject_raw, is_itcs) VALUES (%s,%s,%s) RETURNING journal_id",
                            (j["publisher"], j["subject"], j["is_itcs"]))
                jid = cur.fetchone()[0]
                j["journal_id"] = jid
                for t, alias in split_titles(j["title"]):
                    cur.execute("INSERT INTO journal_titles(journal_id, lang, title, alias_type, title_normalized) "
                                "VALUES (%s,%s,%s,%s,%s)", (jid, detect_lang(t), t, alias, normalize(t)))
                cur.execute("INSERT INTO journal_status(journal_id, version_id, list_level, inclusion_raw, order_raw) "
                            "VALUES (%s,%s,%s,%s,%s)", (jid, vid, j["level"], j["inclusion"], j["order"]))
        if conn.execute("SELECT to_regclass('public.articles')").fetchone()[0]:
            from app.importer_articles import relink_journals   # lazy: pulls in the embedding stack
            print("articles relinked to journals:", relink_journals(conn))
        if own:
            conn.commit()
    finally:
        if own:
            conn.close()
    print("imported version", vid, "sha256", sha256(xlsx)[:16])
    return journals


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    run(root / "supplementary/KOKSNVO_list_2026-09-15.xlsx",
        "postgresql://registry:registry@localhost:5433/registry",
        root / "eval/results/registry_dump.json")
