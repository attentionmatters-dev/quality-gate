"""The gate as a whole: a clean project passes, every kind of violation blocks."""

import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

GATE = Path(__file__).resolve().parent.parent
NOREPLY = "1+test@users.noreply.github.com"
CLEAN = 'def add(a: int, b: int) -> int:\n    """Add two numbers."""\n    return a + b\n'
WORKFLOW = "on: push\npermissions: {}\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n"


def git(project: Path, *arguments: str, email: str = NOREPLY) -> None:
    identity = {"GIT_CONFIG_GLOBAL": "/dev/null"}
    for role in ("AUTHOR", "COMMITTER"):
        identity |= {f"GIT_{role}_NAME": "test", f"GIT_{role}_EMAIL": email}
    subprocess.run(["git", *arguments], cwd=project, env=os.environ | identity, check=True)


def write(project: Path, path: str, text: str) -> None:
    (project / path).parent.mkdir(parents=True, exist_ok=True)
    (project / path).write_text(text)


def report(project: Path, hits: dict[str, list[int]]) -> None:
    """A coverage report with one hit count per line of each file."""
    classes = ""
    for path, counts in hits.items():
        lines = "".join(f'<line number="{n}" hits="{c}"/>' for n, c in enumerate(counts, 1))
        classes += f'<class name="x" filename="{path}"><lines>{lines}</lines></class>'
    write(
        project,
        "coverage.xml",
        f"<coverage><sources><source>{project}</source></sources><packages><package>"
        f"<classes>{classes}</classes></package></packages></coverage>",
    )


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A repository with a base commit, and a branch that adds one covered function."""
    git(tmp_path, "init", "--quiet", "--initial-branch=main")
    write(tmp_path, ".gitignore", "coverage.xml\n.mypy_cache/\n.ruff_cache/\n")
    git(tmp_path, "add", "--all")
    git(tmp_path, "commit", "--quiet", "--message", "chore: base")
    git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    write(tmp_path, "app.py", CLEAN)
    report(tmp_path, {"app.py": [1, 0, 1]})
    return tmp_path


def run_gate(project: Path, email: str = NOREPLY) -> subprocess.CompletedProcess[str]:
    git(project, "add", "--all")
    git(project, "commit", "--quiet", "--message", "feat: change", email=email)
    environment = {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}
    return subprocess.run(
        [str(GATE / "gate.sh")],
        cwd=project,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def test_a_clean_project_passes(project: Path) -> None:
    report(project, {"app.py": [1, 1, 1]})
    result = run_gate(project)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Commit hygiene" in result.stdout


def lint(project: Path) -> None:
    write(project, "app.py", "import os\n\n\n" + CLEAN)


def blanket_except(project: Path) -> None:
    code = "def f() -> None:\n    try:\n        print()\n    except Exception:\n        pass\n"
    write(project, "app.py", code)


def formatting(project: Path) -> None:
    write(project, "app.py", CLEAN.replace("a + b", "a+b"))


def types(project: Path) -> None:
    write(project, "app.py", "def add(a, b):\n    return a + b\n")


def complexity(project: Path) -> None:
    lines = "".join(f"    if x == {n}:\n        return {n}\n" for n in range(10))
    write(project, "app.py", f"def f(x: int) -> int:\n{lines}    return -1\n")


def uncovered(project: Path) -> None:
    report(project, {"app.py": [1, 0, 0]})


def unmeasured(project: Path) -> None:
    write(project, "new/other.py", CLEAN)


def no_report(project: Path) -> None:
    (project / "coverage.xml").unlink()


def action_pin(project: Path) -> None:
    write(project, ".github/workflows/a.yml", WORKFLOW + "      - uses: actions/checkout@v7\n")


def action_pin_in_an_action(project: Path) -> None:
    write(project, "sub/action.yml", "runs:\n  steps:\n    - uses: actions/checkout@v7\n")


def file_size(project: Path) -> None:
    write(project, "long.yml", "a: 1\n" * 301)


def shell_script(project: Path) -> None:
    write(project, "a.sh", '#!/bin/sh\ncd "$1"\nrm -rf $2\nunused=1\n')


def weaker_settings(project: Path) -> None:
    write(project, "ruff.toml", 'exclude = ["app.py"]\n')


VIOLATIONS: list[tuple[Callable[[Path], None], str]] = [
    (lint, "F401"),
    (blanket_except, "BLE001"),
    (formatting, "would be reformatted"),
    (types, "no-untyped-def"),
    (complexity, "app.py::f: 11 (allowed 10)"),
    (uncovered, "Failure. Coverage is below 80"),
    (unmeasured, "new/other.py: changed, but not in"),
    (no_report, "coverage.xml is missing"),
    (action_pin, "not pinned"),
    (action_pin_in_an_action, "not pinned"),
    (file_size, "long.yml: 301 (allowed 300)"),
    (shell_script, "SC2164"),
    (weaker_settings, "weakens the gate"),
]


@pytest.mark.parametrize(("violate", "message"), VIOLATIONS)
def test_a_violation_blocks(project: Path, violate: Callable[[Path], None], message: str) -> None:
    report(project, {"app.py": [1, 1, 1]})
    violate(project)
    result = run_gate(project)
    assert result.returncode != 0
    assert message in result.stdout + result.stderr


def test_a_personal_address_blocks(project: Path) -> None:
    report(project, {"app.py": [1, 1, 1]})
    result = run_gate(project, email="person@example.org")
    assert result.returncode != 0
    assert "non-anonymous" in result.stdout


@pytest.mark.skipif(shutil.which("jscpd") is None, reason="jscpd is not installed")
def test_copied_code_blocks(project: Path) -> None:
    lines = "".join(f"    value_{n} = first * {n} + second - {n}\n" for n in range(30))
    code = f"def f(first: int, second: int) -> None:\n{lines}"
    write(project, "web/a.js", code)
    write(project, "web/b.js", code)
    report(project, {"app.py": [1, 1, 1]})
    result = run_gate(project)
    assert result.returncode != 0
    assert "threshold" in (result.stdout + result.stderr).lower()


@pytest.mark.skipif(shutil.which("trivy") is None, reason="trivy is not installed")
@pytest.mark.parametrize("name", ["requirements.txt", "requirements-tools.txt"])
def test_a_known_vulnerability_blocks(project: Path, name: str) -> None:
    write(project, name, "jinja2==2.10\n")  # CVE-2019-10906
    report(project, {"app.py": [1, 1, 1]})
    result = run_gate(project)
    assert result.returncode != 0
    assert "CVE-2019-10906" in result.stdout


def test_a_missing_tool_fails_in_ci(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    tools = [shutil.which(name) for name in ("uv", "git", "bash")]
    monkeypatch.setenv("PATH", ":".join({str(Path(str(tool)).parent) for tool in tools}))
    monkeypatch.setenv("CI", "true")
    if shutil.which("jscpd"):
        pytest.skip("jscpd is installed next to another tool")
    report(project, {"app.py": [1, 1, 1]})
    result = run_gate(project)
    assert result.returncode == 1
    assert "jscpd is not installed" in result.stderr
