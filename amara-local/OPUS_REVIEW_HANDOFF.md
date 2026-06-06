# HANDOFF - amara-local

`amara-local` is the local Amara plugin development and acceptance package.

## Scope

- Owns `amara-local/src/amara_local/`.
- Owns Amara PRD/backlog/research docs under `docs/opus-research/`.
- Owns Amara-specific Opus review evidence under `opus-review/`.
- May read `amara-study` store/catalog outputs.
- Must not treat `amara-research` findings as V1 live execution evidence.

## Read Order

1. `docs/opus-research/HANDOFF.md`
2. `docs/opus-research/v1/PROJECT-BOUNDARIES.md`
3. `docs/opus-research/v1/PRD-v1.md`
4. `docs/opus-research/v1/TASK-BACKLOG-v1.md`
5. `opus-review/2026-06-06-opus-review-index.md`
6. `opus-review/2026-06-06-v1-live-acceptance.md`
7. `opus-review/2026-06-06-v2-r1-backend-abstraction.md`
8. `opus-review/2026-06-06-v2-r2-community-preflight.md`
9. `opus-review/2026-06-06-v2-r3-context-layer.md`
10. `opus-review/2026-06-06-v2-r3-readiness-pack.md`
11. `opus-review/2026-06-06-v2-risk-register.md`

## Current Review Focus

- V1 live acceptance hardening: G1-G8 pack evidence discovery, plan/write-scope boundary checks, dry-run report to dry-run manifest link checks, dry-run/live manifest checks, blocker-free execute manifest checks, screenshot evidence bound to the selected manifest, G3 visual retrieval evidence, G4 KB-to-plan Study provenance linkage, G6 safety checklist evidence, structured G7 seed comparison, concrete G8 blocker details, and CI fail-on-not-ready behavior.
- V2 R1 backend abstraction: official UE5.8 backend adapter, backend router, safety classification, G10 dry-run parity blocker/write-scope checks, G10 backend-preview operation/tool/argument linkage checks, G10 backend-preview write-argument scope checks, G10 declared-vs-classified tool safety reconciliation, and execute preflight blocking for unknown/escape-hatch/destructive tools.
- V2 R2 community preflight: VibeUE/Monolith inventory scaffolding remains read-only and blocked until loopback, disposable-copy, read-only manifest, and known safety-class evidence exist.
- V2 R3 context/readiness: context evidence is a planner side channel only, planner context refs must be backed by supplied ContextEvidence and matching evidence paths when declared, Study-derived skill packs must carry Study provenance plus template/backend mappings, skill-pack `technique_ref` values must be linked through OperationPlan top-level `technique_refs`, blocked context or invalid planner adjunct evidence becomes a readiness policy gap, G11 approval-request blocked operations, blocker lists, trace/shot identity, request id, required-review labels, human-reviewer signature metadata, and markdown audit content must match the report's dangerous operations/blockers and report/manifest identity, including embedded manifest trace/shot consistency, and G9-G11 readiness is generated as a repeatable artifact.
- V2 license/risk governance: StraySpark and UE-MCP are registered as `risk_only`; they can be reviewed as concepts but cannot become code dependencies, enabled backends, or execute backends.

## 2026-06-07 Opus Review Delta

- G11 approval markdown is now treated as bound audit evidence, not a presence-only side artifact.
- The driver writes review metadata into `approval_request.md`: `required_review` and `signature.required_reviewer`.
- V2 readiness rejects approval markdown that does not name the same request id, status, shot id, plan hash, signable hash, required-review label, human reviewer, blocked operation fields, and blocker text as the JSON approval request.
- Review this delta with `opus-review/2026-06-06-v2-r3-readiness-pack.md`; it is part of R3 G11 readiness semantics, not a manual approval bypass.
- Git scope for the Opus handoff commit is `amara-local/` only. Dirty `../amara-research` files remain excluded from this package review.

## Non-Scope For This Review

- Dirty runtime/project files under `../amara-research` are not part of the `amara-local` review or commits.
- `amara-local` backend inventory validation uses the local schema copy at `src/amara_local/backends/backend_inventory.schema.json`; the dirty `../amara-research/backend_inventory.schema.json` file is not required for tests.
- VibeUE and Monolith are not execute-routable backends.
- StraySpark and UE-MCP are not code dependencies and are not execute-routable backends.
- Dangerous tool approval artifacts are audit records only; they do not bypass automatic execute blocking.

## Opus Return Closure

Opus commit `f77996c` added a review report only and rejected the prior engineering state as NOT-READY. The three blocking items are now closed in `amara-local`:

- B1/B2: R3 skill-pack `technique_ref` closure is implemented end to end. `build_operation_plan()` promotes skill-pack `technique_ref` values into top-level `technique_refs` with order-preserving de-duplication, and V2 readiness blocks externally supplied planner evidence when a skill pack is not linked to OperationPlan `technique_refs`.
- B3: backend inventory schema validation no longer depends on the out-of-scope `../amara-research` dirty schema; tests load the local `amara_local.backends` schema copy.
- Additional V1 hardening: G1 rejects supplied plan evidence with writes outside `/Game/AI_Drafts/` or missing `asserted_scope=True`; G2 rejects dry-run reports whose `planned_writes` fail the same boundary check and now requires dry-run report `blockers: []`. G2 also requires `manifest_path` to resolve to a real dry-run manifest file with `mode=dry_run` and `blockers: []`, so an embedded report `manifest` cannot substitute for missing or execute-mode dry-run manifest evidence. G2/G5 require an execute manifest with `blockers: []`, and evidence-root discovery prefers blocker-free execute manifests while binding screenshot evidence to the selected manifest. G3 no longer accepts text-only retrieval evidence; at least one candidate must carry a visual reason, non-empty `score_breakdown.visual`, an existing thumbnail file, and positive three-axis bounds. G4 no longer accepts a bare source-style `technique_ref`; a valid plan must include a Study skill pack with matching `study.technique_card` provenance, source metadata, top-level technique-ref linkage, and a card id that appears in the KB query evidence. Evidence-root discovery now prefers a KB/plan pair whose card ids actually match, so stale but individually valid KB JSON cannot shadow the plan evidence. G6 no longer accepts only pytest/coverage text; it also requires a passed `amara_local.v1_safety_checklist` JSON with write-scope, protected-asset, dry-run-default, local-embedding, no-hardcoded-secret, and no-external-egress checks. G7 no longer accepts bare `{"status":"passed"}` seed evidence, and G8 no longer accepts a generic blocker file with only `connection reset` / `missing tool` text. G8 requires blocker status plus a concrete failure reason, tool or operation context, and argument/parameter context.
- Verification was rerun from `D:\workspace\ue5-niagara\amara-local` after these fixes.

## Verification

```bash
python -m pytest amara-local/src/amara_local/tests -q
python -m pytest -q
```

Latest repository full-suite evidence from `D:\workspace\ue5-niagara`:

```text
python -m pytest -q
467 passed
```
