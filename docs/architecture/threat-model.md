# Threat model

- **Purpose:** Threats to quality-gate, their risk and the mitigations in place, following the threat modeling standard of Attention Matters (STRIDE). Base model: none.
- **Status:** Current
- **Date:** 2026-12-27 (last change)

Headings and table columns follow the standard; do not change them.

## 1. What are we working on?

A GitHub Action and scripts that check the code of other projects in their CI and on the computers of their developers. The repository holds no personal data and no credentials. What needs protection is the integrity of the gate: its code runs in every project that uses it.

```mermaid
flowchart LR
  dev([Developer]) -->|pull request| gate[quality-gate]
  tools[Tool downloads] -->|checksum| ci
  gate -->|pinned commit| ci[CI of a project]
```

| ID | Element | Type | Trust boundary |
| --- | --- | --- | --- |
| F1 | Pull request → quality-gate | Data flow | Contributor → repository |
| F2 | quality-gate → CI of a project | Data flow | Repository → repository |
| F3 | Tool downloads → CI of a project | Data flow | Internet → CI |

## 2. What can go wrong?

| ID | Element | STRIDE | Threat | Risk | Reason |
| --- | --- | --- | --- | --- | --- |
| T1 | F1, F2 | T | A harmful change to the gate reaches all projects | medium | One place with effect on all projects |
| T2 | F3 | T | A tool is replaced at its source | medium | Has happened to a tool in use (CVE-2026-33634) |
| T3 | F2 | T | A project weakens its gate unnoticed | medium | The project controls its own CI |

## 3. What are we doing about it?

| Threat | Decision | Mitigation | Evidence |
| --- | --- | --- | --- |
| T1 | mitigate | The owner merges every change; projects pin a commit and adopt a new one through their own pull request; the action needs only read access and no secret | `.github/rulesets/`, `action.yml` |
| T2 | mitigate | Binary tools with pinned SHA-256, Python tools with hashes in the lock file, actions pinned to commits | `tool-versions.env`, `uv.lock`, `checks/check_action_pins.py` |
| T3 | mitigate | Exceptions and weakening settings are listed with a reason and visible in the pull request (`checks/check_settings.py`); the architect agent reports deviations | `tools/*-exceptions.txt` in the projects |

Open risks with a concrete attack path are tracked privately; here only: "T… — open risk, tracked privately". Known limits of a mitigation may be stated if they describe no attack path.

## 4. Did we do a good job?

- **Last review:** 2026-12-27, reason: first version
- **Pull requests** answer: "Does this change the threat model?"
