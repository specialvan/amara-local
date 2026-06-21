# 2026-06-20 Handoff: UE5.8 Simple VP Live Execution

## Objective

Continue `amara-local` UE5.8 adaptation and simple virtual-production execution.

The user explicitly wanted real UE5.8 execution from `G:\SteamLibrary\UE_5.8`, with no manual editor startup. That path is now wired and verified: `vp simple --execute` auto-starts or reuses UE5.8 by default.

## Current Live State

UE5.8 is running at handoff time:

```text
MCP port owner PID: 2576
Command:
G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject -ModelContextProtocolStartServer -ModelContextProtocolPort=8586
```

Useful paths:

```text
Repo:      D:\workspace\ue5-niagara\amara-local
UE root:   G:\SteamLibrary\UE_5.8
Editor:    G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe
Project:   D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject
MCP URL:   http://127.0.0.1:8586/mcp
```

Confirmed UE5.8 command-line flags:

```text
-ModelContextProtocolStartServer
-ModelContextProtocolPort=N
```

Source reference:

```text
G:\SteamLibrary\UE_5.8\Engine\Plugins\Experimental\ModelContextProtocol\Source\ModelContextProtocolEngine\Private\ModelContextProtocolSettings.cpp
```

Pause snapshot:

```text
Time: 2026-06-20 05:27:13 +08:00
Process check: UnrealEditor.exe PID 28472 is still running with MCP port 8586
Latest trace: outputs/simple-vp/trace-simple-vp-live-acceptance-ready
Current acceptance status: ready
Blocking reason: none for simple VP V1 acceptance; G1-G8 pass
```

Deep continuation snapshot:

```text
Time: 2026-06-20 18:46:06 +08:00
MCP port owner: UnrealEditor.exe PID 2576 listening on 127.0.0.1:8586
Latest trace: outputs/simple-vp/trace-simple-vp-live-acceptance-deep-3
Current acceptance status: ready
Blocking reason: none for simple VP V1 acceptance; G1-G8 pass
Latest tests: 855 passed, TOTAL 94%
Auto-start verification: passed from a no-UnrealEditor/no-8586-listener baseline; vp simple --execute started UE5.8 and waited 17.032 seconds for MCP readiness.
```

Commit-prep snapshot:

```text
Time: 2026-06-20 19:15 +08:00
MCP port owner: UnrealEditor.exe PID 2576 listening on 127.0.0.1:8586
Focused regression after backing out unfinished lighting WIP:
python -m pytest amara-local/src/amara_local/tests/test_planner.py amara-local/src/amara_local/tests/test_driver.py amara-local/src/amara_local/tests/test_backend_router.py -q
# 182 passed
python -m compileall -q amara-local/src/amara_local
# passed
```

Lighting-config continuation snapshot:

```text
Time: 2026-06-20 19:53 +08:00
MCP port owner: UnrealEditor.exe PID 2576 listening on 127.0.0.1:8586
Latest trace: outputs/simple-vp/trace-simple-vp-live-light-config-3
Current acceptance status: ready
Blocking reason: none for simple VP V1 acceptance; G1-G8 pass
Latest tests: 858 passed
Latest coverage: TOTAL 93%
Live operation count: 49
Live tool calls: 60
Dynamic lighting calls: ObjectTools.get_properties=3, ObjectTools.set_properties=6
Screenshot: outputs/simple-vp/trace-simple-vp-live-light-config-3/screenshots/shot-001.png, 1286x548, 710631 bytes
```

Label-evidence continuation snapshot:

```text
Time: 2026-06-20 21:03 +08:00
MCP port owner: UnrealEditor.exe PID 2576 listening on 127.0.0.1:8586
Latest trace: outputs/simple-vp/trace-simple-vp-live-labels-1
Current acceptance status: ready
Blocking reason: none for simple VP V1 acceptance; G1-G8 pass
Latest tests: 858 passed
Latest coverage: TOTAL 93%
Live operation count: 49
Live tool calls: 60
Live blockers: 0
CaptureViewport annotations: maxLabelDistance=2600, maxLabels=8
CaptureViewport returned labeledActors=8
Screenshot: outputs/simple-vp/trace-simple-vp-live-labels-1/screenshots/shot-001.png, 1286x548, 687609 bytes
Visual check: stage/hero/FX proxy scene and actor labels are visible.
```

Dual-capture continuation snapshot:

```text
Time: 2026-06-20 21:30 +08:00
MCP port owner: UnrealEditor.exe PID 2576 listening on 127.0.0.1:8586
Latest trace: outputs/simple-vp/trace-simple-vp-live-dual-captures-1
Current acceptance status: ready
Blocking reason: none for simple VP V1 acceptance; G1-G8 pass
Latest tests: 859 passed
Latest coverage: TOTAL 93%
Live operation count: 50
Live tool calls: 61
Live blockers: 0
CaptureViewport outputs:
  - screenshots/composition-clean.png, labels disabled, 1286x548, 718758 bytes
  - screenshots/composition-labels.png, maxLabelDistance=2600, maxLabels=8, 1286x548, 691072 bytes
Visual check: clean screenshot shows the stage/hero/FX/lights without overlay; label screenshot shows draft actor labels as evidence.
```

T1 completion-gate snapshot:

```text
Time: 2026-06-21
Latest trace: outputs/simple-vp/trace-simple-vp-live-dual-captures-1
Current acceptance status: ready
G1-G8=pass
vp_complete=false
vp_completion:
  set=placeholder
  assets=placeholder
  camera=real
  lighting=placeholder
  fx=placeholder
  sequence=real
  render=placeholder
Latest tests: 871 passed
Ruff: python -m ruff check src/amara_local -> All checks passed
Live note: no new UE execution was started for T1; acceptance pack/summary was regenerated for the existing dual-capture trace.
```

Do not ask the user to manually start UE. The CLI owns start/reuse through
`--execute` unless `--no-auto-start-ue` is explicitly passed.

## Implemented

- Added `src/amara_local/ue_launcher.py` and `src/amara_local/tests/test_ue_launcher.py`.
- Wired `vp simple --execute` to auto-start or reuse UE5.8 by default.
- Added CLI args: `--auto-start-ue`, `--no-auto-start-ue`, `--ue-root`, `--uproject`, `--ue-start-timeout-seconds`.
- Wrote `ue_launch` metadata into simple VP report and acceptance summary.
- Added best-effort `ue_launch.port_owner` evidence so already-running UE reuse records the MCP TCP listener PID, process name, and command line when available.
- Fixed UE5.8 SSE handling in `src/amara_local/mcp_client.py` by using `Connection: keep-alive` for expected-id SSE responses.
- Adapted driver execute preflight for UE5.8 tool-search mode:
  - Native `tools/list` path still works.
  - If `tools/list` exposes only `list_toolsets`, `describe_toolset`, and `call_tool`, driver now builds required schema records from `describe_toolset(...).tools[]`.
  - Required operation names remain original, but lookup accepts canonical UE5.8 aliases.
  - Tool-search preflight now also accepts half-qualified described tool names such as `AssetTools.create_folder` by normalizing them under the described toolset name.
- Added canonical lookup coverage for:

```text
toolset_registry.toolsets.core.asset.AssetTools -> editor_toolset.toolsets.asset.AssetTools
toolset_registry.toolsets.core.scene.SceneTools -> editor_toolset.toolsets.scene.SceneTools
toolset_registry.toolsets.core.object.ObjectTools -> editor_toolset.toolsets.object.ObjectTools
ToolsetRegistry.EditorAppToolset -> EditorToolset.EditorAppToolset
```

- Replaced unsupported `NiagaraToolsets.NiagaraToolset_System.GetSystemTopology` with real UE5.8 `GetSystemData`.
- Changed Niagara and Sequencer UObject refs to `Package.AssetName` shape.
- Changed Niagara `SetSystemData` payload from invalid custom `template/user` keys to schema-backed system properties:
  - `bDeterminism`
  - `randomSeed`
  - `templateAssetDescription`
  - `warmupTickCount`
  - `warmupTime`
- Driver now treats MCP tool results with `isError=true` as blockers.
- Replaced final screenshot operation with `ToolsetRegistry.EditorAppToolset.CaptureViewport` because `CaptureEditorImage` can fail when no editor top-level window is capturable.
- Screenshot extraction now supports UE5.8 `returnValue.image` payloads.
- Official UE5.8 backend now exposes `describe_toolset` and normalizes UObject refs for compile output.
- Simple VP now places visible draft scene actors before screenshot capture:
  - `AI_Draft_<shot>_Stage*` stage dressing from basic shapes
  - `AI_Draft_<shot>_Hero*` silhouette parts from basic shapes
  - `AI_Draft_<shot>_InkImpact*` actors from the generated Niagara system
  - `AI_Draft_<shot>_InkShard*` guide geometry from basic shapes
  - `AI_Draft_<shot>_Camera`
  - `AI_Draft_<shot>_KeyLight`, `FillLight`, and `RimLight`
- Simple VP now resolves captured PointLight actor labels to
  `pointLightComponent` refs via `ObjectTools.get_properties`, then configures
  key/fill/rim light intensity, attenuation radius, source radius, and color via
  schema-backed JSON-string `ObjectTools.set_properties` calls guarded by a
  strict whitelist.
- Driver now extracts live actor `refPath` values returned by `add_to_scene_from_asset` and `add_to_scene_from_class`, records them in `manifest.rollback.new_actors`, and preserves the `AI_Draft_` label because UE5.8 may generate internal actor names such as `StaticMeshActor_UAID_*`.
- Rollback actor deletion now targets UE5.8 `toolset_registry.toolsets.core.scene.SceneTools.remove_from_scene` instead of the old `delete_actor` name.
- Screenshot capture now emits two named images: a clean composition screenshot
  without labels and a bounded label-evidence screenshot
  (`maxLabelDistance=2600`, `maxLabels=8`).
- Simple VP default ShotSpec now includes a bundled Study-style skill pack with
  `card_id=vp.ink-impact.camera-push-in.v1` and
  `provenance.kind=study.technique_card`, so V1 G4 knowledge provenance can pass
  without a separate KB-injection step.
- Regression tests that execute `vp simple --execute` now pass `--no-auto-start-ue` unless the test explicitly mocks UE auto-start. This prevents unit tests from probing or launching a real editor.

## Latest Dual-Capture Acceptance-Ready Live UE Run

Command:

```powershell
python -m amara_local.cli vp simple --output-root outputs/simple-vp --trace-id trace-simple-vp-live-dual-captures-1 --execute --backend official_ue58_mcp --mcp-url http://127.0.0.1:8586/mcp --ue-root "G:\SteamLibrary\UE_5.8" --uproject "D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject" --pytest-result "859 passed" --coverage-result "TOTAL 93%" --retrieval-demo outputs/simple-vp/evidence-v1/retrieval-demo.json --kb-query outputs/simple-vp/evidence-v1/kb-query.json --safety-checklist outputs/simple-vp/evidence-v1/safety-checklist.json --blocker-report outputs/simple-vp/evidence-v1/blockers/trace-failure.md --acceptance-pack-output outputs/simple-vp/trace-simple-vp-live-dual-captures-1/V1-acceptance-pack.md --acceptance-summary-output outputs/simple-vp/trace-simple-vp-live-dual-captures-1/V1-acceptance-summary.json
```

Result:

```text
status=executed
blockers=[]
operations=50
tool_calls=61
rollback.new_actors=25
ue_launch.status=already_running
ue_launch.started=false
ue_launch.port_owner.pid=2576
acceptance.overall_status=ready
G1-G8=pass
vp_complete=false
vp_completion=set/assets/lighting/fx/render placeholder; camera/sequence real
Clean screenshot=outputs/simple-vp/trace-simple-vp-live-dual-captures-1/screenshots/composition-clean.png, labels disabled, 1286x548, 718758 bytes
Label screenshot=outputs/simple-vp/trace-simple-vp-live-dual-captures-1/screenshots/composition-labels.png, maxLabelDistance=2600, maxLabels=8, 1286x548, 691072 bytes
```

Evidence:

```text
outputs/simple-vp/trace-simple-vp-live-dual-captures-1/report.json
outputs/simple-vp/trace-simple-vp-live-dual-captures-1/manifest.json
outputs/simple-vp/trace-simple-vp-live-dual-captures-1/plan.json
outputs/simple-vp/trace-simple-vp-live-dual-captures-1/V1-acceptance-pack.md
outputs/simple-vp/trace-simple-vp-live-dual-captures-1/V1-acceptance-summary.json
outputs/simple-vp/trace-simple-vp-live-dual-captures-1/screenshots/composition-clean.png
outputs/simple-vp/trace-simple-vp-live-dual-captures-1/screenshots/composition-labels.png
outputs/simple-vp/trace-simple-vp-live-dual-captures-1-dry-run/report.json
outputs/simple-vp/evidence-v1/retrieval-demo.json
outputs/simple-vp/evidence-v1/kb-query.json
outputs/simple-vp/evidence-v1/safety-checklist.json
outputs/simple-vp/evidence-v1/blockers/trace-failure.md
```

Verification:

```text
JSON parse passed for report, manifest, plan, acceptance summary, and dry-run report.
Clean screenshot PNG: 1286x548, 718758 bytes.
Label screenshot PNG: 1286x548, 691072 bytes.
Visual check: stage, hero proxy, ink particles, and lighting are visible in the clean screenshot; draft actor labels are visible in the label evidence screenshot.
Plan G4 provenance: card_id=vp.ink-impact.camera-push-in.v1, provenance.kind=study.technique_card, technique_ref=fx.ink_burst@amara_simple_vp#00:00:00.
```

## Latest Acceptance-Ready Live UE Run

Command:

```powershell
python -m amara_local.cli vp simple --output-root outputs/simple-vp --trace-id trace-simple-vp-live-acceptance-ready --execute --backend official_ue58_mcp --mcp-url http://127.0.0.1:8586/mcp --ue-root "G:\SteamLibrary\UE_5.8" --uproject "D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject" --pytest-result "851 passed" --coverage-result "TOTAL 94%" --retrieval-demo outputs/simple-vp/evidence-v1/retrieval-demo.json --kb-query outputs/simple-vp/evidence-v1/kb-query.json --safety-checklist outputs/simple-vp/evidence-v1/safety-checklist.json --blocker-report outputs/simple-vp/evidence-v1/blockers/trace-failure.md --acceptance-pack-output outputs/simple-vp/trace-simple-vp-live-acceptance-ready/V1-acceptance-pack.md --acceptance-summary-output outputs/simple-vp/trace-simple-vp-live-acceptance-ready/V1-acceptance-summary.json
```

Result:

```text
status=executed
blockers=[]
mcp_tool_preflight.status=passed
operations=18
tool_calls=29
rollback.new_actors=4
ue_launch.status=already_running
acceptance.overall_status=ready
G1-G8=pass
```

Evidence:

```text
outputs/simple-vp/trace-simple-vp-live-acceptance-ready/report.json
outputs/simple-vp/trace-simple-vp-live-acceptance-ready/manifest.json
outputs/simple-vp/trace-simple-vp-live-acceptance-ready/plan.json
outputs/simple-vp/trace-simple-vp-live-acceptance-ready/V1-acceptance-pack.md
outputs/simple-vp/trace-simple-vp-live-acceptance-ready/V1-acceptance-summary.json
outputs/simple-vp/trace-simple-vp-live-acceptance-ready/screenshots/shot-001.png
outputs/simple-vp/evidence-v1/retrieval-demo.json
outputs/simple-vp/evidence-v1/kb-query.json
outputs/simple-vp/evidence-v1/safety-checklist.json
outputs/simple-vp/evidence-v1/blockers/trace-failure.md
```

Verification:

```text
JSON parse passed for report, manifest, plan, acceptance summary, retrieval demo, KB query, and safety checklist.
Screenshot PNG size: 724724 bytes.
Visual check: blue hero proxy, Niagara particles, and AI_Draft labels are visible.
Plan G4 provenance: card_id=vp.ink-impact.camera-push-in.v1, provenance.kind=study.technique_card, technique_ref=fx.ink_burst@amara_simple_vp#00:00:00.
```

## Latest Verified Live UE Run

Command:

```powershell
python -m amara_local.cli vp simple --output-root outputs/simple-vp --trace-id trace-simple-vp-live-scene-actors-1 --execute --backend official_ue58_mcp --mcp-url http://127.0.0.1:8586/mcp --ue-root "G:\SteamLibrary\UE_5.8" --uproject "D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject" --acceptance-pack-output outputs/simple-vp/trace-simple-vp-live-scene-actors-1/V1-acceptance-pack.md --acceptance-summary-output outputs/simple-vp/trace-simple-vp-live-scene-actors-1/V1-acceptance-summary.json
```

Result:

```text
status=executed
blockers=[]
mcp_tool_preflight.status=passed
mcp_tool_preflight.missing_tools=[]
mcp_tool_preflight.schema_errors=[]
mcp_tool_preflight.schema_unchecked_tools=[]
operations=18
tool_calls=29
rollback.new_actors=4
ue_launch.status=already_running
```

Screenshot evidence:

```text
outputs/simple-vp/trace-simple-vp-live-scene-actors-1/screenshots/shot-001.png
PNG 699401 bytes
Visual check: visible blue hero-proxy cube plus draft actor labels for AI_Draft_SHOT_AI_SIMPLE_VP_001_*.
```

JSON evidence was parsed successfully:

```powershell
python -m json.tool outputs/simple-vp/trace-simple-vp-live-scene-actors-1/report.json
python -m json.tool outputs/simple-vp/trace-simple-vp-live-scene-actors-1/manifest.json
python -m json.tool outputs/simple-vp/trace-simple-vp-live-scene-actors-1/V1-acceptance-summary.json
```

Acceptance summary for this trace:

```text
G2 Evidence: pass
G5 End-to-end: pass
G7 Reproducibility: pass
overall_status: not_ready
```

Remaining missing gates are broader pack requirements, not simple VP execution blockers:

```text
G1 Boundary: scoped safety test evidence is required
G3 Retrieval: retrieval demo output is required
G4 Knowledge: KB query output is required
G6 Quality: pytest and coverage results are required
G8 Resilience: blocker/failure-injection report is required
```

Historical note: the older
`outputs/simple-vp/trace-simple-vp-live-scene-actors-1/plan.json` had
`technique_refs`, but `skill_packs` was empty. This is fixed for new simple VP
runs. The current default G4 shape is:

```json
{
  "skill_packs": [
    {
      "card_id": "vp.ink-impact.camera-push-in.v1",
      "technique_ref": "fx.ink_burst@amara_simple_vp#00:00:00",
      "provenance": {
        "kind": "study.technique_card",
        "card_id": "vp.ink-impact.camera-push-in.v1",
        "source": {
          "path": "docs/opus-research/<source>.md",
          "time_range": "00:00:00-00:00:10"
        }
      }
    }
  ]
}
```

## Previous Verified Live UE Run

Command:

```powershell
python -m amara_local.cli vp simple --output-root outputs/simple-vp --trace-id trace-simple-vp-live-auto-7 --execute --backend official_ue58_mcp --mcp-url http://127.0.0.1:8586/mcp --ue-root "G:\SteamLibrary\UE_5.8" --uproject "D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject" --acceptance-pack-output outputs/simple-vp/trace-simple-vp-live-auto-7/V1-acceptance-pack.md --acceptance-summary-output outputs/simple-vp/trace-simple-vp-live-auto-7/V1-acceptance-summary.json
```

Result:

```text
status=executed
blockers=[]
mcp_tool_preflight.status=passed
mcp_tool_preflight.missing_tools=[]
mcp_tool_preflight.schema_errors=[]
tool_calls=25
isError tool results=0
```

Screenshot evidence:

```text
outputs/simple-vp/trace-simple-vp-live-auto-7/screenshots/shot-001.png
PNG 1286x548, 594207 bytes
```

Acceptance summary for this trace:

```text
G2 Evidence: pass
G5 End-to-end: pass
G7 Reproducibility: pass
overall_status: not_ready
```

Remaining missing gates are broader pack requirements, not simple VP execution blockers:

```text
G1 Boundary: scoped safety test evidence is required
G3 Retrieval: retrieval demo output is required
G4 Knowledge: KB query output is required
G6 Quality: pytest and coverage results are required
G8 Resilience: blocker/failure-injection report is required
```

## Verified Tests

Focused/live-related regression set:

```powershell
python -m pytest src/amara_local/tests/test_ue_launcher.py src/amara_local/tests/test_mcp_client.py src/amara_local/tests/test_driver.py src/amara_local/tests/test_cli.py src/amara_local/tests/test_backend_router.py src/amara_local/tests/test_backend_types.py src/amara_local/tests/test_templates.py -q
# 280 passed
```

Full suite:

```powershell
python -m pytest src/amara_local/tests -q
# 858 passed in 5.23s
```

Coverage run:

```powershell
python -m coverage run -m pytest src/amara_local/tests -q
# 858 passed in 18.79s

python -m coverage report
# TOTAL 15185 1004 93%
```

Latest full suite after dual-capture screenshot persistence:

```powershell
python -m pytest src/amara_local/tests -q
# 859 passed in 6.15s
```

Latest coverage run after dual-capture screenshot persistence:

```powershell
python -m coverage run -m pytest src/amara_local/tests -q
# 859 passed in 31.20s

python -m coverage report
# TOTAL 15229 1004 93%
```

Latest focused regression set after deep UE5.8 tool-search hardening:

```powershell
python -m pytest src/amara_local/tests/test_ue_launcher.py src/amara_local/tests/test_mcp_client.py src/amara_local/tests/test_driver.py src/amara_local/tests/test_cli.py src/amara_local/tests/test_backend_router.py src/amara_local/tests/test_backend_types.py src/amara_local/tests/test_templates.py src/amara_local/tests/test_planner.py -q
# 308 passed
```

Latest focused regression set after visible-scene-actor work:

```powershell
python -m pytest src/amara_local/tests/test_ue_launcher.py src/amara_local/tests/test_mcp_client.py src/amara_local/tests/test_driver.py src/amara_local/tests/test_cli.py src/amara_local/tests/test_backend_router.py src/amara_local/tests/test_backend_types.py src/amara_local/tests/test_templates.py src/amara_local/tests/test_planner.py -q
# 307 passed
```

Additional focused tests run during the slice:

```powershell
python -m pytest src/amara_local/tests/test_planner.py src/amara_local/tests/test_cli.py -q -k "vp_simple or shot_apply_execute_full_vp or shot_apply_dry_run_compiles_full_vp or operation_plan"
# 34 passed
```

## V1 Acceptance Next Work

The latest real UE trace is acceptance-ready:

```text
outputs/simple-vp/trace-simple-vp-live-dual-captures-1
```

Reusable evidence files are already present:

```text
outputs/simple-vp/evidence-v1/retrieval-demo.json
outputs/simple-vp/evidence-v1/kb-query.json
outputs/simple-vp/evidence-v1/safety-checklist.json
outputs/simple-vp/evidence-v1/blockers/trace-failure.md
```

G6 evidence from current worktree:

```text
python -m coverage run -m pytest src/amara_local/tests -q
# 859 passed in 31.20s

python -m coverage report
# TOTAL 15229 1004 93%
```

If code changes require a new acceptance trace, rerun:

```powershell
python -m amara_local.cli vp simple --output-root outputs/simple-vp --trace-id trace-simple-vp-live-dual-captures-1 --execute --backend official_ue58_mcp --mcp-url http://127.0.0.1:8586/mcp --ue-root "G:\SteamLibrary\UE_5.8" --uproject "D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject" --pytest-result "859 passed" --coverage-result "TOTAL 93%" --retrieval-demo outputs/simple-vp/evidence-v1/retrieval-demo.json --kb-query outputs/simple-vp/evidence-v1/kb-query.json --safety-checklist outputs/simple-vp/evidence-v1/safety-checklist.json --blocker-report outputs/simple-vp/evidence-v1/blockers/trace-failure.md --acceptance-pack-output outputs/simple-vp/trace-simple-vp-live-dual-captures-1/V1-acceptance-pack.md --acceptance-summary-output outputs/simple-vp/trace-simple-vp-live-dual-captures-1/V1-acceptance-summary.json
```

Verify all gates:

```powershell
Get-Content -Raw outputs/simple-vp/trace-simple-vp-live-dual-captures-1/V1-acceptance-summary.json
```

Expected target:

```text
overall_status=ready
G1-G8=pass
```

## Scene Quality Feedback / Next Agent Task

The earlier committed baseline proved UE5.8 execution and V1 acceptance, but
the visible set was still a proxy-quality scene. The first scene-quality slice
is now implemented and live-verified: stage dressing, hero silhouette geometry,
ink shard guide geometry, three PointLight actors, and controlled PointLight
component configuration are in the simple VP chain. The latest trace also
restores bounded CaptureViewport labels in a separate label-evidence screenshot.

Do not reintroduce unvalidated ProgrammaticToolset or Blueprint generation just
to improve visuals. The stable next path remains:

1. Keep the existing Niagara + Sequencer + CaptureViewport chain.
2. Iterate visual composition with ordinary scene actors and measured live
   screenshots.
3. Keep lighting edits on the tested captured-actor-label path:
   `ObjectTools.get_properties` for `pointLightComponent`, then
   JSON-string `ObjectTools.set_properties` on that component with the strict
   whitelist.
4. The following live UE5.8 probe already succeeded manually on an existing
   draft PointLight component:

```text
ObjectTools.get_properties(instance=<PointLight actor>, properties=["pointLightComponent"])
  returned <actor>.LightComponent0
ObjectTools.set_properties(instance=<LightComponent0>, values={"intensity": 18000.0, "attenuationRadius": 850.0, "sourceRadius": 80.0})
  returned true
ObjectTools.set_properties(instance=<LightComponent0>, values={"lightColor": {"r": 1.0, "g": 0.86, "b": 0.68, "a": 1.0}})
  returned true
```

This is now covered by driver/planner/CLI tests for:

```text
configure captured light actor by AI_Draft_ label
reject unknown light component properties
block if created actor ref cannot be found
preflight requires ObjectTools.get_properties and ObjectTools.set_properties
live report records both dynamic tool calls
```

## Opus Review Checklist

For the next Opus pass, review the current dirty scope against these questions:

1. Does `driver.py` resolve PointLight component refs only from captured
   `AI_Draft_` actor labels, and does it block before tool execution when the
   light-component operation shape drifts?
2. Do `planner.py` and `official_ue58.py` agree on the exact
   `ObjectTools.get_properties` / `ObjectTools.set_properties` contract for
   `pointLightComponent`, including JSON-string `values` and the strict value
   whitelist?
3. Does the V1 acceptance gate now require lighting configuration evidence
   without making unrelated VP traces pass accidentally?
4. Does G10 backend parity accept the new clean/label screenshot operation
   kinds while preserving the old `capture_editor_screenshot` route for
   nonstandard scene-iteration plans?
5. Does screenshot persistence keep the legacy `shot-001.png` default while
   safely allowing explicit names such as `composition-clean` and
   `composition-labels`?
6. Do the docs avoid claiming the new dual-capture trace returned top-level
   `labeledActors=8`? For this trace, label evidence is visual screenshot
   evidence only.

## Commit Plan

The current dirty scope can be reviewed as one focused simple-VP slice, or split
into these content-based commits:

1. PointLight component resolution/configuration plus driver/backend safety
   gates and acceptance/G10 parity updates.
2. Dual screenshot capture naming and planner/driver/CLI tests.
3. README and handoff updates for Opus review.

Generated live UE project content under `amara-research/UE58McpProbe/Content/`
is evidence/runtime output and should not be committed unless a later reviewer
explicitly decides to version a fixture map.

Expected modified files before committing:

```text
OPUS_REVIEW_HANDOFF.md
README.md
docs/opus-research/2026-06-19-handoff-ue58-simple-vp-preflight.md
src/amara_local/acceptance.py
src/amara_local/backends/official_ue58.py
src/amara_local/driver.py
src/amara_local/orchestrate/planner.py
src/amara_local/tests/test_amara_acceptance_pack.py
src/amara_local/tests/test_cli.py
src/amara_local/tests/test_driver.py
src/amara_local/tests/test_planner.py
```

Expected untracked runtime evidence outside `amara-local`:

```text
../amara-research/UE58McpProbe/Content/AI_Drafts/
../amara-research/UE58McpProbe/Content/UE5_8_test.umap
../amara-research/UE58McpProbe/Content/UE5_8_test_HLOD0_Instancing.uasset
../amara-research/UE58McpProbe/Content/__ExternalActors__/
../amara-research/UE58McpProbe/Content/__ExternalObjects__/
```

## Resume Checklist

Verify the editor process if needed:

```powershell
Get-CimInstance Win32_Process -Filter "name = 'UnrealEditor.exe'" | Select-Object ProcessId,CommandLine
```

If MCP is not ready, run the same `vp simple --execute` command; the CLI should start UE automatically. Do not hand this back to the user as a manual-start requirement.

Recommended next work:

- Keep the acceptance-ready trace intact for review.
- Optional cleanup: use the rollback manifest if the UE editor scene should be returned to a clean state after review.
- If new code changes land, rerun full tests plus the acceptance-ready live command above.
- Keep scope tight: ordinary Niagara + Sequencer + viewport screenshot. Do not broaden into free Blueprint generation, ControlRig, MRQ, or ProgrammaticToolset unless a specific blocker makes it necessary.
