from pathlib import Path

import pytest

from checks.check_complexity import LIMIT, main, measure
from checks.exceptions import problems


def branches(count: int) -> str:
    """A function of complexity count + 1."""
    lines = "".join(f"    if x == {n}:\n        return {n}\n" for n in range(count))
    return f"def f(x):  # noqa: C901\n{lines}    return -1\n"


def test_measures_functions_above_the_limit_despite_noqa(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text(branches(LIMIT))
    (tmp_path / "b.py").write_text(branches(LIMIT - 1))
    assert measure(tmp_path) == {"a.py::f": LIMIT + 1}


def test_the_command_fails_for_new_complex_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.py").write_text(branches(LIMIT))
    assert main() == 1
    (tmp_path / "tools").mkdir()
    exceptions = tmp_path / "tools" / "complexity-exceptions.txt"
    exceptions.write_text(f"a.py::f {LIMIT + 1}  # from before the gate\n")
    assert main() == 0
    exceptions.write_text("a.py::f\n")
    assert main() == 1
    assert "expected" in capsys.readouterr().out


def test_a_second_function_of_the_same_name_is_not_covered(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text(branches(LIMIT) + "\n\n" + branches(LIMIT))
    measured = measure(tmp_path)
    assert measured == {"a.py::f": LIMIT + 1, "a.py::f#2": LIMIT + 1}
    assert len(problems(measured, LIMIT, {"a.py::f": LIMIT + 1})) == 1
