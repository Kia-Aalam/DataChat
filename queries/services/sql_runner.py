"""Safe execution of untrusted, model-generated SQL."""
import math
import sqlite3
import time
from pathlib import Path

ALLOWED_FUNCS_DENY = {"load_extension", "randomblob", "zeroblob"}


def authorizer(action, arg1, arg2, db, source):
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ and arg1 == "data":
        return sqlite3.SQLITE_OK
    if (action == sqlite3.SQLITE_FUNCTION
            and arg2.lower() not in ALLOWED_FUNCS_DENY):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def run_query(db_path, sql, max_rows=500, seconds=3):
    uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
        conn.set_authorizer(authorizer)
        deadline = time.monotonic() + seconds
        conn.set_progress_handler(
            lambda: time.monotonic() > deadline, 1000)
        cur = conn.execute(sql)  # one statement only
        columns = [c[0] for c in cur.description]
        rows = cur.fetchmany(max_rows + 1)
        return columns, rows[:max_rows], len(rows) > max_rows
    finally:
        conn.close()


def json_safe(value):
    if isinstance(value, bytes):
        return value.hex()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value
