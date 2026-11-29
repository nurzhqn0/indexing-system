"""Apply backend/sql/*.sql in order to an existing database, once each.
`python -m app.migrate`. 001 is not idempotent: it counts as applied if `journals` exists."""
import os
from pathlib import Path

import psycopg

DSN = os.environ.get("DATABASE_URL", "postgresql://registry:registry@localhost:5433/registry")
SQL_DIR = Path(__file__).resolve().parents[1] / "sql"


LOCK_KEY = 74001   # serialises concurrent migrate runs


def migrate(conn) -> list:
    conn.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_KEY,))   # held until commit
    conn.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
        filename text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())""")
    applied = {r[0] for r in conn.execute("SELECT filename FROM schema_migrations")}
    if not applied and conn.execute("SELECT to_regclass('public.journals')").fetchone()[0]:
        conn.execute("INSERT INTO schema_migrations (filename) VALUES (%s)", ("001_schema.sql",))
        applied.add("001_schema.sql")
    done = []
    for path in sorted(SQL_DIR.glob("*.sql")):
        if path.name in applied:
            continue
        conn.execute(path.read_text(encoding="utf-8"))
        conn.execute("INSERT INTO schema_migrations (filename) VALUES (%s)", (path.name,))
        done.append(path.name)
    conn.commit()
    return done


if __name__ == "__main__":
    with psycopg.connect(DSN) as c:
        print("applied:", migrate(c) or "nothing new")
