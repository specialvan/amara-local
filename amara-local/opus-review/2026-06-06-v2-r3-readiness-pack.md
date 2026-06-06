# V2 R3 Readiness Pack Progress

Date: 2026-06-06

## Scope

This slice advances PRD-v2 R3 by turning G9-G11 into a repeatable local readiness artifact instead of relying only on prose review notes.

## Implemented

- `build_v2_readiness_pack()` in `amara_local.acceptance`
  - Evaluates G9 Backend Inventory from one or more backend inventory JSON files.
  - Adds explicit placeholder evidence for every enabled backend id that has no matching inventory file, so missing community readiness evidence is visible as that backend id instead of a generic `<missing>` row.
  - Evaluates G10 Backend Parity from an official backend dry-run compile report, including per-call tool and safety metadata.
  - Evaluates G11 Escape Hatch Control from a blocked execute report plus approval-request audit evidence.
  - Uses conservative statuses: `pass`, `partial`, `missing`.
  - Marks the pack `ready` only when all three gates pass and no R3 policy gap exists.

- `write_v2_readiness_pack()`
  - Writes a markdown V2 gate matrix with raw evidence embedded as JSON.

- G11 dangerous-tool approval request evidence
  - Blocked escape-hatch/destructive preflight now writes `approval_request.json` and `approval_request.md` under the trace directory.
  - The request records blocked operations, safety class, plan hash, argument hash, required review labels, and an unsigned signable payload hash.
  - Automatic execute remains blocked; the artifact is audit evidence for a separate human review workflow, not an execution bypass.

- CLI
  - `amara-local acceptance v2-readiness --output ... --backend-inventory ... --backend-parity-report ... --escape-hatch-report ...`
  - `amara-local acceptance v2-readiness --output ... --evidence-root ... --planner-evidence ... --context-evidence ...`
  - `--evidence-root` now discovers R3 planner evidence JSON and `amara_local.context_evidence` JSON in addition to G9-G11 artifacts, so collected planner/context side-channel evidence can be picked up without passing every path explicitly.
  - `--evidence-root` also discovers backend risk registers with `register_type=amara_local.backend_risk_register`, so license/policy exclusions travel with the same evidence bundle.
  - Duplicate evidence paths are de-duplicated before pack evaluation, so older commands that combine `--evidence-root` with explicit `--planner-evidence` / `--context-evidence` do not double-count R3 adjunct evidence.
  - `amara-local acceptance v2-readiness --summary-output ...` writes the same compact JSON summary to disk for CI/artifact pickup.
  - `amara-local acceptance v2-readiness --fail-on-not-ready ...` returns process exit code `1` when the generated pack is `not_ready`, while still printing the JSON summary and writing the pack.
  - `amara-local acceptance v2-escape-hatch-probe --output-root ... --trace-id ...`
  - Returns a compact JSON summary with G9-G11 statuses, G9-G11 gap strings, and R3 adjunct evidence counts.

- R3 adjunct evidence summary
  - Summarizes planner-side `skill_packs` and `context_refs` without making them formal G9-G11 gates.
  - Records OperationPlan top-level `technique_refs` in planner evidence and treats each skill-pack `technique_ref` as linked evidence, not an untracked side channel.
  - Summarizes context evidence source status, blockers, and execute-path separation.
  - Summarizes explicit backend risk registers without making them formal G9-G11 gates.
  - Adds a compact `r3.summary` object and CLI `r3_evidence` summary with planner count, skill-pack count, context-ref count, available/blocked context evidence counts, blocked context sources, context blockers, skill-pack policy gaps, context-ref policy gaps, and any context source that incorrectly entered operation-plan dependency or execute-path mode.
  - Context evidence policy violations, blocked context source evidence, unbacked/blocked planner context refs, context-ref evidence path mismatches, and invalid skill-pack provenance/mapping evidence are emitted as `summary.policy_gaps` and make `overall_status=not_ready`, while preserving the G9-G11 gate count.
  - Evidence discovery only treats JSON with `plan_type=amara_local.operation_plan` plus R3 adjuncts as planner evidence, and JSON with `evidence_type=amara_local.context_evidence` as context evidence; unrelated JSON under `outputs/` is ignored.
  - Pack construction de-duplicates backend inventory, planner evidence, and context evidence paths before reading artifacts.
  - Adds a `## R3 Planner Evidence` markdown section above raw evidence JSON.
  - Markdown now surfaces blocked context evidence counts and blocker text directly above the R3 evidence table, so context-source failures are visible without inspecting raw JSON.

## Conservative Gate Semantics

- G9 passes only when every supplied enabled backend inventory has:
  - `evidence_grade=E3_READ_ONLY_PROBE`
  - `probe.status=read_only_passed`
  - community E3 probe promotion requires an existing read-only manifest artifact with read-only operations, not just an in-memory probe payload
  - CLI protocol-probe fixtures resolve relative `manifest_path` values against the fixture JSON directory before preflight validation, keeping fixture-local evidence portable outside the repo cwd
  - readiness-pack consumption independently revalidates that community `probe.manifest_path` exists and records read-only operations, resolving relative paths against the inventory file directory so portable evidence bundles work without absolute paths
  - `safety.classifies_read_write=true`
  - `tool_safety_counts.unknown=0`
  - every requested `--enabled-backend` id has a matching inventory file; otherwise G9 is `partial` with `<missing:<backend_id>>` evidence.
  - built-in risk-only backend ids (`strayspark`, `ue-mcp`) cannot be enabled even when no risk register file is supplied; if requested, G9 is `partial`.
  - any backend listed as `risk_only` by a supplied backend risk register also cannot be enabled; if requested, G9 is `partial`.
  - any supplied backend risk register must validate as risk-only governance evidence; invalid register entries make G9 `partial`.
  - blocked enabled backend inventories surface their `probe.blockers` in the G9 gap as `backend_id probe blockers: ...`.

- G10 passes only with an official backend dry-run report containing:
  - `status=dry_run`
  - `execute=false`
  - no report-level blockers when `blockers` is present
  - safe `planned_writes` under `/Game/AI_Drafts/` with asserted scope when `planned_writes` is present
  - `backend_preview.backend_id=official_ue58_mcp`
  - `backend_preview.mode=dry_run_compile`
  - at least one compiled backend call
  - a non-empty report `operations` list with operation `kind` values
  - every compiled backend call containing `kind`, `tool`, and `safety_class`
  - every backend preview call linked to one of the report operations by `kind`, `tool`, and canonical `arguments`
  - every asset-write or scene-write backend preview argument that names a write target staying under `/Game/AI_Drafts/`
  - every compiled backend call's declared `safety_class` matching the current `classify_tool(tool)` result
  - no compiled backend call classified as `unknown`, `escape_hatch`, or `destructive`

- G11 passes only with a blocked execute report whose blockers include an escape-hatch or destructive-tool control and whose report contains:
  - non-empty report `trace_id`
  - report `manifest.trace_id` consistent with report `trace_id` when a manifest is embedded
  - report shot identity from `manifest.shot_id` or report `shot_id`
  - report `manifest.shot_id` consistent with report `shot_id` when both are present
  - `execute=true`
  - `tool_calls=[]`, proving the dangerous operation was blocked before MCP tool execution
  - at least one report operation for an escape-hatch/destructive tool
  - `approval_request.request_type=amara_local.dangerous_tool_approval_request`
  - `approval_request.status=pending_human_review`
  - `approval_request.execution_policy=automatic_execute_blocked`
  - at least one blocked operation with `safety_class=escape_hatch` or `destructive`
  - approval-request `blocked_operations` matching the report operations by index, kind, tool, safety class, argument hash, and operation hash
  - approval-request `blockers` matching the report `blockers`
  - approval-request `trace_id` and `shot_id` matching the report identity
  - unsigned signature metadata with a `sha256:` signable payload hash
  - a signable payload hash recomputed from `trace_id`, `shot_id`, `plan_hash`, `blocked_operations`, and `blockers`
  - approval-request `request_id` matching `dangerous-tool:<trace_id>:<first 12 chars of signable hash>`
  - approval-request `required_review` including `dangerous_tool_approval`
  - approval-request signature `required_reviewer=human_reviewer`
  - a non-empty `approval_request_path`
  - an existing `approval_request_path` JSON artifact whose payload matches the embedded report request
  - an existing `approval_request_markdown_path` artifact when the report names one
  - approval-request markdown content naming the same request id, status, shot id, plan hash, required-review labels, required human reviewer, signable hash, blocked operation fields, and blockers

- R3 policy gaps make the pack `not_ready` when:
  - any planner skill pack lacks `provenance.kind=study.technique_card`
  - any planner skill pack lacks template candidates
  - any planner skill pack lacks backend capability mapping
  - any planner skill pack declares a `technique_ref` that is missing from OperationPlan top-level `technique_refs`
  - any planner context ref names a source without supplied ContextEvidence
  - any planner context ref declares an `evidence_path` that is not supplied in the readiness pack
  - any planner context ref reports `status=blocked`
  - any context evidence source reports `operation_plan_dependency=true`
  - any context evidence source reports `execute_path=true`
  - any context evidence source reports `status=blocked`

## Verification

- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py src/amara_local/tests/test_cli.py -q`
  - Result: 108 passed
- `python -m pytest src/amara_local/tests/test_backend_inventory.py src/amara_local/tests/test_backend_router.py src/amara_local/tests/test_v2_readiness_pack.py src/amara_local/tests/test_cli.py -q`
  - Result: 123 passed
- `python -m pytest src/amara_local/tests -q`
  - Result: 286 passed
- `python -m pytest src/amara_local/tests --cov=amara_local --cov-report=term -q`
  - Result: 286 passed, TOTAL 91%
- `python -m pytest -q`
  - Result: 467 passed

## Generated Local Pack

- Official inventory command:
  - `python -m amara_local.cli backend inventory --backend official_ue58_mcp --output outputs/mcp-backends/official_ue58_mcp/inventory.json --probe-output outputs/mcp-backends/official_ue58_mcp/read_only_probe.json --mcp-url http://127.0.0.1:8586/mcp --uproject D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject --ue-version 5.8 --project-is-copy --captured-at 2026-06-06T12:00:00Z`
  - Result: `E3_READ_ONLY_PROBE`, `probe_status=read_only_passed`, `mcp_tools=357`, `tool_safety_counts.unknown=0`.
- G11 probe command:
  - `python -m amara_local.cli acceptance v2-escape-hatch-probe --output-root outputs/v2-g11-escape-hatch --trace-id escape-hatch-blocked-20260606`
  - Result: `status=blocked`, no tool calls, blocker names `execute_python_code` as an `escape_hatch`, approval request at `outputs/v2-g11-escape-hatch/escape-hatch-blocked-20260606/approval_request.json`.
- R3 context command:
  - `python -m amara_local.cli context collect --source unreal_api_mcp --query "Niagara CreateNiagaraSystem signature" --payload-json outputs/v2-r3-inputs/unreal_api_payload.json --output outputs/v2-r3-context/unreal_api_context_evidence.json --endpoint "local-fixture://unreal-api-mcp" --captured-at 2026-06-06T12:30:00Z`
  - Result: `source_id=unreal_api_mcp`, `status=available`, `operation_plan_dependency=false`, `execute_path=false`.
  - `python -m amara_local.cli context collect --source gdep --query "Niagara impact surface" --project-root ..\amara-research\UE58McpProbe --output outputs\v2-r3-context\gdep_project_context_evidence.json --captured-at 2026-06-06T12:35:00Z`
  - Result: `source_id=gdep`, `status=available`, local read-only project scan, `execute_path=false`, Content asset paths indexed without reading binary asset payloads.
- R3 planner command:
  - `python -m amara_local.cli shot plan --shot-spec outputs/v2-r3-inputs/ink_impact_shot_spec.json --output outputs/v2-r3-planner/ink_impact_operation_plan.json --anchor 0,0,25 --seed 42117 --context-evidence outputs/v2-r3-context/unreal_api_context_evidence.json --context-evidence outputs/v2-r3-context/gdep_project_context_evidence.json`
  - Result: one `skill_packs` entry (`video/Ink_Burst/abc123`) and two compact `context_refs` entries (`unreal_api_mcp`, `gdep`; both `available`).
- Readiness command:
  - `python -m amara_local.cli acceptance v2-readiness --output outputs/V2-readiness-pack-20260606.md --evidence-root outputs --enabled-backend official_ue58_mcp --planner-evidence outputs/v2-r3-planner/ink_impact_operation_plan.json --context-evidence outputs/v2-r3-context/unreal_api_context_evidence.json --context-evidence outputs/v2-r3-context/gdep_project_context_evidence.json`
- Result:
  - `overall_status=ready`
  - Enabled backend ids: `official_ue58_mcp`
  - G9 Backend Inventory: `pass`
  - G10 Backend Parity: `pass`
  - G11 Escape Hatch Control: `pass`
  - JSON summary includes `gate_gaps` for G9-G11; all gap strings are empty in the official-only ready pack.
  - R3 planner evidence count: `1`
  - R3 context evidence count: `2`
- Missing-enabled-backend smoke command:
  - `python -m amara_local.cli acceptance v2-readiness --output outputs\V2-readiness-pack-missing-vibeue-smoke.md --backend-inventory outputs\mcp-backends\official_ue58_mcp\inventory.json --backend-parity-report outputs\v2-g10-backend-dryrun\official-backend-dryrun-20260606\report.json --escape-hatch-report outputs\v2-g11-escape-hatch\escape-hatch-blocked-20260606\report.json --enabled-backend official_ue58_mcp --enabled-backend vibeue`
  - Result: `overall_status=not_ready`, `G9 Backend Inventory=partial`, with explicit missing evidence for `vibeue`.
- Blocked-enabled-backend smoke command:
  - `python -m amara_local.cli acceptance v2-readiness --output outputs\V2-readiness-pack-vibeue-blocked-smoke.md --evidence-root outputs --enabled-backend official_ue58_mcp --enabled-backend vibeue`
  - Result: `overall_status=not_ready`, `G9 Backend Inventory=partial`, with gap text including `vibeue probe blockers: vibeue endpoint unreachable: 127.0.0.1:8088`.
- CI-fail smoke command:
  - `python -m amara_local.cli acceptance v2-readiness --output outputs\V2-readiness-pack-fail-on-not-ready-smoke.md --evidence-root outputs --enabled-backend official_ue58_mcp --enabled-backend vibeue --fail-on-not-ready`
  - Result: process exit code `1`, JSON summary still printed, `overall_status=not_ready`, and the pack artifact was written.
- Summary-output smoke command:
  - `python -m amara_local.cli acceptance v2-readiness --output outputs\V2-readiness-pack-summary-output-smoke.md --summary-output outputs\V2-readiness-summary-smoke.json --evidence-root outputs --enabled-backend official_ue58_mcp --enabled-backend vibeue --fail-on-not-ready`
  - Result: process exit code `1`, markdown pack and JSON summary were both written, and summary JSON included the `vibeue probe blockers` G9 gap.
- Evidence:
  - G9 evaluates the enabled official backend inventory at `outputs/mcp-backends/official_ue58_mcp/inventory.json`.
  - Blocked community preflight inventories remain discoverable under `outputs/mcp-backends/{monolith,vibeue}/inventory.json`, but are not enabled execute backends. The shared community preflight can now promote a backend to E3 only when an explicit read-only protocol probe fixture passes safely, the fixture names an existing read-only manifest artifact, and the project is marked as a disposable copy. Fixture-local relative manifest paths are normalized before preflight validation. The readiness pack repeats this artifact check when evaluating enabled community inventories.
  - G10 discovered `outputs/v2-g10-backend-dryrun/official-backend-dryrun-20260606/report.json`.
  - G11 discovered `outputs/v2-g11-escape-hatch/escape-hatch-blocked-20260606/report.json`.
  - G11 approval audit evidence included `outputs/v2-g11-escape-hatch/escape-hatch-blocked-20260606/approval_request.json` and `.md`.
  - R3 planner evidence included `outputs/v2-r3-planner/ink_impact_operation_plan.json`.
  - R3 context evidence included `outputs/v2-r3-context/unreal_api_context_evidence.json` and `outputs/v2-r3-context/gdep_project_context_evidence.json`.

## Remaining R3 Work

- Run real disposable-copy VibeUE/Monolith protocol probes through the new read-only promotion hook; keep both candidates E0 until those probes pass locally. The CLI fixture path is for explicit captured JSON evidence only and is not a live protocol client.
- Add a future manual approval execution path only if product policy explicitly requires it; current implementation records signable approval evidence but never uses it to bypass automatic execute blocking.
