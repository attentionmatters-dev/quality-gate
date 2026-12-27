"""Files of the repository in the current folder."""

from __future__ import annotations

import subprocess
from pathlib import Path


def git(*arguments: str) -> str:
    return subprocess.run(["git", *arguments], capture_output=True, text=True, check=True).stdout


def tracked_files(*patterns: str) -> list[str]:
    """Tracked files that exist; ``-z`` keeps names with special characters as they are."""
    output = git("ls-files", "-z", "--", *(f":(glob){pattern}" for pattern in patterns))
    return [path for path in output.split("\0") if path and Path(path).is_file()]
