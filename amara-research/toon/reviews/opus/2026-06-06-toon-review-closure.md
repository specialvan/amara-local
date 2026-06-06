# Opus Review Closure - Toon Research Package

Date: 2026-06-06

This file is the second-pass closure checklist for the Opus review of
`amara-research/toon/`. It does not add new production claims. It centralizes
the evidence that the original required fix and the suggested validator hardening
are now covered by package-local documents, JSON evidence, tests, and commit
history.

## Review Inputs

| Input | Path | Purpose |
| --- | --- | --- |
| Initial Opus review | `../../../../claude-review/amara-research-toon/2026-06-06/opus-review-toon-research-package.md` | Original findings and required fix. |
| Response record | `../../../../claude-review/amara-research-toon/2026-06-06/opus-review-toon-research-package-response.md` | Response summary, validation commands, and fixed-gate evidence. |
| Toon review handoff | `../../OPUS_REVIEW_HANDOFF.md` | Package read order, scope boundaries, and verification entry. |
| Package validator | `../../validate_toon_package.py` | Static contract and evidence-chain validation. |
| Validator tests | `../../test_validate_toon_package.py` | Regression tests for the hash and local-link gates added after review. |

## Closure Matrix

| Opus item | Current status | Current evidence | Verification gate |
| --- | --- | --- | --- |
| Required: S19 PNG SHA-256 narrative docs drifted from the current artifact hash. | Closed. The current S19 hash is `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`; the previous value is referenced only as shortened `4dbde373...f412deb3` here and in the historical review context. | `../../README.md`, `../../12-local-environment-probe.md`, `../../15-production-vfx-landing-priority-stack.md`, `../../17-2026-market-pipeline-addendum.md`, `../../source-registry.md`, `../../ue_two_card_fx_library.latest.json`. | `check_documented_output_hashes()` and `check_documented_sha256_values_are_registered()`. |
| Suggested: validator should compare report hashes with local output files when outputs are visible. | Implemented as an automatic check, while preserving static review portability when outputs are absent. | `../../validate_toon_package.py` function `check_output_file_hashes()`. | Called for S17 and S19 reports during `python toon/validate_toon_package.py`. |
| Suggested: validator should catch stale hashes left in narrative markdown. | Implemented as an automatic package-wide markdown scan for full SHA-256 values. | `../../validate_toon_package.py` function `check_documented_sha256_values_are_registered()`. | Fails when a markdown file contains a full SHA-256 value not registered in JSON evidence. |
| Follow-up hardening: second-pass review links should not drift. | Implemented as an automatic local Markdown link check across the full `amara-research/` package, including root and Toon handoff files. | `../../validate_toon_package.py` functions `markdown_link_validation_root()` and `check_markdown_local_links()`. | Reports `MARKDOWN LOCAL LINKS OK` during `python toon/validate_toon_package.py`. |
| Validator enhancement should be tested. | Implemented with focused pytest coverage for hash gates, SHA registration, local links, and the package-level link root. | `../../test_validate_toon_package.py`. | `python -m pytest toon/test_validate_toon_package.py -q`. |

## Non-Regression Checks From The Original Review

| Review focus | Current boundary |
| --- | --- |
| Claim evidence IDs must exist in `source-registry.md`. | Validator still reports `CLAIMS OK`; the live count is intentionally owned by the command output, not pinned in this closure file. |
| S17/S19 must remain debug-layer output evidence, not final toon quality. | README, local probe docs, source registry, and claim language continue to describe S17 as command-line MRQ nonblack PNG/hash evidence and S19 as two-card debug 2D FX library PNG/hash evidence. |
| S11 must remain toolchain-blocked wrapper source evidence. | `12-local-environment-probe.md` and validator output keep the MSVC `14.43.34808` UBT blocker; this is not compiled wrapper or populated NiagaraSystem proof. |
| S18A must remain clean-room proxy/cache sequence binding evidence. | The package continues to describe S18A as proxy/cache governance and Sequencer binding, not real FBX or Alembic import. |
| S18 Data Channel work must remain listener-contract evidence. | `ue_ndc_toon_impact_bridge.latest.json` remains the authority; it does not claim runtime Niagara population, MRQ frame output, or final quality. |
| S20 must stay aligned with render-budget manifest and private sample topology review. | The package keeps S20 as a render-budget/private-topology planning gate; removed impact-slash timing bridge artifacts are not current package claims. |

## Selected Commit Evidence

| Commit | Scope |
| --- | --- |
| `05f65d6` | Fixed the S19 narrative hash drift in package docs and recorded the Opus review issue. |
| `1605951` | Added output hash verification and Opus response evidence. |
| `1548147` | Added documented hash consistency tests. |
| `0be8f55` | Added the package-wide unregistered SHA-256 markdown guard. |
| `8987a5d` | Exposed the follow-up review and response entry points in package handoff docs. |
| `d8acf7e` | Added this second-pass closure checklist and made it a required package file. |
| `e6efc85` | Added local Markdown link validation for Toon review links and synced the response record. |
| `061f132` | Extended local Markdown link validation to the root `amara-research/` entry point. |

## Commands For Second-Pass Review

Run from the repository root:

```powershell
python amara-research\toon\validate_toon_package.py
python -m pytest amara-research\toon\test_validate_toon_package.py -q
python -m json.tool amara-research\toon\ue_two_card_fx_library.latest.json
python -m json.tool amara-research\toon\ue_mrq_commandline_preview_hash.latest.json
```

Expected validator signals:

- `TOON PACKAGE VALID`
- `MARKDOWN LOCAL LINKS OK`
- `DOCUMENTED OUTPUT HASHES OK`
- `DOCUMENTED SHA-256 REGISTRY OK`
- Pytest reports all tests passing.

## What Still Must Not Be Claimed

- Final toon compositing quality.
- Project-owned visible Niagara output.
- Populated Sim Cache playback.
- Commercial third-party asset clearance.
- Odyssey/Image Plate parity.
- Real FBX or Alembic import evidence for S18A.
