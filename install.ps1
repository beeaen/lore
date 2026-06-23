# install.ps1 — one-line installer for lore (Windows).
#   irm https://raw.githubusercontent.com/beeaen/lore/main/install.ps1 | iex
# Override the source repo with $env:LORE_REPO before running.

$ErrorActionPreference = "Stop"
$Repo = if ($env:LORE_REPO) { $env:LORE_REPO } else { "beeaen/lore" }

Write-Host "lore installer (from git+https://github.com/$Repo)"

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Warning "uv is required but not found."
    Write-Host  "  Install it:  irm https://astral.sh/uv/install.ps1 | iex"
    exit 1
}

Write-Host "Installing the lore CLI..."
uv tool install --force "git+https://github.com/$Repo"

if (Get-Command claude -ErrorAction SilentlyContinue) {
    $exe = (Get-Command lore).Source
    Write-Host "Registering MCP server with Claude Code..."
    claude mcp add -s user lore -- "$exe"
} else {
    Write-Warning "claude CLI not found; skipping MCP registration."
    Write-Host  "  Later:  claude mcp add -s user lore -- lore"
}

Write-Host ""
Write-Host "Done. Restart Claude Code, then run lore_index on a project."
