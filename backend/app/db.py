import os
import sqlite3
import threading
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "vermoegen.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS account(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  type TEXT NOT NULL CHECK (type IN ('bank','broker','crypto')),
  active INTEGER NOT NULL DEFAULT 1,
  sort INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS position(
  id INTEGER PRIMARY KEY,
  account_id INTEGER NOT NULL REFERENCES account(id),
  name TEXT NOT NULL,
  isin TEXT, ticker TEXT, coin_id TEXT,
  type TEXT NOT NULL CHECK (type IN ('etf','stock','crypto')),
  country TEXT, sector TEXT, currency TEXT
);
CREATE TABLE IF NOT EXISTS snap_cash(
  date TEXT NOT NULL,
  account_id INTEGER NOT NULL REFERENCES account(id),
  cash REAL,
  PRIMARY KEY (date, account_id)
);
CREATE TABLE IF NOT EXISTS snap_position(
  date TEXT NOT NULL,
  position_id INTEGER NOT NULL REFERENCES position(id),
  quantity REAL, price REAL, value REAL,
  price_stale INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (date, position_id)
);
CREATE TABLE IF NOT EXISTS etf_weight(
  isin TEXT NOT NULL,
  dimension TEXT NOT NULL CHECK (dimension IN ('country','sector')),
  key TEXT NOT NULL,
  weight REAL NOT NULL,
  source TEXT, as_of TEXT,
  PRIMARY KEY (isin, dimension, key)
);
CREATE TABLE IF NOT EXISTS etf_source(
  isin TEXT PRIMARY KEY,
  url TEXT NOT NULL
);
"""

_local = threading.local()


def db_path() -> Path:
    return Path(os.environ.get("VT_DB_PATH", str(DEFAULT_PATH)))


def get_db() -> sqlite3.Connection:
    """Eine Verbindung pro Thread (FastAPI bedient Anfragen parallel aus einem Thread-Pool)."""
    path = db_path()
    conns = _local.__dict__.setdefault("conns", {})
    if path not in conns:
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(path, timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        # DELETE statt WAL: eine einzige Datei, die OneDrive sauber synchronisiert
        conn.execute("PRAGMA journal_mode = DELETE")
        conn.executescript(SCHEMA)
        if conn.execute("PRAGMA user_version").fetchone()[0] == 0:
            conn.execute("PRAGMA user_version = 1")  # Schema-Stand; spätere Änderungen migrieren ab hier
        conns[path] = conn
    return conns[path]
