import sqlite3
import threading
from contextlib import contextmanager


SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    pw TEXT NOT NULL,
    verified INTEGER NOT NULL DEFAULT 0,
    token_version INTEGER NOT NULL DEFAULT 0,
    created_at BIGINT NOT NULL,
    profile TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS lockouts (
    email TEXT PRIMARY KEY,
    fails INTEGER NOT NULL DEFAULT 0,
    lock_count INTEGER NOT NULL DEFAULT 0,
    locked_until BIGINT NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS otps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL,
    purpose TEXT NOT NULL,
    code_hash TEXT NOT NULL,
    expires_at BIGINT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    sent_at BIGINT NOT NULL,
    used INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS otps_lookup
ON otps(email, purpose, used);

CREATE TABLE IF NOT EXISTS identities (
    provider TEXT NOT NULL,
    provider_uid TEXT NOT NULL,
    user_id BIGINT NOT NULL,
    created_at BIGINT NOT NULL,
    PRIMARY KEY (provider, provider_uid)
);

CREATE TABLE IF NOT EXISTS login_codes (
    code_hash TEXT PRIMARY KEY,
    user_id BIGINT NOT NULL,
    expires_at BIGINT NOT NULL,
    used INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id BIGINT NOT NULL,
    page TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at BIGINT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    key TEXT NOT NULL,
    ts BIGINT NOT NULL
);

CREATE INDEX IF NOT EXISTS events_key
ON events(key, ts);
"""

POSTGRES_SCHEMA = SQLITE_SCHEMA.replace(
    "INTEGER PRIMARY KEY AUTOINCREMENT",
    "BIGSERIAL PRIMARY KEY"
)

ADVISORY_LOCK = 7340211


class Result:
    """Rows are read while the lock is held, so no other thread can touch the
    connection between running a query and reading its answer."""

    def __init__(self, rows: list, rowcount: int):
        self._rows = rows
        self._next = 0
        self.rowcount = rowcount

    def fetchall(self) -> list:
        rows = self._rows[self._next:]
        self._next = len(self._rows)
        return rows

    def fetchone(self):
        if self._next >= len(self._rows):
            return None
        row = self._rows[self._next]
        self._next += 1
        return row


class Database:
    """One connection shared by every request thread.

    FastAPI runs plain `def` endpoints in a thread pool, and both SQLite and
    psycopg keep transaction state on the connection. A re-entrant lock makes
    each query, and each whole transaction, run one thread at a time.
    """

    def __init__(self, url: str):
        self.lock = threading.RLock()
        self.kind = (
            "postgres"
            if url.startswith(("postgres://", "postgresql://"))
            else "sqlite"
        )

        if self.kind == "postgres":
            import psycopg
            from psycopg.rows import dict_row

            self.conn = psycopg.connect(
                url,
                autocommit=True,
                row_factory=dict_row
            )
            self.conn.execute(POSTGRES_SCHEMA)
        else:
            path = (
                url.removeprefix("sqlite:///")
                if url.startswith("sqlite:///")
                else url
            )

            self.conn = sqlite3.connect(
                path,
                check_same_thread=False,
                isolation_level=None,
                timeout=10
            )
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.execute("PRAGMA synchronous=NORMAL")
            self.conn.executescript(SQLITE_SCHEMA)

    def execute(self, sql: str, params: tuple = ()) -> Result:
        if self.kind == "postgres":
            sql = sql.replace("?", "%s")

        with self.lock:
            cursor = self.conn.execute(sql, params)
            rows = cursor.fetchall() if cursor.description else []
            return Result(rows, cursor.rowcount)

    @contextmanager
    def tx(self):
        with self.lock:
            if self.kind == "postgres":
                with self.conn.transaction():
                    self.conn.execute(
                        "SELECT pg_advisory_xact_lock(%s)",
                        (ADVISORY_LOCK,)
                    )
                    yield
            else:
                self.conn.execute("BEGIN IMMEDIATE")

                try:
                    yield
                except BaseException:
                    self.conn.execute("ROLLBACK")
                    raise
                else:
                    self.conn.execute("COMMIT")

    def close(self):
        with self.lock:
            self.conn.close()


def connect(url: str) -> Database:
    return Database(url)
