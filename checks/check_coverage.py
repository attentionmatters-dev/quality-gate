"""Fail if less than 80 % of the changed Python lines are covered by tests.

Reads the Cobertura report ``coverage.xml`` that the tests of the project
wrote before. A changed file that the report does not contain fails too, so a
new folder cannot stay unmeasured. Tests themselves are not measured.

Usage: check_coverage.py <base revision>
"""

from __future__ import annotations

import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from checks.repository import git

LIMIT = 80
REPORT = Path("coverage.xml")
# Copied from the software factory and tested in this repository.
SHARED = ("tools/public_write_guard.py", "tools/strip_attribution.py")


def is_measured(path: str) -> bool:
    """Whether the coverage of a changed file counts."""
    parts = Path(path).parts
    test = "tests" in parts or parts[-1].startswith("test_") or parts[-1] == "conftest.py"
    return path.endswith(".py") and not test and path not in SHARED


def changed_files(base: str) -> list[str]:
    """Python files changed since the branch left ``base``, with uncommitted changes."""
    start = git("merge-base", base, "HEAD").strip()
    output = git("diff", "--name-only", "-z", "--diff-filter=d", start, "--", "*.py")
    return [path for path in output.split("\0") if path and is_measured(path)]


def files_in_report(report: str, root: Path) -> set[str]:
    """Paths of the report relative to the repository."""
    tree = ET.fromstring(report)
    sources = [Path(node.text or "") for node in tree.iter("source")] or [root]
    found = set()
    for node in tree.iter("class"):
        for source in sources:
            path = root / source / node.attrib["filename"]
            if path.is_file() and path.is_relative_to(root):
                found.add(path.relative_to(root).as_posix())
    return found


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: check_coverage.py <base revision>")
        return 2
    changed = changed_files(argv[0])
    if not changed:
        print("No measured Python file changed.")
        return 0
    if not REPORT.is_file():
        print(f"{REPORT} is missing; run the tests with coverage before the gate.")
        return 1
    known = files_in_report(REPORT.read_text(encoding="utf-8"), Path.cwd())
    missing = [path for path in changed if path not in known]
    for path in missing:
        print(f"{path}: changed, but not in {REPORT}; measure it (coverage setting 'source')")
    if missing:
        return 1
    command = ["diff-cover", str(REPORT), f"--compare-branch={argv[0]}", f"--fail-under={LIMIT}"]
    command += ["--exclude", *SHARED]
    return subprocess.run(command).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
