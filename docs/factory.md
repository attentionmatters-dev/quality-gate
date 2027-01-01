# Shared building blocks

quality-gate uses the shared building blocks of the Attention Matters software factory (private repository attentionmatters-dev/Attention-Matters, ADR-0001). Set up from the project template on 2026-12-27. This list records each building block and whether it still matches the factory. Check it before changing a building block listed here, and update it in the same pull request.

**Status:** *same* (identical to the factory), *adapted* (same principle, project-specific content), *diverging* (deliberately different), *origin* (this repository is the reference).

| Building block | Files | Status | Reason for deviation |
| --- | --- | --- | --- |
| Hard rules and working agreement | `CLAUDE.md` | same | – |
| No tool attribution, commit identity | `CLAUDE.md`, `.claude/settings.json` | same | – |
| No open weaknesses in public places | `CLAUDE.md`, `SECURITY.md`, `tools/public_write_guard.py`, hook in `.claude/settings.json` | same | – |
| Workflow, Ready and Done | `CONTRIBUTING.md`, `.github/pull_request_template.md` | same | – |
| Documentation standard | `docs/README.md` and folder structure | same | – |
| Threat model | `docs/architecture/threat-model.md` | same | – |
| Quality goals | `docs/development/quality.md` | same | – |
| Single check entry point | `tools/check.sh` | same | – |
| Commit hygiene, pull request title check | `checks/check_commit_hygiene.py`, `checks/check_pr_title.py`, `commit-hygiene/` | origin | Reference implementation, with tests. |
| Removal of tool attribution | `tools/strip_attribution.py`, `.github/workflows/strip-attribution.yml` | same | – |
| Actions pinned to commit SHAs, minimal permissions | `checks/check_action_pins.py` | origin | Reference implementation, with tests. |
| Quality gate | `gate.sh`, `action.yml`, `checks/`, `client/gate.sh` | origin | Factory ADR-0012. |
| Public security rating | `.github/workflows/scorecard.yml`, badge in `README.md` | origin | OpenSSF Scorecard, weekly; public repositories only. |
| Secret scan | `.github/workflows/ci.yml`, job *Secret scan* | same | – |
| Keys and tokens: avoid, cut, date, list | `CLAUDE.md` | same | – |
| Dependency updates | `.github/dependabot.yml` | same | – |
| Branch protection | `.github/rulesets/protect-main.json` | same | Imported by the owner in the repository settings. |

The scripts in `tools/` have their reference implementation in fruehlux; their tests run here too.
