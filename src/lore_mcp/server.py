"""Lore — MCP stdio server exposing the codebase-memory tools, plus a small CLI.

  lore            run the MCP server over stdio (default)
  lore install    register this server with Claude Code
  lore --version
"""

import shutil
import subprocess
import sys

from mcp.server.fastmcp import FastMCP

from . import __version__, core

mcp = FastMCP("lore")


@mcp.tool()
def lore_index(root: str = ".") -> str:
    """Scan a project directory and store its file structure and code symbols
    (functions, classes) in persistent memory. The index is a SNAPSHOT -- re-run
    after changes to keep it fresh. `root` should be the project directory; pass
    an absolute path for reliable results."""
    return core.do_index(root)


@mcp.tool()
def lore_map(root: str = ".") -> str:
    """Compact map of KNOWN files and symbols from the last index -- a cheap
    orientation aid, NOT a complete or current listing. Extraction is shallow
    and the index can be stale, so treat results as hints. For completeness or
    "does X exist" questions, verify with grep/ripgrep."""
    return core.do_map(root)


@mcp.tool()
def lore_find(query: str, root: str = ".") -> str:
    """Look up where a symbol is defined ACCORDING TO THE LAST INDEX. Returns
    known definitions only -- not a full search, and possibly stale. To find
    every match, call-sites, or to confirm something does NOT exist, use grep."""
    return core.do_find(query, root)


@mcp.tool()
def lore_outline(path: str, root: str = ".") -> str:
    """Symbol outline of one file from the last index (names + line ranges).
    Lets you jump to lines instead of reading the whole file, but may be
    incomplete (shallow extraction) or stale -- line numbers can drift."""
    return core.do_outline(path, root)


@mcp.tool()
def lore_remember(note: str, tags: list[str] | None = None, root: str = ".") -> str:
    """Store a durable, curated fact about this project -- an architecture
    decision, where something lives, a gotcha -- so future sessions can recall
    it instead of rediscovering it. This is the high-trust, miss-free memory."""
    return core.do_remember(note, tags, root)


@mcp.tool()
def lore_recall(query: str = "", root: str = ".") -> str:
    """Recall curated facts stored for this project. An empty query returns the
    most recent notes."""
    return core.do_recall(query, root)


def cmd_install(args) -> int:
    claude = shutil.which("claude")
    cmd = ["claude", "mcp", "add", "-s", "user", "lore", "--", "lore"]
    if claude is None:
        print("claude CLI not found on PATH. Install Claude Code, then run:")
        print("  " + " ".join(cmd))
        return 1
    print("Registering MCP server with Claude Code:")
    print("  " + " ".join(cmd))
    try:
        subprocess.run([claude, *cmd[1:]], check=True)
    except subprocess.CalledProcessError as exc:
        print(f"Registration failed (exit {exc.returncode}). Run it manually:")
        print("  " + " ".join(cmd))
        return 1
    print("Done. Restart Claude Code to load lore.")
    return 0


def main() -> None:
    argv = sys.argv[1:]
    if argv:
        if argv[0] in ("--version", "-V"):
            print(f"lore {__version__}")
            return
        if argv[0] in ("-h", "--help"):
            print(__doc__.strip())
            return
        if argv[0] == "install":
            sys.exit(cmd_install(argv[1:]))
    mcp.run()


if __name__ == "__main__":
    main()
