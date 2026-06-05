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
5. `opus-review/2026-06-05-v1-acceptance.md`

## Verification

```bash
python -m pytest amara-local/src/amara_local/tests -q
python -m pytest -q
```
