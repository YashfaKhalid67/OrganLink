"""Unified database layer.

Queries are written with ``?`` placeholders. For MySQL they are rewritten to
``%s`` at execute time. A connection is created lazily per request and closed
when the request ends.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager

from flask import current_app, g

try:
    import mysql.connector
    from mysql.connector import errors as mysql_errors
except ImportError:  # pragma: no cover
    mysql = None
    mysql_errors = None


def _backend() -> str:
    return current_app.config["DB_BACKEND"]


def _convert_placeholders(query: str) -> str:
    if _backend() == "mysql":
        return query.replace("?", "%s")
    return query


# ---------------------------------------------------------------------------
# Cursor wrapper — gives both backends the same surface used by the routes.
# ---------------------------------------------------------------------------


class Cursor:
    """Thin wrapper that normalises the differences between sqlite3 and
    mysql-connector cursors used in this project."""

    def __init__(self, raw, backend: str):
        self._raw = raw
        self._backend = backend
        self._last_columns: list[str] = []

    def execute(self, query: str, params: tuple | list | dict | None = None):
        rewritten = query.replace("?", "%s") if self._backend == "mysql" else query
        if params is None:
            self._raw.execute(rewritten)
        else:
            self._raw.execute(rewritten, params)
        if self._raw.description:
            self._last_columns = [d[0] for d in self._raw.description]
        return self

    def executemany(self, query: str, seq):
        rewritten = query.replace("?", "%s") if self._backend == "mysql" else query
        self._raw.executemany(rewritten, seq)
        return self

    def fetchone(self):
        return self._raw.fetchone()

    def fetchall(self):
        return self._raw.fetchall()

    @property
    def column_names(self):
        # sqlite3 doesn't expose column_names directly; MySQL connector does.
        if self._backend == "mysql":
            return self._raw.column_names
        return tuple(self._last_columns)

    @property
    def rowcount(self):
        return self._raw.rowcount

    @property
    def lastrowid(self):
        return self._raw.lastrowid

    def close(self):
        try:
            self._raw.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Connection management
# ---------------------------------------------------------------------------


def _open_connection():
    backend = _backend()
    if backend == "mysql":
        if mysql is None:
            raise RuntimeError("mysql-connector-python is not installed")
        cfg = current_app.config
        conn = mysql.connector.connect(
            host=cfg["MYSQL_HOST"],
            port=cfg["MYSQL_PORT"],
            user=cfg["MYSQL_USER"],
            password=cfg["MYSQL_PASSWORD"],
            database=cfg["MYSQL_DATABASE"],
            autocommit=False,
        )
        return conn
    if backend == "sqlite":
        conn = sqlite3.connect(current_app.config["SQLITE_PATH"])
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    raise RuntimeError(f"Unknown DB_BACKEND: {backend}")


def get_connection():
    """Return the per-request connection, creating it if needed."""
    if "db_conn" not in g:
        g.db_conn = _open_connection()
    return g.db_conn


def get_cursor() -> Cursor:
    """Return a fresh wrapped cursor for the current request."""
    conn = get_connection()
    backend = _backend()
    if backend == "mysql":
        raw = conn.cursor(buffered=True)
    else:
        raw = conn.cursor()
    return Cursor(raw, backend)


@contextmanager
def cursor():
    cur = get_cursor()
    try:
        yield cur
    finally:
        cur.close()


def commit():
    if "db_conn" in g:
        g.db_conn.commit()


def rollback():
    if "db_conn" in g:
        try:
            g.db_conn.rollback()
        except Exception:
            pass


def close_db(_exc=None):
    conn = g.pop("db_conn", None)
    if conn is None:
        return
    try:
        conn.close()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Convenience helpers used by route modules
# ---------------------------------------------------------------------------


def query_all(sql: str, params: tuple | list | None = None):
    with cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def query_one(sql: str, params: tuple | list | None = None):
    with cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def execute(sql: str, params: tuple | list | None = None):
    with cursor() as cur:
        cur.execute(sql, params)
        commit()
        return cur.rowcount


def next_id(table: str, column: str) -> int:
    """Return MAX(column)+1 for tables that don't use AUTO_INCREMENT.

    ``table`` and ``column`` come from trusted, hard-coded strings inside the
    route layer (never from user input), so it's safe to interpolate them.
    """
    sql = f"SELECT COALESCE(MAX({column}), 0) + 1 FROM {table}"
    row = query_one(sql)
    return int(row[0]) if row and row[0] is not None else 1
