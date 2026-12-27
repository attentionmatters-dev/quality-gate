from pathlib import Path

import pytest

from checks.exceptions import check, problems, read_exceptions


def test_an_unlisted_item_above_the_limit_fails() -> None:
    assert problems({"a": 11, "b": 10}, 10, {}) == ["a: 11 (allowed 10); split it"]


def test_a_listed_item_passes_but_must_not_grow() -> None:
    assert problems({"a": 13}, 10, {"a": 13}) == []
    assert problems({"a": 14}, 10, {"a": 13}) != []


def test_an_outdated_entry_fails() -> None:
    assert "remove" in problems({}, 10, {"a": 13})[0]
    assert "remove" in problems({"a": 9}, 10, {"a": 13})[0]
    assert "lower" in problems({"a": 12}, 10, {"a": 13})[0]


def test_reads_entries_and_needs_a_reason(tmp_path: Path) -> None:
    path = tmp_path / "list.txt"
    assert read_exceptions(path) == {}
    path.write_text("# note\n\na.py::f 13  # parser\n")
    assert read_exceptions(path) == {"a.py::f": 13}
    path.write_text("a.py::f 13\n")
    with pytest.raises(ValueError):
        read_exceptions(path)
    assert check({}, 10, path) == 1
