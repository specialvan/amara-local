# amara-local

Local Amara plugin package.

This package owns the executable Amara local plugin work: `amara_local` Python source, UE/MCP execution adapters, safety gates, templates, dry-run/live driver, rollback, asset retrieval, Study read-only consumption, and Amara V1/V2 planning material.

## UE Version Policy

- Active plugin development targets UE5.8 through the official `official_ue58_mcp` backend.
- UE5.7 material is frozen as backup/reference only; do not add new active development, backend inventory, or execution work for UE5.7.
- Historical UE5.7 research may remain cited when explaining Amara's origin or third-party precedent, but implementation and acceptance work should resolve to UE5.8.
- UE5.8 MCP interface pitfalls and toolset discovery rules are tracked in `docs/opus-research/ue58-mcp-adaptation-notes.md`.

## Entry Points

- Handoff: `OPUS_REVIEW_HANDOFF.md`
- Source: `src/amara_local/` inside this package (`amara-local/src/amara_local/` from repo root)
- Product/research docs: `docs/opus-research/`
- Opus review evidence: `opus-review/`

## Test

```bash
python -m pytest amara-local/src/amara_local/tests -q
```
