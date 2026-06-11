# UE5.8 MCP Adaptation Notes

Date: 2026-06-10

Sources reviewed: the saved UE5.8 Claude handoff articles under `D:\workspace\ue5-niagara\docs\UE5.8-claude\`, including `UE5 MCP 源码级全拆解：6288 行代码如何把 AI 指令翻译成引擎操作.html`.

## Decision

`amara-local` now adapts to the UE5.8 MCP interface. Do not spend this line of work compiling UE5.8, and do not continue active UE5.7 implementation work. UE5.7 remains backup/reference only.

The correct direction is to use UE5.8's official `ModelContextProtocol` and `ToolsetRegistry` surfaces as the editor-control layer, then keep Amara's governance, dry-run, write-scope, manifest, rollback, and acceptance checks above that layer.

The 2026-06-10 source-level breakdown confirms this should remain a ToolsetRegistry-first integration, not an ad hoc Python/editor-control path. The article traces `POST /mcp` JSON-RPC `tools/call` through `FToolsetRegistryToolAdapter::RunAsync`, `FToolDescriptor::FromString`, and `ToolsetRegistry::ExecuteTool`; tool names such as `PCGToolset.PCGToolset.SpawnGraphInstance` are parsed as `ToolsetName.ToolsetClassName.ToolFunctionName`.

## Startup And Handshake

UE5.8 MCP requires the `ModelContextProtocol` plugin to be enabled in the target `.uproject`.

Known startup commands from the reviewed document:

```text
ModelContextProtocol.StartServer
ModelContextProtocol.GenerateClientConfig ClaudeCode
```

Endpoint is not a hard-coded fact. The reviewed article uses `http://127.0.0.1:8000/mcp`; current `amara-local` defaults to `http://127.0.0.1:8586/mcp`. Adapter code must use configured endpoint discovery, not assume either port globally.

JSON-RPC sequence:

1. `initialize`
2. read `Mcp-Session-Id` from the response headers
3. send `notifications/initialized`
4. call `tools/list` or `tools/call`

`Mcp-Session-Id` becomes invalid after editor restart and may expire after inactivity. The client must surface a clear reinitialize hint when stale-session errors appear.

## Toolset Discovery

Do not hard-code "18 toolsets" or "21 toolsets" as acceptance truth. The user environment may expose 18 callable AI/plugin toolsets, while the reviewed article reported 21. Treat the count as live evidence from `list_toolsets`.

Important UE5.8 MCP toolsets to discover and classify before use:

```text
PCGToolset.PCGToolset
toolset_registry.toolsets.core.scene.SceneTools
toolset_registry.toolsets.core.object.ObjectTools
toolset_registry.toolsets.core.asset.AssetTools
ToolsetRegistry.EditorAppToolset
ProgrammaticToolset.ProgrammaticToolset
NiagaraToolsets.NiagaraToolset_System
NiagaraToolsets.NiagaraToolset_Component
GASToolsets.GASToolset
StateTreeToolset.StateTreeToolset
```

`amara-local backend inventory --backend official_ue58_mcp` should record actual `toolsets`, `toolset_count`, observed important toolsets, and missing important toolsets in `read_only_probe.json`. `inventory.json` stays schema-compatible and should not overclaim toolset availability.

## Interface Pitfalls

PCG graph references must use `Package.AssetName`, for example:

```text
/PCG/SampleContent/SimpleForest/PCGGraphs/SimpleForest.SimpleForest
```

Do not use only:

```text
/PCG/SampleContent/SimpleForest/PCGGraphs/SimpleForest
```

Object property names are UE reflection JSON names, not necessarily C++ names. Examples from the reviewed document:

```text
StaticMesh -> staticMesh
PCGVolume -> pCGVolume
```

Before any `set_properties` call, prefer a read-only property discovery step such as `list_properties`, then copy the exact property names into write operations.

`set_properties` can update UPROPERTY data without refreshing render state. Material overrides may not visually update unless the render state is dirtied. Until a render-dirty path is proven, prefer setting visual overrides during actor creation or another creation-time initialization flow.

`ProgrammaticToolset` payloads may use strict dict wrappers. Generated scripts should validate required keys and use explicit key access instead of relying on `dict.get(key, default)`.

For repeated editor edits, use `ProgrammaticToolset` or a purpose-built batch operation instead of hundreds of separate `tools/call` requests.

For fast scene beautification iteration, planner output must make the intended UE5.8 MCP route explicit:

- Batch asset/scene setup and repeated post-process/material/light/camera tweaks go through a single reviewed `ProgrammaticToolset.ProgrammaticToolset.Execute` operation where practical.
- PCG scene generation goes through `PCGToolset.PCGToolset.SpawnGraphInstance` and `PCGToolset.PCGToolset.ExecuteGraphInstance`, using Package.AssetName graph refs, optional `scene_iteration.pcg.json_params` emitted as the UE reflection `jsonParams` spawn argument, and the UE reflection `pCGVolume` argument for execution. `json_params` / `jsonParams` may be an empty string, but non-empty values must be JSON object strings and any embedded `/Game/` paths must stay under `/Game/AI_Drafts/`. Direct backend-preview PCG spawn calls must use `AI_Draft_` names and exactly three non-bool numbers for `location`, `rotation`, and `scale`; direct backend-preview PCG execute calls must keep `pCGVolume.refPath` under `/Game/AI_Drafts/` with a final actor segment starting `AI_Draft_`. Non-draft spawn names, malformed transforms, and `/Temp` PCG volumes are not acceptable readiness evidence.
- PCG-only scene iteration is the positive automatic execute path: after the official backend loads the UE5.8 adaptation toolset set, `tools/list` preflight must see both PCG tools and the driver may execute those scene-write calls under the normal `/Game/AI_Drafts/` and schema gates. G10 backend parity should accept this fast route without requiring the full Niagara/Sequencer VP chain only when backend-preview evidence contains PCG graph spawning, PCG graph execution, and screenshot capture.
- PCG scene iteration must not pass against placeholder schemas. `tools/list` evidence must expose `SpawnGraphInstance` required keys/properties `graph`, `name`, `transform`, nested `graph.refPath` as `string`, nested `transform.location`, `transform.rotation`, `transform.scale` as `array` values with `number` items, and, when graph params are supplied, an optional top-level `jsonParams` property with `string` type; `ExecuteGraphInstance` must expose required key/property `pCGVolume` plus nested `pCGVolume.refPath` as `string`. Placeholder, shallow, or type-erased PCG schemas and plans that send `pcg_volume` instead of reflected `pCGVolume` must block before any PCG write call. Even when schemas validate, execute preflight must reject PCG payload semantics that would drift away from the UE5.8 route: graph refs must use `Package.AssetName`, spawn names must start with `AI_Draft_`, transform vectors must be exactly three numbers, optional `jsonParams` must match canonical `scene_iteration.pcg.json_params`, non-empty graph params must parse as JSON objects with embedded `/Game/` paths under `/Game/AI_Drafts/`, and execute volume refs must remain under `/Game/AI_Drafts/` with `AI_Draft_` actor names. Planner and R3 readiness must enforce the same PCG spawn-name, canonical `volume_ref`, optional `json_params` payload, and three-number transform invariants before malformed scene-iteration evidence can be treated as ready; legacy `pcg_volume` or `pCGVolume` metadata aliases are not substitutes for `scene_iteration.pcg.volume_ref`. Driver execute preflight must also reject raw scene-iteration plans before loading toolsets or calling `tools/list` when `scene_iteration.pcg` metadata itself violates those graph/name/transform/json_params/volume actor invariants, when PCG work does not contain canonical `scene_iteration.pcg.volume_ref`, exactly one `spawn_pcg_graph_instance` and exactly one `execute_pcg_graph_instance` operation using the exact official PCG tools, JSON-object `arguments`, and `/Game/AI_Drafts/` `write_path`, whose operation arguments no longer match `scene_iteration.pcg.graph`, `name`, `transform`, reflected `jsonParams`, and reflected `pCGVolume`, whose present `rollback.new_actors` is not a list, or whose list-shaped `rollback.new_actors` no longer contains the declared `scene_iteration.pcg.volume_ref`. R3 planner-evidence readiness must mirror this operation/rollback consistency check when a planner artifact includes `operations` or `rollback`, so hand-edited scene-iteration evidence cannot pass review while silently drifting away from the executable PCG route. The official backend compiler must not normalize the legacy `pcg_volume` alias; backend-preview compile errors should be recorded as evidence while the driver still performs MCP preflight, and R3/G10 readiness must reject non-empty `backend_preview.errors`.
- The official backend compiler must apply those PCG checks to both canonical operation kinds and exact MCP tool-name calls. Direct use of `PCGToolset.PCGToolset.SpawnGraphInstance` / `ExecuteGraphInstance` must still route through the typed PCG compilers, not a generic passthrough that can bypass reflected `jsonParams` / `pCGVolume` validation.
- Fast scene beautification may set `scene_iteration.include_standard_chain=false` to skip the default Niagara/Sequencer VP chain and run only scene-iteration operations plus screenshot capture. This keeps iteration focused on Programmatic/PCG writes instead of unrelated template generation.
- PCG scene-iteration rollback is actor-scoped, not asset-scoped. `pcg.name` must start with `AI_Draft_` before `SpawnGraphInstance` is emitted. `volume_ref` is required for `ExecuteGraphInstance`; its final actor segment must match `pcg.name` and start with `AI_Draft_`; the planner records that ref in list-shaped `rollback.new_actors` so controlled rollback can delete only Amara-created draft PCG actors. Execute preflight and R3 readiness must reject non-dict `rollback` containers and present non-list `rollback.new_actors` values before accepting PCG scene-iteration evidence.
- The official UE5.8 backend execute surface must load the UE5.8 adaptation toolset set before `tools/list` preflight, including `PCGToolset.PCGToolset`, `ProgrammaticToolset.ProgrammaticToolset`, and `toolset_registry.toolsets.core.object.ObjectTools`, so scene-generation tools are not dependent on stale default toolset loading.
- Legacy `AssetTools.create_folder` setup remains acceptable for ordinary V1 plans, but scene-iteration plans must not fan out folder/setup edits as separate `AssetTools` calls when a Programmatic batch is supplied.
- `ProgrammaticToolset` remains an escape-hatch class in `amara-local`; routing through it is a planner/backend alignment requirement, not automatic live-execute permission.
- R3 readiness must treat `scene_iteration` as planner evidence: discover it under evidence roots, summarize intended toolsets/modes, surface PCG graph/name/volume refs for audit, and turn malformed Programmatic/PCG refs, malformed PCG `json_params`, or out-of-scope `/Game` paths into policy gaps. When planner evidence includes executable `operations`, `scene_iteration.programmatic_batch.operations` must be a non-empty list of supported fast-beautification DSL operations, the executable Programmatic arguments must pass strict-dict compatibility checks such as rejecting `dict.get(key, default)`, and the batch must be backed by exactly one matching `batch_scene_iteration_programmatic` operation using `ProgrammaticToolset.ProgrammaticToolset.Execute`, preserving the batch operations payload, declaring `requires_review=true`, keeping operation `write_path` and `arguments.context.write_scope` at `/Game/AI_Drafts/`, keeping `arguments.context.mode` aligned with `scene_iteration.mode`, keeping `arguments.context.shot_id` aligned with top-level `shot_id`, and carrying the top-level `programmatic_scene_iteration_review` human-review label. Unsupported operation names such as destructive deletes or arbitrary script execution must block before backend preview, toolset loading, or `tools/list`; official backend dry-run compile must apply the same allowlist before recording Programmatic backend-preview calls, and direct official-backend Programmatic preview of scene-iteration `operations` must also require dict-shaped `arguments.context` with `write_scope == /Game/AI_Drafts/`. Supported operation names must also pass per-operation payload policy: unknown fields such as `script` / `code`, malformed `ensure_folders.paths`, out-of-scope `/Game` paths, malformed common refs/targets/tags/transforms/list payloads, and nested non-scalar `set_post_process.values` are blockers, not opaque Programmatic data.
- R3/G10 cross-evidence readiness must also compare those PCG graph/name/volume refs against the official backend preview calls. A readiness pack that declares a PCG scene iteration in planner evidence must not pass against an unrelated VP-chain backend parity report or a backend preview that lacks matching `SpawnGraphInstance` / `ExecuteGraphInstance` arguments.

Screenshots may be stale when the workstation is locked. Treat screenshots as visual evidence only when freshness is plausible, and corroborate with logs or data when capture freshness is uncertain.

## Implementation Rules

- Read-only inventory may call `list_toolsets`, `tools/list`, safe level/asset/actor queries, and optional screenshot capture.
- Execute mode must treat `tools/list` as a pre-write compatibility gate: the MCP client must expose `tools/list`, required operation tool names must be present exactly once, and each exposed `inputSchema` should be checked for top-level `type: object`, schema-shape validity, required keys, primitive value types, `additionalProperties=false` key mismatches, and `additionalProperties` object-schema value mismatches before the first write `tools/call`. Missing `tools/list`, missing schemas, duplicate required tool records, non-object top-level schema types, malformed `required`/`properties`/`items`/`additionalProperties` containers, malformed property subschemas, or empty/malformed/unsupported JSON `type` declarations are blocker evidence, not best-effort compatibility.
- Execute reports should record a stable hash and short summary for each required tool's exposed `inputSchema` so UE5.8 MCP/toolset drift can be diagnosed from evidence without pasting large schemas into manifests. Fingerprint hashes must be full `sha256:<64 hex>` digests. Valid list-shaped JSON Schema `type` declarations must remain visible in fingerprint summaries instead of being collapsed to an empty type, and readiness evidence must reject empty, unsupported, or non-object fingerprint type summaries while accepting supported lists that include `object`. Fingerprint summaries must also carry list-shaped `required_keys` and `property_keys` values plus an `additional_properties` summary shaped as `true`, `false`, or `null`.
- MCP preflight diagnostic fields (`missing_tools`, `schema_errors`, `schema_unchecked_tools`) must be list-shaped. Passing reports should carry empty lists; if populated, every item must be a non-empty string.
- Official backend preview evidence must keep report operation `kind`/`tool` fields and backend preview call `kind`/`tool`/`safety_class` fields as non-empty strings, and must keep report operation `arguments` and backend preview call `arguments` object-shaped before canonical matching. Missing, list-shaped, null, boolean, or scalar arguments are malformed evidence, even when canonical hashing would otherwise collapse them to the same `{}` digest; malformed scalar identifiers are also malformed evidence even when Python `str()` conversion would otherwise let signatures appear to match. Duplicate report operations or backend preview calls with the same `kind`, `tool`, and canonical object-shaped `arguments` are malformed evidence because linkage checks must prove the exact operation and compiled-call sets, not only set membership. Report operations must also be covered by matching backend preview calls, so stale or uncompiled operations cannot hide in the parity report.
- Readiness evidence for official execute reports must bind MCP preflight `required_tools` bidirectionally to the backend preview calls: `required_tools` must be a duplicate-free list of non-empty strings, every preview call tool must be preflighted, and every required tool in preflight evidence must be backed by a preview call.
- Readiness evidence must also prove those required tools were actually present in `tools/list`: `available_tools` must be a duplicate-free list of non-empty strings, must include every required tool, and `available_tool_count` must match the unique available-tools list.
- `schema_fingerprints` must be duplicate-free by tool name and must not name tools outside `required_tools`, so schema drift evidence cannot silently shadow itself or smuggle stale unrequired tool summaries into passed readiness evidence.
- Loading PCG/Object/Programmatic/GAS/StateTree toolsets is not automatic execute permission.
- Scene-iteration Programmatic batches must still block before toolset loading, `tools/list`, or PCG write calls unless a separate scoped human approval path is implemented.
- Execute preflight must reject hand-edited scene-iteration drift before loading toolsets or calling `tools/list`: executable `operations` must be a list, `scene_iteration` must be a dict, must include `programmatic_batch` or `pcg`, `include_standard_chain` must be boolean when present, and `programmatic_batch` / `pcg` must be dicts when present. Programmatic batch drift must also reject unless `scene_iteration.programmatic_batch.operations` is a non-empty list of supported fast-beautification DSL operations, each operation passes the shared per-op payload policy, Programmatic arguments pass strict-dict compatibility checks such as rejecting `dict.get(key, default)`, exactly one `batch_scene_iteration_programmatic` operation backs the batch, the operation uses `ProgrammaticToolset.ProgrammaticToolset.Execute`, keeps `requires_review=true`, keeps operation `write_path` at `/Game/AI_Drafts/`, keeps `arguments.operations` matched to `scene_iteration.programmatic_batch.operations`, keeps `arguments.context.write_scope` at `/Game/AI_Drafts/`, keeps `arguments.context.mode` aligned with `scene_iteration.mode`, and keeps `arguments.context.shot_id` aligned with the top-level `shot_id`.
- Dangerous-tool approval artifacts for scene-iteration Programmatic batches must carry `programmatic_scene_iteration_review`. If a hand-edited raw plan omits the planner-added top-level label while still declaring `scene_iteration.programmatic_batch`, the driver should infer the label in the approval request while keeping automatic execute blocked.
- Write execution still requires Amara's existing `plan -> dry-run -> execute` gates, `/Game/AI_Drafts/` write scope, protected asset checks, manifest evidence, and blocker handling.
- `ProgrammaticToolset` is an escape/batch capability and must be treated as high-risk until scoped and reviewed.
- UE5.8 MCP live success must be proven by live probe or manifest evidence. Static notes from this document are not live execution proof.
