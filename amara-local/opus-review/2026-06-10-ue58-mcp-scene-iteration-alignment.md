# UE5.8 MCP Scene Iteration Alignment

Date: 2026-06-10

## Source Reviewed

`D:\workspace\ue5-niagara\docs\UE5.8-claude\UE5 MCP 源码级全拆解：6288 行代码如何把 AI 指令翻译成引擎操作.html`

## Findings

- UE5.8 MCP should remain the active editor-control direction for `amara-local`.
- The source breakdown traces AI calls through `POST /mcp` JSON-RPC `tools/call`, `FToolsetRegistryToolAdapter::RunAsync`, `FToolDescriptor::FromString`, and `ToolsetRegistry::ExecuteTool`.
- Tool names are resolved as `ToolsetName.ToolsetClassName.ToolFunctionName`; `PCGToolset.PCGToolset.SpawnGraphInstance` is the documented naming pattern.
- `PCGToolset` exposes AI-callable graph operations including `SpawnGraphInstance` and `ExecuteGraphInstance`.
- The article's technical decision table recommends `ProgrammaticToolset + PCGToolset` for batch asset processing and scene generation.

## Implemented

- Added ShotSpec `scene_iteration` preservation in OperationPlan evidence.
- Added planner emission for `ProgrammaticToolset.ProgrammaticToolset.Execute` batch scene/asset iteration operations.
- Added planner emission for `PCGToolset.PCGToolset.SpawnGraphInstance`, including optional `scene_iteration.pcg.json_params` mapped to reflected `jsonParams`; empty strings are allowed, while non-empty graph params must parse as JSON objects and keep embedded `/Game/` paths under `/Game/AI_Drafts/`.
- Added planner emission for `PCGToolset.PCGToolset.ExecuteGraphInstance` using the UE reflection `pCGVolume` argument.
- Scene-iteration plans no longer fan out the initial folder setup through separate `AssetTools.create_folder` calls when a Programmatic batch is supplied.
- Planner guards reject metadata-only `scene_iteration` routes that would suppress setup without declaring Programmatic or PCG work.
- Planner guards now reject PCG graph refs that do not use Package.AssetName.
- Planner guards now reject `/Game` paths embedded in Programmatic batch payloads unless they stay under `/Game/AI_Drafts/`.
- CLI coverage now proves `shot plan` writes scene-iteration OperationPlan evidence and `shot apply --backend official_ue58_mcp` dry-run compiles the scene-iteration route into Programmatic Execute plus PCG Spawn/Execute calls with the expected safety classes.
- Official backend execute setup now loads the UE5.8 adaptation toolset set before `tools/list` preflight, including `PCGToolset.PCGToolset`, `ProgrammaticToolset.ProgrammaticToolset`, and ObjectTools.
- PCG-only scene-iteration CLI execute coverage now proves the positive path: adaptation toolsets are loaded, both PCG tools are visible in `tools/list`, backend-preview calls are `scene_write`, and `SpawnGraphInstance` / `ExecuteGraphInstance` are called before the standard Niagara/Sequencer chain.
- PCG fake-live coverage now exposes schema-specific `tools/list` records for `SpawnGraphInstance` (`graph`, `name`, `transform`, optional `jsonParams`) and `ExecuteGraphInstance` (`pCGVolume`), so tests prove reflected argument drift blocks before writes instead of passing against placeholder schemas.
- Driver execute preflight now rejects placeholder, shallow, or type-erased PCG schemas in production paths as well: PCG spawn must require/define `graph`, `name`, `transform`, nested `graph.refPath` as `string`, nested `transform.location`, `transform.rotation`, `transform.scale` as `array` values with `number` items, and, when used, optional `jsonParams` as `string`; PCG execute must require/define `pCGVolume` plus nested `pCGVolume.refPath` as `string` before writes are allowed.
- Driver execute preflight now also rejects PCG payload semantic drift before writes: spawn graph refs without `Package.AssetName`, spawn names outside `AI_Draft_`, transform vectors that are not exactly three numbers, malformed or out-of-scope `jsonParams`, and execute volume refs outside `/Game/AI_Drafts/` or without `AI_Draft_` actor names.
- Planner and R3 readiness now enforce the same PCG spawn-name, canonical `volume_ref`, optional `json_params`, and transform-vector invariants for scene iteration: `scene_iteration.pcg.name` must start with `AI_Draft_`, `scene_iteration.pcg.volume_ref` must be present without relying on legacy `pcg_volume` / `pCGVolume` metadata aliases, `scene_iteration.pcg.json_params` must be a string when supplied, non-empty values must be JSON object strings whose embedded `/Game/` paths stay under `/Game/AI_Drafts/`, and `location`, `rotation`, and `scale` must each be exactly three non-bool numbers before the plan/evidence is accepted.
- V2 G10 readiness now rejects non-empty `backend_preview.errors`, so CLI dry-run evidence that records official backend compile errors cannot pass backend-parity review.
- Official backend compile now rejects the legacy `pcg_volume` alias rather than normalizing it; CLI backend-preview compile errors are recorded while the driver still emits MCP preflight blocker evidence.
- Official backend compile now routes exact MCP tool-name calls for `PCGToolset.PCGToolset.SpawnGraphInstance` and `PCGToolset.PCGToolset.ExecuteGraphInstance` through the same typed PCG compilers as canonical operation kinds, so direct backend call surfaces cannot bypass reflected `jsonParams` / `pCGVolume` validation.
- Direct official-backend PCG preview now applies scene-iteration payload semantics before recording evidence: spawn calls require `AI_Draft_` names plus three-number `location` / `rotation` / `scale` vectors, and execute calls reject `pCGVolume.refPath` values outside `/Game/AI_Drafts/` or PCG volume actors that do not start with `AI_Draft_`. Non-draft spawn names, malformed transforms, `/Temp`, or non-draft PCG volumes cannot become backend-preview evidence.
- Added explicit fast-iteration mode with `scene_iteration.include_standard_chain=false`; planner skips the default Niagara/Sequencer VP chain, emits scene-iteration operations plus screenshot capture only, narrows planned writes to `/Game/AI_Drafts/`, and avoids rollback claims for uncreated Sequence/Niagara/Report assets.
- G10 backend parity now treats fast PCG scene iteration as its own official UE5.8 MCP route instead of forcing full Niagara/Sequencer VP coverage: backend-preview evidence must contain PCG graph spawning, PCG graph execution, and screenshot capture.
- Added PCG actor rollback evidence for fast scene iteration: `volume_ref.refPath` is required, must point to the same actor as `pcg.name`, that actor must start with `AI_Draft_`, and the planner records the ref in list-shaped `rollback.new_actors` for controlled draft-actor deletion.
- Driver execute preflight now rejects raw scene-iteration plans whose executable `operations` field is not a list and whose outer `scene_iteration` container drifts away from planner/R3 semantics: non-dict `scene_iteration`, missing both `programmatic_batch` and `pcg`, non-bool `include_standard_chain`, non-dict `programmatic_batch`, and non-dict `pcg` all block before toolset loading. It also rejects Programmatic batches whose executable operation drifts away from `scene_iteration.programmatic_batch` (missing/empty/non-list `scene_iteration.programmatic_batch.operations`, strict-dict-incompatible payloads such as `dict.get(key, default)`, missing or duplicate `batch_scene_iteration_programmatic`, wrong tool, missing `requires_review=true`, mismatched batch operations, `write_path` outside `/Game/AI_Drafts/`, or `arguments.context` drift for `write_scope`, `mode`, or `shot_id`). It also rejects plans that declare `scene_iteration.pcg` but carry invalid PCG metadata, including malformed or out-of-scope `json_params`, do not contain canonical `scene_iteration.pcg.volume_ref`, anything other than exactly one PCG spawn and one PCG execute operation with exact `PCGToolset.PCGToolset.SpawnGraphInstance` / `PCGToolset.PCGToolset.ExecuteGraphInstance` tool names, JSON-object `arguments`, and `/Game/AI_Drafts/` `write_path`, whose PCG operation arguments no longer match the planner metadata including reflected `jsonParams`, whose execute operation omits reflected `pCGVolume`, whose `rollback` is not a dict, whose present `rollback.new_actors` is not a list, or whose list-shaped `rollback.new_actors` no longer contains the declared `scene_iteration.pcg.volume_ref`, before loading toolsets or reaching `tools/list`; malformed rollback evidence no longer crashes report/manifest generation.
- Driver coverage now proves scene-iteration Programmatic batches block before toolset loading, `tools/list`, or PCG writes, while still producing dangerous-tool approval evidence.
- Scene-iteration Programmatic batches now use a supported-operation allowlist for the fast-beautification DSL. Planner, driver execute preflight, and R3 readiness reject unsupported op names such as `delete_actor`, so the reviewed `ProgrammaticToolset` route cannot silently turn into destructive actor/asset mutation or arbitrary script execution.
- Official backend compile now applies the same Programmatic DSL allowlist before recording backend-preview calls for `ProgrammaticToolset.ProgrammaticToolset.Execute`, so dry-run evidence cannot bless unsupported scene-iteration batch ops.
- Dangerous-tool approval evidence now infers `programmatic_scene_iteration_review` from `scene_iteration.programmatic_batch` for hand-edited raw plans that omit the planner-added label; this keeps the approval artifact review contract intact without changing the escape-hatch block.
- V2 R3 readiness now treats OperationPlan `scene_iteration` as planner evidence instead of ignoring it as an ungoverned side channel.
- R3 summaries and markdown now expose fast-only scene-iteration count directly, so reviewers can see whether a plan is using the quick PCG/Programmatic iteration route without opening raw JSON.
- Evidence-root discovery now picks up scene-iteration-only and malformed scene-iteration OperationPlan artifacts.
- R3 summaries and markdown now expose scene iteration count, toolsets, modes, PCG graph/name/volume refs, and policy gaps.
- Readiness policy gaps reject Programmatic batch payload paths, PCG volume refs, and PCG `json_params` payload paths outside `/Game/AI_Drafts/`, and reject malformed non-bool `include_standard_chain` evidence.
- Planner now automatically adds `programmatic_scene_iteration_review` when `scene_iteration.programmatic_batch` is present. R3 readiness also rejects hand-edited scene-iteration OperationPlan evidence when executable `operations` drift away from `scene_iteration.programmatic_batch`: missing/empty/non-list or unsupported `scene_iteration.programmatic_batch.operations`, strict-dict-incompatible payloads such as `dict.get(key, default)`, missing or duplicate Programmatic Execute operations, mismatched batch operations payloads, missing review markers, missing `programmatic_scene_iteration_review`, a tool other than `ProgrammaticToolset.ProgrammaticToolset.Execute`, Programmatic operation `write_path` drift, or `arguments.context` drift for `write_scope`, `mode`, or `shot_id` become policy gaps before execute preflight.
- Programmatic fast-beautification DSL policy now validates payload shape, not only operation names. Planner/backend preview/driver execute preflight/R3 all reject unknown top-level fields such as `script` / `code`, malformed `ensure_folders.paths`, out-of-scope `/Game` paths, malformed common refs/targets/tags/transforms/list payloads, and nested non-scalar `set_post_process.values`, so an allowlisted op cannot carry opaque arbitrary Programmatic data.
- Direct official-backend Programmatic preview now rejects scene-iteration `operations` payloads unless `arguments.context` is a dict and `arguments.context.write_scope` is exactly `/Game/AI_Drafts/`, matching the planner/driver/R3 contract before preview evidence is recorded.
- Readiness policy gaps now also reject PCG volume refs whose final actor segment does not match `pcg.name` or does not use the controlled `AI_Draft_` prefix.
- R3 readiness now also rejects hand-edited scene-iteration OperationPlan evidence when executable `operations` or `rollback` drift away from `scene_iteration.pcg`: malformed or out-of-scope canonical `json_params`, missing or duplicate PCG spawn/execute operations, PCG operation tool drift, non-object PCG operation arguments, PCG operation `write_path` drift, mismatched spawn arguments including reflected `jsonParams`, missing or mismatched execute `pCGVolume`, present non-list rollback `new_actors`, and missing rollback `new_actors` coverage become policy gaps before execute preflight.
- R3/G10 cross-evidence readiness now rejects packs where planner evidence declares PCG graph/name/volume refs but the official backend preview does not contain matching PCG SpawnGraphInstance and ExecuteGraphInstance arguments. Fast PCG scene-iteration evidence must be backed by the same PCG backend-preview route, not an unrelated VP-chain report.

## Boundary

This is a planner/backend alignment slice. It does not claim live UE success or production visual quality. `ProgrammaticToolset` remains an `escape_hatch` safety class, so automatic live execute is still blocked until explicit governance approves a scoped Programmatic route.

## Verification

```text
python -m pytest src/amara_local/tests/test_backend_router.py::test_official_backend_loads_ue58_adaptation_toolsets_for_execute_preflight src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_scene_iteration_programmatic_before_loading -q
2 passed

python -m pytest src/amara_local/tests/test_planner.py::test_build_operation_plan_routes_scene_iteration_through_programmatic_and_pcg src/amara_local/tests/test_planner.py::test_build_operation_plan_rejects_scene_iteration_pcg_graph_without_package_asset src/amara_local/tests/test_planner.py::test_build_operation_plan_rejects_scene_iteration_programmatic_path_outside_scope -q
3 passed

python -m pytest src/amara_local/tests/test_cli.py::test_shot_plan_writes_scene_iteration_programmatic_and_pcg_plan src/amara_local/tests/test_cli.py::test_shot_apply_dry_run_compiles_scene_iteration_official_backend_preview -q
2 passed

python -m pytest src/amara_local/tests/test_cli.py::test_shot_apply_execute_pcg_only_scene_iteration_uses_official_backend_router -q
1 passed

python -m pytest src/amara_local/tests/test_planner.py::test_build_operation_plan_can_skip_standard_chain_for_fast_scene_iteration src/amara_local/tests/test_cli.py::test_shot_apply_execute_pcg_only_scene_iteration_uses_official_backend_router src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_malformed_scene_iteration_standard_chain_flag -q
3 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_summarizes_fast_scene_iteration_planner -q
1 passed

python -m pytest src/amara_local/tests/test_planner.py::test_build_operation_plan_can_skip_standard_chain_for_fast_scene_iteration src/amara_local/tests/test_planner.py::test_build_operation_plan_rejects_scene_iteration_pcg_non_draft_volume_ref src/amara_local/tests/test_planner.py::test_build_operation_plan_rejects_scene_iteration_pcg_volume_name_mismatch src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_non_draft_scene_iteration_pcg_actor src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_mismatched_scene_iteration_pcg_actor -q
5 passed

python -m pytest src/amara_local/tests/test_cli.py::test_shot_apply_execute_pcg_only_scene_iteration_uses_official_backend_router src/amara_local/tests/test_cli.py::test_shot_apply_execute_blocks_pcg_execute_argument_schema_drift -q
2 passed

python -m pytest src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_placeholder_pcg_spawn_schema_before_writes src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_placeholder_pcg_execute_schema_before_writes -q
2 passed

python -m pytest src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_placeholder_pcg_spawn_schema_before_writes src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_placeholder_pcg_execute_schema_before_writes src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_shallow_pcg_spawn_transform_schema_before_writes src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_shallow_pcg_spawn_graph_schema_before_writes src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_pcg_spawn_leaf_schema_without_types_before_writes src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_pcg_spawn_graph_without_package_asset_before_writes src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_pcg_spawn_bad_transform_vector_before_writes src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_shallow_pcg_execute_volume_schema_before_writes src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_pcg_execute_volume_refpath_schema_without_type_before_writes src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_pcg_execute_non_draft_volume_before_writes -q
10 passed

python -m pytest src/amara_local/tests/test_planner.py src/amara_local/tests/test_v2_readiness_pack.py -q
281 passed

python -m pytest src/amara_local/tests/test_backend_router.py::test_official_backend_compiles_pcg_execute_operation_with_reflection_arg src/amara_local/tests/test_backend_router.py::test_official_backend_rejects_legacy_pcg_volume_alias src/amara_local/tests/test_cli.py::test_shot_apply_execute_blocks_pcg_execute_argument_schema_drift -q
3 passed

python -m pytest src/amara_local/tests/test_planner.py src/amara_local/tests/test_backend_router.py src/amara_local/tests/test_backend_types.py src/amara_local/tests/test_mcp_client.py -q
70 passed

python -m pytest src/amara_local/tests/test_planner.py src/amara_local/tests/test_backend_router.py src/amara_local/tests/test_backend_types.py src/amara_local/tests/test_mcp_client.py src/amara_local/tests/test_driver.py -q
107 passed

python -m pytest src/amara_local/tests/test_driver.py -q
45 passed

python -m pytest src/amara_local/tests/test_cli.py -q
62 passed

python -m pytest src/amara_local/tests/test_planner.py::test_build_operation_plan_rejects_scene_iteration_pcg_name_without_draft_prefix src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_pcg_spawn_name_without_draft_prefix_before_writes src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_scene_iteration_pcg_name_without_draft_prefix -q
3 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_accepts_g10_fast_pcg_scene_iteration_preview src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_rejects_g10_fast_pcg_scene_iteration_without_execute -q
2 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q
267 passed

python -m pytest src/amara_local/tests/test_planner.py::test_build_operation_plan_rejects_scene_iteration_pcg_without_volume_ref src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_scene_iteration_pcg_without_volume_ref -q
2 passed

python -m pytest src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_scene_iteration_pcg_without_execute_before_loading -q
1 passed

python -m pytest src/amara_local/tests/test_driver.py::test_run_operation_plan_execute_blocks_scene_iteration_pcg_argument_drift_before_loading -q
4 passed

python -m pytest src/amara_local/tests/test_cli.py::test_shot_apply_execute_blocks_pcg_execute_argument_schema_drift -q
1 passed

python -m pytest src/amara_local/tests/test_driver.py -q -k missing_execute_volume
1 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k pcg_plan_drift
17 passed

python -m pytest src/amara_local/tests/test_planner.py -q -k legacy_volume_alias
1 passed

python -m pytest src/amara_local/tests/test_driver.py -q -k legacy_volume_alias
1 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k legacy_volume_alias
1 passed

python -m pytest src/amara_local/tests/test_driver.py -q -k pcg_metadata_drift
6 passed

python -m pytest src/amara_local/tests/test_planner.py -q -k pcg_json_params
4 passed

python -m pytest src/amara_local/tests/test_backend_router.py -q -k pcg_spawn_graph_instance_json_params
4 passed

python -m pytest src/amara_local/tests/test_backend_router.py -q -k "direct_pcg_spawn_tool_json_params or direct_pcg_execute_tool_legacy_volume_alias"
2 passed

python -m pytest src/amara_local/tests/test_backend_router.py -q -k "programmatic_destructive_op"
2 passed

python -m pytest src/amara_local/tests/test_backend_router.py -q
28 passed

python -m pytest src/amara_local/tests/test_mcp_client.py -q -k json_params
2 passed

python -m pytest src/amara_local/tests/test_driver.py -q -k "pcg_metadata_drift or pcg_spawn_json_params_malformed"
9 passed

python -m pytest src/amara_local/tests/test_driver.py -q -k pcg_spawn_json_params_schema
2 passed

python -m pytest src/amara_local/tests/test_driver.py -q -k pcg_argument_drift
5 passed

python -m pytest src/amara_local/tests/test_driver.py -q -k pcg_write_path_drift
2 passed

python -m pytest src/amara_local/tests/test_driver.py -q -k pcg_tool_and_argument_shape_drift
4 passed

python -m pytest src/amara_local/tests/test_driver.py -q -k duplicate_scene_iteration_pcg_operations
2 passed

python -m pytest src/amara_local/tests/test_planner.py::test_build_operation_plan_routes_scene_iteration_through_programmatic_and_pcg src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_scene_iteration_programmatic_without_review_label -q
2 passed

python -m pytest src/amara_local/tests/test_planner.py::test_build_operation_plan_routes_scene_iteration_through_programmatic_and_pcg src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_scene_iteration_programmatic_plan_drift src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_scene_iteration_programmatic_without_review_label src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_blocks_scene_iteration_pcg_plan_drift src/amara_local/tests/test_v2_readiness_pack.py::test_build_v2_readiness_pack_summarizes_fast_scene_iteration_planner -q
27 passed

python -m pytest src/amara_local/tests/test_driver.py -q -k programmatic_plan_drift
20 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k scene_iteration_programmatic_plan_drift
10 passed

python -m pytest src/amara_local/tests/test_driver.py src/amara_local/tests/test_v2_readiness_pack.py -q
395 passed

python -m pytest src/amara_local/tests/test_driver.py -q -k "scene_iteration or escape_hatch"
46 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q
297 passed

python -m pytest src/amara_local/tests/test_driver.py -q
96 passed

python -m pytest src/amara_local/tests/test_planner.py -q
25 passed

python -m pytest src/amara_local/tests/test_planner.py src/amara_local/tests/test_v2_readiness_pack.py -q
321 passed

python -m pytest src/amara_local/tests/test_planner.py src/amara_local/tests/test_driver.py src/amara_local/tests/test_v2_readiness_pack.py -q
417 passed

python -m pytest src/amara_local/tests/test_planner.py src/amara_local/tests/test_backend_router.py src/amara_local/tests/test_mcp_client.py src/amara_local/tests/test_driver.py src/amara_local/tests/test_v2_readiness_pack.py -q
485 passed

python -m pytest src/amara_local/tests -q
775 passed

cd D:\workspace\ue5-niagara
python -m pytest -q
1089 passed

python -m pytest src/amara_local/tests/test_planner.py -q -k bad_ensure_folders_payload
1 passed

python -m pytest src/amara_local/tests/test_backend_router.py -q -k bad_post_process_values
1 passed

python -m pytest src/amara_local/tests/test_backend_router.py -q -k "nested_script_field or bad_post_process_values"
2 passed

python -m pytest src/amara_local/tests/test_backend_router.py -q -k context_write_scope_drift
3 passed

python -m pytest src/amara_local/tests/test_driver.py -q -k bad_post_process_values
1 passed

python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "programmatic_plan_drift and scalar"
1 passed

python -m pytest src/amara_local/tests/test_planner.py src/amara_local/tests/test_backend_router.py src/amara_local/tests/test_mcp_client.py -q
92 passed

python -m pytest src/amara_local/tests/test_driver.py src/amara_local/tests/test_v2_readiness_pack.py -q
397 passed

python -m pytest src/amara_local/tests -q
783 passed

cd D:\workspace\ue5-niagara
python -m pytest -q
1098 passed

python -m pytest src/amara_local/tests/test_backend_router.py -q
33 passed

python -m pytest src/amara_local/tests/test_backend_router.py -q -k "pcg_execute_volume_scope_or_actor_drift or compiles_pcg_execute_operation_with_reflection_arg"
3 passed

python -m pytest src/amara_local/tests/test_backend_router.py -q
35 passed

python -m pytest src/amara_local/tests/test_backend_router.py -q -k "pcg_spawn_name_or_transform_drift or compiles_pcg_spawn_operation_with_graph_ref_guard or pcg_spawn_graph_instance_json_params"
7 passed

python -m pytest src/amara_local/tests/test_backend_router.py -q
37 passed

python -m pytest src/amara_local/tests -q
787 passed

cd D:\workspace\ue5-niagara
python -m pytest -q
1102 passed
```
