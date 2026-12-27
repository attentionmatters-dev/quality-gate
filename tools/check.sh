#!/usr/bin/env bash
# Runs the same checks locally and in CI: the tests of the gate, then the gate on itself.
#
# Usage: tools/check.sh [revision-range]
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== Tests (pytest)"
uv run --locked pytest -q --cov --cov-report=xml

./gate.sh "$@"
