import pytest

from checks.check_action_pins import unpinned, violations

SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"


def test_accepts_sha_with_version_comment() -> None:
    assert violations(f"      - uses: actions/checkout@{SHA} # v7.0.1\n") == []


@pytest.mark.parametrize(
    "text",
    [
        "steps:\n  - uses: actions/checkout@v7\n",
        "steps:\n  - uses: actions/checkout@3d3c42e # v7.0.1\n",
        "steps: [{uses: actions/checkout@v7}]\n",
        "steps:\n  - name: a\n    'uses': >-\n      actions/checkout@v7\n",
        "steps:\n  - uses: docker://alpine:3\n",
    ],
)
def test_rejects_what_is_not_pinned(text: str) -> None:
    assert len(unpinned(text)) == 1


def test_accepts_pinned_and_local_references() -> None:
    digest = "sha256:" + "a" * 64
    uses = (f"actions/checkout@{SHA}", "./setup", f"docker://alpine@{digest}")
    assert unpinned("steps:\n" + "".join(f"  - uses: {u}\n" for u in uses)) == []


def test_rejects_sha_without_version_comment() -> None:
    assert violations(f"      - uses: actions/checkout@{SHA}\n") == [
        f"line 1: actions/checkout@{SHA} has no version comment"
    ]


@pytest.mark.parametrize(
    "line",
    [
        '- "uses": actions/checkout@v7',
        "- 'uses': actions/checkout@v7",
        "- uses : actions/checkout@v7",
        '"uses" : actions/checkout@v7',
        "-   uses: actions/checkout@v7",
        "- {uses: actions/checkout@v7}",
        '- {name: Check out, "uses" : actions/checkout@v7}',
        "- uses: >-",
        "- uses:",
        "- uses: actions/checkout@v7 trailing",
    ],
)
def test_rejects_every_way_to_write_an_unpinned_action(line: str) -> None:
    assert violations(f"      {line}\n")


def test_accepts_a_pinned_action_with_quoted_key() -> None:
    assert violations(f'  - "uses" : actions/checkout@{SHA} # v7.0.1\n') == []


def test_ignores_other_text_with_the_word() -> None:
    text = "  # uses: actions/checkout@v7\n  run: 'echo uses: nothing'\n  uses_cache: no\n"
    assert violations(text) == []
