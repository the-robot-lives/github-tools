# Changelog — utilities/shell/github-utils

## 2026-12-22
- Added `zai-quota` — reports z.ai quota windows, credits and reset times as text or `--json`; installed by `make install`

## 2026-10-28
- docs: add AGENT-README.md (agent orientation)

## [Unreleased]
- Added `gh-wait release <pr|sha>` — tracks a release through merge → CI bump commit → ArgoCD sync (at the bump revision) → rollout, with the ArgoCD Application found live by repo URL (`--app` to pin). `--from` skips waiting on earlier gates, never fact resolution. Read-only. `deploy`'s rollout check moved into a shared helper (no behaviour change). Version 0.2.0. PR #18 → develop; fixes #19 → develop; → stage (#20) → main (#22, 28216c8).
- Added `gh-wait` — one-prefix poller for PR reviews (`pr-review`), checks (`pr-checks`), PR state (`pr-state`), Actions runs (`run`, incl. `cancelled_no_steps` + `--rerun-cancelled`), k8s rollouts to a sha (`deploy`, optional ArgoCD gate) and a one-shot `status`. Deterministic exits 0/1/2/3, key=value or `--json` output. Python 3 stdlib; wraps read-only `gh`/`kubectl`. `make install` installs it; `make install-gh-wait` installs only it.
- Marketing / about page + Read the Docs Sphinx tree (`.readthedocs.yaml`, `docs/conf.py`, Nocturne theme overlay). Positioning in `marketing/`.
- Terraform provider lives in its own public repo: [the-robot-lives/terraform-provider-readthedocs](https://github.com/the-robot-lives/terraform-provider-readthedocs).
- Added `submodule-status` — recursive submodule dashboard (worktrees + ages, open PRs/branches, Actions CI). fzf TUI with clickable OSC-8 links, `--web` HTML dashboard, `--table` / `--json`. Python 3 stdlib collector; `gh` optional. Cached under `~/.cache/submodule-status/`.
- `make install` now also copies `lib/submodule_status.py` to `~/.local/share/github-utils/` and `make test` runs `bash -n` + unit tests.
- Added `docs/PROJ-ARCH.md` and `docs/PROJ-LAYOUT.md` (+ summaries) for this utility.
- Added `docs/PROJ-HOWTO.md` (+ summary) — task-oriented guides for install, bulk commit/push, `--dry-run`, `--config`, `--assist`, and nested-submodule handling.
- Added `docs/PROJ-FAQ.md` (+ summary) — why/when/compared-to-what answers: `foreach` vs. this tool, subtrees vs. submodules, `--dry-run`/`--no-push`/`--assist` distinctions, partial-push-failure recovery, and the stateless/no-external-writes trust note.

## 2026-10-26
- Doc sweep: seeded `.meta/pointers.yaml` with 9 file anchors (PR #38); refreshed PROJ-LAYOUT/ARCH/SCHEMA (+ summaries) for `gh-wait` and `agh` (CI workflow, tests/fakes, coverage gate); added THREAT-MODEL (+ summary).

## [m1-subtree-import] — 2026-06-14 — tag: `utilities-shell-github-utils/m1-subtree-import`
Initial landing of the `github-tools` submodule-workflow utility as a git subtree, followed immediately by ignore-file cleanup.

### Added
- `submodule-commit` — interactive bulk commit/push tool for dirty git submodules with nested bubbling
- `Makefile` with `make install` target (installs to `~/.local/bin`)
- `README.md` documenting installation, prerequisites (`git`, `fzf`), and config via `infra-config.yaml`
- `.gitignore` for the utility directory
