# Opus Review - amara_local V2 R2 Community Backend Preflight

Date: 2026-06-06
Executor: Codex
Scope: R2 preflight command support for VibeUE and Monolith without enabling community backend execute routing.

## Result

R2 can now be started safely from `amara-local backend inventory` for the two community candidates. The command writes schema-shaped inventory/probe artifacts for `vibeue` and `monolith`, but reports `blocked` / `E0_UNVERIFIED` until a disposable copy project has a reachable, locally constrained backend.

The shared community preflight now also has an injectable read-only protocol probe contract. Default CLI behavior remains blocked when no protocol probe exists, but tests prove that a loopback reachable backend can be promoted to `E3_READ_ONLY_PROBE` only when the supplied probe returns an object-shaped payload, records non-empty string-shaped `status=read_only_passed`, object-shaped `observed_features` with boolean-shaped feature values, list-shaped tool and read-only operation containers with object-shaped entries and required non-empty string-shaped `name`/`safety_class` fields, includes at least one read-only tool in the local classifier-derived inventory, reconciles declared safety classes against the local classifier, has no unsafe read-path operations, uses operation names that still classify as read-only, names an existing read-only manifest file artifact with non-empty string-shaped `manifest_path` and non-empty string-shaped `status=read_only_passed`, has no malformed status/blocker containers/items, no empty blocker items, no non-empty blockers, and list-shaped manifest read-only operation containers with object-shaped entries and required non-empty string-shaped `name`/`safety_class` fields, and the target project is explicitly marked as a disposable copy.

The CLI exposes this only as an explicit local fixture path: `--community-protocol-probe-fixture <json>`. This does not create a live community protocol client and does not add community backend execution routing; it loads a local JSON payload into the same safety validator used by the lower-level preflight builder. The fixture payload itself must be a JSON object, must name a non-empty string-shaped `manifest_path` that resolves to an existing file, reports a non-empty string-shaped passed read-only probe, omits `blockers` or uses an empty blocker list, rejects non-string or empty status values, rejects non-string or empty status/blocker items, and contains object-shaped `observed_features` with boolean-shaped known feature values plus list-shaped protocol tool, protocol operation, and manifest operation containers with entries carrying required non-empty string-shaped `name`/`safety_class` fields, preventing in-memory, malformed, directory, or blocked probe payloads from being treated as E3 evidence without a captured artifact. When a fixture uses a relative `manifest_path`, the CLI resolves it against the fixture JSON directory before validation so fixture folders can move without depending on the process cwd. Readiness validation also resolves relative manifest paths against the inventory file directory so captured evidence bundles remain portable.

## Files Changed

| Area | Files |
| --- | --- |
| Shared preflight | `src/amara_local/backends/preflight.py` |
| Inventory schema | `src/amara_local/backends/backend_inventory.schema.json`, `src/amara_local/backends/inventory_schema.py` |
| VibeUE candidate | `src/amara_local/backends/vibeue.py` |
| Monolith candidate | `src/amara_local/backends/monolith.py` |
| CLI | `src/amara_local/cli.py` |
| Tests | `src/amara_local/tests/test_backend_inventory.py`, `src/amara_local/tests/test_cli.py` |

## Requirement Mapping

| Requirement | Status | Evidence |
| --- | --- | --- |
| V2-C5 VibeUE read-only spike | Preflight + guarded E3 hook | `backend inventory --backend vibeue` writes blocked inventory and records endpoint/auth/escape-hatch assumptions. An explicit safe local protocol-probe fixture can now promote inventory to E3 only for a disposable project copy with an existing read-only manifest file artifact; no real local VibeUE probe has passed. |
| V2-C6 Monolith read-only spike | Preflight + guarded E3 hook | `backend inventory --backend monolith` writes blocked inventory and enforces loopback-only preflight before TCP probing. The shared E3 promotion path is available only behind the disposable-copy and manifest-artifact guards; no real local Monolith discover/guide probe has passed. |
| G9 Backend Inventory | Partial | Community candidates now have schema-valid blocked inventory paths; execute-enabled backend routing is still only official UE5.8. |
| G10 Backend Parity | Unchanged | `get_backend("vibeue")` remains rejected; community backends are not execute-routable. |
| G11 Escape Hatch Control | Preserved | VibeUE records `execute_python`; Monolith records `console`; neither enters automatic execute. |

## Local Probe Evidence

```bash
python -m amara_local.cli backend inventory --backend vibeue --output outputs\mcp-backends\vibeue\inventory.json --probe-output outputs\mcp-backends\vibeue\read_only_probe.json --uproject D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject --ue-version 5.8 --project-is-copy --captured-at 2026-06-06T12:00:00Z
# probe_status=blocked, evidence_grade=E0_UNVERIFIED
# blocker: vibeue endpoint unreachable: 127.0.0.1:8088

python -m amara_local.cli backend inventory --backend monolith --output outputs\mcp-backends\monolith\inventory.json --probe-output outputs\mcp-backends\monolith\read_only_probe.json --uproject D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject --ue-version 5.8 --project-is-copy --captured-at 2026-06-06T12:00:00Z
# probe_status=blocked, evidence_grade=E0_UNVERIFIED
# blocker: monolith endpoint unreachable: 127.0.0.1:9316
```

## Verification

Latest 2026-06-09 hardening verification:

```bash
python -m pytest src/amara_local/tests/test_backend_risk_registry.py src/amara_local/tests/test_backend_inventory.py src/amara_local/tests/test_backend_router.py src/amara_local/tests/test_v2_readiness_pack.py src/amara_local/tests/test_cli.py -q
# 298 passed

python -m pytest src/amara_local/tests -q
# 518 passed

python -m pytest -q
# 759 passed
```

```bash
python -m pytest src\amara_local\tests\test_cli.py -q -k "backend_inventory_command"
# 5 passed

python -m pytest src/amara_local/tests/test_backend_inventory.py src/amara_local/tests/test_backend_router.py src/amara_local/tests/test_v2_readiness_pack.py src/amara_local/tests/test_cli.py -q
# 105 passed

python -m pytest src/amara_local/tests -q
# 270 passed

@'
import json
from pathlib import Path
import jsonschema
from amara_local.backends.inventory_schema import load_backend_inventory_schema
schema = load_backend_inventory_schema()
for path in ['outputs/mcp-backends/vibeue/inventory.json', 'outputs/mcp-backends/monolith/inventory.json']:
    jsonschema.validate(json.loads(Path(path).read_text(encoding='utf-8')), schema)
    print(f'valid {path}')
'@ | python -
# generated VibeUE and Monolith inventory JSON validated via jsonschema against amara-local's local backend inventory schema

python -m pytest -q
# 270 passed

git diff --check
# exit code 0, no output
```

## Non-Scope

- No VibeUE or Monolith plugin was installed.
- No project content was sent to either backend.
- No community backend is added to `shot apply --backend` or `shot rollback --backend`.
- This is not R2 completion; it is the repeatable preflight path needed before R2 E3 evidence can exist.
