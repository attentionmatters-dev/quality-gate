"""Fail if a project weakens the gate by its settings without a listed reason.

Settings that exclude files or switch rules off, and configuration files that
do so for other tools, have to be listed in ``tools/gate-exceptions.txt``:
``name  # reason``, for example ``tool.ruff.lint.per-file-ignores  # …``.
Dependencies need a lock file, otherwise the vulnerability scan misses them.
"""

from __future__ import annotations

import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from checks.repository import tracked_files

EXCEPTIONS_FILE = Path("tools/gate-exceptions.txt")
RUFF = frozenset(
    "exclude extend-exclude force-exclude include extend"
    " per-file-ignores extend-per-file-ignores".split()
)
MYPY = frozenset("exclude ignore_errors disable_error_code follow_imports strict".split())
FILES = frozenset(
    ".jscpd.json .trivyignore .trivyignore.yaml .shellcheckrc shellcheckrc"
    " mypy.ini .mypy.ini setup.cfg actionlint.yml actionlint.yaml".split()
)


def weakening(settings: dict[str, Any], prefix: str, names: frozenset[str]) -> Iterator[str]:
    """Names of the settings that can weaken a tool, in nested tables too."""
    for key, value in settings.items():
        name = f"{prefix}.{key}"
        if key in names and not (key == "strict" and value is True):
            yield name
        elif isinstance(value, dict):
            yield from weakening(value, name, names)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    yield from weakening(item, name, names)


def found_in(path: str) -> set[str]:
    """Weakening settings of one file; the name tells the file if it is not at the root."""
    name = Path(path).name
    folder = "" if name == path else f"{Path(path).parent.as_posix()}/"
    if name in FILES:
        return {path}
    if name in ("ruff.toml", ".ruff.toml"):
        settings = tomllib.loads(Path(path).read_text(encoding="utf-8"))
        return {f"{folder}{item}" for item in weakening(settings, "tool.ruff", RUFF)}
    if name == "pyproject.toml":
        tools = tomllib.loads(Path(path).read_text(encoding="utf-8")).get("tool", {})
        ruff = weakening(tools.get("ruff", {}), "tool.ruff", RUFF)
        mypy = weakening(tools.get("mypy", {}), "tool.mypy", MYPY)
        return {f"{folder}{item}" for item in (*ruff, *mypy)}
    return set()


def without_lock(path: str) -> bool:
    """Whether a pyproject.toml declares dependencies that no lock file pins."""
    if Path(path).name != "pyproject.toml" or Path(path).with_name("uv.lock").is_file():
        return False
    content = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    return bool(content.get("project", {}).get("dependencies") or content.get("dependency-groups"))


def read_list(text: str) -> set[str]:
    """Names of the list; an entry without a reason is an error."""
    names = set()
    for raw in text.splitlines():
        name, _, reason = raw.partition("#")
        if name.strip() and not reason.strip():
            raise ValueError(f"{EXCEPTIONS_FILE}: entry without a reason: {name.strip()}")
        if name.strip():
            names.add(name.strip())
    return names


def main() -> int:
    text = EXCEPTIONS_FILE.read_text(encoding="utf-8") if EXCEPTIONS_FILE.exists() else ""
    try:
        listed = read_list(text)
    except ValueError as error:
        print(error)
        return 1
    files = tracked_files()
    found = {name for path in files for name in found_in(path)}
    problems = [f"{n}: weakens the gate; list it in {EXCEPTIONS_FILE}" for n in found - listed]
    problems += [f"{n}: no longer used; remove it from {EXCEPTIONS_FILE}" for n in listed - found]
    problems += [f"{p}: dependencies without uv.lock" for p in files if without_lock(p)]
    for problem in sorted(problems):
        print(problem)
    if problems:
        return 1
    print(f"No setting weakens the gate, except for {len(listed)} listed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
