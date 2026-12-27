# Quality goals

- **Purpose:** Prioritised quality goals of quality-gate with scenario, measure, threshold and check
- **Status:** Current
- **Date:** 2026-12-27

| ID | Goal | Scenario | Measure and threshold | Check |
|---|---|---|---|---|
| Q1 | Effective | A pull request contains a violation the gate covers | Every kind of violation blocks | `tests/test_gate.py`, one project per violation |
| Q2 | Reproducible | The same commit is checked locally and in CI | Same version of gate and tools; a missing tool fails in CI | `uv.lock`, `tool-versions.env`, `client/gate.sh`, tests |
| Q3 | Fast | A session checks its change before pushing | Shared checks take less than a minute in the largest project | Measured at the rollout |

**Known limits.** The binary tools in `tool-versions.env` are updated by hand. Coverage is measured for Python only.
