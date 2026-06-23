"""SQLite-backed persistent store, one database per project root.

Databases live under ~/.lore/ (override with LORE_HOME), keyed by a hash of the
project's absolute path, so indexing never writes anything into the project
itself. Search uses plain LIKE (not FTS5) to stay portable across every
Python/SQLite build; ranked full-text search is a later concern.
"""

import hashlib
import os
import sqlite3
from datetime import datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS files (
    id        INTEGER PRIMARY KEY,
    path      TEXT UNIQUE NOT NULL,
    lang      TEXT,
    size      INTEGER,
    mtime     REAL,
    n_symbols INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS symbols (
    id       INTEGER PRIMARY KEY,
    file_id  INTEGER NOT NULL REFERENCES files(id) ON DELETE CASCADE,
    name     TEXT NOT NULL,
    kind     TEXT,
    line     INTEGER,
    end_line INTEGER
);
CREATE INDEX IF NOT EXISTS idx_symbols_name ON symbols(name);
CREATE INDEX IF NOT EXISTS idx_symbols_file ON symbols(file_id);
CREATE TABLE IF NOT EXISTS notes (
    id         INTEGER PRIMARY KEY,
    note       TEXT NOT NULL,
    tags       TEXT,
    created_at TEXT
);
"""


def _db_home() -> Path:
    return Path(os.environ.get("LORE_HOME") or (Path.home() / ".lore"))


def _normalized_root(root: str) -> str:
    # normcase + normpath so one project always maps to one DB regardless of path
    # casing or separators (matters on case-insensitive Windows filesystems).
    return os.path.normcase(os.path.normpath(str(Path(root).resolve())))


def _db_path_for(root: str) -> Path:
    base = _db_home()
    base.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(_normalized_root(root).encode("utf-8")).hexdigest()[:16]
    return base / f"{key}.sqlite"


def _escape_like(s: str) -> str:
    return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class Store:
    def __init__(self, root: str = "."):
        self.root = str(Path(root).resolve())
        self.conn = sqlite3.connect(_db_path_for(root))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

    def close(self) -> None:
        self.conn.close()

    # --- indexing ----------------------------------------------------------
    def clear_files(self) -> None:
        self.conn.execute("DELETE FROM files")  # cascades to symbols

    def add_file(self, path, lang, size, mtime, symbols) -> None:
        cur = self.conn.execute(
            "INSERT INTO files(path, lang, size, mtime, n_symbols) VALUES (?, ?, ?, ?, ?)",
            (path, lang, size, mtime, len(symbols)),
        )
        if symbols:
            fid = cur.lastrowid
            self.conn.executemany(
                "INSERT INTO symbols(file_id, name, kind, line, end_line) VALUES (?, ?, ?, ?, ?)",
                [(fid, n, k, l, e) for (n, k, l, e) in symbols],
            )

    def set_meta(self, key, value) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", (key, str(value))
        )

    def get_meta(self, key):
        row = self.conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

    # --- queries -----------------------------------------------------------
    def get_map(self):
        """Return [(path, lang, n_symbols, [(name, kind, line), ...]), ...]."""
        files = self.conn.execute(
            "SELECT id, path, lang, n_symbols FROM files ORDER BY path"
        ).fetchall()
        by_file: dict[int, list] = {}
        for r in self.conn.execute(
            "SELECT file_id, name, kind, line FROM symbols ORDER BY file_id, line"
        ):
            by_file.setdefault(r["file_id"], []).append((r["name"], r["kind"], r["line"]))
        return [(f["path"], f["lang"], f["n_symbols"], by_file.get(f["id"], [])) for f in files]

    def find_symbols(self, query, limit=30):
        like = f"%{query}%"
        return self.conn.execute(
            """SELECT f.path AS path, s.name AS name, s.kind AS kind, s.line AS line
                 FROM symbols s JOIN files f ON f.id = s.file_id
                WHERE s.name LIKE ? COLLATE NOCASE
                ORDER BY (s.name = ? COLLATE NOCASE) DESC, length(s.name) ASC, f.path
                LIMIT ?""",
            (like, query, limit),
        ).fetchall()

    def _to_relposix(self, path: str) -> str:
        p = Path(path)
        if p.is_absolute():
            try:
                return p.resolve().relative_to(self.root).as_posix()
            except ValueError:
                pass  # absolute but outside this root: fall back to name matching
        s = str(path).replace("\\", "/")
        return s[2:] if s.startswith("./") else s

    def get_outline(self, path):
        """Return (stored_path, [symbol rows]) for an exact or path-boundary match."""
        needle = self._to_relposix(path)
        row = self.conn.execute(
            """SELECT id, path FROM files
                WHERE path = ? OR path LIKE ? ESCAPE '\\'
                ORDER BY (path = ?) DESC, length(path) LIMIT 1""",
            (needle, "%/" + _escape_like(needle), needle),
        ).fetchone()
        if row is None:
            return None
        syms = self.conn.execute(
            "SELECT name, kind, line, end_line FROM symbols WHERE file_id = ? ORDER BY line",
            (row["id"],),
        ).fetchall()
        return row["path"], syms

    # --- freshness ---------------------------------------------------------
    def current_mtime(self, relpath):
        try:
            return (Path(self.root) / relpath).stat().st_mtime
        except OSError:
            return None

    def is_stale(self, relpath) -> bool:
        row = self.conn.execute("SELECT mtime FROM files WHERE path = ?", (relpath,)).fetchone()
        if row is None:
            return True  # not indexed at all
        cur = self.current_mtime(relpath)
        return cur is None or (row["mtime"] is not None and abs(cur - row["mtime"]) > 1e-6)

    def staleness(self):
        """(changed, missing, total) comparing stored vs current file mtimes."""
        changed = missing = 0
        rows = self.conn.execute("SELECT path, mtime FROM files").fetchall()
        for r in rows:
            cur = self.current_mtime(r["path"])
            if cur is None:
                missing += 1
            elif r["mtime"] is not None and abs(cur - r["mtime"]) > 1e-6:
                changed += 1
        return changed, missing, len(rows)

    # --- notes -------------------------------------------------------------
    def add_note(self, note, tags) -> None:
        self.conn.execute(
            "INSERT INTO notes(note, tags, created_at) VALUES (?, ?, ?)",
            (note, ",".join(tags) if tags else "", _now()),
        )
        self.conn.commit()

    def find_notes(self, query, limit=20):
        like = f"%{query}%"
        return self.conn.execute(
            """SELECT note, tags, created_at FROM notes
                WHERE note LIKE ? COLLATE NOCASE OR tags LIKE ? COLLATE NOCASE
                ORDER BY id DESC LIMIT ?""",
            (like, like, limit),
        ).fetchall()

    def recent_notes(self, limit=20):
        return self.conn.execute(
            "SELECT note, tags, created_at FROM notes ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
