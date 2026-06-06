# Opus Review - amara_local V2 R1 Backend Abstraction

Date: 2026-06-06
Executor: Codex
Scope: V2 R1 backend abstraction, official UE5.8 adapter parity, explicit backend routing, inventory safety classification, and execute safety preflight.

## Result

V2 R1 is implemented as an additive backend layer. V1 shot planning/apply behavior remains compatible, while `shot apply` and `shot rollback` can explicitly route execute mode through `official_ue58_mcp`.

## Files Changed

| Area | Files |
| --- | --- |
| Backend types | `src/amara_local/backends/types.py` |
| Official adapter | `src/amara_local/backends/official_ue58.py` |
| Router | `src/amara_local/backends/router.py` |
| CLI parity | `src/amara_local/cli.py` |
| Execute safety | `src/amara_local/driver.py` |
| Tests | `src/amara_local/tests/test_backend_types.py`, `src/amara_local/tests/test_backend_router.py`, `src/amara_local/tests/test_cli.py`, `src/amara_local/tests/test_driver.py`, `src/amara_local/tests/test_amara_acceptance_pack.py`, `src/amara_local/tests/test_backend_inventory.py` |
| Review evidence | `opus-review/2026-06-06-v2-r1-backend-abstraction.md` |

## V2 Requirement Mapping

| Requirement | Status | Evidence |
| --- | --- | --- |
| V2-C1 backend abstraction | Pass for R1 | `UEBackend` protocol, `BackendCall`, and `ToolSafetyClass` added in `backends/types.py`. |
| V2-C2 official backend adapter | Pass for R1 | `OfficialUE58Backend` wraps `MCPClient`, exposes initialize/inventory/classify/compile/call, and preserves driver-compatible `load_recommended_toolsets` / `call_tool`. |
| V2-C3 backend inventory | Partial/pass for official backend | Official inventory now records `tool_safety_counts`, `classifies_read_write`, and normalized escape-hatch categories while keeping schema validation green. |
| V2-C4 safety class | Pass for R1/R1.1 | Classification exists for read-only, scene-write, asset-write, destructive, escape-hatch, and unknown tools. Driver preflight blocks unknown, escape-hatch, and arbitrary destructive calls before loading toolsets. |
| G9 backend inventory | Partial/pass for official backend | `official_ue58_mcp` has schema-valid read-only inventory with safety classification. VibeUE and Monolith E3 inventories remain R2 work. |
| G10 backend parity | Pass for official backend | CLI dry-run and execute paths can use `--backend official_ue58_mcp`; dry-run compiles OperationPlan through the adapter without connecting to MCP, execute preserves the V1 operation result surface. Readiness now rejects incomplete operation evidence, backend-preview calls not linked to report operation kind/tool/arguments, unsafe backend-preview write arguments, compiled-call safety labels that do not match the current tool classifier, and community execute backends. |
| G11 escape hatch control | Partial/pass for local driver | `execute_python_code` and similar tools classify as `escape_hatch` and are blocked before automatic execute. Arbitrary destructive tools are also blocked; generated rollback delete operations remain the controlled exception under draft-scope validation. |

## G10 Dry-Run Evidence

```bash
python -m amara_local.cli shot apply --plan ..\outputs\amara-live-g5\plan_live_g5_20260605.json --output-root outputs\v2-g10-backend-dryrun --trace-id official-backend-dryrun-20260606 --backend official_ue58_mcp --mcp-url http://127.0.0.1:8586/mcp
# status=dry_run, execute=false, tool_calls=[]
# backend_preview.backend_id=official_ue58_mcp
# backend_preview.mode=dry_run_compile
# backend_preview.calls=14
```

Artifact: `outputs/v2-g10-backend-dryrun/official-backend-dryrun-20260606/report.json` (ignored runtime evidence).

## Verification

```bash
python -m pytest src\amara_local\tests -q
# 281 passed in 2.21s

python -m pytest src\amara_local\tests --cov=amara_local --cov-report=term -q
# 281 passed in 4.59s, TOTAL 91%

python -m pytest -q
# 461 passed in 4.34s

git diff --check
# exit code 0, no output
```

## Explicit Non-Scope

- VibeUE is not implemented in R1; `get_backend("vibeue")` raises `ValueError`.
- Monolith is not implemented in R1.
- Backend inventory classification remains read-only/probe-oriented and is not promoted to write/execute evidence in this slice.
- Full G11 manual approval execution remains open by policy: blocked calls are prevented and signable approval-request audit artifacts are recorded, but no approval artifact bypasses automatic execute blocking.
