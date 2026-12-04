#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
export PATH="/usr/local/python/current/bin:${HOME}/.local/bin:/usr/local/bin:/usr/bin:/bin"
PYTHONPATH="$REPO_ROOT:$REPO_ROOT/services/api" uv run --project services/api python scripts/nightly_export.py
