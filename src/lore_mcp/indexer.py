"""File walking and lightweight symbol extraction.

Python is parsed with `ast`; JS/TS/Go use a handful of line-anchored regexes for
common declaration forms. Everything else is recorded as a file (for the map)
but yields no symbols. Deliberately shallow — the goal is "roughly where does X
live", not a compiler front end. Callers must treat results as partial.
"""

import ast
import os
import re
import tokenize
from datetime import datetime
from pathlib import Path

IGNORE_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv", "env",
    "dist", "build", ".next", ".nuxt", "target", "out", "coverage", "vendor",
    ".idea", ".vscode", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox",
    ".gradle", "site-packages", ".lore",
}

LANG_BY_EXT = {
    ".py": "py", ".pyi": "py",
    ".js": "js", ".jsx": "js", ".mjs": "js", ".cjs": "js",
    ".ts": "ts", ".tsx": "ts",
    ".go": "go",
    ".rs": "rust", ".java": "java", ".rb": "ruby", ".php": "php", ".cs": "csharp",
    ".c": "c", ".h": "c", ".cpp": "cpp", ".hpp": "cpp", ".cc": "cpp",
    ".md": "md", ".json": "json", ".toml": "toml", ".yaml": "yaml", ".yml": "yaml",
    ".sh": "sh", ".ps1": "ps1", ".html": "html", ".css": "css", ".sql": "sql",
    ".txt": "txt",
}

SYMBOL_LANGS = {"py", "js", "ts", "go"}

MAX_FILE_SIZE = 1_000_000  # 1 MB; bigger files are almost never hand-read source

_JS_PATTERNS = [
    (re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)"), "function"),
    (re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+([A-Za-z_$][\w$]*)"), "class"),
    (re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>"), "function"),
    (re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?function"), "function"),
]

_GO_PATTERNS = [
    (re.compile(r"^\s*func\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)\s*\("), "func"),
    (re.compile(r"^\s*type\s+([A-Za-z_]\w*)\s+struct\b"), "struct"),
    (re.compile(r"^\s*type\s+([A-Za-z_]\w*)\s+interface\b"), "interface"),
]


def _py_symbols(text):
    out = []
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):  # ValueError: source contains NUL bytes
        return out
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append((node.name, "function", node.lineno, getattr(node, "end_lineno", node.lineno)))
        elif isinstance(node, ast.ClassDef):
            out.append((node.name, "class", node.lineno, getattr(node, "end_lineno", node.lineno)))
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out.append((f"{node.name}.{sub.name}", "method", sub.lineno,
                                getattr(sub, "end_lineno", sub.lineno)))
    return out


def _regex_symbols(text, patterns):
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for pat, kind in patterns:
            m = pat.match(line)
            if m:
                out.append((m.group(1), kind, lineno, lineno))
                break
    return out


def extract_symbols(text, lang):
    if lang == "py":
        return _py_symbols(text)
    if lang in ("js", "ts"):
        return _regex_symbols(text, _JS_PATTERNS)
    if lang == "go":
        return _regex_symbols(text, _GO_PATTERNS)
    return []


def _is_binary(path) -> bool:
    try:
        with open(path, "rb") as fh:
            return b"\x00" in fh.read(1024)
    except OSError:
        return True


def walk_files(root):
    """Yield (abspath, relposix, size, mtime, lang) for indexable files."""
    root = Path(root).resolve()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith(".")]
        for name in filenames:
            ext = os.path.splitext(name)[1].lower()
            lang = LANG_BY_EXT.get(ext)
            if lang is None:
                continue
            ap = os.path.join(dirpath, name)
            if os.path.islink(ap):  # don't follow symlinks out of the project tree
                continue
            try:
                st = os.stat(ap)
            except OSError:
                continue
            if st.st_size > MAX_FILE_SIZE or _is_binary(ap):
                continue
            rel = Path(ap).relative_to(root).as_posix()
            yield ap, rel, st.st_size, st.st_mtime, lang


def _read_source(path, lang):
    # Python may declare a non-UTF-8 encoding via a PEP 263 cookie; tokenize.open
    # honors it (and the BOM). Fall back to a permissive UTF-8 read otherwise.
    if lang == "py":
        try:
            with tokenize.open(path) as fh:
                return fh.read()
        except (OSError, SyntaxError, ValueError):
            pass
    try:
        return Path(path).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def index_codebase(store, root="."):
    """Full reindex: clear then rescan. Returns (n_files, n_symbols)."""
    root = Path(root).resolve()
    n_files = n_symbols = 0
    with store.conn:
        store.clear_files()
        for ap, rel, size, mtime, lang in walk_files(root):
            symbols = []
            if lang in SYMBOL_LANGS:
                symbols = extract_symbols(_read_source(ap, lang), lang)
            store.add_file(rel, lang, size, mtime, symbols)
            n_files += 1
            n_symbols += len(symbols)
        store.set_meta("root", str(root))
        store.set_meta("indexed_at", datetime.now().isoformat(timespec="seconds"))
    return n_files, n_symbols
