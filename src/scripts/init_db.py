"""Create (or recreate) the MVP SQLite database from schema + seed scripts.

Usage:
    python scripts/init_db.py                 # default data/edu_cs.db, with seed
    python scripts/init_db.py --no-seed       # schema only
    python scripts/init_db.py --path data/custom.db
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings  # noqa: E402
from app.db import init_database  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize the edu-cs SQLite database")
    parser.add_argument("--path", help="SQLite file path (default: CS_DB_PATH)")
    parser.add_argument("--no-seed", action="store_true", help="skip demo seed data")
    args = parser.parse_args()

    path = Path(args.path) if args.path else get_settings().db_path()
    init_database(path, seed=not args.no_seed)

    with sqlite3.connect(str(path)) as conn:
        tables = conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name LIKE 'cs_%'"
        ).fetchone()[0]
        sessions = conn.execute("SELECT COUNT(*) FROM cs_session").fetchone()[0]
        faqs = conn.execute("SELECT COUNT(*) FROM cs_faq").fetchone()[0]
    print(f"database ready: {path}")
    print(f"  cs_* tables: {tables}")
    print(f"  sessions: {sessions}, faqs: {faqs}, seed={'off' if args.no_seed else 'on'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
