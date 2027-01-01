# quality-gate

[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/attentionmatters-dev/quality-gate/badge)](https://scorecard.dev/viewer/?uri=github.com/attentionmatters-dev/quality-gate)

The shared quality gate of all Attention Matters projects: checks, thresholds and pinned tools in one place.

What a tool can measure blocks the merge. Every project uses the same gate in a pinned version and receives a new one as a pull request that has to pass its own checks first. An improvement is therefore made once and does not have to be copied from project to project.

## What blocks a merge

| Check | Blocks on | Tool |
| --- | --- | --- |
| Lint and format | Any violation, including a blanket `except` | ruff |
| Types | Any error in strict mode | mypy |
| Complexity | A function above 10 | ruff, `checks/check_complexity.py` |
| Coverage | Less than 80 % of the changed Python lines covered, or a changed file that is not measured | diff-cover, `checks/check_coverage.py` |
| Duplicates | More than 3 % of the lines of code (Python, JavaScript, TypeScript, CSS, Bash) | jscpd |
| Shell scripts, workflows | Any warning or error | ShellCheck, actionlint |
| Action pins | An action not pinned to a commit, a container image not pinned to a digest | `checks/check_action_pins.py` |
| File size | A source file above 300 lines (Python, Shell, JavaScript, TypeScript, CSS, Terraform, YAML) | `checks/check_file_size.py` |
| Dependencies | A known vulnerability of severity high or critical in a lock or requirements file | Trivy |
| Settings | A setting of the project that excludes files or switches rules off without a listed reason; dependencies without a lock file | `checks/check_settings.py` |
| Commit hygiene | Tool attribution, a personal e-mail address, a title that breaks Conventional Commits | `commit-hygiene/` |

Python checks run only in projects that contain Python. The secret scan (gitleaks) and CodeQL run as workflows in each project.

## Use it in a project

The jobs in `.github/workflows/ci.yml` load the gate, pinned to the commit of a release:

```yaml
on:
  push:
  pull_request:
    types: [opened, synchronize, reopened, edited] # edited: the title is checked too

jobs:
  commit-hygiene:
    name: Commit hygiene
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@<commit> # version
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: attentionmatters-dev/quality-gate/commit-hygiene@<commit> # v1.0.0
  checks:
    name: Checks
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@<commit> # version
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: attentionmatters-dev/quality-gate@<commit> # v1.0.0
      - run: tools/check.sh
```

Copy `client/gate.sh` to `tools/gate.sh`. The project's `tools/check.sh` runs its own tests with coverage (`coverage.xml`) and then `tools/gate.sh`. On a computer the script loads the version pinned in the workflow, so the local result matches CI. A project with a `uv.lock` has mypy in its own development dependencies, because the type check needs its packages.

A project keeps what is specific to it: further checks, rules in its `pyproject.toml`, and three lists of exceptions. Every entry needs a reason, and an entry that is no longer needed fails the gate.

| List | Entry | For |
| --- | --- | --- |
| `tools/complexity-exceptions.txt` | `path::function 13  # reason` | Functions from before the gate; the value must not grow |
| `tools/file-size-exceptions.txt` | `path 411  # reason` | Files from before the gate; the length must not grow |
| `tools/gate-exceptions.txt` | `tool.ruff.lint.per-file-ignores  # reason` | Settings that exclude files or switch rules off |

A single false alarm is suppressed at the affected line, with a reason.

## Releases

A new version in `pyproject.toml` on `main` becomes a release. Dependabot proposes it to the projects. A stricter check or a higher threshold is a new major version, because it can block merges that passed before.

## How it is built

Claude Code implements; the owner sets goals, approves decisions and merges. The gate checks itself: `tools/check.sh` runs its tests, including one project per kind of violation, and then the gate on this repository.
