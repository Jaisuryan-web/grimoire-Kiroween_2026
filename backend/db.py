"""SQLite connection and schema (stdlib, no ORM). One shared connection guarded by LOCK."""
import sqlite3
import threading

from backend.config import settings

LOCK = threading.RLock()
_conn: sqlite3.Connection | None = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, spec_name TEXT, mode TEXT,
  pipeline TEXT DEFAULT 'grimoire', status TEXT, created_at TEXT,
  llm_calls INTEGER DEFAULT 0, tokens INTEGER DEFAULT 0, provider TEXT, model TEXT);
CREATE TABLE IF NOT EXISTS entries (
  id TEXT PRIMARY KEY, session_id TEXT NOT NULL,
  level INTEGER NOT NULL CHECK(level BETWEEN 0 AND 3),
  kind TEXT NOT NULL CHECK(kind IN ('fact','hypothesis','objection','decision')),
  target_id TEXT, title TEXT NOT NULL, content_json TEXT NOT NULL,
  author_ks TEXT NOT NULL, supports TEXT DEFAULT '[]', contradicts TEXT DEFAULT '[]',
  confidence REAL DEFAULT 0.5,
  status TEXT NOT NULL CHECK(status IN ('open','accepted','rejected','superseded')),
  rule_ids TEXT DEFAULT '[]', is_fixture INTEGER DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS agenda (id TEXT PRIMARY KEY, session_id TEXT, ks TEXT, trigger_entry TEXT,
  priority REAL, state TEXT CHECK(state IN ('queued','running','done','rejected')),
  created_at TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS ledger (seq INTEGER PRIMARY KEY, session_id TEXT, ts TEXT, event_type TEXT,
  payload_json TEXT, prev_hash TEXT, hash TEXT);
CREATE INDEX IF NOT EXISTS ix_entries_session ON entries(session_id, level);
CREATE INDEX IF NOT EXISTS ix_agenda_session ON agenda(session_id, state);
"""


def connect(path: str | None = None) -> sqlite3.Connection:
    """(Re)open the shared connection and ensure the schema exists."""
    global _conn
    with LOCK:
        if _conn is not None:
            _conn.close()
        _conn = sqlite3.connect(path or settings().db_path, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.executescript(SCHEMA)
        _conn.commit()
        return _conn


def init_schema(path: str | None = None, fresh: bool = False) -> None:
    """Create the schema; fresh=True drops all data first (reseed on boot)."""
    conn = connect(path)
    if fresh:
        with LOCK:
            conn.executescript("DELETE FROM sessions; DELETE FROM entries; DELETE FROM agenda; DELETE FROM ledger;")
            conn.commit()


def get() -> sqlite3.Connection:
    return _conn if _conn is not None else connect()


def query(sql: str, args: tuple = ()) -> list[dict]:
    with LOCK:
        return [dict(r) for r in get().execute(sql, args).fetchall()]


def execute(sql: str, args: tuple = ()) -> None:
    with LOCK:
        conn = get()
        conn.execute(sql, args)
        conn.commit()
