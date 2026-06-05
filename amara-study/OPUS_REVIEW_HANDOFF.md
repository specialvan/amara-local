# HANDOFF - amara-study

`amara-study` is the Amara extension knowledge base package.

## Scope

- Owns the `study` Python package under `study/`.
- Owns Study PRD, backlog, implementation notes, tests, and runtime path policy.
- Owns Study-specific Opus review evidence under `opus-review/`.
- Produces local store/catalog outputs for `amara-local` read-only consumption.

## Read Order

1. `study/HANDOFF.md`
2. `study/PRD.md`
3. `study/TASK-BACKLOG.md`
4. `opus-review/SG1-SG9-REVIEW.md`

## Verification

```bash
python -m pytest amara-study/study/tests/study -q
python -m study.cli audit --project-root . --json
```
