# HANDOFF - amara-local

`amara-local` is the local Amara plugin development and acceptance package.

## Scope

- Owns `amara-local/src/amara_local/`.
- Owns Amara PRD/backlog/research docs under `docs/opus-research/`.
- Owns Amara-specific Opus review evidence under `opus-review/`.
- May read `amara-study` store/catalog outputs.
- Must not treat `amara-research` findings as V1 live execution evidence.

## UE Version Policy

- Active plugin development now targets UE5.8 only, via the official `official_ue58_mcp` backend and UE5.8 MCP/ToolsetRegistry surface.
- UE5.7 is frozen as backup/reference material. Do not add new UE5.7 execution adapters, active backend inventory, acceptance gates, or feature work.
- Existing UE5.7 research remains historical context for Amara and third-party precedent, but implementation decisions must resolve to UE5.8 unless the user explicitly changes this policy.

## Read Order

1. `OPUS_REVIEW_HANDOFF.md` for the current review package and review boundary.
2. `docs/opus-research/2026-06-19-handoff-ue58-simple-vp-preflight.md` for the UE5.8 simple VP live-run chronology, commands, trace evidence, and resume checklist.
3. `README.md` -> Simple Virtual Production for the user-facing execution path.
4. `outputs/simple-vp/trace-simple-vp-live-dual-captures-1/V1-acceptance-summary.json`, then the same trace's `report.json`, `manifest.json`, `plan.json`, and screenshots.
5. `docs/opus-research/v1/PROJECT-BOUNDARIES.md`
6. `docs/opus-research/v1/PRD-v1.md`
7. `docs/opus-research/v1/TASK-BACKLOG-v1.md`
8. Historical Opus evidence under `opus-review/2026-06-06-*` and `opus-review/2026-06-10-*` only after the current package is understood.
9. `docs/opus-research/HANDOFF.md` is historical V1 context; it is not the current entry point.

## 2026-06-21 Commit Readiness / Review Boundary

This handoff is ready for the next Opus review pass on the `amara-local` scope.

Latest local verification before commit:

```text
python -m pytest src\amara_local\tests -q
# 888 passed in 7.24s

python -m ruff check src\amara_local
# All checks passed!

git diff --check -- amara-local
# no whitespace errors; only the existing CRLF normalization warning for test_cli.py
```

Current code also includes follow-up hardening from the T1 review findings:

- Registry entries now carry `state=ready|reserved`; reserved registry slots are treated as placeholder and cannot satisfy VP real-completion detection.
- `kind=real` registry paths must stay under `/Game/`; `kind=blockout` paths must stay under `/Engine/BasicShapes/`.
- Final-stage BasicShapes blocking now covers stage, hero, ink shard, and ink impact add operations unless explicit blockout metadata is present.

Commit boundary:

- Include `amara-local` code, tests, README, handoff, and `claude-review/docs/v3/2026-06-21-opus-review-T1-completion-gate.md`.
- Do not include sibling `amara-research` runtime/Fab/UE project outputs in this review package.

## 2026-06-21 UE5.8 Real Asset Motion Handoff

User requested the downloaded UE5.8 assets be adapted and made to move:

```text
E:\ueproject5.6\UE5_8_TSET\Content\MWLandscapeAutoMaterial
E:\ueproject5.6\UE5_8_TSET\Content\Dark_Knight
```

Current result is **live UE5.8 execution succeeded for the real environment/hero/motion path**. No external Opus subagent was launched from this interface; this section is the review handoff for an Opus/human reviewer.

Verified live trace:

```text
Trace: outputs/simple-vp/trace-ue58-real-assets-motion-live-4
Shot: SHOT_AI_REAL_MOTION_004
status=executed
blockers=0
Clean screenshot: outputs/simple-vp/trace-ue58-real-assets-motion-live-4/screenshots/composition-clean.png
Label screenshot: outputs/simple-vp/trace-ue58-real-assets-motion-live-4/screenshots/composition-labels.png
Sequence: /Game/AI_Drafts/Sequences/LS_SHOT_AI_REAL_MOTION_004
```

Real source assets used:

```text
/Game/MWLandscapeAutoMaterial/Meshes/Background/SM_MWAM_MountainA
/Game/MWLandscapeAutoMaterial/Meshes/Background/SM_MWAM_MountainB
/Game/MWLandscapeAutoMaterial/Meshes/Cover/SM_MWAM_StoneA
/Game/MWLandscapeAutoMaterial/Meshes/Plants/SM_MWAM_GrassA
/Game/Dark_Knight/Dark_Knight_Male/Meshes/SKM_DKM_Full_With_Sword
/Game/Dark_Knight/Dark_Knight_Male/Animations/Anim_DKM_Attack_01
```

Motion evidence:

- The Dark Knight actor is bound to `/Game/AI_Drafts/Sequences/LS_SHOT_AI_REAL_MOTION_004`.
- The sequence contains a `/Script/MovieSceneTracks.MovieSceneSkeletalAnimationTrack`.
- A skeletal animation section is created and assigned `/Game/Dark_Knight/Dark_Knight_Male/Animations/Anim_DKM_Attack_01`.
- The driver now preserves dynamic refs across actor binding -> animation track -> section -> animation clip.

Acceptance status after recheck:

```text
G2 Evidence=pass
G5 End-to-end=pass
G7 Reproducibility=pass
vp_completion:
  set=real
  assets=real
  camera=real
  lighting=real
  fx=placeholder
  sequence=real
  animation=real
  render=placeholder
vp_complete=false
```

`vp_complete=false` is still expected because FX evidence is still placeholder-level and render evidence is still editor `CaptureViewport`, not MRQ/MovieGraph with output hash. The real asset/motion request itself is satisfied by the live trace above.

Implementation deltas for this round:

- Asset registry now includes the UE5.8 MWLandscapeAutoMaterial environment meshes, Dark Knight skeletal mesh, and `Anim_DKM_Attack_01`.
- Planner real-asset mode emits MW terrain actors, Dark Knight actor, sequence binding, skeletal animation track/section/range, and animation clip assignment.
- Driver execute policy allows source reads from `/Game/MWLandscapeAutoMaterial/` and `/Game/Dark_Knight/` while writes remain under `/Game/AI_Drafts/`.
- UE5.8 lighting environment calls use the correct component properties: SkyLight `lightComponent`, ExponentialHeightFog `component`, and PostProcessVolume `settings`.
- Simple VP content acceptance now uses `vp_completion` stage detection, so real MW/Dark_Knight operation kinds are counted for G2/G5 instead of only the older `add_stage_` / `add_hero_` blockout prefixes.
- CLI fake MCP tests now model requested component refs generically, including `pointLightComponent`, `lightComponent`, and `component`.

Verification:

```text
python -m pytest src\amara_local\tests\test_asset_registry.py src\amara_local\tests\test_planner.py src\amara_local\tests\test_driver.py src\amara_local\tests\test_cli.py src\amara_local\tests\test_amara_acceptance_pack.py src\amara_local\tests\test_vp_completion.py -q
# 301 passed in 1.51s
```

Review risks to keep visible:

- Old partial AI_Draft actors from earlier live attempts may still exist in the UE level; live-4 was anchored away from them instead of destructively cleaning them.
- FX is visually present in the screenshot, but automated FX completion remains placeholder until non-black/hash evidence is formalized.
- Render completion remains placeholder until MRQ/MovieGraph output evidence is produced.
- V1 umbrella acceptance remains `not_ready` only because non-scene gates such as retrieval, KB, quality pack, and resilience evidence were not supplied for this narrow live run.

## 2026-06-21 V3/T1 Completion Gate Handoff

User resumed after the pause and requested continued deep progress.

Current state is **T1 complete and verified**. This does not mean the simple VP scene is visually complete: `vp_complete=false` is the expected result until later stages replace blockout assets, lighting environment, visible FX proof, and MRQ/MovieGraph render evidence.

Verified T1 result on the existing live trace:

```text
Trace: outputs/simple-vp/trace-simple-vp-live-dual-captures-1
acceptance.overall_status=ready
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
```

No new UE live execution was started for T1. The existing trace's acceptance pack/summary was regenerated with the new completion fields.

### Why Opus Returned The Work

Opus V3 review reframed the issue: the official UE5.8 MCP route is still the correct default, but the simple VP output is only an L0 orchestration skeleton. The current scene is still mostly `/Engine/BasicShapes/*`, PointLight-only lighting, template-derived Niagara, and editor `CaptureViewport` evidence. V3 completion now means the 7 VP stages in `claude-review/docs/v3/2026-06-21-vp-completion-definition.md` all become machine-detectable `real`.

Authoritative V3 read order for this round:

1. `claude-review/docs/v3/2026-06-21-vp-completion-definition.md`
2. `claude-review/docs/v3/2026-06-21-prd-vp-visual-quality.md`
3. `claude-review/docs/v3/2026-06-21-northstar-acceptance-ladder.md`
4. `claude-review/docs/v3/2026-06-21-codex-task-T1-completion-gate-and-asset-registry.md`

### Intended T1 Scope

T1 should land the engineering ground layer only:

- Add VP completion evidence to V1 acceptance summary: `vp_completion` per 7 stages plus `vp_complete`.
- Add an asset registry and route simple VP stage/hero blockout assets through it.
- Add execute preflight blockers for unmarked BasicShapes in final-stage `add_stage_*` / `add_hero_*` operations.
- Extract light component policy constants into a single source used by both `driver.py` and `backends/official_ue58.py`.
- Keep existing simple VP live path executable by marking current BasicShapes entries as `blockout`; completion should still report stages 1/2 as `placeholder`.

### Completed T1 Delta

Files added for T1:

```text
src/amara_local/assets/registry.json
src/amara_local/assets/registry.py
src/amara_local/light_components.py
src/amara_local/tests/test_asset_registry.py
src/amara_local/tests/test_vp_completion.py
src/amara_local/vp_completion.py
```

Completed implementation:

- `light_components.py` now defines `LIGHT_COMPONENT_PROPERTY` and `LIGHT_COMPONENT_VALUE_KEYS`.
- `driver.py` and `backends/official_ue58.py` now import those light constants instead of defining local duplicate constants.
- `assets/registry.json` seeds current BasicShapes usage as `kind=blockout` and includes reserved `stage_environment` / `hero_main` real slots.
- `assets/registry.py` defines `AssetEntry`, registry validation, `resolve()`, and `operation_asset_metadata()`.
- `planner.py` now imports the registry helpers, removes local BasicShapes constants, routes simple VP stage/hero/shard BasicShapes through `registry_entry_id`, and `_add_asset_actor_operation()` can resolve registry metadata while still allowing direct `asset_path` for generated Niagara assets.
- `vp_completion.py` implements conservative 7-stage completion detection.
- `acceptance.py` now loads plan/report/manifest evidence conservatively and adds `vp_completion` / `vp_complete` to V1 summary.
- `cli.py` surfaces `vp_completion` / `vp_complete` in acceptance summary JSON outputs.
- `driver.py` implements `_blockout_in_final_stage_blockers()` before any toolset/list-tools work. Unmarked BasicShapes in `add_stage_*` / `add_hero_*` block execute; explicit blockout metadata is allowed.
- Tests now cover VP completion baseline/real asset/MRQ, asset registry validation, planner registry metadata, BasicShapes execute gate, CLI summary fields, and light whitelist single-source identity.

### T1 Verification

```text
python -m pytest src/amara_local/tests/test_vp_completion.py src/amara_local/tests/test_asset_registry.py src/amara_local/tests/test_amara_acceptance_pack.py src/amara_local/tests/test_planner.py src/amara_local/tests/test_driver.py src/amara_local/tests/test_cli.py -q
# 284 passed in 1.98s

python -m pytest src/amara_local/tests -q
# 871 passed in 7.37s

python -m ruff check src/amara_local
# All checks passed!

git diff --check
# clean for amara-local; only sibling amara-research CRLF warnings were reported

python -m amara_local.cli acceptance pack --output outputs\simple-vp\trace-simple-vp-live-dual-captures-1\V1-acceptance-pack.md --pytest-result "871 passed" --coverage-result "TOTAL 93%" --manifest outputs\simple-vp\trace-simple-vp-live-dual-captures-1\manifest.json --screenshot outputs\simple-vp\trace-simple-vp-live-dual-captures-1\screenshots\composition-clean.png --screenshot outputs\simple-vp\trace-simple-vp-live-dual-captures-1\screenshots\composition-labels.png --blocker-report outputs\simple-vp\evidence-v1\blockers\trace-failure.md --retrieval-demo outputs\simple-vp\evidence-v1\retrieval-demo.json --kb-query outputs\simple-vp\evidence-v1\kb-query.json --plan outputs\simple-vp\trace-simple-vp-live-dual-captures-1\plan.json --dry-run-report outputs\simple-vp\trace-simple-vp-live-dual-captures-1-dry-run\report.json --seed-comparison outputs\simple-vp\trace-simple-vp-live-dual-captures-1\seed_compare.json --safety-checklist outputs\simple-vp\evidence-v1\safety-checklist.json --live-execution --summary-output outputs\simple-vp\trace-simple-vp-live-dual-captures-1\V1-acceptance-summary.json
# overall_status=ready; vp_complete=false; set/assets/lighting/fx/render=placeholder; camera/sequence=real
```

### Next Recommended Work

T2 should target lighting environment completion: SkyLight, ExponentialHeightFog, PostProcessVolume exposure/color/bloom, and related plan/report evidence so stage 4 can move from `placeholder` to `real`.

### Current Dirty Scope Notes

Expected dirty `amara-local` scope now includes the earlier simple VP dual-capture/light changes plus completed T1 completion-gate/asset-registry files above. Dirty and untracked `../amara-research` runtime/project files remain outside the `amara-local` review commit unless explicitly requested.

## 2026-06-20 Current Opus Review Package

Review target: UE5.8 simple virtual-production V1 acceptance and visible-scene quality hardening on the `official_ue58_mcp` backend.

Current acceptance evidence:

```text
Trace: outputs/simple-vp/trace-simple-vp-live-dual-captures-1
status=executed
operations=50
tool_calls=61
blockers=0
rollback.new_actors=25
acceptance.overall_status=ready
G1-G8=pass
Clean screenshot: screenshots/composition-clean.png, labels disabled, 1286x548, 718758 bytes
Label screenshot: screenshots/composition-labels.png, maxLabelDistance=2600, maxLabels=8, 1286x548, 691072 bytes
UE launch: already_running, UnrealEditor.exe PID 2576, MCP 127.0.0.1:8586
```

Current implementation delta for review:

- Simple VP now creates stage dressing, hero silhouette parts, ink shard guide geometry, a camera, generated Niagara impact actors, and a key/fill/rim PointLight rig.
- PointLight actors are added as normal draft actors, then their captured `AI_Draft_` actor labels are resolved to `pointLightComponent` refs with `ObjectTools.get_properties`; component intensity/radius/color writes go through JSON-string `ObjectTools.set_properties`.
- Driver and official backend preflight now strictly gate those dynamic light-component operations: draft actor labels only, `pointLightComponent` only, and the value whitelist `{intensity, attenuationRadius, sourceRadius, lightColor}` only.
- Standard simple VP screenshot capture now emits two stable files: `composition-clean.png` for visual review and `composition-labels.png` for actor-label evidence. Do not claim the new trace returned a top-level `labeledActors=8`; the evidence is visible labels in the second screenshot.
- V1 simple VP content evidence now requires lighting configuration operations, and G10 backend parity accepts both new screenshot operation kinds.

Current verification:

```text
python -m pytest src/amara_local/tests/test_planner.py src/amara_local/tests/test_driver.py src/amara_local/tests/test_cli.py src/amara_local/tests/test_amara_acceptance_pack.py -q
# 272 passed in 1.38s

python -m pytest src/amara_local/tests -q
# 859 passed in 6.15s

python -m coverage run -m pytest src/amara_local/tests -q
# 859 passed in 31.20s
python -m coverage report
# TOTAL 15229 1004 93%

git diff --check
# clean
```

The focused 272-test regression and `git diff --check` were rerun after the latest handoff edits. The 859-test suite and coverage numbers are from the dual-capture implementation verification; only docs changed afterward.

Expected dirty `amara-local` review scope:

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

Expected untracked runtime evidence outside this package:

```text
../amara-research/UE58McpProbe/Content/AI_Drafts/
../amara-research/UE58McpProbe/Content/UE5_8_test.umap
../amara-research/UE58McpProbe/Content/UE5_8_test_HLOD0_Instancing.uasset
../amara-research/UE58McpProbe/Content/__ExternalActors__/
../amara-research/UE58McpProbe/Content/__ExternalObjects__/
```

Those UE project files are live runtime output and should not be included in the `amara-local` review commit unless Opus explicitly decides to version a fixture map.

## Current Review Focus

- 2026-06-20 simple VP live acceptance: verify the dual-capture trace, the dynamic PointLight component resolution/configuration path, screenshot persistence, V1 G1-G8 acceptance evidence, and G10 backend parity for the new screenshot kinds.
- V1 live acceptance hardening: G1-G8 pack evidence discovery, plan/write-scope boundary checks, dry-run report to dry-run manifest link checks, dry-run/live manifest checks, blocker-free execute manifest checks, screenshot evidence bound to the selected manifest, G3 visual retrieval evidence, G4 KB-to-plan Study provenance linkage, G6 safety checklist evidence, structured G7 seed comparison, concrete G8 blocker details, and CI fail-on-not-ready behavior.
- V2 R1 backend abstraction: official UE5.8 backend adapter, backend router, safety classification, G10 dry-run parity blocker/write-scope checks, G10 bidirectional backend-preview operation/tool/argument linkage checks, G10 backend-preview operation/call scalar and argument object-shape checks, G10 duplicate operation and backend-preview call rejection, G10 backend-preview write-argument scope checks, G10 declared-vs-classified tool safety reconciliation, and execute preflight blocking for unknown/escape-hatch/destructive tools plus MCP `tools/list` absence and `inputSchema` drift, including duplicate required tool records, missing top-level object schemas, malformed schema-shape/type declarations, and `additionalProperties` schema drift.
- V2 R2 community preflight: VibeUE/Monolith inventory scaffolding remains read-only and blocked until loopback, disposable-copy, read-only manifest, and known safety-class evidence exist.
- V2 R3 context/readiness: context evidence is a planner side channel only, supplied planner and ContextEvidence payloads must be JSON objects with declared `plan_type=amara_local.operation_plan` / `evidence_type=amara_local.context_evidence`, planner context refs must be backed by supplied ContextEvidence and matching evidence paths when declared, planner context refs must carry string-shaped `source_id`, `status`, `evidence_path`, and blocker entries when supplied, supplied ContextEvidence must carry string-shaped `source_id`, `status`, blocker entries, and boolean-shaped dependency/execute flags when those fields are supplied, Study-derived skill packs must carry string-shaped Study provenance, `card_id`, `technique_ref`, template mappings, and backend mappings, skill-pack `technique_ref` values must be linked through OperationPlan top-level `technique_refs`, present-but-malformed `technique_refs`, `skill_packs`, `context_refs`, and `asset_primitives` planner adjunct containers or non-string `technique_refs` items are discovered and reported as readiness policy gaps, blocked context or invalid planner adjunct evidence becomes a readiness policy gap, G11 approval-request blocked operations, blocker lists, trace/shot identity, request id, required-review labels, human-reviewer signature metadata, and markdown audit content must match the report's dangerous operations/blockers and report/manifest identity, including embedded manifest trace/shot consistency, and G9-G11 readiness is generated as a repeatable artifact.
- V2 license/risk governance: StraySpark and UE-MCP are registered as `risk_only`; they can be reviewed as concepts but cannot become code dependencies, enabled backends, protocol-probed backends, runtime imports, automatic-execute paths, or execute backends; supplied risk registers must retain the exact policy statement, string-shaped `captured_at`, and entries must carry non-empty schema-pattern unique backend ids, non-empty review metadata (`display_name`, `reason`, `license.name`, `license.notes`), non-empty string-list `evidence_sources`, `commercial_use_requires_review=true`, `automatic_execute_allowed=false`, the exact concept-review-only `allowed_actions` set, the exact computed `summary`, and the exact prohibited-action set before they can contribute risk-only exclusions. Invalid supplied risk registers still make G9 `partial`, but their supplied backend ids are not trusted as risk-only exclusions.

## 2026-06-07 Opus Review Delta

- G11 approval markdown is now treated as bound audit evidence, not a presence-only side artifact.
- The driver writes review metadata into `approval_request.md`: `required_review` and `signature.required_reviewer`.
- V2 readiness rejects approval markdown that does not name the same request id, status, shot id, plan hash, signable hash, required-review label, human reviewer, blocked operation fields, and blocker text as the JSON approval request.
- Review this delta with `opus-review/2026-06-06-v2-r3-readiness-pack.md`; it is part of R3 G11 readiness semantics, not a manual approval bypass.
- Git scope for the Opus handoff commit is `amara-local/` only. Dirty `../amara-research` files remain excluded from this package review.

## 2026-06-08 Community Read-Only Hardening Delta

- Community `E3_READ_ONLY_PROBE` promotion now rejects read-only protocol operations whose tool names do not locally classify as `read_only`.
- Community preflight now rejects non-object protocol payloads, malformed or empty protocol `status`, `observed_features` containers/items, declared-vs-classified tool safety mismatches, malformed protocol `tools` and `read_only_operations` containers/items, empty protocol tool `name`/`safety_class` fields, malformed or empty protocol `manifest_path`, malformed or empty manifest status, malformed blocker containers/items, empty blocker items, malformed `read_only_operations` containers/items, and malformed or empty protocol-payload or manifest operation `name`/`safety_class` fields before promotion; community `tool_safety_counts` are derived from the local classifier, not trusted labels, at least one read-only tool must be present, and malformed readiness inventory payloads, empty or schema-pattern-mismatched `backend_id`, empty or malformed `evidence_grade`, empty or schema-pattern-mismatched `enabled_backend_ids` filter entries, `probe`/`safety` containers, count containers, null/empty/boolean/string/fractional/negative count fields across every standard safety class, unknown count keys, `probe.status`, `probe.manifest_path`, malformed or empty `probe.blockers` container/items, `safety.classifies_read_write`, safety support booleans, or malformed/empty/unsupported `safety.escape_hatches` container/items become G9 gaps instead of parser crashes, silent defaulting, or string-splitting artifacts.
- V2 readiness independently revalidates community read-only manifest operation container/item shape, required non-empty string-shaped operation `name`/`safety_class` fields, and local classifier results, so stale or hand-crafted community inventory bundles cannot pass G9 with malformed operation entries or by labeling a write/destructive operation as read-only.
- Community read-only manifest artifacts must resolve to existing files, explicitly report non-empty string-shaped `status=read_only_passed`, and either omit `blockers` or provide an empty blocker list before preflight or V2 readiness can treat them as E3 evidence; directory artifacts, missing or empty status, malformed status/blocker containers/items, empty blocker items, and non-empty blocker lists are rejected.
- Verification from `D:\workspace\ue5-niagara`: affected risk/backend/readiness/CLI suite -> `411 passed`; latest `python -m pytest src/amara_local/tests -q` -> `601 passed`; latest repo-root `python -m pytest -q` -> `859 passed`. The prior sibling `amara-study/study/tests/study/test_quality_audit.py` plugin asset query fixture failures are closed by the Study audit fixture gate.

## 2026-06-09 UE5.8 MCP Schema-Shape Delta

- Execute preflight now treats malformed required-tool `inputSchema` structure as a blocker before the first write `tools/call`.
- Duplicate `tools/list` records for any required operation tool now block execute preflight instead of silently selecting one schema.
- The driver records schema-shape errors through `mcp_tool_preflight.schema_errors` for malformed `required`, `properties`, property subschema, array `items`, `additionalProperties`, and empty/malformed/unsupported JSON `type` declarations.
- G10 readiness now rejects official backend report operations whose `kind`/`tool` fields are not non-empty strings, duplicate report operations with the same `kind`/`tool`/canonical argument signature, backend preview calls whose `kind`/`tool`/`safety_class` fields are not non-empty strings, duplicate backend preview calls with the same `kind`/`tool`/canonical argument signature, report operations not covered by backend preview calls, and report operations or backend preview calls whose `arguments` are missing or not JSON objects, so canonical argument matching cannot silently normalize malformed values to `{}` or string-cast malformed scalar identifiers.
- `mcp_tool_preflight.schema_fingerprints` now preserves valid list-shaped top-level JSON Schema `type` declarations, so schemas such as `["object", "null"]` remain diagnosable in evidence; V2 readiness now rejects empty, non-object, or unsupported fingerprint type summaries while accepting supported string-list type summaries that include `object`, requires fingerprint `input_schema_hash` values to be full `sha256:<64 hex>` digests, requires fingerprint `required_keys`, `property_keys`, and `additional_properties` summaries to match driver evidence shape, rejects required-tool preflight evidence that names tools not present in the official backend preview calls, and rejects passed preflight evidence when `required_tools`, `available_tools`, `missing_tools`, `schema_errors`, or `schema_unchecked_tools` contain malformed containers/items, `required_tools` / `available_tools` / `schema_fingerprints` contain duplicate tool evidence, `schema_fingerprints` name tools not required by preflight, required tools are missing from `available_tools`, or `available_tool_count` disagrees with `available_tools`.
- `additionalProperties` object schemas now validate unknown operation argument values before writes; malformed `additionalProperties` values are blocker evidence instead of being ignored.
- Regression coverage proves duplicate required tool records, duplicate report operations, duplicate backend preview calls, uncovered report operations, malformed schemas, malformed preview operation/call scalar fields and arguments, malformed list-shaped readiness evidence, malformed fingerprint hashes and summary fields, non-object or unsupported fingerprint type summaries, duplicate `required_tools` / `available_tools` / `schema_fingerprints` evidence, and stale unrequired `schema_fingerprints` tools are rejected, while valid exposed schemas, including list-shaped top-level schema types, still execute with useful fingerprints.

## 2026-06-10 Toon AssetPrimitive Governance Delta

- `amara_local.assets.primitives` now defines the governed toon shot capability set: `toon_npr_material`, `toon_outline`, `toon_postprocess`, `niagara_fx_attach`, `sequencer_shot_build`, and `mrq_preview_render`.
- Operation plans now preserve ShotSpec `asset_primitives`, so reusable toon/VFX asset claims are carried into driver evidence instead of being lost between planning and apply.
- Execute preflight blocks before toolset loading when an `AssetPrimitive` is `technique_only`, malformed, missing live asset fields, missing a non-empty `inputs` object, names live UE paths outside `/Game/AI_Drafts/`, or references an external live asset without source reference and license-name evidence. This implements the toon research handoff rule that technique-only claims may inform notes, but unlicensed external assets must not enter live apply.
- V2 R3 readiness now treats OperationPlan `asset_primitives` as planner evidence, summarizes primitive ids/capabilities, discovers asset-primitive-only plans under `--evidence-root`, and emits policy gaps when the same live-asset governance contract fails. Present-but-malformed `asset_primitives` fields are also discovered instead of ignored, so invalid primitive evidence makes readiness `not_ready` before live execute is attempted.
- R3 evidence discovery now applies the same malformed-container rule to planner `technique_refs`, `skill_packs`, and `context_refs`; non-string or empty `technique_refs` items are rejected before skill-pack closure, so hand-authored OperationPlans with object/string/null adjuncts or string-castable technique refs become category-specific policy gaps instead of being silently skipped or accepted.
- R3 skill-pack evidence now rejects string-castable malformed `card_id`, `provenance.card_id`, `technique_ref`, `template_candidates`, and `backend_capabilities` values. Summaries only expose strict non-empty strings, so numeric or boolean values cannot satisfy Study provenance, template, backend, or technique-ref closure checks.
- R3 context-ref evidence now rejects string-castable malformed `source_id`, `status`, `evidence_path`, and `blockers` values. Summaries and evidence-path matching only expose strict non-empty strings, so numeric or boolean values cannot create plausible context sources, statuses, path refs, or blocker text.
- Supplied R3 ContextEvidence now rejects string-castable malformed `source_id`, `status`, and `blockers` values plus non-boolean `operation_plan_dependency` / `execute_path` flags. Malformed supplied context sources are not trusted to back planner `context_refs`, so they produce both source-shape and missing-evidence policy gaps when appropriate.
- Explicit R3 planner and ContextEvidence paths now reject missing artifacts, unreadable JSON, non-object JSON payloads, and wrong declared artifact types as readiness policy gaps instead of silently treating them as empty side-channel evidence.
- R3 readiness markdown now surfaces AssetPrimitive counts, primitive ids, capabilities, input keys, and AssetPrimitive policy gaps above the raw JSON evidence, so audit review does not need to inspect the embedded JSON for primitive coverage.
- Readiness now requires a live AssetPrimitive `acceptance_image` to resolve to an existing file artifact. Missing acceptance images are R3 policy gaps; execute preflight still only enforces the live-asset metadata contract before toolset loading.
- Focused coverage: `test_asset_primitives.py`, `test_driver.py::{test_run_operation_plan_execute_blocks_unlicensed_external_asset_primitive,test_run_operation_plan_execute_blocks_asset_primitive_without_inputs,test_run_operation_plan_execute_blocks_asset_primitive_outside_ai_drafts}`, `test_planner.py::test_build_operation_plan_preserves_asset_primitives_for_execute_gate`, and `test_v2_readiness_pack.py::{test_build_v2_readiness_pack_blocks_invalid_asset_primitive,test_build_v2_readiness_pack_markdown_lists_asset_primitives,test_build_v2_readiness_pack_blocks_missing_asset_primitive_acceptance_image,test_build_v2_readiness_pack_blocks_asset_primitive_without_inputs,test_build_v2_readiness_pack_blocks_asset_primitive_outside_ai_drafts,test_discover_v2_readiness_evidence_finds_asset_primitive_planner_only,test_discover_v2_readiness_evidence_finds_malformed_asset_primitive_planner,test_discover_v2_readiness_evidence_finds_malformed_skill_pack_planner,test_discover_v2_readiness_evidence_finds_malformed_context_ref_planner,test_discover_v2_readiness_evidence_finds_malformed_technique_refs_planner,test_build_v2_readiness_pack_blocks_malformed_technique_refs_container,test_build_v2_readiness_pack_blocks_non_string_technique_ref_items,test_build_v2_readiness_pack_blocks_non_string_skill_pack_technique_ref,test_build_v2_readiness_pack_blocks_string_castable_skill_pack_lists,test_build_v2_readiness_pack_blocks_string_castable_skill_pack_card_ids,test_build_v2_readiness_pack_blocks_string_castable_context_ref_scalars,test_build_v2_readiness_pack_blocks_string_castable_context_ref_blockers,test_build_v2_readiness_pack_blocks_malformed_context_evidence_fields,test_build_v2_readiness_pack_does_not_back_context_ref_with_malformed_context_source,test_build_v2_readiness_pack_blocks_non_object_planner_evidence_payload,test_build_v2_readiness_pack_blocks_non_object_context_evidence_payload,test_build_v2_readiness_pack_blocks_missing_planner_evidence_path,test_build_v2_readiness_pack_blocks_unreadable_planner_evidence_json,test_build_v2_readiness_pack_blocks_missing_context_evidence_path,test_build_v2_readiness_pack_blocks_unreadable_context_evidence_json,test_build_v2_readiness_pack_blocks_wrong_type_planner_evidence,test_build_v2_readiness_pack_blocks_wrong_type_context_evidence}`.
- Historical focused verification snapshot: `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q` -> `257 passed`; `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py src/amara_local/tests/test_cli.py -q` -> `315 passed`; `python -m pytest src/amara_local/tests -q` -> `639 passed`; repo-root `python -m pytest -q` -> `918 passed`.
- Review note: `opus-review/2026-06-10-toon-asset-primitive-governance.md`.

## 2026-06-10 UE5.8 MCP Scene Iteration Alignment Delta

- Reviewed `D:\workspace\ue5-niagara\docs\UE5.8-claude\UE5 MCP 源码级全拆解：6288 行代码如何把 AI 指令翻译成引擎操作.html`.
- Source-document direction remains UE5.8 official MCP/ToolsetRegistry: JSON-RPC `tools/call` reaches `FToolsetRegistryToolAdapter::RunAsync`, resolves tool names through `FToolDescriptor::FromString`, then executes `ToolsetRegistry::ExecuteTool`.
- The article explicitly recommends `ProgrammaticToolset + PCGToolset` for batch asset processing / scene generation. `build_operation_plan()` now preserves ShotSpec `scene_iteration` metadata and emits:
  - `ProgrammaticToolset.ProgrammaticToolset.Execute` for reviewed batch scene/asset beautification operations.
  - `PCGToolset.PCGToolset.SpawnGraphInstance` for PCG graph spawning, including optional `scene_iteration.pcg.json_params` emitted as reflected `jsonParams`; empty strings are allowed, but non-empty values must be JSON object strings whose embedded `/Game/` paths stay under `/Game/AI_Drafts/`.
  - `PCGToolset.PCGToolset.ExecuteGraphInstance` with `pCGVolume` for PCG graph execution.
- Scene-iteration plans skip the legacy three-call `AssetTools.create_folder` setup when a Programmatic batch is supplied; ordinary V1 plans keep the existing folder setup behavior.
- Planner-side guards reject metadata-only scene-iteration routes, PCG graph refs without Package.AssetName, and `/Game` paths inside Programmatic batch payloads unless they are under `/Game/AI_Drafts/`.
- CLI coverage now proves `shot plan` preserves scene-iteration evidence and `shot apply --backend official_ue58_mcp` dry-run compiles the first three scene-iteration calls to Programmatic Execute, PCG SpawnGraphInstance, and PCG ExecuteGraphInstance with the expected `escape_hatch` / `scene_write` safety classes.
- Official backend execute setup now loads the UE5.8 adaptation toolset set, including PCG, Programmatic, Object, Niagara, GAS, and StateTree toolsets, before `tools/list` preflight; this prevents PCG scene-generation plans from depending on the older generic recommended-toolset list.
- PCG-only scene-iteration CLI execute coverage now proves the positive route: `shot apply --execute --backend official_ue58_mcp` loads the UE5.8 adaptation toolsets, sees both PCG tools in `tools/list`, records PCG backend-preview calls as `scene_write`, executes `SpawnGraphInstance` then `ExecuteGraphInstance`, and still skips the legacy `AssetTools.create_folder` fan-out.
- PCG fake-live coverage now uses schema-specific `tools/list` records for `SpawnGraphInstance` (`graph`, `name`, `transform`, and optional `jsonParams`) and `ExecuteGraphInstance` (`pCGVolume`); a corrupted raw plan using `pcg_volume` now blocks during MCP preflight before any PCG write call.
- Production execute preflight now also rejects placeholder, shallow, or type-erased PCG input schemas: `SpawnGraphInstance` must require and define `graph`, `name`, `transform`, nested `graph.refPath` as `string`, nested `transform.location`, `transform.rotation`, `transform.scale` as `array` values with `number` items, and, when the operation supplies PCG graph params, optional `jsonParams` as `string`; `ExecuteGraphInstance` must require and define `pCGVolume` plus nested `pCGVolume.refPath` as `string` before PCG scene writes are allowed.
- Production execute preflight also rejects raw PCG payload semantics that generic JSON Schema cannot prove: spawn graph refs must use `Package.AssetName`, spawn names must start with `AI_Draft_`, spawn transform vectors must contain exactly three numbers, optional non-empty `jsonParams` must parse as a JSON object string with embedded `/Game/` paths under `/Game/AI_Drafts/`, and execute volume refs must stay under `/Game/AI_Drafts/` with `AI_Draft_` actor names before any PCG scene write reaches MCP.
- Planner and V2 R3 readiness now reject scene-iteration PCG spawn names unless `scene_iteration.pcg.name` starts with `AI_Draft_`, reject missing canonical `scene_iteration.pcg.volume_ref` instead of accepting legacy `pcg_volume` / `pCGVolume` metadata aliases, reject non-string, non-object-JSON, or out-of-scope-path `scene_iteration.pcg.json_params`, and reject PCG transform vectors unless `location`, `rotation`, and `scale` each contain exactly three non-bool numbers, so malformed fast-iteration evidence is blocked before backend preview or execute.
- Official backend compile now also rejects the legacy `pcg_volume` alias instead of normalizing it. CLI backend-preview compile errors are recorded under `backend_preview.errors`, then the driver still produces the MCP preflight blocker evidence, and V2 G10 readiness rejects non-empty backend-preview compile errors.
- Official backend compile now routes both canonical PCG operation kinds and exact MCP tool-name calls for `PCGToolset.PCGToolset.SpawnGraphInstance` / `ExecuteGraphInstance` through the same typed PCG compilers, so direct backend call surfaces cannot bypass reflected `jsonParams` / `pCGVolume` validation.
- Official backend compile now also applies PCG payload semantics at backend-preview time: direct `SpawnGraphInstance` calls require names to start with `AI_Draft_` and `location` / `rotation` / `scale` transform vectors to contain exactly three non-bool numbers, while direct `ExecuteGraphInstance` calls require `pCGVolume.refPath` to stay under `/Game/AI_Drafts/` and its final actor segment to start with `AI_Draft_`. A hand-authored PCG backend-preview call can no longer use non-draft spawn names, malformed transforms, `/Temp` volumes, or non-draft PCG volumes as evidence.
- Fast scene-iteration plans may set `scene_iteration.include_standard_chain=false`; planner then emits only Programmatic/PCG operations plus screenshot capture, declares `/Game/AI_Drafts/` as the write surface, and does not claim rollback assets for Sequence/Niagara/Report outputs that were not created.
- V2 G10 backend parity now recognizes the fast PCG scene-iteration route separately from the full Niagara/Sequencer VP chain. A PCG scene-iteration backend preview can pass G10 only when it covers PCG graph spawning, PCG graph execution, and screenshot capture; missing `ExecuteGraphInstance` remains a G10 policy gap instead of being hidden behind the older full-VP-chain error.
- PCG scene-iteration rollback evidence is now actor-scoped: `volume_ref.refPath` is required, its final actor segment must match `pcg.name`, must start with `AI_Draft_`, and is recorded as a list item in `rollback.new_actors` for the existing controlled draft-actor rollback path.
- Driver execute preflight now also rejects raw or hand-edited scene-iteration plans whose executable `operations` container is not a list, whose `scene_iteration` container itself drifts away from planner/R3 semantics (non-dict `scene_iteration`, missing both `programmatic_batch` and `pcg`, non-bool `include_standard_chain`, non-dict `programmatic_batch`, or non-dict `pcg`), whose Programmatic batch operation drifts away from `scene_iteration.programmatic_batch` (missing/empty/non-list `scene_iteration.programmatic_batch.operations`, strict-dict-incompatible payloads such as `dict.get(key, default)`, missing or duplicate `batch_scene_iteration_programmatic`, wrong tool, missing `requires_review=true`, mismatched batch operations, `write_path` outside `/Game/AI_Drafts/`, or `arguments.context` drift for `write_scope`, `mode`, or `shot_id`), and plans that declare `scene_iteration.pcg` but have invalid PCG metadata (`graph` without Package.AssetName, non-`AI_Draft_` names, malformed or out-of-scope `json_params`, malformed transform triplets, missing canonical `volume_ref`, non-draft volume actors, or volume actor/name mismatch), are missing or duplicate `spawn_pcg_graph_instance` / `execute_pcg_graph_instance`, whose PCG operation tool drifts away from `PCGToolset.PCGToolset.SpawnGraphInstance` / `PCGToolset.PCGToolset.ExecuteGraphInstance`, whose PCG operation `arguments` stop being JSON objects, whose PCG operation `write_path` drifts away from `/Game/AI_Drafts/`, whose operation arguments drift away from `scene_iteration.pcg.graph`, `name`, `transform`, reflected `jsonParams`, or reflected `pCGVolume`, whose `rollback` is not a dict, whose present `rollback.new_actors` is not a list, or whose list-shaped `rollback.new_actors` omits the declared `scene_iteration.pcg.volume_ref`; this happens before toolset loading, `tools/list`, or PCG write calls, and malformed rollback evidence no longer crashes manifest generation.
- Driver coverage now proves scene-iteration Programmatic batches block before any toolset loading, `tools/list`, or PCG write call, while still generating dangerous-tool approval evidence for the Programmatic operation.
- Scene-iteration Programmatic batch operations now use an explicit fast-beautification DSL allowlist. Planner, driver execute preflight, and R3 readiness reject unsupported operation names such as `delete_actor` before backend preview, toolset loading, or `tools/list`, so the reviewed `ProgrammaticToolset` batch route cannot silently become a destructive or arbitrary-script channel.
- The Programmatic fast-beautification DSL now has per-operation payload policy as well as an operation-name allowlist. Unknown top-level fields such as `script` / `code`, malformed `ensure_folders.paths`, out-of-scope `/Game` paths, malformed common refs/targets/tags/transforms/list payloads, and nested non-scalar `set_post_process.values` block through the shared planner/backend/driver/R3 policy before Programmatic dry-run evidence, toolset loading, or readiness promotion.
- Direct official-backend Programmatic preview now also requires scene-iteration `operations` payloads to carry a dict `arguments.context` with `write_scope == /Game/AI_Drafts/`. This closes the remaining backend-preview gap where hand-authored Programmatic operations could pass payload policy while omitting the same scope context that planner/driver/R3 require.
- Official backend compile now applies the same Programmatic DSL allowlist to `ProgrammaticToolset.ProgrammaticToolset.Execute` backend-preview calls. A hand-authored `batch_scene_iteration_programmatic` operation with an unsupported op cannot become dry-run evidence merely because `ProgrammaticToolset` is preview-only escape-hatch work.
- Driver dangerous-tool approval requests now infer `programmatic_scene_iteration_review` from `scene_iteration.programmatic_batch` even when a hand-edited raw plan omits the planner-added top-level label; this preserves review evidence without making `ProgrammaticToolset` automatically executable.
- V2 R3 readiness now treats OperationPlan `scene_iteration` as planner evidence, discovers scene-iteration-only and malformed scene-iteration plans under `--evidence-root`, summarizes scene iteration count/toolsets/modes plus fast-only count, surfaces PCG graph/name/volume refs, fast scene iteration, and policy gaps in markdown, and rejects Programmatic batch or PCG volume refs that carry `/Game` paths outside `/Game/AI_Drafts/` plus malformed non-bool `include_standard_chain` flags.
- R3 readiness also rejects PCG volume refs whose final actor segment does not match `pcg.name` or does not use the controlled `AI_Draft_` prefix.
- Planner now automatically adds `programmatic_scene_iteration_review` when `scene_iteration.programmatic_batch` is present. R3 planner-evidence readiness mirrors that Programmatic fast-beautification route when a scene-iteration artifact carries executable `operations`: `scene_iteration.programmatic_batch.operations` must be a non-empty list of supported fast-beautification DSL operations, the executable arguments must pass the same Programmatic strict-dict compatibility check as planner/backend compile, must be backed by exactly one `batch_scene_iteration_programmatic` operation, must use `ProgrammaticToolset.ProgrammaticToolset.Execute`, must preserve the declared batch operations, must keep `requires_review=true`, must keep operation `write_path` and `context.write_scope` at `/Game/AI_Drafts/`, must keep `context.mode` aligned with `scene_iteration.mode`, must keep `context.shot_id` aligned with top-level `shot_id`, and must carry the same top-level human-review label.
- R3 planner-evidence readiness now mirrors the PCG raw-plan consistency guard when a scene-iteration artifact carries executable `operations` or `rollback`: PCG spawn/execute operations must be present exactly once each, PCG operation tools must remain `PCGToolset.PCGToolset.SpawnGraphInstance` / `PCGToolset.PCGToolset.ExecuteGraphInstance`, PCG operation `arguments` must remain JSON objects, PCG operation `write_path` must remain `/Game/AI_Drafts/`, spawn arguments must match `scene_iteration.pcg.graph` / `name` / `transform` / optional reflected `jsonParams`, execute arguments must include reflected `pCGVolume` and match `scene_iteration.pcg.volume_ref`, and `rollback.new_actors` must be list-shaped and include that same volume ref.
- R3/G10 cross-evidence readiness now rejects packs where R3 declares PCG scene-iteration graph/name/volume refs but the official backend preview does not contain matching PCG SpawnGraphInstance and ExecuteGraphInstance calls. A generic VP-chain parity report can no longer make PCG scene-iteration planner evidence look ready.
- Boundary: `ProgrammaticToolset` remains classified as `escape_hatch`; the new route gives correct dry-run/backend-preview alignment but does not create an automatic live-execute bypass.
- Focused verification after the Programmatic human-review label guard: planner/R3 review-label focused regressions -> `2 passed`; Programmatic plus PCG scene-iteration focused regressions -> `43 passed`; Programmatic raw-plan drift focused regressions -> `19 passed`; Programmatic R3 plan-drift focused regressions -> `9 passed`; PCG legacy metadata/semantic/jsonParams/rollback/write-path/tool-drift focused regressions remain covered by planner/backend/client/driver/R3 focused suites.
- Current PCG direct tool-name backend compile verification: `python -m pytest src/amara_local/tests/test_backend_router.py -q` -> `37 passed`.
- Current Programmatic DSL payload-policy verification: `python -m pytest src/amara_local/tests/test_planner.py -q -k bad_ensure_folders_payload` -> `1 passed`; `python -m pytest src/amara_local/tests/test_backend_router.py -q -k "nested_script_field or bad_post_process_values"` -> `2 passed`; `python -m pytest src/amara_local/tests/test_backend_router.py -q -k context_write_scope_drift` -> `3 passed`; `python -m pytest src/amara_local/tests/test_driver.py -q -k bad_post_process_values` -> `1 passed`; `python -m pytest src/amara_local/tests/test_v2_readiness_pack.py -q -k "programmatic_plan_drift and scalar"` -> `1 passed`.
- Current integration verification: repo-root `python -m pytest amara-local\src\amara_local\tests -q` -> `791 passed`; repo-root `python -m pytest -q` -> `1107 passed`; `git diff --check` -> clean.

## Non-Scope For This Review

- Dirty runtime/project files under `../amara-research` are not part of the `amara-local` review or commits.
- `amara-local` backend inventory validation uses the local schema copy at `src/amara_local/backends/backend_inventory.schema.json`; the dirty `../amara-research/backend_inventory.schema.json` file is not required for tests.
- VibeUE and Monolith are not execute-routable backends.
- StraySpark and UE-MCP are not code dependencies and are not execute-routable backends.
- Dangerous tool approval artifacts are audit records only; they do not bypass automatic execute blocking.

## Opus Return Closure

Opus commit `f77996c` added a review report only and rejected the prior engineering state as NOT-READY. The three blocking items are now closed in `amara-local`:

- B1/B2: R3 skill-pack `technique_ref` closure is implemented end to end. `build_operation_plan()` promotes skill-pack `technique_ref` values into top-level `technique_refs` with order-preserving de-duplication, and V2 readiness blocks externally supplied planner evidence when a skill pack is not linked to OperationPlan `technique_refs`.
- B3: backend inventory schema validation no longer depends on the out-of-scope `../amara-research` dirty schema; tests load the local `amara_local.backends` schema copy.
- Additional V1 hardening: G1 rejects supplied plan evidence with writes outside `/Game/AI_Drafts/` or missing `asserted_scope=True`; G2 rejects dry-run reports whose `planned_writes` fail the same boundary check and now requires dry-run report `blockers: []`. G2 also requires `manifest_path` to resolve to a real dry-run manifest file with `mode=dry_run` and `blockers: []`, so an embedded report `manifest` cannot substitute for missing or execute-mode dry-run manifest evidence. G2/G5 require an execute manifest with `blockers: []`, and evidence-root discovery prefers blocker-free execute manifests while binding screenshot evidence to the selected manifest. G3 no longer accepts text-only retrieval evidence; at least one candidate must carry a visual reason, non-empty `score_breakdown.visual`, an existing thumbnail file, and positive three-axis bounds. G4 no longer accepts a bare source-style `technique_ref`; a valid plan must include a Study skill pack with matching `study.technique_card` provenance, source metadata, top-level technique-ref linkage, and a card id that appears in the KB query evidence. Evidence-root discovery now prefers a KB/plan pair whose card ids actually match, so stale but individually valid KB JSON cannot shadow the plan evidence. G6 no longer accepts only pytest/coverage text; it also requires a passed `amara_local.v1_safety_checklist` JSON with write-scope, protected-asset, dry-run-default, local-embedding, no-hardcoded-secret, and no-external-egress checks. G7 no longer accepts bare `{"status":"passed"}` seed evidence, and G8 no longer accepts a generic blocker file with only `connection reset` / `missing tool` text. G8 requires blocker status plus a concrete failure reason, tool or operation context, and argument/parameter context.
- Verification was rerun from `D:\workspace\ue5-niagara\amara-local` after these fixes.

## Verification

```bash
python -m pytest amara-local/src/amara_local/tests -q
python -m pytest -q
```

Historical 2026-06-11 local and repository evidence, superseded by the current integration verification above:

```text
cd D:\workspace\ue5-niagara\amara-local
python -m pytest src/amara_local/tests -q
775 passed

cd D:\workspace\ue5-niagara
python -m pytest -q
1089 passed
```
