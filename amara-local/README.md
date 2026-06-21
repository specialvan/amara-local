# amara-local

Local Amara plugin package.

This package owns the executable Amara local plugin work: `amara_local` Python source, UE/MCP execution adapters, safety gates, templates, dry-run/live driver, rollback, asset retrieval, Study read-only consumption, and Amara V1/V2 planning material.

## UE Version Policy

- Active plugin development targets UE5.8 through the official `official_ue58_mcp` backend.
- UE5.7 material is frozen as backup/reference only; do not add new active development, backend inventory, or execution work for UE5.7.
- Historical UE5.7 research may remain cited when explaining Amara's origin or third-party precedent, but implementation and acceptance work should resolve to UE5.8.
- UE5.8 MCP interface pitfalls and toolset discovery rules are tracked in `docs/opus-research/ue58-mcp-adaptation-notes.md`.

## Entry Points

- Handoff: `OPUS_REVIEW_HANDOFF.md`
- Source: `src/amara_local/` inside this package (`amara-local/src/amara_local/` from repo root)
- Product/research docs: `docs/opus-research/`
- Opus review evidence: `opus-review/`

## Simple Virtual Production

The fastest UE5.8 path is:

```bash
amara-local vp simple --output-root outputs/simple-vp --trace-id trace-simple-vp
```

This creates a standard ink-impact Niagara + push-in Sequencer plan under `/Game/AI_Drafts/`, writes `shot_spec.json`, `plan.json`, `report.json`, `manifest.json`, and `seed_compare.json`, and dry-run compiles the plan through the `official_ue58_mcp` backend preview.

To also write a V1 acceptance pack summary for the simple VP run:

```bash
amara-local vp simple --output-root outputs/simple-vp --trace-id trace-simple-vp --acceptance-pack-output outputs/simple-vp/trace-simple-vp/V1-acceptance-pack.md --acceptance-summary-output outputs/simple-vp/trace-simple-vp/V1-acceptance-summary.json
```

Live UE execution is explicit, and `--execute` auto-starts or reuses UE5.8 by
default:

```bash
amara-local vp simple --output-root outputs/simple-vp --trace-id trace-simple-vp-live --execute --backend official_ue58_mcp --mcp-url http://127.0.0.1:8586/mcp --ue-root "G:\SteamLibrary\UE_5.8" --uproject "D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject"
```

Execute mode starts `UnrealEditor.exe` with `-ModelContextProtocolStartServer`
and `-ModelContextProtocolPort=<port>` if the MCP endpoint is not already
ready. The report's `ue_launch.port_owner` field records the best-effort local
TCP listener PID/process metadata for the MCP port when available. Use
`--no-auto-start-ue` only when an external process manager owns the editor
lifecycle.

Execute mode still uses the normal UE5.8 MCP toolset loading, tool-search-aware
schema preflight, `/Game/AI_Drafts/` write guard, manifest, blocker, rollback,
and viewport screenshot evidence path.

The live simple VP chain creates visible draft scene actors in addition to the
draft assets: a cube hero proxy from `/Engine/BasicShapes/Cube`, the generated
Niagara system actor, a camera actor, and a key-light actor. Their live UE
`refPath` values are captured into `manifest.rollback.new_actors` with
`AI_Draft_` labels so rollback can remove UE-generated `*_UAID_*` actor refs.
The current scene pass expands that proxy set into stage dressing, hero
silhouette parts, ink shard guide geometry, and a three-point PointLight rig.
PointLight components are resolved from captured `AI_Draft_` actor labels through
`ObjectTools.get_properties(pointLightComponent)` and configured with
schema-backed JSON-string `ObjectTools.set_properties` calls guarded by a strict
light-property whitelist.
`CaptureViewport` now writes two review images: a clean composition screenshot
without labels and a bounded label-evidence screenshot
(`maxLabelDistance=2600`, `maxLabels=8`). Latest live evidence for this path is
`outputs/simple-vp/trace-simple-vp-live-dual-captures-1`: `status=executed`, 50
operations, 61 MCP tool calls, 0 blockers, V1 G1-G8 pass, and screenshots at
1286x548:
`screenshots/composition-clean.png` (718758 bytes) and
`screenshots/composition-labels.png` (691072 bytes).
The acceptance summary also includes `vp_completion` for the 7 V3 stages and
`vp_complete`; the current dual-capture trace is intentionally
`vp_complete=false` because set/assets/lighting/fx/render remain blockout or
placeholder evidence.

When `--execute` is combined with `--acceptance-pack-output`, the command first writes a separate dry-run preflight report and then runs the live UE execution so the generated acceptance pack can reference both dry-run and live evidence.

## Test

```bash
python -m pytest amara-local/src/amara_local/tests -q
```
