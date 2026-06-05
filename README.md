# UE5 Niagara Manga Motion Pipeline

Governance-first project for Phase-1 closed-loop delivery plus isolated Amara engineering packages.

## Quick Start

```bash
python -m pip install -e .[dev]
python -m pytest -v
python -m ue5_mangju_pipeline.cli run-preview --script tests/fixtures/scripts/basic_short_script.txt
python -m ue5_mangju_pipeline.cli run-governed --script tests/fixtures/scripts/basic_short_script.txt --feedback "节奏总体可用" --pipeline-version 0.2.0
python -m ue5_mangju_pipeline.cli validate-ue5-context --live-context-json docs/ue5/live_context.sample.json
python -m ue5_mangju_pipeline.cli apply-ue5 --bundle outputs/pipeline/<trace_id>.preview_bundle.json
python -m ue5_mangju_pipeline.cli apply-ue5 --bundle outputs/pipeline/<trace_id>.preview_bundle.json --bridge-module ue5_mangju_pipeline.integrations.ue5.unreal_live_bridge_project --live-context-json docs/ue5/live_context.sample.json --live
```

## Amara Packages

| Package | Purpose |
| --- | --- |
| `amara-local/` | Local Amara plugin development, UE/MCP execution, safety, templates, acceptance |
| `amara-study/` | Extension knowledge base: ingest, TechniqueCards, store/catalog, Study acceptance |
| `amara-research/` | Research and development方案输入: MCP backends, scorecards, probe scripts, roadmap |

Python import names remain stable:

- `amara_local` is discovered from `amara-local/src`.
- `study` is discovered from `amara-study`.

## Start Here

- `amara-local/`
- `amara-study/`
- `amara-research/`

## Implemented Baseline

- T1 script structuring
- T2 schema and validation
- T3 storyboard generation
- T4 action orchestration
- T5 VFX parameter generation
- T6 UE5 project assembly
- T7 render control
- T8 minimum closed-loop integration
- T9 styleboard generation
- T10 consistency validation
- T11 feedback learning log
- UE5 apply adapters (Sequencer/Niagara/MRQ, dry-run + live runtime)

## UE5 Live Notes

- `apply-ue5 --live` will use direct `unreal.apply_*` hooks first.
- If direct hooks are missing, runtime will load a bridge module.
- Default bridge template: `ue5_mangju_pipeline.integrations.ue5.unreal_live_bridge_template`.
- You can set custom bridge module via project payload key `ue5_bridge_module`.
- CLI supports non-invasive injection: `--bridge-module`, `--disable-bridge`, `--live-context-json`.
- CLI supports preflight validation: `validate-ue5-context` (`--live` optional for runtime asset checks).
