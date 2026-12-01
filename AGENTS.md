# Agent guide for osr-forge

osr-forge is a standalone Python package and CLI that converts tabletop adventure module PDFs into playable [osrlib](https://github.com/mmacy/osrlib-python) `Adventure` documents: an LLM-assisted extraction pipeline, deterministic geometry synthesis, a human correction loop built on an overrides file, and validation against the real osrlib models.

## Start here

- `docs/spec.md` is the single source of truth. Read it before any implementation work. It is decision-complete: contracts, pipeline architecture, and a phased roadmap. Implement in phase order.
- osrlib (a sibling checkout at `../osrlib-python`, published as `osrlib`) is the downstream authority. Converted output must load through the pinned osrlib (`check_document`, `Adventure.model_validate`, `validate_adventure`) — never re-implement or fork its validation. When an output-format question comes up, osrlib's models and documentation are the authority; verify against them rather than working from memory.
- Never hand-edit generated artifacts (`adventure.json`, `report.json`, previews). Corrections belong in `overrides.yaml` — assembly purity is the core invariant.

## Plans and branches

The plans under `docs/phase-N-plan.md` are the record of phases already built. The worktree and pull request rules are in the suite guide at `../CLAUDE.md`.

Clean up after your own branches. When a pull request you opened merges, or you abandon its branch, remove the worktree you made for it with `git worktree remove`, delete the local branch with `git branch -D`, and delete the remote branch if GitHub has not already. Use `-D` rather than `-d`, because git reports a squash-merged branch as unmerged. Do this before you report the work finished. Leave alone any worktree or branch that you did not make, that has uncommitted changes, or whose pull request is still open.

## Toolchain

- Python ≥ 3.14. Package management with `uv` exclusively (`uv add`, `uv sync`, `uv run`) — never `pip`.
- Format with `ruff format`, lint with `ruff check`, type-check with `pyright`, test with `pytest` (not unittest).
- Type hints use built-in generics (`list[str]`, `dict[str, int]`). Do not import `List`/`Dict`/`Tuple` from `typing` and do not use `from __future__ import annotations`.
- Docstrings are Google style, written in Markdown. Maximum line length 120.
- CI runs the checks a change needs and no others. `.github/ci-scope.toml` is the map: each prose file it names lists the test files and jobs that read it, and a change to such files alone runs only those (a published page runs the docs build, `docs/licensing.md` also runs the test that reads it, and the README, the changelog, this file, `.claude/`, the tool notes, and the design documents run nothing, because nothing in CI reads them). Any file the map doesn't name is code, and code runs every job, except that the `docs` job skips a change confined to `tests/`, `typings/`, and the `tools/` directories other than `tools/docs/`. Each job's `roots` in the map name the files it runs or builds from, and `tests/test_ci_scope.py` follows their imports and path constants and fails when one reaches a path on that job's `skip_for` list. When you add a test that reads a prose file, add the test file to that file's rule in the map; when a test or check starts reading an unmapped prose file, give it a rule. `tests/test_ci_scope.py` fails until the map, the test sources, and the workflow's `paths-ignore` list agree.
- Live model runs (the extraction runner, the eval sweep) need the `OSRFORGE_FOUNDRY_*` environment variables (see the README's provider table). When they aren't set, derive them from the authenticated Azure CLI session instead of asking: discover the Azure OpenAI resource with `az cognitiveservices account list`, its deployments with `az cognitiveservices account deployment list`, and a key with `az cognitiveservices account keys list`; export the values into the process environment only. The Claude provider's live check (`tools/live/claude_cache_check.py`) needs `ANTHROPIC_API_KEY` and `OSRFORGE_CLAUDE_LEDGER`, and the API key is in the `ANTHROPIC_API_KEY=` line of `~/repos/re-pod/.env`, which git ignores. Every live Claude request is charged to the ledger that `OSRFORGE_CLAUDE_LEDGER` names, and the shared ledger is `~/.re-pod/map-plan/claude-ledger.json`. The Clef provider's live check (`tools/live/clef_check.py`) needs `OSRFORGE_CLEF_ACCOUNT_ID` and `OSRFORGE_CLEF_LEDGER`, and takes its token from `OSRFORGE_CLEF_TOKEN` or the wrangler login; the shared ledger is `~/.re-pod/map-plan/clef-ledger.json`. The local Clef backend's live check (`tools/live/clef_local_check.py`) needs a System One server running, such as the maintainer's Ollama with `clef-flash` pulled, and no ledger. Never start, stop, or restart that server: it's the maintainer's. Never write credentials, keys, endpoints, or resource names into the repository — this file records the method, nothing more.

## Greenfield discipline

Refactor freely and update every call site — tests are the safety net. No re-exports or aliases kept to preserve an old import path, no deprecation scaffolding, no code kept "just in case" — git history is the archive. Release changes nothing about this: delete, don't deprecate — no workarounds, compatibility shims, or other accommodations. Do the right thing even when it's the hard thing, and question existing code and the decisions behind it as the project matures — what was right then may not be right now. The exception is the artifact contracts (`adventure.json` stamped document, `report.json` flag and finding vocabularies, `overrides.yaml` schema): external consumers read these, and they are a public API, additive-only within a schema version. That fence is owner-suspended (declared 2026-07-16) while no external consumers exist — the only consumers today are the owner's own projects — and the owner's declaration governs until they deem external consumers to exist.

## Standing obligations

- **The eval regression rule.** Any PR that edits extraction prompts or schemas, `MONSTER_ALIASES`, resolution logic, or the model deployment re-runs the eval sweep (`tools/eval/README.md`) and commits the updated `tools/eval/corpus/scoreboard.json` in the same PR — the same edits that strand fixtures re-measure quality: one workflow, two obligations (the fixture re-record rule lives in `tools/extract/README.md` and `tests/assets/README.md`). A PR that changes the scorer's matching or metric semantics carries the offline counterpart: re-score the standing sweep pair, refresh the band, record the pair in the phase amendment. A metric dropping by more than the recorded noise band (the living table in `tools/eval/README.md`) requires an explicit justification in the PR description; silence is a blocked merge.
- **The BYOM scoreboard refresh.** Entries on `tools/eval/byom-scoreboard.json` (the first `publish` run creates it, and it is not committed yet) refresh best-effort by whoever owns the module — contributors cannot re-run sweeps over modules they don't own, so BYOM entries never gate a merge. A stale entry is visible via its `osrforge_version` stamp, never blocking. The owner's BYOM sources live outside this repo: the private corpus at `~/Documents/osr-forge-byom/` holds each member's manifest plus `source.sha256` sidecar, and `SOURCES.md` there records the local retail-PDF paths and hashes — the licensing fence keeps those specifics out of this repository, so this line records only where to look.
- **Truth-semantics migrations complete in-phase.** A phase that changes what a truth file can assert — a new metric, a new assertion key, a matching-convention change — finishes the corresponding truth passes over every corpus member, committed and BYOM alike, before the phase closes. Those passes are agent work under `tools/eval/AUTHORING.md` (agents author, an adversarial pass verifies; the runbook's independence line, not a human's hands, is what makes truth trustworthy) — a phase must not end by relabeling them "owner work," which is how phase 7 left the HotO/B3/B4 custom passes dangling. The one leg that legitimately remains out-of-band is owner sampling, and it leaves the phase as a GitHub issue assigned to the module owner — never as a prose note in a handoff.
- **Changelog discipline.** A PR that changes user-visible behavior adds its bullet to the `[Unreleased]` section of `CHANGELOG.md` in the same PR. A release renames that section to the version and date.

## Crashes come first

A crash is a traceback from the CLI or from a pipeline stage on an input that osr-forge accepted. The inputs include module PDFs, `overrides.yaml`, workdirs, and cached stage outputs. A hang or a process that dies is also a crash. A refusal that osr-forge documents is not a crash: a typed error for bad content, a validation error, or a flag or finding in `report.json`.

- A crash is the highest priority. Fix it in the current work session, ahead of other planned work. A crash that a user's input can cause comes before every other crash.
- A crash found while working on something else is fixed in the same session. Do not leave it, and do not defer it to an issue. If the fix needs a decision only the maintainer can make, stop and ask at once.
- A crash fix includes a test that reproduces the crash.
- A release waits until the work already in flight is complete. When no other work is in flight or planned for the session, fix the crash and release at once, following the runbook in `.claude/skills/release/SKILL.md`.

## Defects found along the way

A defect you notice while working on something else is yours to handle, by fixing it or by filing it. Never leave it unrecorded.

- Fix it in the current change only when all three hold: it's in a file the change already edits, someone who runs the converter couldn't observe the fix (it changes nothing in the documents it writes, its command line, or its reports, and needs no changelog bullet of its own), and the fix needs no review of its own.
- Otherwise file an issue that says where the defect is and how to reproduce it, and name the issue in your report. Filing the issue is handling it.
- In a review, a defect the branch introduced is fixed in the branch. A defect that `main` already has gets an issue, not a fix in the branch. A branch gets one fix round, and a second review checks only those fixes. Anything else it finds becomes an issue.
- A crash is the exception, and "Crashes come first" above governs it.

## Releasing

The version lives in `pyproject.toml` alone and the bump procedure is: edit the version, run `uv lock`, and nothing else — the goldens re-bless deliberately on version bumps per `tests/assets/README.md`. The full runbook — the annotated tag that drives `release.yml`, the machine-checked licensing fence in `check_dist.py`, the local dry run, recovery, and the 0.1.0 one-time setup provenance — is `.claude/skills/release/SKILL.md`.

## Invariants the spec imposes

- **Assembly purity.** `adventure.json`, `report.json`, and previews are a deterministic function of cached stage outputs plus `overrides.yaml`. LLM calls happen only in the extraction stages; correcting a draft never re-rolls the model.
- **Provider isolation.** Pipeline code never imports a vendor SDK; all model access goes through the `ModelProvider` protocol, or, in the tracing stage, the `ReadingProvider` and `DecisionProvider` protocols. Vendor specifics live in adapters only: Azure AI Foundry and `gpt-5.4` in `providers/foundry.py`, the `anthropic` library in `providers/claude.py`, the Workers AI endpoint in `providers/clef.py`, and a local System One server's endpoint in `providers/clef_local.py`.
- **No network in tests.** Unit and pipeline tests run against `FixtureProvider` fixtures and the tracing providers' recordings. Live-model calls happen only in the on-demand eval harness and the live checks under `tools/live/`, never in CI.
- **osrlib stays outside.** osr-forge depends on osrlib; nothing here is a candidate for merging into it (osrlib is sans-I/O and frozen-API).

## Licensing

Package code is MIT. osr-forge ships no game content — osrlib's OGL data stays in osrlib, and the eval corpus references adventures by pointer + hash, never by bundled PDF.

`LICENSE-OGL.md` covers the SRD monster names and statistics that some test assets record. Its header is osr-forge's own, and its license text, from the `DESIGNATION OF PRODUCT IDENTITY` heading line through `END OF LICENSE`, stays identical to the copy the installed osrlib ships. `tests/test_licensing.py` fails when the two differ.

The fences bind the repo and the wheel, not users: converting a privately owned, non-redistributable module locally is the primary use case and must never be constrained by them. The design corollary: no pipeline feature may persist module text outside the user's workdir — anything that does (fixture recording) stays opt-in, developer-facing, and out of the conversion path. The BYOM measurement fence is the same rule applied to evals (`tools/eval/AUTHORING.md`): truth files, sidecars, and workdirs for retail modules stay in the owner's private corpus directory, and the committed BYOM scoreboard carries only aggregate counts and ratios — no retail-derived text ever enters the repository, permanently.
