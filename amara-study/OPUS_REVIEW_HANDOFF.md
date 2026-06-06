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

## 2026-06-07 Opus Review Delta

- Latest Study-focused code commit: `3e9ad6c fix(study): 拆分 Houdini 可用性与轻量置信度`.
- Houdini lightweight inspection now separates `hython_status`, `trusted_node_graph_available`, `trusted_node_graph_blocker`, and `best_effort_confidence`; Opus should not read hython availability as trusted node-graph evidence.
- `study acceptance-pack` continues to report SG3/SG4 as deferred and SG5 as not yet satisfied; this is the intended boundary while real transcript/OCR/VLM work remains user-authorized only.
- `amara-study` remains a producer package. `amara-local` may read generated store/catalog outputs, but Study does not execute UE edits.

## Verification

```bash
python -m pytest amara-study/study/tests/study -q
python -m study.cli audit --project-root . --json
python -m study.cli acceptance-pack --project-root . --output amara-study\study\outputs\STUDY-acceptance-pack.md --pytest-result "123 passed" --coverage-result "full repo pytest: 467 passed; study package pytest: 123 passed" --json
```

Current evidence snapshot:

```text
python -m pytest amara-study\study\tests\study -q
123 passed

python -m study.cli audit --project-root . --json
status=pass

python -m study.cli acceptance-pack ... --json
evidence_issues=[]
```
