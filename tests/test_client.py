"""client/gate.sh, the script that projects copy to tools/gate.sh."""

import os
import subprocess
from pathlib import Path

import pytest

CLIENT = Path(__file__).resolve().parent.parent / "client" / "gate.sh"
URL = "https://github.com/attentionmatters-dev/quality-gate"


def git(repository: Path, *arguments: str) -> str:
    command = ["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *arguments]
    return subprocess.run(
        command, cwd=repository, capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.fixture
def remote(tmp_path: Path) -> Path:
    """Stands in for the repository on GitHub; its gate prints its arguments."""
    repository = tmp_path / "remote"
    repository.mkdir()
    (repository / "gate.sh").write_text('#!/bin/sh\necho "gate in $PWD with $*"\n')
    (repository / "gate.sh").chmod(0o755)
    git(repository, "init", "--quiet")
    git(repository, "add", "--all")
    git(repository, "commit", "--quiet", "--message", "gate")
    return repository


def run_client(
    tmp_path: Path, remote: Path, workflow: str, **extra: str
) -> subprocess.CompletedProcess[str]:
    project = tmp_path / "project"
    (project / "tools").mkdir(parents=True, exist_ok=True)
    (project / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    (project / ".github" / "workflows" / "ci.yml").write_text(workflow)
    script = project / "tools" / "gate.sh"
    script.write_bytes(CLIENT.read_bytes())
    environment = {key: value for key, value in os.environ.items() if key != "QUALITY_GATE"}
    environment |= {
        "XDG_CACHE_HOME": str(tmp_path / "cache"),
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": f"url.file://{remote}.insteadOf",
        "GIT_CONFIG_VALUE_0": URL,
    }
    return subprocess.run(
        ["bash", str(script), "a..b"],
        env=environment | extra,
        capture_output=True,
        text=True,
        check=False,
    )


def pin(commit: str) -> str:
    return f"      - uses: attentionmatters-dev/quality-gate@{commit} # v1.0.0\n"


def test_loads_the_pinned_commit_once(tmp_path: Path, remote: Path) -> None:
    workflow = pin(git(remote, "rev-parse", "HEAD"))
    expected = f"gate in {tmp_path / 'project'} with a..b\n"
    first = run_client(tmp_path, remote, workflow)
    assert (first.returncode, first.stdout) == (0, expected), first.stderr
    remote.rename(tmp_path / "gone")
    assert run_client(tmp_path, remote, workflow).stdout == expected


def test_uses_the_gate_of_the_action_in_ci(tmp_path: Path, remote: Path) -> None:
    result = run_client(tmp_path, remote, "", QUALITY_GATE=str(remote))
    assert result.returncode == 0
    assert "with a..b" in result.stdout


@pytest.mark.parametrize("workflow", ["", pin("v1.0.0"), pin("a" * 40) + pin("b" * 40)])
def test_needs_exactly_one_pinned_commit(tmp_path: Path, remote: Path, workflow: str) -> None:
    result = run_client(tmp_path, remote, workflow)
    assert result.returncode == 1
    assert "exactly one pinned commit" in result.stderr


def test_a_commit_that_cannot_be_loaded_leaves_nothing_behind(tmp_path: Path, remote: Path) -> None:
    result = run_client(tmp_path, remote, pin("a" * 40))
    assert result.returncode != 0
    assert list((tmp_path / "cache" / "quality-gate").iterdir()) == []


def test_leaves_the_project_alone_in_a_git_hook(tmp_path: Path, remote: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    git(project, "init", "--quiet")
    git(project, "commit", "--quiet", "--allow-empty", "--message", "project")
    before = git(project, "rev-parse", "HEAD")
    hook = {"GIT_DIR": str(project / ".git"), "GIT_INDEX_FILE": str(project / ".git" / "index")}
    result = run_client(tmp_path, remote, pin(git(remote, "rev-parse", "HEAD")), **hook)
    assert result.returncode == 0, result.stderr
    assert git(project, "rev-parse", "HEAD") == before
    assert git(project, "config", "core.bare") == "false"
