#!/usr/bin/env bash
set -euo pipefail

# install.sh — one-line installer for lore (macOS/Linux).
#   curl -fsSL https://raw.githubusercontent.com/beeaen/lore/main/install.sh | bash
# Override the source repo with the LORE_REPO env var.

# Wrap in main() so a partially-downloaded pipe never executes.
main() {
    REPO="${LORE_REPO:-beeaen/lore}"
    echo "lore installer (from git+https://github.com/${REPO})"

    if ! command -v uv >/dev/null 2>&1; then
        echo "error: uv is required but not found." >&2
        echo "  Install it:  curl -LsSf https://astral.sh/uv/install.sh | sh" >&2
        exit 1
    fi

    echo "Installing the lore CLI..."
    uv tool install --force "git+https://github.com/${REPO}"

    if command -v claude >/dev/null 2>&1; then
        echo "Registering MCP server with Claude Code..."
        claude mcp add -s user lore -- "$(command -v lore)" \
            || echo "note: registration failed; run: claude mcp add -s user lore -- lore"
    else
        echo "claude CLI not found; later run: claude mcp add -s user lore -- lore"
    fi

    echo ""
    echo "Done. Restart Claude Code, then run lore_index on a project."
}

main "$@"
