# Opus Review - amara_local V2 Risk-Only Backend Register

Date: 2026-06-06
Executor: Codex
Scope: PRD-v2 license and policy exclusion handling for community backends that must not become code dependencies or execute backends.

## Result

`amara-local` now has an explicit backend risk register path for PRD-v2 OUT items:

- `strayspark` is recorded as `risk_only` because the package is docs-locked / license-gated.
- `ue-mcp` is recorded as `risk_only` because the package is BUSL / commercial-license gated.
- Both may be used only for concept and policy review.
- Neither can be selected through the backend router.
- If either is passed as an enabled backend to V2 readiness, G9 becomes `partial` even when no risk register file is supplied.
- `acceptance v2-readiness --evidence-root <outputs>` now discovers backend risk registers automatically when a JSON file declares `register_type=amara_local.backend_risk_register`.
- If a supplied risk register violates the risk-only policy, V2 readiness marks G9 `partial` and keeps the pack `not_ready`.

## Files Changed

| Area | Files |
| --- | --- |
| Risk registry | `src/amara_local/backends/risk_registry.py` |
| Router guard | `src/amara_local/backends/router.py` |
| Readiness evidence | `src/amara_local/acceptance.py` |
| CLI | `src/amara_local/cli.py` |
| Tests | `src/amara_local/tests/test_backend_risk_registry.py`, `src/amara_local/tests/test_v2_readiness_pack.py`, `src/amara_local/tests/test_cli.py` |

## Commands

```bash
python -m amara_local.cli backend risk-register --output outputs/mcp-backends/risk-register.json --captured-at 2026-06-06T18:00:00Z
```

Summary fields:

- `risk_only_backend_ids=["strayspark", "ue-mcp"]`
- `invalid_entries=[]`

```bash
python -m amara_local.cli acceptance v2-readiness --output outputs/V2-readiness-pack-risk-smoke.md --risk-register outputs/mcp-backends/risk-register.json --enabled-backend strayspark
```

Expected behavior:

- G9 is `partial`.
- Gap includes `strayspark is risk_only and cannot be enabled`.
- The pack includes a `## V2 Backend Risk Register` section.

Built-in risk-only behavior:

```bash
python -m amara_local.cli acceptance v2-readiness --output outputs/V2-readiness-pack-built-in-risk-smoke.md --enabled-backend strayspark
```

Expected behavior:

- G9 is `partial`.
- Gap includes `strayspark is risk_only and cannot be enabled` even without a risk register file.

Invalid-register behavior:

```bash
python -m amara_local.cli acceptance v2-readiness --output outputs/V2-readiness-pack-invalid-risk-smoke.md --risk-register outputs/mcp-backends/invalid-risk-register.json --enabled-backend official_ue58_mcp
```

Expected behavior:

- `overall_status=not_ready`.
- G9 is `partial`.
- Gap includes `risk register invalid: ...`.

Evidence-root behavior:

```bash
python -m amara_local.cli acceptance v2-readiness --output outputs/V2-readiness-pack-risk-root-smoke.md --evidence-root outputs
```

Expected behavior:

- `discovered_evidence.risk_register_paths` includes `outputs/mcp-backends/risk-register.json`.
- `risk_evidence.risk_only_backend_ids` includes `strayspark` and `ue-mcp`.

## Verification

- `python -m pytest src/amara_local/tests/test_backend_risk_registry.py -q`
  - Result: `4 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "risk_register or risk_only"`
  - Result: `2 passed, 25 deselected`
- `python -m pytest src/amara_local/tests/test_cli.py -q -k "risk_register"`
  - Result: `2 passed, 44 deselected`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py::test_discover_v2_readiness_evidence_finds_outputs_artifacts -q`
  - Result: `1 passed`
- `python -m pytest src/amara_local/tests/test_cli.py::test_acceptance_v2_readiness_command_can_discover_outputs_evidence -q`
  - Result: `1 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_marks_invalid_risk_register_partial -q`
  - Result: `1 passed`
- `python -m pytest src/amara_local/tests/test_cli.py::test_acceptance_v2_readiness_command_marks_invalid_risk_register_not_ready -q`
  - Result: `1 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_builtin_risk_only_backend_without_register -q`
  - Result: `1 passed`
- `python -m pytest src/amara_local/tests/test_cli.py::test_acceptance_v2_readiness_command_blocks_builtin_risk_only_backend -q`
  - Result: `1 passed`
- `python -m pytest -q`
  - Result: `233 passed`

## Non-Scope

- No StraySpark or UE-MCP package is imported.
- No protocol client is added for either backend.
- No execute routing is added for either backend.
