# OPUS REVIEW HANDOFF - toon research package

Date: 2026-06-06

This is the review entry for `amara-research/toon/`. It is separate from the root MCP backend research package.

## Scope

- Reviews UE5 toon/anime production-line research, local reproduction evidence, and the proposed `amara_local` implementation handoff.
- Treats public studio and vendor cases as production patterns unless the source proves final-frame UE usage.
- Treats local UE evidence as gated proof only for the exact reported capability and boundary.
- Does not claim final toon quality, project-owned visible Niagara, populated Sim Cache playback, or commercial asset clearance.

## Read Order

1. `README.md`
2. `11-research-coverage-and-decision-audit.md`
3. `12-local-environment-probe.md`
4. `15-production-vfx-landing-priority-stack.md`
5. `17-2026-market-pipeline-addendum.md`
6. `07-amara-local-implementation-handoff.md`
7. `source-registry.md`
8. `claim-register.seed.json`

## Follow-Up Review

- Initial Opus review: `../../claude-review/amara-research-toon/2026-06-06/opus-review-toon-research-package.md`
- Response and fixed-gate evidence: `../../claude-review/amara-research-toon/2026-06-06/opus-review-toon-research-package-response.md`
- Closure checklist for second-pass review: `reviews/opus/2026-06-06-toon-review-closure.md`

## Verification

```bash
python toon/validate_toon_package.py
python -m pytest toon/test_validate_toon_package.py -q
python -m json.tool toon/claim-register.seed.json
python -m json.tool toon/vfx_candidate_registry.seed.json
```

## Review Focus

- Confirm every claim evidence ID exists in `source-registry.md`.
- Confirm S17 and S19 remain described as nonblack debug-layer MRQ/hash evidence, not final toon output.
- Confirm S11 remains a C++ wrapper source plus local toolchain blocker, not compiled wrapper evidence.
- Confirm S18A remains proxy/cache governance and Sequencer binding evidence, not real FBX or Alembic import.
- Confirm S18 Data Channel work remains payload/listener contract evidence at the level reported in `ue_ndc_toon_impact_bridge.latest.json`.
- Confirm `amara_local` recommendations are implementable without committing third-party assets.

## 2026-06-07 Validation Delta

- S20 texture-source validation now requires `transparent_pixels` plus consistent alpha pixel totals in PNG metadata, so source PNG/hash evidence cannot drop alpha coverage silently.
- Added a data-level S21 validator for future texture/material adherence manifests. It accepts only outside-Unreal, project-owned source/hash, planned material binding evidence.
- S21 material bindings must mirror the matched source output `image_metadata`; binding-level alpha coverage cannot drift from the source PNG/hash record.
- The S21 validator rejects transparent-source loss, UE Texture2D import overclaims, and UE material-binding overclaims.
- This is validation hardening only. The current package still does not claim UE Texture2D import, material instance binding, rendered-frame quality, or final toon compositing.

## Open Decision For Opus

S20 should stay aligned with the current roadmap language: render-budget manifest and private sample topology review. The removed `impact_slash_timing_bridge` file set is not a current package claim unless a future probe lands with schema, report, script, and claim coverage.
