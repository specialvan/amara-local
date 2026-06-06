# Opus Review Index - amara_local 2026-06-06

Date: 2026-06-06
Executor: Codex
Scope: Current `amara-local` V1/V2 engineering handoff for Opus review.

## Recommended Review Order

1. `OPUS_REVIEW_HANDOFF.md`
2. `opus-review/2026-06-06-v1-live-acceptance.md`
3. `opus-review/2026-06-06-v2-r1-backend-abstraction.md`
4. `opus-review/2026-06-06-v2-r2-community-preflight.md`
5. `opus-review/2026-06-06-v2-r3-context-layer.md`
6. `opus-review/2026-06-06-v2-r3-readiness-pack.md`
7. `opus-review/2026-06-06-v2-risk-register.md`

## Review Questions

- Does V1 G1-G8 live acceptance now require enough real evidence to prevent unsafe-boundary, stale, blocked dry-run/live traces, missing or execute-mode dry-run manifest links, malformed, text-only retrieval, missing-thumbnail retrieval, invalid-bounds retrieval, bare technique-ref knowledge, stale KB/plan discovery, KB/plan card mismatches, thin quality, or thin blocker artifacts from passing?
- Does V2 R1 keep the official UE5.8 MCP backend compatible while adding explicit routing, safety classification, and G10 dry-run parity rejection for blocked reports, incomplete operation evidence, backend-preview calls not linked to report operation kind/tool/arguments, unsafe planned-write evidence, unsafe backend-preview write arguments, unsafe compiled calls, or declared safety classes that do not match the current classifier?
- Does V2 R2 keep VibeUE/Monolith constrained to read-only preflight evidence without enabling execute routing?
- Does V2 R3 preserve context evidence as planner side-channel metadata while requiring planner context refs to be backed by matching ContextEvidence artifacts, requiring skill-pack `technique_ref` values to be linked through OperationPlan top-level `technique_refs`, and treating blocked/invalid adjunct evidence as readiness policy gaps?
- Do G9-G11 readiness semantics stay conservative enough for governance-first promotion, including G11 approval-request blocked operations, blocker lists, trace/shot identity, request id, required-review labels, human-reviewer signature metadata, and markdown audit content matching the report's dangerous operations/blockers, review obligations, and report/manifest identity, including embedded manifest trace/shot consistency?
- Are license-locked backends registered as `risk_only` without code dependency or execute routing?
- Did the post-`f77996c` remediation remove the test dependency on dirty `../amara-research/backend_inventory.schema.json` by using the local `amara-local` schema contract?

## Verification Evidence

```text
python -m pytest -q
467 passed
```

Post-Opus return note: `claude-review/docs/v2/2026-06-06-opus-deep-review.md` is preserved as the rejection snapshot. Current review should use the closure evidence in `OPUS_REVIEW_HANDOFF.md`, including G1/G2 boundary-evidence hardening, G2 dry-run manifest link hardening, G2/G5 blocker-free manifest hardening, G3 visual retrieval hardening, G4 KB-to-plan provenance hardening, G6 safety-checklist hardening, G7 seed evidence hardening, and G8 blocker-detail hardening, plus the updated R2/R3 notes below.

## Explicit Exclusions

- `../amara-research` UE runtime/project dirty files are excluded from this `amara-local` handoff.
- Community backend execution remains disabled.
- StraySpark and UE-MCP remain risk-only concept references, not dependencies or backends.
- Escape-hatch/destructive operations remain blocked automatically.
