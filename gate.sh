#!/usr/bin/env bash
# The shared quality gate. Runs in the root of the project to check; the project
# runs its own tests with coverage first (coverage.xml).
#
# Usage: gate.sh [revision-range]
# Commit hygiene covers the given range, by default origin/main..HEAD. The
# secret scan and CodeQL run in the workflows of the project. Locally a missing
# tool (install_tools.sh) is skipped with a notice; in CI it fails the gate.
set -euo pipefail
gate="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

rules="E,F,W,I,B,UP,BLE"

need() { # tool
  if command -v "$1" >/dev/null; then
    return 0
  fi
  if [ "${CI:-}" = "true" ]; then
    echo "::error::$1 is not installed; the quality-gate action installs it" >&2
    exit 1
  fi
  echo "Skipped: $1 is not installed ($gate/install_tools.sh). CI runs the check."
  return 1
}

locked() { # command with the tools of the gate, in the versions of its uv.lock
  uv run --quiet --project "$gate" --frozen --no-dev "$@"
}

check() { # name [argument ...]: a check of the gate; -P keeps modules of the project out
  local name="$1"
  shift
  PYTHONPATH="$gate" locked python -P -m "checks.$name" "$@"
}

tracked() { # pathspec: whether the repository has such a file
  [ -n "$(git ls-files -- "$1" | head -n 1)" ]
}

base=""
if git rev-parse --verify --quiet origin/main >/dev/null; then
  base="origin/main"
elif [ "${CI:-}" = "true" ]; then
  echo "::error::origin/main is missing; check out with fetch-depth: 0" >&2
  exit 1
else
  echo "Skipped: coverage of changed lines and commit hygiene, origin/main is missing (git fetch)."
fi

echo "== Settings (nothing weakens the gate without a listed reason)"
check check_settings

if tracked '*.py'; then
  echo "== Lint (ruff)"
  locked ruff check --extend-select "$rules" .

  echo "== Format (ruff)"
  locked ruff format --check .

  echo "== Types (mypy, strict)"
  if [ -f uv.lock ]; then
    if ! grep -q '^name = "mypy"$' uv.lock; then
      echo "mypy needs the dependencies of the project: uv add --dev mypy" >&2
      exit 1
    fi
    uv run mypy --strict .
  else
    requirements=()
    for file in requirements.txt requirements-dev.txt; do
      if [ -f "$file" ]; then
        requirements+=(--with-requirements "$file")
      fi
    done
    locked ${requirements[@]+"${requirements[@]}"} mypy --strict --explicit-package-bases .
  fi

  echo "== Complexity (at most 10 per function)"
  check check_complexity

  if [ -n "$base" ]; then
    echo "== Coverage of changed lines (at least 80 %)"
    check check_coverage "$base"
  fi
fi

echo "== Duplicates (at most 3 %)"
if need jscpd; then
  jscpd --threshold 3 --format python,javascript,typescript,css,bash --reporters console,threshold .
fi

if tracked '*.sh'; then
  echo "== Shell scripts (ShellCheck)"
  git ls-files -z '*.sh' | xargs -0 uv run --quiet --project "$gate" --frozen --no-dev \
    shellcheck --external-sources --severity=warning
fi

if tracked '.github/workflows/*'; then
  echo "== Workflows (actionlint with ShellCheck)"
  if need actionlint; then
    locked actionlint
  fi
fi

echo "== Action pins (commit SHA)"
check check_action_pins

echo "== File size (at most 300 lines)"
check check_file_size

echo "== Known vulnerabilities in dependencies (Trivy)"
if need trivy; then
  trivy fs --config "$gate/trivy.yaml" --scanners vuln --severity HIGH,CRITICAL --include-dev-deps --skip-dirs .venv \
    --file-patterns 'pip:requirements[^/]*\.txt$' --exit-code 1 --no-progress --quiet .
fi

range="${1:-${base:+$base..HEAD}}"
if [ -n "$range" ]; then
  echo "== Commit hygiene ($range)"
  check check_commit_hygiene "$range"
fi
