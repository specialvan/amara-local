# HANDOFF - amara-research

`amara-research` is the Amara research and development方案输入 package.

## Scope

- Owns MCP/community backend research, source registry, backend notes, claim register, schemas, and probe scripts.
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

## Verification

```bash
python -m json.tool amara-research/backend_inventory.schema.json
python -m json.tool amara-research/claim-register.schema.json
python -m json.tool amara-research/claim-register.seed.json
```
