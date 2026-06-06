# HANDOFF - amara-research

`amara-research` is the Amara research and development方案输入 package.

## Scope

- Owns MCP/community backend research, source registry, backend notes, claim register, schemas, and probe scripts.
- Owns the separate `toon/` UE5 toon/anime production-line research package and its local reproduction evidence handoff.
- Feeds `amara-local` V2/R0 backend planning.
- Does not implement the local plugin and does not count as `amara-local` V1 live execution proof.

## Read Order

1. `README.md`
2. `00-research-methodology.md`
3. `01-community-map.md`
4. `02-amara-fit-gap.md`
5. `03-adoption-roadmap.md`
6. `04-selection-scorecard.md`
7. `opus-review/2026-06-05-research-package-review.md`

For the toon/anime production-line package, read:

1. `toon/OPUS_REVIEW_HANDOFF.md`
2. `toon/README.md`
3. `toon/11-research-coverage-and-decision-audit.md`
4. `toon/12-local-environment-probe.md`
5. `toon/15-production-vfx-landing-priority-stack.md`
6. `toon/17-2026-market-pipeline-addendum.md`
7. `toon/07-amara-local-implementation-handoff.md`

For the Opus follow-up response, read:

1. `../claude-review/amara-research-toon/2026-06-06/opus-review-toon-research-package.md`
2. `../claude-review/amara-research-toon/2026-06-06/opus-review-toon-research-package-response.md`
3. `toon/reviews/opus/2026-06-06-toon-review-closure.md`

## Verification

```bash
python -m json.tool amara-research/backend_inventory.schema.json
python -m json.tool amara-research/claim-register.schema.json
python -m json.tool amara-research/claim-register.seed.json
python amara-research/toon/validate_toon_package.py
python -m pytest amara-research/toon/test_validate_toon_package.py -q
```
