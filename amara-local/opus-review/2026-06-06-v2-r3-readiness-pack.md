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
  - Requires explicitly supplied planner evidence and ContextEvidence artifacts to exist, load as JSON, have object-shaped payloads, and declare `plan_type=amara_local.operation_plan` or `evidence_type=amara_local.context_evidence`; missing artifacts, unreadable JSON, non-object payloads, and wrong artifact types are policy gaps instead of empty side-channel evidence.
  - Summarizes planner-side `asset_primitives` as governed toon/VFX reusable asset evidence, including primitive ids, capabilities, input keys, live UE path-scope gaps, acceptance-image artifact gaps, and policy gaps.
  - Records OperationPlan top-level `technique_refs` in planner evidence and treats each skill-pack `technique_ref` as linked evidence, not an untracked side channel.
  - Requires skill-pack `card_id`, `provenance.card_id`, `technique_ref`, `template_candidates`, and `backend_capabilities` evidence to be strict non-empty strings or lists of non-empty strings; malformed values are policy gaps instead of being string-cast into valid-looking evidence.
  - Requires planner context-ref `source_id`, `status`, `evidence_path`, and `blockers` evidence to be strict non-empty strings or lists of non-empty strings; malformed values are policy gaps instead of being string-cast into context sources, path refs, or blocker text.
  - Requires supplied ContextEvidence `source_id`, `status`, and `blockers` evidence to be strict non-empty strings or lists of non-empty strings and dependency/execute flags to be booleans when supplied; malformed values are policy gaps instead of being string-cast into context-source backing or execute-path separation.
  - Summarizes context evidence source status, blockers, policy gaps, and execute-path separation.
  - Summarizes explicit backend risk registers without making them formal G9-G11 gates.
  - Adds a compact `r3.summary` object and CLI `r3_evidence` summary with planner count, skill-pack count, context-ref count, available/blocked context evidence counts, blocked context sources, context blockers, skill-pack policy gaps, context-ref policy gaps, context-evidence policy gaps, and any context source that incorrectly entered operation-plan dependency or execute-path mode.
  - Context evidence policy violations, blocked context source evidence, unbacked/blocked planner context refs, context-ref evidence path mismatches, and invalid skill-pack provenance/mapping evidence are emitted as `summary.policy_gaps` and make `overall_status=not_ready`, while preserving the G9-G11 gate count.
  - Invalid AssetPrimitive live-asset governance evidence is emitted as `summary.policy_gaps` and makes `overall_status=not_ready` before live execute is attempted.
  - Live AssetPrimitive records must carry a non-empty `inputs` object; R3 evidence and markdown expose the input keys for audit review.
  - Live AssetPrimitive `ue_asset_path`, `preview_level`, and `mrq_preset` values must stay under `/Game/AI_Drafts/` before readiness can pass.
  - Live AssetPrimitive `acceptance_image` values must resolve to existing file artifacts during readiness; missing image artifacts are R3 policy gaps.
  - Evidence discovery treats JSON with `plan_type=amara_local.operation_plan` plus R3 adjuncts, including present-but-malformed `technique_refs`, `skill_packs`, `context_refs`, and `asset_primitives`, as planner evidence; non-string or empty `technique_refs` items are rejected instead of being string-cast into plausible linkage evidence, and JSON with `evidence_type=amara_local.context_evidence` is context evidence. Unrelated JSON under `outputs/` is ignored.
  - Pack construction de-duplicates backend inventory, planner evidence, and context evidence paths before reading artifacts.
  - Adds a `## R3 Planner Evidence` markdown section above raw evidence JSON.
  - Markdown now surfaces AssetPrimitive counts, primitive ids, capabilities, input keys, AssetPrimitive policy gaps, blocked context evidence counts, and blocker text directly above the R3 evidence table, so primitive/context-source failures are visible without inspecting raw JSON.

## Conservative Gate Semantics

- G9 passes only when every supplied enabled backend inventory has:
  - an object-shaped backend inventory JSON payload; non-object JSON payloads surface as readiness gaps instead of parser crashes
  - a non-empty string-shaped `backend_id` matching the local inventory schema pattern `^[a-z0-9_\-]+$`; malformed, empty, or pattern-mismatched values surface as readiness gaps instead of being stringified into plausible backend labels
  - non-empty string-shaped `evidence_grade=E3_READ_ONLY_PROBE`
  - object-shaped `probe` evidence plus non-empty string-shaped `probe.status=read_only_passed` and non-empty string-shaped `probe.manifest_path` when supplied
  - community E3 probe promotion requires an object-shaped protocol payload with non-empty string-shaped `status=read_only_passed` plus an existing read-only manifest file artifact referenced by non-empty string-shaped `manifest_path` with non-empty string-shaped `status=read_only_passed`, no malformed status/blocker containers/items, no empty blocker items, no non-empty manifest-level blockers, object-shaped protocol `observed_features` with boolean-shaped known feature values, list-shaped protocol tool and read-only operation containers plus list-shaped manifest read-only operation containers with object-shaped entries, required non-empty string-shaped protocol tool and operation `name`/`safety_class` fields, and read-only operations whose operation names still classify as read-only under the local safety classifier, not just an in-memory probe payload; non-object protocol payloads, malformed or empty protocol `status`, malformed or empty protocol `manifest_path`, malformed protocol `observed_features`, malformed or empty protocol tool/operation fields, malformed protocol `read_only_operations` containers/items, malformed or empty manifest status, malformed or empty blocker containers/items, malformed `read_only_operations` containers/items, missing or empty operation `name`/`safety_class`, directory manifest artifacts, or protocol-payload/manifest operation field shapes block preflight promotion before inventory can reach E3
  - CLI protocol-probe fixtures resolve relative `manifest_path` values against the fixture JSON directory before preflight validation, keeping fixture-local evidence portable outside the repo cwd
  - readiness-pack consumption independently revalidates that community `probe.manifest_path` is non-empty string-shaped, resolves to an existing file, reports non-empty string-shaped `status=read_only_passed`, carries no malformed status/blocker containers/items, empty blocker items, or non-empty manifest-level blockers, and records list-shaped read-only operation containers with object-shaped entries and required non-empty string-shaped `name`/`safety_class` fields whose operation names still classify as read-only under the local safety classifier, resolving relative paths against the inventory file directory so portable evidence bundles work without absolute paths
  - object-shaped `safety` evidence plus boolean-shaped `safety.classifies_read_write=true`, with supplied safety support fields also requiring boolean shape
  - malformed `safety.escape_hatches` containers, item types, empty items, and enum values surface as readiness gaps instead of string-splitting artifacts
  - `tool_safety_counts.unknown=0`, with community probe counts derived from the local classifier, preflight rejecting declared-vs-classified tool safety mismatches, and malformed count containers, unsupported count keys, null or empty supplied count values, boolean count values, stringified count values, fractional count values, or negative count fields across every standard safety class surfaced as readiness gaps instead of parser crashes or silent defaulting
  - enabled community inventories must include at least one classifier-derived read-only tool count, proving read-only tool inventory evidence exists
  - requested `--enabled-backend` ids must be string-shaped, non-empty, and match the local inventory schema backend id pattern `^[a-z0-9_\-]+$`; malformed, empty, or pattern-mismatched filter entries surface as G9 gaps while preserving valid enabled ids in readiness evidence
  - every requested `--enabled-backend` id has a matching inventory file; otherwise G9 is `partial` with `<missing:<backend_id>>` evidence.
  - built-in risk-only backend ids (`strayspark`, `ue-mcp`) cannot be enabled even when no risk register file is supplied; if requested, G9 is `partial`.
  - any backend listed as `risk_only` by a supplied backend risk register also cannot be enabled; if requested, G9 is `partial`.
  - any supplied backend risk register must validate as risk-only governance evidence, including the exact top-level risk policy statement, string-shaped `captured_at`, non-empty schema-pattern unique `entry.backend_id` values, non-empty review metadata (`display_name`, `reason`, `license.name`, `license.notes`), non-empty string-list `evidence_sources`, `license.commercial_use_requires_review=true`, `execution_policy.automatic_execute_allowed=false`, exact concept-review-only `allowed_actions`, exact computed `summary`, and exact `prohibited_actions` for `code_dependency`, `execute_backend`, `enabled_backend`, `protocol_probe`, and `runtime_import`; invalid register entries make G9 `partial`, and invalid supplied registers do not contribute supplied risk-only backend ids.
  - blocked enabled backend inventories surface valid non-empty list-shaped `probe.blockers` in the G9 gap as `backend_id probe blockers: ...`; malformed inventory-level `probe.blockers` containers, non-string blocker items, or empty blocker items produce explicit G9 gaps.

- G10 passes only with an official backend dry-run or executed compile report containing:
  - `status=dry_run` plus `execute=false`, or `status=executed` plus `execute=true`
  - no report-level blockers when `blockers` is present
  - safe `planned_writes` under `/Game/AI_Drafts/` with asserted scope when `planned_writes` is present
  - `backend_preview.backend_id=official_ue58_mcp`
  - `backend_preview.mode=dry_run_compile`
  - at least one compiled backend call
  - a non-empty report `operations` list with non-empty string-shaped operation `kind`/`tool` values and object-shaped `arguments`
  - no duplicate report operation exact signatures by `kind`, `tool`, and canonical object-shaped `arguments`
  - every compiled backend call containing non-empty string-shaped `kind`, `tool`, `safety_class`, and object-shaped `arguments`
  - no duplicate compiled backend call exact signatures by `kind`, `tool`, and canonical object-shaped `arguments`
  - every report operation covered by one compiled backend call with matching `kind`, `tool`, and canonical object-shaped `arguments`
  - every backend preview call linked to one of the report operations by `kind`, `tool`, and canonical object-shaped `arguments`
  - every asset-write or scene-write backend preview argument that names a write target staying under `/Game/AI_Drafts/`
  - every compiled backend call's declared `safety_class` matching the current `classify_tool(tool)` result
  - no compiled backend call classified as `unknown`, `escape_hatch`, or `destructive`
  - when `execute=true`, passed `mcp_tool_preflight` evidence whose `missing_tools`, `schema_errors`, and `schema_unchecked_tools` are empty list-shaped diagnostic fields with non-empty string items if ever populated, whose `required_tools` is a duplicate-free list of non-empty strings binding bidirectionally to backend preview calls, whose `available_tools` is a duplicate-free list of non-empty strings containing every required tool, whose `available_tool_count` matches the unique available-tools list, and whose complete duplicate-free `schema_fingerprints` cover every required tool without naming unrequired tools and with valid `sha256:<64 hex>` hashes, object-including supported `top_level_type`, `required_keys`, `property_keys`, and `additional_properties` summaries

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
  - any explicitly supplied planner evidence or ContextEvidence artifact is missing, unreadable JSON, not a JSON object, or has the wrong declared artifact type
  - any planner `technique_refs` container is present but not list-shaped
  - any planner `technique_refs` item is not a non-empty string
  - any planner `skill_packs` container is present but not list-shaped
  - any planner skill pack lacks `provenance.kind=study.technique_card`
  - any planner skill-pack `card_id`, `provenance.card_id`, or `technique_ref` value is present but not a non-empty string
  - any planner skill pack lacks template candidates
  - any planner skill-pack `template_candidates` item is not a non-empty string
  - any planner skill pack lacks backend capability mapping
  - any planner skill-pack `backend_capabilities` item is not a non-empty string
  - any planner skill pack declares a `technique_ref` that is missing from OperationPlan top-level `technique_refs`
  - any planner AssetPrimitive is malformed, has a malformed `asset_primitives` container, is `technique_only`, lacks live asset fields, lacks a non-empty `inputs` object, names `ue_asset_path` / `preview_level` / `mrq_preset` outside `/Game/AI_Drafts/`, references an external live asset without source and license-name evidence, or names an `acceptance_image` artifact that cannot be resolved to an existing file
  - any planner `context_refs` container is present but not list-shaped
  - any planner context-ref `source_id`, `status`, or `evidence_path` value is present but not a non-empty string
  - any planner context-ref `blockers` value is present but not a list of non-empty strings
  - any planner context ref names a source without supplied ContextEvidence
  - any planner context ref declares an `evidence_path` that is not supplied in the readiness pack
  - any planner context ref reports `status=blocked`
  - any supplied ContextEvidence `source_id` or `status` value is present but not a non-empty string
  - any supplied ContextEvidence `blockers` value is present but not a list of non-empty strings
  - any supplied ContextEvidence `operation_plan_dependency` or `execute_path` value is present but not a boolean
  - any context evidence source reports `operation_plan_dependency=true`
  - any context evidence source reports `execute_path=true`
  - any context evidence source reports `status=blocked`

## Verification

Latest 2026-06-10 AssetPrimitive malformed-evidence/inputs/path-scope/markdown/artifact, malformed planner adjunct, R3 evidence artifact/type/payload-shape, `technique_refs` shape, skill-pack field-shape, context-ref field-shape, context-evidence field-shape, and package verification:

- `python -m pytest src/amara_local/tests/test_asset_primitives.py src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_unlicensed_external_asset_primitive src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_asset_primitive_without_inputs src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_asset_primitive_outside_ai_drafts src/amara_local/tests/test_planner.py::test_build_operation_plan_preserves_asset_primitives_for_execute_gate src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_invalid_asset_primitive src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_markdown_lists_asset_primitives src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_missing_asset_primitive_acceptance_image src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_asset_primitive_without_inputs src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_asset_primitive_outside_ai_drafts src/amara_local/tests/test_v2_readiness_pack.py::test_discover_v2_readiness_evidence_finds_asset_primitive_planner_only src/amara_local/tests/test_v2_readiness_pack.py::test_discover_v2_readiness_evidence_finds_malformed_asset_primitive_planner -q`
  - Result: `18 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "malformed_skill_pack_planner or malformed_context_ref_planner"`
  - Result: `2 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "malformed_technique_refs_container or non_string_technique_ref_items or malformed_technique_refs_planner"`
  - Result: `3 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "non_string_skill_pack_technique_ref or string_castable_skill_pack_lists or string_castable_skill_pack_card_ids"`
  - Result: `3 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "string_castable_context_ref_scalars or string_castable_context_ref_blockers"`
  - Result: `2 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "malformed_context_evidence_fields or malformed_context_source"`
  - Result: `2 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "non_object_planner_evidence_payload or non_object_context_evidence_payload"`
  - Result: `2 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "missing_planner_evidence_path or unreadable_planner_evidence_json or missing_context_evidence_path or unreadable_context_evidence_json"`
  - Result: `4 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "wrong_type_planner_evidence or wrong_type_context_evidence"`
  - Result: `2 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q`
  - Result: `257 passed`
- `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py src/amara_local/tests/test_cli.py -q`
  - Result: `315 passed`
- `python -m pytest src/amara_local/tests -q`
  - Result: `639 passed`
- `python -m pytest -q`
  - Result: `918 passed`

Latest 2026-06-09 community protocol-payload/non-empty-status/non-empty-file-manifest-path/observed-feature-container-and-boolean/tool-and-operation-container-and-required-field-shape, protocol-tool-and-operation-non-empty-field-shape, manifest/status/blocker/operation-container-and-required-non-empty-field-shape, non-empty backend/evidence-grade-shape, backend-id-pattern, enabled-backend-id shape/pattern, risk-register-policy, risk-register-captured-at shape, risk-register-backend-id shape/pattern, risk-register-backend-id uniqueness, risk-register-review-metadata shape, risk-register-evidence-sources provenance, risk-register-summary exactness, risk-register-commercial-review policy, risk-register-automatic-execute policy, risk-register-allowed-actions exact policy, risk-register-prohibited-action exactness, risk-register-invalid-register exclusion policy, probe/status/manifest-path/blocker-shape and non-empty blocker items, safety-boolean/support-boolean-shape, non-empty escape-hatch-item-shape, count-container/key/range/type/null-empty, inventory parser hardening, and UE5.8 MCP execute duplicate required-tool, `inputSchema` schema-shape, schema-fingerprint emission, schema-fingerprint readiness, schema-fingerprint hash and summary-field validation, schema-fingerprint object-type validation, backend-preview duplicate-call, duplicate-operation, scalar-field, argument object-shape, and bidirectional operation coverage validation, preflight-to-preview tool binding, malformed or duplicate `required_tools` / `available_tools` / `schema_fingerprints` evidence rejection, stale unrequired schema-fingerprint tool rejection, diagnostic-list item-shape rejection, and preflight available-tool consistency hardening verification:

- `python -m pytest src/amara_local/tests/test_backend_risk_registry.py src/amara_local/tests/test_backend_inventory.py src/amara_local/tests/test_backend_router.py src/amara_local/tests/test_v2_readiness_pack.py src/amara_local/tests/test_cli.py -q`
  - Result: `411 passed`
- `python -m pytest src/amara_local/tests -q`
  - Result: `601 passed`
- `python -m pytest -q`
  - Result: `859 passed`

Earlier baseline retained from the initial R3 readiness slice:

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
  - Blocked community preflight inventories remain discoverable under `outputs/mcp-backends/{monolith,vibeue}/inventory.json`, but are not enabled execute backends. The shared community preflight can now promote a backend to E3 only when an explicit read-only protocol probe fixture passes safely, the fixture names an existing blocker-free `read_only_passed` manifest file artifact, recorded operations locally classify as read-only, and the project is marked as a disposable copy. Fixture-local relative manifest paths are normalized before preflight validation. The readiness pack repeats this artifact and classifier check when evaluating enabled community inventories.
  - G10 discovered `outputs/v2-g10-backend-dryrun/official-backend-dryrun-20260606/report.json`.
  - G11 discovered `outputs/v2-g11-escape-hatch/escape-hatch-blocked-20260606/report.json`.
  - G11 approval audit evidence included `outputs/v2-g11-escape-hatch/escape-hatch-blocked-20260606/approval_request.json` and `.md`.
  - R3 planner evidence included `outputs/v2-r3-planner/ink_impact_operation_plan.json`.
  - R3 context evidence included `outputs/v2-r3-context/unreal_api_context_evidence.json` and `outputs/v2-r3-context/gdep_project_context_evidence.json`.

## Remaining R3 Work

- Run real disposable-copy VibeUE/Monolith protocol probes through the new read-only promotion hook; keep both candidates E0 until those probes pass locally. The CLI fixture path is for explicit captured JSON evidence only and is not a live protocol client.
- Add a future manual approval execution path only if product policy explicitly requires it; current implementation records signable approval evidence but never uses it to bypass automatic execute blocking.
