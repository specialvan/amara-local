# UE5.8 Virtual Production Phase 1 Design

Date: 2026-06-03

## Context

The active goal is to continue the UE5.8 virtual-production PoC. Phase 0 is complete for the prepared MetaHumans UE5.8 copy:

- UE editor: `G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe`
- Project: `D:\epicgames\ueprojects\MetaHumans_UE58_AI_PoC\MetaHumans.uproject`
- MCP endpoint: `http://127.0.0.1:8586/mcp`
- Current level: `/Game/Levels/MetaHumanSample`
- Inventory evidence: 51 actors, 727 assets

The user selected approach A: a minimal controllable virtual-production draft. The design must also respect the user's concerns:

- PCG is not reliable enough for this stage.
- Blueprint graph automation often fails and should not be the main path.
- MCP cannot reliably understand what a model looks like or whether a city/object placement is aesthetically correct.
- Human review is still better for visual judgment; AI should handle structured, repeatable, verifiable operations.

## Objective

Create a 5-second draft cinematic in the UE5.8 MetaHumans PoC copy:

- A simple camera push-in around the existing MetaHuman sample scene.
- A manga-impact Niagara particle-flow effect placed near the character or background.
- All created assets and reports are under `/Game/AI_Drafts/`.
- The result is verifiable through asset existence checks, scene inventory, Sequencer checks, and editor screenshot evidence.

This phase is not complete until a screenshot or preview artifact proves the editor state can be inspected.

## Non-Goals

This phase will not:

- Generate cities or large environments with PCG.
- Auto-author complex Blueprint graphs.
- Modify or overwrite original MetaHumans sample assets.
- Depend on third-party GitHub plugins.
- Claim semantic model understanding beyond asset names, actor names, transforms, and screenshots.
- Run a final high-cost MRQ render without explicit user approval.

## Target Assets

Create or verify these paths:

```text
/Game/AI_Drafts/
/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s
/Game/AI_Drafts/Niagara/NS_AI_MangaImpact
/Game/AI_Drafts/Reports/
```

If an asset already exists, inspect before reuse. Do not overwrite a draft asset unless it is clearly an AI draft and the operation is documented in the report.

## Scene Strategy

Use the current `/Game/Levels/MetaHumanSample` as the host scene. Do not change the original sample sequence. Prefer existing scene anchors:

- Character actor: `/Game/Levels/MetaHumanSample.MetaHumanSample:PersistentLevel.BP_Ada_C_1`
- Existing cameras: `Cam_Mid`, `Cam_Near`, `Cam_Moving`, `Cam_Far`
- Existing sample sequence actor: `MetaHumanSample_Sequence` is read-only for this phase

The first draft can use a new or duplicated draft camera under an AI draft label/folder. If the toolset makes creating a new camera unsafe, use viewport positioning and actor placement as the first visual proof, then defer Sequencer camera binding to the next checkpoint.

## Niagara Effect Strategy

The initial effect is intentionally simple:

- Direction: edge-to-center or side-rear-to-character flow.
- Shape: speed-line particles plus ink-like burst accents.
- Motion: curl-noise trails, not full SPH/fluid simulation.
- Controls: `Intensity`, `BurstCount`, `Lifetime`, `ColorA`, `ColorB`, `FlowDirection`, `CurlNoiseScale`.

Implementation should inspect the live `NiagaraToolsets.NiagaraToolset_System` schema before calling write tools. If creating a full Niagara system through MCP is not stable, the fallback is to create a draft report and a deferred actor/component plan, not to force fragile Blueprint or PCG work.

## Sequencer Strategy

The target sequence is 5 seconds:

- Create `/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s`.
- Set playback range to approximately 5 seconds.
- Bind a camera or camera-like actor.
- Add a simple push-in motion.
- Bind or trigger the draft Niagara effect if the required tool calls are stable.

The work should not touch `/Game/Levels/MetaHumanSample.MetaHumanSample:PersistentLevel.MetaHumanSample_Sequence` or any source sample sequence asset.

## Verification

Minimum verification for Phase 1:

1. `AssetTools.exists` confirms `/Game/AI_Drafts/`.
2. `AssetTools.exists` confirms the draft sequence asset or records why it could not be created.
3. `AssetTools.exists` confirms the draft Niagara asset or records why it could not be created.
4. `SceneTools.find_actors` or equivalent confirms any placed draft actor/component.
5. `SequencerTools` confirms sequence range and camera binding when the sequence is created.
6. `EditorAppToolset.CaptureEditorImage` or `SlateInspectorToolset.Screenshot` produces a screenshot artifact.
7. A JSON or Markdown report is written under a safe local or `/Game/AI_Drafts/Reports/` path describing actions and evidence.

## Error Handling

- If MCP write calls fail, stop and inspect the specific tool schema/error before trying another write path.
- If a tool would affect original sample assets, skip it and record the reason.
- If the tool cannot create a stable Niagara system, preserve the camera/sequence progress and document the Niagara blocker.
- If UE becomes unresponsive, do not issue additional write calls until the process and port state are verified.

## Acceptance Criteria

Phase 1 is accepted when current evidence proves:

- The UE5.8 MetaHumans PoC copy is the active project.
- No original MetaHumans project or original sample sequence was modified.
- Draft work is scoped to `/Game/AI_Drafts/`.
- A 5-second draft sequence and/or a documented partial sequence checkpoint exists.
- A manga-impact Niagara draft asset and/or a documented Niagara blocker exists.
- A screenshot/report artifact exists for review.

If only a partial checkpoint is achieved, the goal remains active and the report must state the next concrete MCP call or manual UE step.
