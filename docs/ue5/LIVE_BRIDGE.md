# UE5 Live Bridge

## Purpose

`apply-ue5 --live` needs an object exposing:

- `apply_sequencer_track(shot_id, track)`
- `apply_niagara_system(effect_id, system)`
- `apply_render_job(job_id, job)`

The runtime resolves this object in order:

1. Direct hooks on `unreal` module (if all methods exist)
2. Bridge factory injected into `UE5Runtime(...)`
3. Bridge module from payload key `ue5_bridge_module`
4. Default template module `ue5_mangju_pipeline.integrations.ue5.unreal_live_bridge_template`

## Payload Keys

- `ue5_live_context.level_sequence_path`
- `ue5_live_context.niagara_asset_map`
- `ue5_live_context.render_preset_map`
- `ue5_bridge_module` (optional custom module path)
- `disable_ue5_bridge` (optional bool, disables bridge fallback)

## Custom Bridge Module Contract

Module must expose:

```python
def build_unreal_bridge(unreal_module, project_payload):
    return bridge_object
```

`bridge_object` must implement the three `apply_*` methods above.

## CLI Injection

`apply-ue5` supports runtime payload injection without editing bundle JSON:

- `--bridge-module <module.path>`
- `--disable-bridge`
- `--live-context-json <path/to/context.json>`

Context JSON example:

```json
{
  "level_sequence_path": "/Game/Cinematics/LS_Comic_Main",
  "niagara_asset_map": {
    "sword_aura": "/Game/VFX/NS_SwordAura",
    "trail": "/Game/VFX/NS_Trail",
    "ink": "/Game/VFX/NS_Ink"
  },
  "render_preset_map": {
    "preview": "/Game/MRQ/Preset_Preview",
    "final": "/Game/MRQ/Preset_Final"
  }
}
```

## Preflight Validation Command

Use this before `apply-ue5 --live`:

```bash
python -m ue5_mangju_pipeline.cli validate-ue5-context \
  --live-context-json docs/ue5/live_context.sample.json \
  --bundle outputs/pipeline/<trace_id>.preview_bundle.json \
  --output outputs/ue5_context_report.json
```

Use `--live` to verify asset existence via UE5 runtime:

```bash
python -m ue5_mangju_pipeline.cli validate-ue5-context \
  --live-context-json docs/ue5/live_context.sample.json \
  --bundle outputs/pipeline/<trace_id>.preview_bundle.json \
  --live
```
