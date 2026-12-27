"""The commands check_file_size and check_action_pins on the files of a repository."""

import subprocess
from pathlib import Path

import pytest

from checks import check_action_pins, check_file_size


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    subprocess.run(["git", "init", "--quiet"], check=True)
    return tmp_path


def add(path: str, text: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text)
    subprocess.run(["git", "add", path], check=True)


def test_file_size_needs_an_exception_with_a_reason(repository: Path) -> None:
    add("a.py", "x = 1\n" * 300)
    add("data.toml", "x = 1\n" * 301)
    assert check_file_size.main() == 0
    add("b.py", "x = 1\n" * 301)
    assert check_file_size.main() == 1
    add("tools/file-size-exceptions.txt", "b.py 301\n")
    assert check_file_size.main() == 1
    add("tools/file-size-exceptions.txt", "b.py 301  # generated\n")
    assert check_file_size.main() == 0


@pytest.mark.parametrize("path", [".github/workflows/a.yml", "action.yml", "sub/action.yaml"])
def test_action_pins_covers_workflows_and_actions(repository: Path, path: str) -> None:
    add(path, "steps:\n  - uses: actions/checkout@v7\n")
    assert check_action_pins.main([]) == 1
    add(path, f"steps:\n  - uses: actions/checkout@{'a' * 40} # v7\n")
    assert check_action_pins.main([]) == 0


def test_names_with_special_characters_are_checked(repository: Path) -> None:
    add("gr\u00f6\u00dfe.py", "x = 1\n" * 301)
    assert check_file_size.main() == 1
    add(".github/workflows/pr\u00fcfung.yml", "steps:\n  - uses: actions/checkout@v7\n")
    assert check_action_pins.main([]) == 1
