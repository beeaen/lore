"""Pure operations behind each tool.

These return ready-to-send text and depend only on the standard library, so the
whole feature set can be exercised without the MCP SDK. Every output is honest
about being PARTIAL and possibly STALE — the index is a navigation hint, never a
source of truth. server.py is a thin layer that exposes these as MCP tools.
"""

from pathlib import Path

from .indexer import index_codebase
from .store import Store

MAX_SYMBOLS_PER_FILE = 15  # keep the map compact; overflow shown as "+N more"


def do_index(root="."):
    target = Path(root).resolve()
    if not target.is_dir():
        return f"Cannot index: not a directory: {target}"
    with Store(root) as st:
        n_files, n_symbols = index_codebase(st, root)
    return (
        f"Indexed {n_files} files, {n_symbols} symbols from {target}.\n"
        "Use lore_map for structure, lore_find to locate a symbol. The index is a "
        "snapshot -- re-run lore_index after changes."
    )


def do_map(root="."):
    with Store(root) as st:
        files = st.get_map()
        indexed_at = st.get_meta("indexed_at")
        changed, missing, _total = st.staleness() if files else (0, 0, 0)
    if not files:
        return "No index yet for this project. Run lore_index first."
    total_syms = sum(n for _, _, n, _ in files)
    lines = [
        f"# codebase map for {Path(root).resolve()}",
        f"# {len(files)} files, {total_syms} symbols" + (f", indexed {indexed_at}" if indexed_at else ""),
    ]
    if changed or missing:
        lines.append(f"# STALE: {changed} changed, {missing} removed since indexing -- run lore_index to refresh.")
    lines.append("# Known symbols only (shallow extraction, can miss things). For completeness use grep.")
    for path, lang, n_symbols, syms in files:
        head = f"{path} ({lang})" if lang else path
        if n_symbols:
            head += f"  [{n_symbols}]"
        lines.append(head)
        for name, kind, line in syms[:MAX_SYMBOLS_PER_FILE]:
            lines.append(f"  {kind} {name}  :{line}")
        if n_symbols > MAX_SYMBOLS_PER_FILE:
            lines.append(f"  ... +{n_symbols - MAX_SYMBOLS_PER_FILE} more")
    return "\n".join(lines)


def do_find(query, root="."):
    with Store(root) as st:
        rows = st.find_symbols(query)
        marked = [(r, st.is_stale(r["path"])) for r in rows]
    if not rows:
        return (
            f"No known symbol matching '{query}' in the last index. "
            "This is NOT a full search -- use grep/ripgrep before concluding it doesn't exist."
        )
    out = []
    for r, stale in marked:
        flag = "  [stale: file changed or removed since index]" if stale else ""
        out.append(f"{r['path']}:{r['line']}  {r['kind']} {r['name']}{flag}")
    out.append("-- known definitions from last index; for ALL matches or call-sites, use grep --")
    return "\n".join(out)


def do_outline(path, root="."):
    with Store(root) as st:
        result = st.get_outline(path)
        stale = st.is_stale(result[0]) if result else False
    if result is None:
        return f"No indexed file matching '{path}'. Not proof it doesn't exist -- verify with grep."
    fpath, syms = result
    header = f"# outline of {fpath} (known symbols from last index)"
    if stale:
        header += "\n# STALE: file changed or removed since indexing -- may be outdated; run lore_index."
    if not syms:
        return f"{header}\n{fpath}: no symbols extracted (non-code, empty, or unsupported language)."
    lines = [header]
    for s in syms:
        span = f":{s['line']}"
        if s["end_line"] and s["end_line"] != s["line"]:
            span += f"-{s['end_line']}"
        lines.append(f"  {s['kind']} {s['name']}{span}")
    return "\n".join(lines)


def do_remember(note, tags=None, root="."):
    tags = tags or []
    with Store(root) as st:
        st.add_note(note, tags)
    suffix = f", tags: {', '.join(tags)}" if tags else ""
    return f"Remembered ({len(note)} chars{suffix})."


def do_recall(query="", root="."):
    with Store(root) as st:
        rows = st.find_notes(query) if query else st.recent_notes()
    if not rows:
        return f"No notes matching '{query}'." if query else "No notes stored for this project yet."
    out = []
    for r in rows:
        tag = f"  [{r['tags']}]" if r["tags"] else ""
        out.append(f"- {r['note']}{tag}")
    return "\n".join(out)
