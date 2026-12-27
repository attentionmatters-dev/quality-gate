import subprocess
from pathlib import Path

import pytest

from checks.check_settings import found_in, main


@pytest.fixture(autouse=True)
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    subprocess.run(["git", "init", "--quiet"], check=True)


def add(path: str, text: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text)
    subprocess.run(["git", "add", path], check=True)


@pytest.mark.parametrize(
    ("path", "text", "name"),
    [
        ("pyproject.toml", "[tool.ruff]\nexclude = ['a']", "tool.ruff.exclude"),
        ("ruff.toml", "[lint.per-file-ignores]\n'*' = ['ALL']", "tool.ruff.lint.per-file-ignores"),
        ("a/ruff.toml", "extend-exclude = ['b']", "a/tool.ruff.extend-exclude"),
        ("pyproject.toml", "[tool.mypy]\nstrict = false", "tool.mypy.strict"),
        (
            "pyproject.toml",
            "[[tool.mypy.overrides]]\nmodule = 'a'\nignore_errors = true",
            "tool.mypy.overrides.ignore_errors",
        ),
        (".trivyignore", "CVE-1", ".trivyignore"),
        ("web/.jscpd.json", "{}", "web/.jscpd.json"),
    ],
)
def test_a_weakening_setting_needs_a_reason(path: str, text: str, name: str) -> None:
    add(path, text)
    assert found_in(path) == {name}
    assert main() == 1
    add("tools/gate-exceptions.txt", f"# list\n{name}\n")
    assert main() == 1
    add("tools/gate-exceptions.txt", f"{name}  # from before the gate\n")
    assert main() == 0


def test_an_entry_that_is_no_longer_used_fails() -> None:
    add("tools/gate-exceptions.txt", "tool.ruff.exclude  # old\n")
    assert main() == 1


def test_usual_settings_pass() -> None:
    add("pyproject.toml", "[tool.ruff]\nline-length = 100\n[tool.mypy]\nstrict = true\n")
    assert main() == 0


def test_dependencies_need_a_lock_file() -> None:
    add("pyproject.toml", "[project]\ndependencies = ['jinja2==2.10']\n")
    assert main() == 1
    add("uv.lock", "")
    assert main() == 0
