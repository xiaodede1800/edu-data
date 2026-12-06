"""SQLite/SQLAlchemy data access for the MVP.

The DDL in app/sql/schema.sql is the source of truth for the MVP schema.
SQLAlchemy is used for engine/session management and parameterized SQL;
the service is intentionally not ORM-heavy so the same SQL can be migrated
to MySQL with minimal changes.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

LOCAL_TZ = timezone(timedelta(hours=8))
_engine: Engine | None = None
SessionLocal: sessionmaker[Session] | None = None


def local_now() -> datetime:
    return datetime.now(LOCAL_TZ)


def now_str() -> str:
    return local_now().strftime("%Y-%m-%d %H:%M:%S")


def today_str() -> str:
    return local_now().strftime("%Y-%m-%d")


def dump_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def load_json(value: Any, default: Any = None) -> Any:
    if value is None or value == "":
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


def row_to_dict(row: Any) -> dict[str, Any] | None:
    if row is None:
        return None
    return dict(row._mapping)


def init_database(path: str | Path | None = None, *, seed: bool = True) -> Path:
    """Create a SQLite database from the schema and (optionally) seed files."""
    settings = get_settings()
    db_path = Path(path) if path else settings.db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    schema = settings.sql_path("schema.sql")
    seed_file = settings.sql_path("seed.sql")
    if not schema.exists():
        raise FileNotFoundError(f"Schema file not found: {schema}")
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(schema.read_text(encoding="utf-8"))
        if seed:
            if not seed_file.exists():
                raise FileNotFoundError(f"Seed file not found: {seed_file}")
            conn.executescript(seed_file.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()
    return db_path


def init_engine(path: str | Path | None = None) -> Engine:
    """(Re)initialize the global SQLAlchemy engine. Tests call this per fixture."""
    global _engine, SessionLocal
    settings = get_settings()
    db_path = Path(path) if path else settings.db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if _engine is not None:
        _engine.dispose()
    url = f"sqlite:///{db_path.as_posix()}"
    engine = create_engine(
        url,
        connect_args={"check_same_thread": False, "timeout": 5},
        pool_pre_ping=True,
    )

    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_connection, _connection_record):  # noqa: ANN001
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("PRAGMA busy_timeout = 5000")
        cursor.close()

    _engine = engine
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return engine


def get_engine() -> Engine:
    if _engine is None:
        init_engine()
    assert _engine is not None
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    if SessionLocal is None:
        init_engine()
    assert SessionLocal is not None
    return SessionLocal


def get_db() -> Iterator[Session]:
    factory = get_session_factory()
    db = factory()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope() -> Iterator[Session]:
    factory = get_session_factory()
    db = factory()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def fetch_one(db: Session, sql: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
    row = db.execute(text(sql), params or {}).first()
    return row_to_dict(row)


def fetch_all(db: Session, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    return [dict(row._mapping) for row in db.execute(text(sql), params or {}).all()]


def execute(db: Session, sql: str, params: dict[str, Any] | None = None) -> Any:
    return db.execute(text(sql), params or {})

# Initialize a default engine for normal app startup. Tests replace it.
init_engine()
