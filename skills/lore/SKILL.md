---
name: lore
description: Use the lore MCP for persistent codebase memory. Call lore_map to orient before globbing a project, lore_find to locate a symbol, and lore_remember/lore_recall for durable project facts (decisions, conventions, gotchas). Treat lore's index as PARTIAL and possibly stale — for completeness ("all callers", "does X exist", refactors/renames) use grep, and never treat absence from lore as proof something doesn't exist.
disable-model-invocation: false
---

# Using lore (codebase memory)

`lore` is a persistent, **honest** codebase-memory MCP. Use it to avoid
re-exploring a project from scratch each session — but treat its index as a
*navigation hint*, never a source of truth.

## Which tool when
- **Orienting in a project** → `lore_map` instead of broad globbing/listing.
- **"Where is symbol X?"** → `lore_find X` (jumps to `path:line`).
- **"What's in this file?"** → `lore_outline <path>`.
- **A durable fact** (a decision, convention, gotcha, where something lives) →
  `lore_remember`; get it back later with `lore_recall`. This curated memory is
  the high-trust part — prefer it for project knowledge.
- **First time on a project, or after big changes** → `lore_index <root>`. The
  index is a snapshot; re-run it whenever output is flagged STALE.

## The discipline (important)
The index is deliberately PARTIAL and can be STALE:
- It only knows symbols from the last `lore_index`; extraction is shallow (it
  misses many JS/TS methods, nested defs, and gives no symbols for languages
  other than Python/JS/TS/Go).
- **Never treat "not found in lore" as "doesn't exist."** For anything that
  needs completeness — every call-site, every match, "is this unused", safe
  renames/refactors — use `grep`/ripgrep over the real files.
- If output says STALE, run `lore_index` before trusting line numbers.

In short: **lore for a fast first pass and durable knowledge; grep for proof.**
