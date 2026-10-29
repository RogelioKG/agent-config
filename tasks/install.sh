#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

stow -v .

# MCP servers used by agents (re-runnable: --force reinstalls)
uv tool install --force --editable "$PWD/mcp/notion-kit"
