#!/usr/bin/env bash
# Fail unless every *runtime* dependency has a permissive license (allow list, not block list:
# an unknown or unusual license also fails, so a person has to review it).
# Dev-only tools (pytest, ruff, ...) are not shipped with the code, so they are not checked.
# Policy and the reasoning behind it: docs/THIRD_PARTY_LICENSES.md
set -euo pipefail

# Build a throwaway environment with only the runtime dependencies, then list their licenses.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
uv export --no-dev --no-hashes --no-emit-project --quiet > "$tmp/requirements.txt"
uv venv --quiet "$tmp/venv"
uv pip install --quiet --python "$tmp/venv/bin/python" -r "$tmp/requirements.txt" pip-licenses

"$tmp/venv/bin/pip-licenses" --python "$tmp/venv/bin/python" \
  --ignore-packages pip-licenses prettytable wcwidth \
  --format=markdown --order=license \
  --partial-match \
  --allow-only="MIT;BSD;Apache;ISC;PSF;Python Software Foundation;PostgreSQL;MPL;Mozilla Public License;Unlicense"
