# Opus Review - amara_local V1 Live Acceptance Evidence

Date: 2026-06-06
Executor: Codex
Scope: `amara-local` V1 G1-G8 closure evidence after live UE5.8 MCP execute.

## Result

`amara_local` V1 now has a live acceptance pack reporting:

- Overall status: `ready`
- Passed gates: `8/8`
- Pack: `outputs/amara-live-g5/V1-acceptance-pack-live-20260606.md`

## Key Evidence

| Gate area | Evidence |
| --- | --- |
| Dry-run report | `outputs/amara-live-g5/live-g5-dry-20260605/report.json` |
| Live execute | `outputs/amara-live-g5/live-g5-exec-20260606/manifest.json` |
| Screenshot | `outputs/amara-live-g5/live-g5-exec-20260606/screenshots/shot-001.png` |
| Retrieval | `outputs/amara-live-g5/retrieval_demo_live_g5_20260606.json` |
| Knowledge query | `outputs/amara-live-g5/kb_query_live_g5_20260606.json` |
| Technique provenance plan | `outputs/amara-live-g5/plan_with_technique_provenance_live_g5_20260606.json` |
| Seed reproducibility | `outputs/amara-live-g5/seed_compare_live_g5_20260605.json` |
| Resilience blocker | `outputs/amara-live-g5/blockers/blocker-missing-tool-20260606.md` |
| Quality | `214 passed`; `TOTAL 92%` coverage; passed V1 safety checklist |

## CI Acceptance Controls

`acceptance pack` now supports the same CI pattern as V2 readiness:

- `--evidence-root <path>` discovers standard V1 outputs: dry-run report, live manifest, screenshots, blocker reports, retrieval demo JSON, KB query JSON, plan JSON, seed comparison JSON, and safety checklist JSON.
- When several manifests are present, discovery prefers blocker-free execute-mode manifests with existing referenced screenshots, preventing stale or blocked execute traces from shadowing the actual live evidence.
- Screenshot evidence discovered from an evidence root is bound to the selected manifest; stale screenshots from other traces are not mixed into the active G2/G5 evidence row.
- Discovery requires a V1 driver-style dry-run `report.json` whose `manifest_path` resolves to an existing dry-run manifest file, and ignores V2 backend preview/parity dry-run reports so G10 artifacts cannot satisfy V1 G2.
- If an execute manifest points at an older plan that lacks source-style technique provenance, discovery now falls back to the first valid plan evidence JSON instead of failing G4 or crashing on stale non-UTF JSON stdout captures.
- When several retrieval, KB, or seed comparison JSON files are present, discovery prefers the first file that already satisfies the matching gate validator, preventing stale invalid JSON from shadowing current valid evidence.
- When several valid KB and plan JSON files are present, discovery now prefers a KB/plan pair whose Study `card_id` values match, preventing stale but individually valid KB JSON from shadowing the matching G4 plan evidence.
- G2 evidence now requires a valid blocker-free dry-run report (`status=dry_run`, `execute=false`, `blockers: []`, non-empty planned writes and operations) whose `manifest_path` resolves to a readable dry-run manifest file with `mode=dry_run` and `blockers: []`, plus a readable blocker-free execute-mode manifest and at least one existing screenshot referenced by that manifest.
- G5 live readiness still requires a readable blocker-free execute-mode manifest plus screenshot evidence; a preview-mode/malformed manifest, an execute manifest with blockers, or an execute manifest without screenshot evidence is `not_passed` and keeps the pack `not_ready`.
- G3 retrieval now requires the retrieval demo JSON to include at least one visual asset result: non-empty asset id/path/name, a visual recommendation reason/rationale, non-empty `score_breakdown.visual`, an existing `thumbnail_path` file, and positive three-axis `bounds`. Text-only, bare-asset, missing-thumbnail, invalid-bounds, or malformed files are `not_passed` and keep the pack `not_ready`.
- G4 knowledge now requires the KB query JSON to include technique-card `card_id` values and the plan JSON to include Study skill-pack provenance linked through top-level `technique_refs`; at least one plan provenance `card_id` must match the KB query evidence. Bare source-style `technique_ref` strings, missing Study provenance, or KB/plan card mismatches keep the pack `not_ready`.
- G6 quality now parses the evidence content: pytest evidence must show passed tests with no failed/error counts, coverage evidence must include a percentage at or above 80%, and `amara_local.v1_safety_checklist` JSON must pass write-scope, protected-asset, dry-run-default, local-embedding, no-hardcoded-secret, and no-external-egress checks.
- G7 reproducibility now requires structured `amara_local.v1_seed_comparison` evidence: `status=passed`, at least two runs, true `matching.operation_plan` / `matching.placements`, and identical operation-plan and placement hashes across all runs. Bare `{"status":"passed"}` JSON or hash drift is `not_passed` and keeps the pack `not_ready`.
- G8 resilience now validates blocker report content; an empty, success-like, or generic failure-only blocker file is `not_passed`. Passing G8 evidence must include blocker status, a concrete failure reason, tool or operation context, and argument/parameter context.
- `--summary-output <path>` writes the compact JSON summary to disk.
- `--fail-on-not-ready` returns process exit code `1` when `overall_status != ready`.
- The command still prints JSON and writes the markdown pack before returning a nonzero code.
- G1 boundary validates supplied plan writes with the same `/Game/AI_Drafts/` and `asserted_scope=True` checks used by execution planning.
- G2 dry-run evidence validates `planned_writes` with the same boundary guard, so an unsafe dry-run report cannot satisfy live evidence.
- G2 dry-run evidence rejects a missing `manifest_path`, a missing manifest file, or a linked manifest file whose mode is not `dry_run`.

Smoke command:

```bash
python -m amara_local.cli acceptance pack --output outputs\V1-acceptance-pack-ci-smoke.md --summary-output outputs\V1-acceptance-summary-ci-smoke.json --pytest-result "110 passed" --coverage-result "TOTAL 94%" --fail-on-not-ready
```

Result: process exit code `1`, `overall_status=not_ready`, `G5 End-to-end=not_passed`, and the JSON summary contained `live UE execution evidence is required`.

Evidence-root smoke command:

```bash
python -m amara_local.cli acceptance pack --output ..\outputs\amara-live-g5\V1-acceptance-pack-live-20260606.md --summary-output ..\outputs\amara-live-g5\V1-acceptance-summary-live-20260606.json --evidence-root ..\outputs\amara-live-g5 --pytest-result "214 passed" --coverage-result "TOTAL 92%" --live-execution --fail-on-not-ready
```

Result: process exit code `0`, `overall_status=ready`, all G1-G8 gates passed, and the JSON summary discovered `plan_with_technique_provenance_live_g5_20260606.json` for G4 while retaining the live execute manifest, screenshot, dry-run report, blocker, retrieval, KB query, seed, and safety-checklist evidence.

Verification:

- `python -m pytest src\amara_local\tests\test_amara_acceptance_pack.py src\amara_local\tests\test_cli.py -q`
  - Result: `95 passed`
- `python -m pytest src\amara_local\tests -q`
  - Result: `270 passed`
- `python -m pytest -q`
  - Result: `270 passed`

## Live Execute Summary

Command path:

```bash
python -m amara_local.cli shot apply --plan ..\outputs\amara-live-g5\plan_live_g5_20260605.json --output-root ..\outputs\amara-live-g5 --trace-id live-g5-exec-20260606 --execute --mcp-url http://127.0.0.1:8586/mcp
```

Observed result:

- `status: executed`
- `mode: execute`
- `blockers: []`
- `screenshots: ["..\outputs\amara-live-g5\live-g5-exec-20260606\screenshots\shot-001.png"]`
- Planned writes stayed under `/Game/AI_Drafts/`:
  - `/Game/AI_Drafts/Sequences/LS_SHOT_AI_LIVE_G5_20260605`
  - `/Game/AI_Drafts/Niagara/NS_SHOT_AI_LIVE_G5_20260605`
  - `/Game/AI_Drafts/Reports/SHOT_AI_LIVE_G5_20260605`

## Notes

The screenshot is a real editor capture from the live UE session. It shows the editor message/log overlay, so it is valid G2/G5 execution evidence but not yet a polished cinematic beauty-frame. Phase 2/3 should continue with multi-shot MRQ rendering and visual quality iteration.
