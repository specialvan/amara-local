# amara-local

Local Amara plugin package.

This package owns the executable Amara local plugin work: `amara_local` Python source, UE/MCP execution adapters, safety gates, templates, dry-run/live driver, rollback, asset retrieval, Study read-only consumption, and Amara V1/V2 planning material.

## Entry Points

- Handoff: `OPUS_REVIEW_HANDOFF.md`
- Source: `src/amara_local/` inside this package (`amara-local/src/amara_local/` from repo root)
- Product/research docs: `docs/opus-research/`
- Opus review evidence: `opus-review/`

## Test

```bash
python -m pytest amara-local/src/amara_local/tests -q
```
