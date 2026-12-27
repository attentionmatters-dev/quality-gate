import subprocess
from pathlib import Path

import pytest

from checks.check_coverage import changed_files, files_in_report, is_measured, main

CODE = "def f() -> int:\n    return 1\n"


def git(*arguments: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
    subprocess.run(["git", *identity, *arguments], check=True, capture_output=True)


def write_report(path: str, *hits: int) -> None:
    lines = "".join(f'<line number="{n}" hits="{h}"/>' for n, h in enumerate(hits, 1))
    Path("coverage.xml").write_text(
        f"<coverage><sources><source>{Path.cwd()}</source></sources><packages><package><classes>"
        f'<class name="x" filename="{path}"><lines>{lines}</lines></class>'
        "</classes></package></packages></coverage>"
    )


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository whose branch adds app.py to the revision ``base``."""
    monkeypatch.chdir(tmp_path)
    git("init", "--quiet")
    git("commit", "--quiet", "--allow-empty", "--message", "base")
    git("tag", "base")
    Path("app.py").write_text(CODE)
    git("add", "app.py")
    git("commit", "--quiet", "--message", "change")
    return tmp_path


@pytest.mark.parametrize(
    ("path", "measured"),
    [
        ("src/app.py", True),
        ("testing.py", True),
        ("tests/factory.py", False),
        ("src/test_app.py", False),
        ("conftest.py", False),
        ("tools/strip_attribution.py", False),
        ("README.md", False),
    ],
)
def test_measures_code_but_not_tests(path: str, measured: bool) -> None:
    assert is_measured(path) is measured


def test_finds_committed_and_uncommitted_changes(repository: Path) -> None:
    (repository / "b.py").write_text(CODE)
    git("add", "b.py")
    assert changed_files("base") == ["app.py", "b.py"]


def test_a_covered_change_passes(repository: Path) -> None:
    write_report("app.py", 1, 1)
    assert main(["base"]) == 0


def test_an_uncovered_change_fails(repository: Path) -> None:
    write_report("app.py", 0, 0)
    assert main(["base"]) == 1


def test_a_change_without_a_report_fails(
    repository: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["base"]) == 1
    assert "is missing" in capsys.readouterr().out


def test_a_change_outside_the_report_fails(
    repository: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_report("other.py", 1)
    assert main(["base"]) == 1
    assert "app.py: changed, but not in" in capsys.readouterr().out


def test_no_change_needs_no_report(repository: Path) -> None:
    assert main(["HEAD"]) == 0
    assert main([]) == 2


def test_reads_paths_relative_to_a_source_folder(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text(CODE)
    report = '<c><source>{}</source><class filename="a.py"/></c>'
    assert files_in_report(report.format(tmp_path / "src"), tmp_path) == {"src/a.py"}
    assert files_in_report(report.format("src"), tmp_path) == {"src/a.py"}
