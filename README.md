# lore

Persistent, **honest** codebase memory for coding agents.

`lore` gives an agent two things across sessions so it doesn't re-explore from
scratch:

1. **Curated knowledge** (`lore_remember` / `lore_recall`) — durable facts about
   a project: decisions, conventions, gotchas, where things live. This is the
   crown jewel: human-curated, high-trust, miss-free.
2. **A navigation index** (`lore_map` / `lore_find` / `lore_outline`) — a cheap
   map of files and code symbols so the agent can jump straight to the right
   lines instead of globbing and reading whole files.

The index is deliberately **partial and possibly stale**, and it says so. Every
output is labelled "known symbols from last index" and points you to `grep` for
completeness. `lore` is a navigation *hint*, never a source of truth — so a miss
degrades to "read it yourself" (slower), never to a wrong, confident answer.

Storage is a per-project SQLite database under `~/.lore/` (override with
`LORE_HOME`). Nothing is written into the project itself.

## Tools

| Tool | What it does |
|------|--------------|
| `lore_index(root)`   | Scan a project, store its files + code symbols. Snapshot — re-run after changes. |
| `lore_map(root)`     | Compact map of *known* files/symbols — orientation hint, not a complete/current listing. |
| `lore_find(query)`   | Known definitions of a symbol → `path:line`. Not a full search; use grep for completeness. |
| `lore_outline(path)` | Symbol outline of one file (may be incomplete or stale). |
| `lore_remember(note, tags)` | Store a durable, curated fact about the project. |
| `lore_recall(query)` | Recall stored facts (empty query = most recent). |

Symbol extraction: Python via `ast`; JS/TS/Go via lightweight regexes; other
text files are listed but not parsed.

## Install

Requires [`uv`](https://docs.astral.sh/uv/) (it manages Python for you).
Replace `beeaen/lore` with your GitHub repo (or set `LORE_REPO`).

### A. One-line script
Windows (PowerShell):
```powershell
irm https://raw.githubusercontent.com/beeaen/lore/main/install.ps1 | iex
```
macOS / Linux:
```bash
curl -fsSL https://raw.githubusercontent.com/beeaen/lore/main/install.sh | bash
```
Installs the `lore` CLI and registers the MCP server with Claude Code.

### B. Claude Code plugin
```
/plugin marketplace add beeaen/lore
/plugin install lore@lore
```
The plugin runs the server via `uvx` from git (needs only `uv`) and ships a
skill that teaches the agent how to use lore correctly.

### C. Manual
```bash
uv tool install "git+https://github.com/beeaen/lore"   # from a checkout: uv tool install .
claude mcp add -s user lore -- lore
```

Restart Claude Code after any method, then run `lore_index` on a project.

> Pick **one** path — both the script and the plugin register an MCP named `lore`.

## Develop

```bash
python tests/smoke.py           # stdlib-only, no deps
python tests/stale_test.py      # verifies staleness signalling
uv run lore --version
```

## Design notes

- One dependency (`mcp`); storage is stdlib `sqlite3`.
- Search uses `LIKE`, not FTS5, for portability across SQLite builds.
- Indexing is a full rescan (no incremental/watch yet).
- The index is a snapshot and intentionally **partial**: extraction is shallow,
  non-Python/JS/TS/Go files get no symbols, and files added after the last index
  won't appear until you re-run `lore_index`. Outputs label themselves and point
  to grep for completeness — treat it as a hint, not a source of truth.

MIT
