import csv
import io
import re
import sqlite3
import uuid
from datetime import date
from pathlib import Path

import pandas as pd
from django.conf import settings
from django.utils.translation import gettext as _

from .normalize import normalize

MAX_BYTES, MAX_ROWS, MAX_COLS = 5 * 1024 * 1024, 50_000, 30
INT_RE = re.compile(r"-?(0|[1-9]\d{0,17})")
REAL_RE = re.compile(r"-?(0|[1-9]\d*)(\.\d+)?")
DATE_RE = re.compile(r"(\d{4})([-/])(\d{1,2})\2(\d{1,2})")


class ImportFailed(Exception):
    status = 400


class FileTooLarge(ImportFailed):
    status = 413


def decode(raw):
    for encoding in ("utf-8-sig", "cp1256"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ImportFailed(_("The file encoding is not supported. Save it as UTF-8."))


def delimiter(text):
    try:
        return csv.Sniffer().sniff(text[:8192], delimiters=",;\t").delimiter
    except csv.Error:
        first = text.split("\n", 1)[0]
        return max(",;\t", key=first.count)


def to_iso(value):
    """ISO string for Gregorian or Jalali dates, else None."""
    m = DATE_RE.fullmatch(value)
    if not m:
        return None
    y, mo, d = int(m[1]), int(m[3]), int(m[4])
    if 1200 <= y <= 1600:  # Jalali calendar
        if not (1 <= mo <= 12 and 1 <= d <= (31 if mo <= 6 else 30)):
            return None
    else:
        try:
            date(y, mo, d)
        except ValueError:
            return None
    return f"{y:04d}-{mo:02d}-{d:02d}"


def convert(values):
    filled = [v for v in values if v != ""]
    if filled:
        if all(INT_RE.fullmatch(v) for v in filled):
            return "INTEGER", [int(v) if v else None for v in values]
        if all(REAL_RE.fullmatch(v) for v in filled):
            return "REAL", [float(v) if v else None for v in values]
        if all(to_iso(v) for v in filled):
            return "DATE", [to_iso(v) if v else None for v in values]
    return "TEXT", [v if v else None for v in values]


def clean_names(originals):
    seen, names = set(), []
    for i, original in enumerate(originals, 1):
        base = re.sub(r"\W+", "_", normalize(original)).strip("_") or f"column_{i}"
        name, n = base, 2
        while name.lower() in seen:
            name, n = f"{base}_{n}", n + 1
        seen.add(name.lower())
        names.append(name)
    return names


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def import_csv(upload, user):
    """Validate the CSV and write it to its own SQLite file."""
    if not upload.name.lower().endswith(".csv"):
        raise ImportFailed(_("Only .csv files are accepted."))
    if upload.size > MAX_BYTES:
        raise FileTooLarge(_("The file is larger than 5 MB."))
    text = decode(upload.read())
    if "\x00" in text:
        raise ImportFailed(_("This is not a valid CSV file."))
    try:
        frame = pd.read_csv(io.StringIO(text), sep=delimiter(text), header=None, dtype=str,
                            keep_default_na=False, nrows=MAX_ROWS + 2)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, ValueError):
        raise ImportFailed(_("This is not a valid CSV file."))
    if len(frame.columns) > MAX_COLS:
        raise ImportFailed(_("The file has more than 30 columns."))
    if len(frame) - 1 > MAX_ROWS:
        raise ImportFailed(_("The file has more than 50,000 rows."))
    if len(frame) < 2:
        raise ImportFailed(_("The file has no data rows."))

    originals = [str(v).strip() for v in frame.iloc[0]]
    columns, data = [], []
    for i, (name, original) in enumerate(zip(clean_names(originals), originals)):
        kind, values = convert([normalize(str(v)).strip() for v in frame.iloc[1:, i].fillna("")])
        columns.append({"name": name, "original_name": original, "type": kind})
        data.append(values)

    folder = Path(settings.MEDIA_ROOT) / "datasets" / str(user.pk)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{uuid.uuid4()}.sqlite3"
    try:
        conn = sqlite3.connect(path)
        try:
            spec = ", ".join(f"{quote(c['name'])} {c['type']}" for c in columns)
            conn.execute(f"CREATE TABLE data ({spec})")
            marks = ",".join("?" * len(columns))
            conn.executemany(f"INSERT INTO data VALUES ({marks})", zip(*data))
            conn.commit()
        finally:
            conn.close()
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return {"db_path": str(path), "row_count": len(frame) - 1,
            "column_count": len(columns), "columns": columns}


def preview(db_path, limit=20):
    conn = sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        cur = conn.execute("SELECT * FROM data LIMIT ?", (limit,))
        return [c[0] for c in cur.description], cur.fetchall()
    finally:
        conn.close()
