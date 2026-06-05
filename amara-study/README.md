# amara-study

Amara extension knowledge base package.

This package owns Study knowledge production: local source inventory, unpacking, lightweight project/document parsing, video governance, TechniqueCards, SQLite/vector store, asset catalog feeds, audit, and Study acceptance evidence.

## Entry Points

- Handoff: `OPUS_REVIEW_HANDOFF.md`
- Source and Study docs: `study/`
- Opus review evidence: `opus-review/`

## Contract

`amara-study` is a producer. `amara-local` is allowed to read generated store/catalog outputs, but `amara-study` does not execute UE edits.

## Test

```bash
python -m pytest amara-study/study/tests/study -q
```
