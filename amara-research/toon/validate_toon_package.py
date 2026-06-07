"""Validate the toon research package.

This script keeps the research package consumable by later PRD and
implementation work. It deliberately verifies the static contracts only; it
does not claim that a UE project has rendered the spike.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path
from typing import Iterable
from urllib.parse import unquote

try:
    import jsonschema
except Exception:  # pragma: no cover - exercised only in lean environments
    jsonschema = None


ROOT = Path(__file__).resolve().parent

REQUIRED_FILES = [
    "README.md",
    "OPUS_REVIEW_HANDOFF.md",
    "reviews/opus/2026-06-06-toon-review-closure.md",
    "test_validate_toon_package.py",
    "01-cn-ue5-anime-production-lines.md",
    "02-production-npr-toolchain.md",
    "03-pipeline-plugins-skills.md",
    "04-niagara-anime-fx-playbook.md",
    "05-asset-compounding-roadmap.md",
    "06-vfx-local-reproduction-matrix.md",
    "07-amara-local-implementation-handoff.md",
    "08-global-ue-animation-pipeline-patterns.md",
    "09-procurement-and-fork-scorecard.md",
    "10-local-reproduction-spike-plan.md",
    "11-research-coverage-and-decision-audit.md",
    "12-local-environment-probe.md",
    "13-next-wave-pipeline-vfx-deep-dive.md",
    "14-market-to-local-reproduction-decision-map.md",
    "15-production-vfx-landing-priority-stack.md",
    "16-mature-ue5-animation-casebook.md",
    "17-2026-market-pipeline-addendum.md",
    "source-registry.md",
    "claim-register.seed.json",
    "asset_primitive.schema.json",
    "toon_styleboard.schema.json",
    "toon_operation_plan.schema.json",
    "toon_reproduction_manifest.schema.json",
    "toon_vfx_reproducibility_manifest.schema.json",
    "local_ue_environment.schema.json",
    "local_ue_environment.latest.json",
    "ue_smoke_probe.schema.json",
    "ue_smoke_probe.latest.json",
    "ue_sandbox_apply.schema.json",
    "ue_sandbox_apply.latest.json",
    "ue_niagara_primitives.schema.json",
    "ue_niagara_primitives.latest.json",
    "ue_vfx_repro_api.schema.json",
    "ue_vfx_repro_api.latest.json",
    "ue_vfx_cache_bake_apply.schema.json",
    "ue_vfx_cache_bake_apply.latest.json",
    "ue_vfx_preview_capture.schema.json",
    "ue_vfx_preview_capture.latest.json",
    "ue_niagara_template_source.schema.json",
    "ue_niagara_template_source.latest.json",
    "ue_niagara_capture_diagnostics.schema.json",
    "ue_niagara_capture_diagnostics.latest.json",
    "ue_niagara_capture_diagnostics.editor_exec.latest.json",
    "ue_niagara_editor_exec_capture.schema.json",
    "ue_niagara_editor_exec_capture.latest.json",
    "ue_niagara_project_owned_authoring.schema.json",
    "ue_niagara_project_owned_authoring.latest.json",
    "ue_niagara_project_system_wrapper.schema.json",
    "ue_niagara_project_system_wrapper.latest.json",
    "ue_mrg_manifest_probe.schema.json",
    "ue_mrg_manifest_probe.latest.json",
    "ue_image_plate_2d_fx.schema.json",
    "ue_image_plate_2d_fx.latest.json",
    "ue_mrq_preview_render_hash.schema.json",
    "ue_mrq_preview_render_hash.latest.json",
    "ue_mrq_commandline_preview_hash.schema.json",
    "ue_mrq_commandline_preview_hash.latest.json",
    "ue_two_card_fx_library.schema.json",
    "ue_two_card_fx_library.latest.json",
    "ue_texture_source_2d_fx.schema.json",
    "ue_texture_source_2d_fx.latest.json",
    "ue_texture_material_adherence.schema.json",
    "ue_texture_material_adherence.latest.json",
    "ue_texture_material_import.schema.json",
    "ue_texture_material_import.latest.json",
    "ue_texture_card_mrq.schema.json",
    "ue_texture_card_mrq.latest.json",
    "ue_texture_card_layer_split.schema.json",
    "ue_texture_card_layer_split.latest.json",
    "ue_flipbook_tile_policy.schema.json",
    "ue_flipbook_tile_policy.latest.json",
    "ue_flipbook_atlas_source.schema.json",
    "ue_flipbook_atlas_source.latest.json",
    "ue_flipbook_atlas_material_import.schema.json",
    "ue_flipbook_atlas_material_import.latest.json",
    "ue_flipbook_atlas_card_mrq.schema.json",
    "ue_flipbook_atlas_card_mrq.latest.json",
    "ue_flipbook_atlas_frame_index_material.schema.json",
    "ue_flipbook_atlas_frame_index_material.latest.json",
    "ue_flipbook_atlas_frame_index_state_mrq.schema.json",
    "ue_flipbook_atlas_frame_index_state_mrq.latest.json",
    "ue_flipbook_atlas_runtime_playback_mrq.schema.json",
    "ue_flipbook_atlas_runtime_playback_mrq.latest.json",
    "ue_flipbook_atlas_sequencer_parameter_mrq.schema.json",
    "ue_flipbook_atlas_sequencer_parameter_mrq.latest.json",
    "ue_flipbook_atlas_render_budget.schema.json",
    "ue_flipbook_atlas_render_budget.latest.json",
    "ue_ndc_toon_impact_bridge.schema.json",
    "ue_ndc_toon_impact_bridge.latest.json",
    "ue_fbx_cache_sequence_ingest.schema.json",
    "ue_fbx_cache_sequence_ingest.latest.json",
    "vfx_candidate_registry.schema.json",
    "vfx_candidate_registry.seed.json",
    "probe_local_ue_environment.py",
    "scripts/toon_generate_texture_source_2d_fx.py",
    "scripts/toon_probe_texture_material_adherence.py",
    "scripts/toon_probe_texture_card_layer_split.py",
    "scripts/toon_probe_flipbook_tile_policy.py",
    "scripts/toon_generate_flipbook_atlas_source.py",
    "scripts/toon_probe_flipbook_atlas_render_budget.py",
    "ue_scripts/toon_probe_texture_material_import.py",
    "ue_scripts/toon_probe_texture_card_mrq.py",
    "ue_scripts/toon_probe_flipbook_atlas_material_import.py",
    "ue_scripts/toon_probe_flipbook_atlas_card_mrq.py",
    "ue_scripts/toon_probe_flipbook_atlas_frame_index_material.py",
    "ue_scripts/toon_probe_flipbook_atlas_frame_index_state_mrq.py",
    "ue_scripts/toon_probe_flipbook_atlas_runtime_playback_mrq.py",
    "ue_scripts/toon_probe_flipbook_atlas_sequencer_parameter_mrq.py",
    "ue_scripts/toon_smoke_probe.py",
    "ue_scripts/toon_create_sequence_sandbox.py",
    "ue_scripts/toon_create_niagara_placeholders.py",
    "ue_scripts/toon_probe_vfx_repro_api.py",
    "ue_scripts/toon_create_vfx_cache_bake_apply_report.py",
    "ue_scripts/toon_create_vfx_preview_capture_report.py",
    "ue_scripts/toon_create_niagara_template_source_report.py",
    "ue_scripts/toon_create_niagara_capture_diagnostics_report.py",
    "ue_scripts/toon_probe_project_owned_niagara_authoring.py",
    "ue_scripts/toon_probe_project_system_wrapper.py",
    "ue_scripts/toon_probe_mrg_manifest.py",
    "ue_scripts/toon_probe_image_plate_2d_fx.py",
    "ue_scripts/toon_probe_mrq_preview_render_hash.py",
    "ue_scripts/toon_probe_two_card_fx_library.py",
    "ue_scripts/toon_probe_ndc_toon_impact_bridge.py",
    "ue_scripts/toon_probe_fbx_cache_sequence_ingest.py",
    "UE58McpProbe/Content/Python/AmaraToonS23TextureCardMRQExecutor.py",
    "UE58McpProbe/Content/Python/AmaraToonS28FlipbookAtlasCardMRQExecutor.py",
    "UE58McpProbe/Content/Python/AmaraToonS30FrameIndexStateMRQExecutor.py",
    "UE58McpProbe/Content/Python/AmaraToonS31RuntimePlaybackMRQExecutor.py",
    "UE58McpProbe/Content/Python/AmaraToonS32SequencerParameterMRQExecutor.py",
    "fixtures/fx_sword_slash_arc_v1.json",
    "fixtures/fx_manga_focus_burst_v1.json",
    "fixtures/ndc_toon_impact_v1.json",
    "fixtures/fx_aura_loop_v1.json",
    "fixtures/fx_magic_circle_ground_v1.json",
    "fixtures/fbx_cache_sequence_ingest.sample.json",
    "fixtures/toon_styleboard_xuanhuan_v1.json",
    "fixtures/operation_plan.three_shot_vfx.sample.json",
    "fixtures/toon_reproduction_manifest.sample.json",
    "fixtures/toon_vfx_reproducibility_manifest.cache_bake.sample.json",
]

SCHEMA_PAIRS = [
    ("toon_styleboard.schema.json", "fixtures/toon_styleboard_xuanhuan_v1.json"),
    ("toon_operation_plan.schema.json", "fixtures/operation_plan.three_shot_vfx.sample.json"),
    ("toon_reproduction_manifest.schema.json", "fixtures/toon_reproduction_manifest.sample.json"),
    ("toon_vfx_reproducibility_manifest.schema.json", "fixtures/toon_vfx_reproducibility_manifest.cache_bake.sample.json"),
    ("local_ue_environment.schema.json", "local_ue_environment.latest.json"),
    ("ue_smoke_probe.schema.json", "ue_smoke_probe.latest.json"),
    ("ue_sandbox_apply.schema.json", "ue_sandbox_apply.latest.json"),
    ("ue_niagara_primitives.schema.json", "ue_niagara_primitives.latest.json"),
    ("ue_vfx_repro_api.schema.json", "ue_vfx_repro_api.latest.json"),
    ("ue_vfx_cache_bake_apply.schema.json", "ue_vfx_cache_bake_apply.latest.json"),
    ("ue_vfx_preview_capture.schema.json", "ue_vfx_preview_capture.latest.json"),
    ("ue_niagara_template_source.schema.json", "ue_niagara_template_source.latest.json"),
    ("ue_niagara_capture_diagnostics.schema.json", "ue_niagara_capture_diagnostics.latest.json"),
    ("ue_niagara_capture_diagnostics.schema.json", "ue_niagara_capture_diagnostics.editor_exec.latest.json"),
    ("ue_niagara_editor_exec_capture.schema.json", "ue_niagara_editor_exec_capture.latest.json"),
    ("ue_niagara_project_owned_authoring.schema.json", "ue_niagara_project_owned_authoring.latest.json"),
    ("ue_niagara_project_system_wrapper.schema.json", "ue_niagara_project_system_wrapper.latest.json"),
    ("ue_mrg_manifest_probe.schema.json", "ue_mrg_manifest_probe.latest.json"),
    ("ue_image_plate_2d_fx.schema.json", "ue_image_plate_2d_fx.latest.json"),
    ("ue_mrq_preview_render_hash.schema.json", "ue_mrq_preview_render_hash.latest.json"),
    ("ue_mrq_commandline_preview_hash.schema.json", "ue_mrq_commandline_preview_hash.latest.json"),
    ("ue_two_card_fx_library.schema.json", "ue_two_card_fx_library.latest.json"),
    ("ue_texture_source_2d_fx.schema.json", "ue_texture_source_2d_fx.latest.json"),
    ("ue_texture_material_adherence.schema.json", "ue_texture_material_adherence.latest.json"),
    ("ue_texture_material_import.schema.json", "ue_texture_material_import.latest.json"),
    ("ue_texture_card_mrq.schema.json", "ue_texture_card_mrq.latest.json"),
    ("ue_texture_card_layer_split.schema.json", "ue_texture_card_layer_split.latest.json"),
    ("ue_flipbook_tile_policy.schema.json", "ue_flipbook_tile_policy.latest.json"),
    ("ue_flipbook_atlas_source.schema.json", "ue_flipbook_atlas_source.latest.json"),
    ("ue_flipbook_atlas_material_import.schema.json", "ue_flipbook_atlas_material_import.latest.json"),
    ("ue_flipbook_atlas_card_mrq.schema.json", "ue_flipbook_atlas_card_mrq.latest.json"),
    ("ue_flipbook_atlas_frame_index_material.schema.json", "ue_flipbook_atlas_frame_index_material.latest.json"),
    ("ue_flipbook_atlas_frame_index_state_mrq.schema.json", "ue_flipbook_atlas_frame_index_state_mrq.latest.json"),
    ("ue_flipbook_atlas_runtime_playback_mrq.schema.json", "ue_flipbook_atlas_runtime_playback_mrq.latest.json"),
    ("ue_flipbook_atlas_sequencer_parameter_mrq.schema.json", "ue_flipbook_atlas_sequencer_parameter_mrq.latest.json"),
    ("ue_flipbook_atlas_render_budget.schema.json", "ue_flipbook_atlas_render_budget.latest.json"),
    ("ue_ndc_toon_impact_bridge.schema.json", "ue_ndc_toon_impact_bridge.latest.json"),
    ("ue_fbx_cache_sequence_ingest.schema.json", "ue_fbx_cache_sequence_ingest.latest.json"),
    ("vfx_candidate_registry.schema.json", "vfx_candidate_registry.seed.json"),
]

PRIMITIVE_FIXTURES = [
    "fixtures/fx_sword_slash_arc_v1.json",
    "fixtures/fx_manga_focus_burst_v1.json",
    "fixtures/ndc_toon_impact_v1.json",
    "fixtures/fx_aura_loop_v1.json",
    "fixtures/fx_magic_circle_ground_v1.json",
]

COVERAGE_PATTERNS = {
    "domestic-vendors": r"厂商|玄机|斗罗|米哈游|艺画|追光|B站|遮天|沧元图",
    "npr-toolchain": r"Genshin|cel|描边|毛发|布料|后期|license|插件|开源",
    "pipeline-skills": r"NPR shader|auto-outline|Sequencer|MRQ|Niagara|skill|plugin|一人|Data Channels",
    "niagara-vfx": r"Niagara|刀光|爆气|法阵|速度线|fork|port|复利|Examples Pack",
    "asset-compounding": r"资产复利|AssetPrimitive|阶段|验收|DoD|manifest",
    "local-reproduction": r"R0|R1|R2|R3|R4|本地复现|OperationPlan|NDC_ToonImpact",
    "implementation-handoff": r"capability|schema|dry-run|rollback|toon-apply-ue5|AssetPrimitive",
    "global-patterns": r"Yuki 7|Armored Saurus|DNEG|Big City Greens|Max & the Midknights|Animation Field Guide|Style Guide|DCC",
    "procurement": r"采购|私有 fork|benchmark|toon-vendor-evaluate|Fab|Reference Only|Standard License",
    "local-spike": r"3-shot|toon-validate-plan|LS_EpisodePreview|shot_010|shot_020|shot_030|S0|S5|复利验证",
    "candidate-registry": r"vfx_candidate_registry|candidate_id|adoption_decision|implement_now|benchmark_only|technique_only|phase2_spike",
    "styleboard": r"toon_styleboard|styleboard_id|lighting|materials|outline|animation|emissive_ceiling|stencil_policy",
    "coverage-audit": r"原始需求覆盖矩阵|当前不应声称|本地实测成功标准|下一步最短路径",
    "environment-probe": r"UE58McpProbe|UnrealEditor\.exe|EngineAssociation|MovieRenderPipeline|NiagaraMRQ|live spike",
    "next-wave-deep-dive": r"KPop Demon Hunters|Sim Cache|Lightweight Emitters|Flipbook Baker|Sparse Volume|Substrate|Game Animation Sample|Project GROT",
    "editor-exec-capture": r"S9|ExecutePythonScript|D3D12|populated_cache_frames|ue_niagara_editor_exec_capture",
    "project-owned-authoring": r"S10|project-owned|NiagaraEmitterFactoryNew|add_emitter_handle|ue_niagara_project_owned_authoring",
    "project-system-wrapper": r"S11|AmaraToonNiagaraAuthoring|AddEmitterToSystem|project_owned_system_with_emitter|ue_niagara_project_system_wrapper",
    "market-local-decision-map": r"A-COM|Odyssey|Movie Render Graph|Image Plate|mrg_render_manifest_callback|S12|hybrid_2d_niagara_fx_stack",
    "mrg-manifest-probe": r"S12|mrg_manifest_probe|MoviePipelineQueue|MovieGraph|render_manifest_contract|ue_mrg_manifest_probe",
    "production-vfx-landing-stack": r"S13|S14|S15|S16|image_plate_2d_fx_probe|project_owned_visible_niagara|MRG manifest|Data Channel impact",
    "image-plate-2d-fx-probe": r"S13|image_plate_2d_fx|project_owned_2d_layer_sequence_bound|M_MangaFocusBurst2D_Debug|LV_ImagePlate2DFXProbe",
    "mrq-preview-render-hash-probe": r"S16|mrq_preview_render_hash|mrq_render_requested_no_completion|MoviePipelinePIEExecutor|ue_mrq_preview_render_hash",
    "mrq-commandline-preview-hash-probe": r"S17|mrq_commandline_preview_hash|mrq_commandline_|AmaraToonMRQCommandlineExecutor|ue_mrq_commandline_preview_hash",
    "two-card-fx-library-probe": r"S19|two_card_fx_library|two_card_nonblack_render_frame|fx_sword_slash_arc_v1|ue_two_card_fx_library",
    "texture-source-2d-fx-probe": r"S20|texture_source_2d_fx|project_owned_texture_source_png_hashes|ue_texture_source_2d_fx",
    "texture-material-import-probe": r"S22|texture_material_import|ue_texture2d_material_binding_assets|ue_texture_material_import",
    "texture-card-mrq-probe": r"S23|texture_card_mrq|texture_card_nonblack_render_frame|ue_texture_card_mrq",
    "texture-card-layer-split-probe": r"S24|texture_card_layer_split|beauty_debug_proxy_split_manifest|ue_texture_card_layer_split",
    "flipbook-tile-policy-probe": r"S25|flipbook_tile_policy|flipbook_tile_policy_manifest|ue_flipbook_tile_policy",
    "flipbook-atlas-source-probe": r"S26|flipbook_atlas_source|flipbook_atlas_source_png_hashes|ue_flipbook_atlas_source",
    "flipbook-atlas-material-import-probe": r"S27|flipbook_atlas_material_import|ue_flipbook_atlas_texture_material_binding_assets|ue_flipbook_atlas_material_import",
    "flipbook-atlas-card-mrq-probe": r"S28|flipbook_atlas_card_mrq|flipbook_atlas_card_nonblack_render_frame|ue_flipbook_atlas_card_mrq",
    "flipbook-atlas-frame-index-material-probe": r"S29|flipbook_atlas_frame_index_material|ue_flipbook_atlas_frame_index_material_graph_bound|ue_flipbook_atlas_frame_index_material",
    "flipbook-atlas-frame-index-state-mrq-probe": r"S30|flipbook_atlas_frame_index_state_mrq|flipbook_atlas_frame_index_state_delta_mrq_frames|ue_flipbook_atlas_frame_index_state_mrq",
    "flipbook-atlas-runtime-playback-mrq-probe": r"S31|flipbook_atlas_runtime_playback_mrq|flipbook_atlas_runtime_frame_index_playback_mrq_frames|ue_flipbook_atlas_runtime_playback_mrq",
    "flipbook-atlas-sequencer-parameter-mrq-probe": r"S32|flipbook_atlas_sequencer_parameter_mrq|flipbook_atlas_sequencer_parameter_mrq|ue_flipbook_atlas_sequencer_parameter_mrq",
    "flipbook-atlas-render-budget-probe": r"S33|flipbook_atlas_render_budget|flipbook_atlas_render_budget_manifest|ue_flipbook_atlas_render_budget",
    "ndc-impact-listener-probe": r"S18|ndc_toon_impact_bridge|ndc_payload_contract|ndc_toon_impact_v1|ue_ndc_toon_impact_bridge",
    "mature-casebook": r"Gundam|Secret Level|War Is Over|Spice Frontier|BellyFant|S17|mrq_commandline_preview_hash",
    "market-pipeline-addendum": r"Malanca|OddBot|Odyssey|S18A|fbx_cache_sequence_ingest|groom_toon_surface_probe",
    "fbx-cache-sequence-ingest-probe": r"S18A|fbx_cache_sequence_ingest|proxy_cache_sequence_bound|ue_fbx_cache_sequence_ingest|classic_cg_proxy_cache",
}

PLACEHOLDER_PATTERN = re.compile(r"TBD|TODO|FIXME|<placeholder>|搜索关键词|N/A")
SOURCE_ID_PATTERN = re.compile(r"^\| ([A-Z0-9][A-Z0-9-]+) \|")
SHA256_PATTERN = re.compile(r"\b[a-f0-9]{64}\b")
MARKDOWN_LINK_PATTERN = re.compile(r"!?\[[^\]\n]+\]\(([^)\n]+)\)")
URI_SCHEME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")

DOCUMENTED_OUTPUT_HASH_REQUIREMENTS = [
    {
        "report": "ue_mrq_commandline_preview_hash.latest.json",
        "references": {
            "README.md": 1,
            "12-local-environment-probe.md": 1,
            "15-production-vfx-landing-priority-stack.md": 1,
            "17-2026-market-pipeline-addendum.md": 1,
            "source-registry.md": 1,
        },
    },
    {
        "report": "ue_two_card_fx_library.latest.json",
        "references": {
            "README.md": 2,
            "12-local-environment-probe.md": 2,
            "15-production-vfx-landing-priority-stack.md": 1,
            "17-2026-market-pipeline-addendum.md": 1,
            "source-registry.md": 1,
        },
    },
    {
        "report": "ue_texture_source_2d_fx.latest.json",
        "references": {
            "README.md": 1,
            "12-local-environment-probe.md": 1,
            "15-production-vfx-landing-priority-stack.md": 1,
            "17-2026-market-pipeline-addendum.md": 1,
            "source-registry.md": 1,
        },
    },
    {
        "report": "ue_flipbook_atlas_source.latest.json",
        "references": {
            "README.md": 1,
            "12-local-environment-probe.md": 1,
            "15-production-vfx-landing-priority-stack.md": 1,
            "17-2026-market-pipeline-addendum.md": 1,
            "source-registry.md": 1,
        },
    },
    {
        "report": "ue_flipbook_atlas_frame_index_state_mrq.latest.json",
        "references": {
            "README.md": 1,
            "12-local-environment-probe.md": 1,
            "15-production-vfx-landing-priority-stack.md": 1,
            "17-2026-market-pipeline-addendum.md": 1,
            "source-registry.md": 1,
        },
    },
    {
        "report": "ue_flipbook_atlas_runtime_playback_mrq.latest.json",
        "references": {
            "README.md": 1,
            "12-local-environment-probe.md": 1,
            "15-production-vfx-landing-priority-stack.md": 1,
            "17-2026-market-pipeline-addendum.md": 1,
            "source-registry.md": 1,
        },
    },
]


def load_json(relative_path: str) -> object:
    return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))


def all_text_files() -> Iterable[Path]:
    yield from ROOT.rglob("*.md")
    yield from ROOT.rglob("*.json")


def fail(message: str) -> None:
    raise SystemExit(f"FAIL: {message}")


def normalize_markdown_local_link_target(raw_target: str) -> str | None:
    target = raw_target.strip()
    if not target or target.startswith("#") or URI_SCHEME_PATTERN.match(target):
        return None
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1].strip()
    target = target.split("#", 1)[0]
    if not target:
        return None
    return unquote(target)


def markdown_link_validation_root() -> Path:
    return ROOT.parent


def check_markdown_local_links(root: Path = ROOT) -> None:
    broken: list[str] = []
    checked = 0
    for path in root.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        for match in MARKDOWN_LINK_PATTERN.finditer(text):
            target = normalize_markdown_local_link_target(match.group(1))
            if target is None:
                continue
            checked += 1
            target_path = Path(target)
            candidate = target_path if target_path.is_absolute() else path.parent / target_path
            if not candidate.exists():
                broken.append(f"{path.relative_to(root)}:{target}")
    if broken:
        fail("broken markdown local links found:\n" + "\n".join(broken))
    print(f"MARKDOWN LOCAL LINKS OK count={checked}")


def resolve_output_file(path_text: str) -> Path | None:
    path = Path(path_text)
    candidates = [path]
    parts = list(path.parts)
    if "outputs" in parts:
        output_index = parts.index("outputs")
        candidates.append(ROOT.parent / Path(*parts[output_index:]))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def check_output_file_hashes(report: dict, label: str) -> None:
    for output in report.get("outputs", {}).get("files", []):
        expected_hash = output.get("sha256")
        if not expected_hash:
            continue
        path_text = output.get("path", "")
        output_path = resolve_output_file(path_text)
        if output_path is None:
            print(f"OUTPUT HASH SKIP {label} missing={path_text}")
            continue
        actual_size = output_path.stat().st_size
        if "size_bytes" in output and output["size_bytes"] != actual_size:
            fail(
                f"{label} output size mismatch for {path_text}: "
                f"{output['size_bytes']} != {actual_size}"
            )
        actual_hash = hashlib.sha256(output_path.read_bytes()).hexdigest()
        if expected_hash != actual_hash:
            fail(
                f"{label} output hash mismatch for {path_text}: "
                f"{expected_hash} != {actual_hash}"
            )


def check_ndc_binding_manifest_file(report: dict, expected_count: int) -> None:
    binding = report["binding_manifest"]
    manifest_path = resolve_output_file(binding.get("path", ""))
    if manifest_path is None:
        if binding.get("written") is True:
            fail(
                "UE NDC toon impact bridge binding manifest missing: "
                f"{binding.get('path', '')}"
            )
        print(f"NDC BINDING MANIFEST SKIP missing={binding.get('path', '')}")
        return

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    target = report["target"]
    expected_payload_ids = [
        payload["payload_id"] for payload in report["payload_contract"]["payloads"]
    ]
    if len(expected_payload_ids) != expected_count:
        fail("UE NDC toon impact bridge report payload_ids count mismatch")

    expected_fields = {
        "manifest_id": "S18_ndc_toon_impact_binding_manifest",
        "plan_trace_id": report["plan_trace_id"],
        "styleboard_id": report["styleboard_id"],
        "primitive_id": target["primitive_id"],
        "operation_id": target["operation_id"],
        "shot_id": target["shot_id"],
        "target_sequence": target["sequence"],
        "target_sequence_exists": binding["target_sequence_exists"],
        "listener_asset_path": report["listener_asset"]["asset_path"],
        "listener_asset_exists": report["listener_asset"]["exists"],
        "payload_count": expected_count,
        "frame_range": report["payload_contract"]["frame_range"],
    }
    for key, expected_value in expected_fields.items():
        if manifest.get(key) != expected_value:
            fail(
                "UE NDC toon impact bridge binding manifest "
                f"{key} mismatch: {manifest.get(key)} != {expected_value}"
            )
    if manifest.get("payload_ids") != expected_payload_ids:
        fail("UE NDC toon impact bridge binding manifest payload_ids mismatch")
    if manifest.get("rollback_entries") != binding["rollback_entries"]:
        fail("UE NDC toon impact bridge binding manifest rollback_entries mismatch")
    print(
        "NDC BINDING MANIFEST FILE OK "
        f"payloads={manifest['payload_count']}"
    )


def check_two_card_render_manifest_file(report: dict) -> None:
    manifest_path = resolve_output_file(report["outputs"].get("manifest_path", ""))
    if manifest_path is None:
        local_outputs = [
            output
            for output in report["outputs"].get("files", [])
            if resolve_output_file(output.get("path", "")) is not None
        ]
        if local_outputs:
            fail(
                "UE two-card FX library render manifest missing: "
                f"{report['outputs'].get('manifest_path', '')}"
            )
        print(f"TWO-CARD RENDER MANIFEST SKIP missing={report['outputs'].get('manifest_path', '')}")
        return

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_fields = {
        "mode": report["mode"],
        "plan_trace_id": report["plan_trace_id"],
        "styleboard_id": report["styleboard_id"],
        "target_primitive_ids": report["target_primitive_ids"],
    }
    for key, expected_value in expected_fields.items():
        if manifest.get(key) != expected_value:
            fail(
                "UE two-card FX library render manifest "
                f"{key} mismatch: {manifest.get(key)} != {expected_value}"
            )

    commandline_keys = ["executor_class", "sequence", "output_resolution"]
    for key in commandline_keys:
        if manifest["commandline_job"].get(key) != report["commandline_job"].get(key):
            fail(
                "UE two-card FX library render manifest commandline_job "
                f"{key} mismatch"
            )
    if manifest.get("render_budget") != report["render_budget"]:
        fail("UE two-card FX library render manifest render_budget mismatch")

    def output_signature(data: dict) -> list[dict]:
        return [
            {
                "path": item.get("path"),
                "size_bytes": item.get("size_bytes"),
                "sha256": item.get("sha256"),
            }
            for item in data["outputs"].get("files", [])
        ]

    if output_signature(manifest) != output_signature(report):
        fail("UE two-card FX library render manifest output files mismatch")

    summary_keys = [
        "highest_evidence_level",
        "frames_rendered",
        "output_hash_count",
        "visible_card_count",
    ]
    for key in summary_keys:
        if manifest["summary"].get(key) != report["summary"].get(key):
            fail(
                "UE two-card FX library render manifest summary "
                f"{key} mismatch"
            )
    print(
        "TWO-CARD RENDER MANIFEST FILE OK "
        f"outputs={len(report['outputs'].get('files', []))}"
    )


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def read_png_dimensions(path: Path) -> tuple[int, int]:
    header = path.read_bytes()[:24]
    if len(header) < 24 or not header.startswith(PNG_SIGNATURE) or header[12:16] != b"IHDR":
        fail(f"texture source output is not a PNG: {path}")
    return struct.unpack(">II", header[16:24])


def check_texture_source_output_file(output: dict, label: str) -> None:
    path_text = output.get("path", "")
    output_path = resolve_output_file(path_text)
    if output_path is None:
        if output.get("written") is True or output.get("exists") is True:
            fail(f"{label} texture output missing: {path_text}")
        print(f"TEXTURE SOURCE OUTPUT SKIP missing={path_text}")
        return

    actual_size = output_path.stat().st_size
    if output.get("size_bytes") != actual_size:
        fail(
            f"{label} texture output size mismatch for {path_text}: "
            f"{output.get('size_bytes')} != {actual_size}"
        )
    expected_hash = output.get("sha256")
    if not isinstance(expected_hash, str) or not SHA256_PATTERN.fullmatch(expected_hash):
        fail(f"{label} texture output hash is invalid: {path_text}")
    actual_hash = hashlib.sha256(output_path.read_bytes()).hexdigest()
    if expected_hash != actual_hash:
        fail(
            f"{label} texture output hash mismatch for {path_text}: "
            f"{expected_hash} != {actual_hash}"
        )

    width, height = read_png_dimensions(output_path)
    metadata = output.get("image_metadata", {})
    if metadata.get("format") != "png":
        fail(f"{label} texture output metadata format is not png: {path_text}")
    if metadata.get("width") != width or metadata.get("height") != height:
        fail(f"{label} texture output dimensions mismatch: {path_text}")
    if metadata.get("pixel_count") != width * height:
        fail(f"{label} texture output pixel_count is inconsistent: {path_text}")
    transparent_pixels = metadata.get("transparent_pixels")
    if not isinstance(transparent_pixels, int) or transparent_pixels < 0:
        fail(f"{label} texture output transparent_pixels is invalid: {path_text}")
    non_transparent_pixels = metadata.get("non_transparent_pixels")
    if not isinstance(non_transparent_pixels, int):
        fail(f"{label} texture output non_transparent_pixels is invalid: {path_text}")
    if transparent_pixels + non_transparent_pixels != metadata["pixel_count"]:
        fail(f"{label} texture output alpha pixel counts are inconsistent: {path_text}")
    if metadata.get("non_transparent_pixels", 0) <= 0:
        fail(f"{label} texture output has no non-transparent pixels: {path_text}")


def output_texture_signature(output: dict) -> dict:
    return {
        "texture_id": output.get("texture_id"),
        "primitive_id": output.get("primitive_id"),
        "path": output.get("path"),
        "size_bytes": output.get("size_bytes"),
        "sha256": output.get("sha256"),
    }


def check_ue_texture_source_2d_fx_report_data(report: dict) -> None:
    if report.get("mode") != "texture_source_2d_fx_probe":
        fail(f"UE texture-source 2D FX mode is unexpected: {report.get('mode')}")
    if report.get("source_policy") != "project_owned_procedural":
        fail("UE texture-source 2D FX source_policy is not project_owned_procedural")

    target_ids = set(report.get("target_primitive_ids", []))
    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    if target_ids != expected_ids:
        fail(f"UE texture-source 2D FX primitive set is unexpected: {sorted(target_ids)}")

    summary = report["summary"]
    evidence = summary.get("highest_evidence_level")
    if evidence != "project_owned_texture_source_png_hashes":
        fail(f"UE texture-source 2D FX evidence overclaims or is unsupported: {evidence}")
    if summary.get("source_policy") != report["source_policy"]:
        fail("UE texture-source 2D FX summary source_policy mismatch")
    if summary.get("frames_rendered") != 0:
        fail("UE texture-source 2D FX should not claim rendered frames")
    boundary = summary.get("boundary", "")
    if "does not prove" not in boundary or "Texture2D import" not in boundary:
        fail("UE texture-source 2D FX boundary does not preserve import/render limits")

    textures = report.get("textures", [])
    outputs = report.get("outputs", {}).get("files", [])
    if summary.get("texture_count") != len(textures):
        fail("UE texture-source 2D FX texture_count does not match texture list")
    if summary.get("output_hash_count") != len(outputs):
        fail("UE texture-source 2D FX output_hash_count does not match output list")
    if len(textures) != len(expected_ids):
        fail("UE texture-source 2D FX texture list does not cover expected primitives")
    if len(outputs) != len(expected_ids):
        fail("UE texture-source 2D FX output list does not cover expected primitives")

    seen_texture_ids: set[str] = set()
    seen_primitive_ids: set[str] = set()
    texture_output_signatures: list[dict] = []
    for texture in textures:
        texture_id = texture.get("texture_id")
        if not texture_id:
            fail("UE texture-source 2D FX texture missing texture_id")
        if texture_id in seen_texture_ids:
            fail(f"UE texture-source 2D FX duplicate texture_id: {texture_id}")
        seen_texture_ids.add(texture_id)

        primitive_id = texture.get("primitive_id")
        if not primitive_id:
            fail(f"UE texture-source 2D FX texture missing primitive_id: {texture_id}")
        if primitive_id not in expected_ids:
            fail(f"UE texture-source 2D FX primitive_id is unexpected: {primitive_id}")
        if primitive_id in seen_primitive_ids:
            fail(f"UE texture-source 2D FX duplicate primitive_id: {primitive_id}")
        seen_primitive_ids.add(primitive_id)

        if texture.get("source_policy") != "project_owned_procedural_source":
            fail(f"UE texture-source 2D FX source_policy is unexpected: {texture_id}")
        intended_asset = texture.get("intended_ue_asset", {})
        if intended_asset.get("imported_to_ue") is True:
            fail(f"UE texture-source 2D FX overclaims UE import: {texture_id}")

        output = texture.get("output_file", {})
        if output.get("texture_id") != texture_id:
            fail(f"UE texture-source 2D FX output texture_id mismatch: {texture_id}")
        if output.get("primitive_id") != primitive_id:
            fail(f"UE texture-source 2D FX output primitive_id mismatch: {texture_id}")
        check_texture_source_output_file(output, "UE texture-source 2D FX")
        texture_output_signatures.append(output_texture_signature(output))

    report_output_signatures = [output_texture_signature(output) for output in outputs]
    if report_output_signatures != texture_output_signatures:
        fail("UE texture-source 2D FX output file list does not match texture entries")

    remaining_gates = " ".join(report.get("remaining_gates", []))
    for required_gate in [
        "Texture2D",
        "S19",
        "beauty/debug",
    ]:
        if required_gate not in remaining_gates:
            fail(f"UE texture-source 2D FX remaining gate missing: {required_gate}")


def check_ue_texture_material_adherence_report_data(report: dict) -> None:
    if report.get("mode") != "texture_material_adherence_probe":
        fail(
            "UE texture material adherence mode is unexpected: "
            f"{report.get('mode')}"
        )
    if report.get("inside_unreal") is not False:
        fail("UE texture material adherence should be generated outside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(
            "UE texture material adherence primitive set is unexpected: "
            f"{sorted(target_ids)}"
        )

    source_report = report.get("source_reports", {}).get("s20_texture_source_2d_fx", {})
    if source_report.get("exists") is not True:
        fail("UE texture material adherence missing S20 source report reference")
    if source_report.get("evidence_level") != "project_owned_texture_source_png_hashes":
        fail("UE texture material adherence S20 evidence level is unsupported")

    source_outputs = report.get("source_outputs", [])
    bindings = report.get("material_bindings", [])
    if source_report.get("source_texture_count") != len(bindings):
        fail("UE texture material adherence source report texture count is stale")
    if source_report.get("source_output_hash_count") != len(source_outputs):
        fail("UE texture material adherence source report output hash count is stale")
    summary = report["summary"]
    if (
        summary.get("highest_evidence_level")
        != "project_owned_texture_material_adherence_manifest"
    ):
        fail("UE texture material adherence evidence level is unsupported")
    if summary.get("source_policy") != "project_owned_procedural":
        fail("UE texture material adherence source_policy mismatch")
    if summary.get("binding_count") != len(bindings):
        fail("UE texture material adherence binding_count mismatch")
    if summary.get("source_texture_count") != source_report.get("source_texture_count"):
        fail("UE texture material adherence source texture count is stale")
    if summary.get("source_output_hash_count") != len(source_outputs):
        fail("UE texture material adherence source_output_hash_count mismatch")
    if summary.get("texture_imports_created") != 0:
        fail("UE texture material adherence should not claim UE texture imports")
    if summary.get("materials_bound_in_ue") != 0:
        fail("UE texture material adherence should not claim UE material bindings")
    if summary.get("frames_rendered") != 0:
        fail("UE texture material adherence should not claim rendered frames")
    boundary = summary.get("boundary", "")
    if "does not prove" not in boundary or "Texture2D import" not in boundary:
        fail("UE texture material adherence boundary does not preserve UE limits")

    source_by_signature: dict[tuple[str, str], dict] = {}
    transparent_total = 0
    for output in source_outputs:
        metadata = output.get("image_metadata", {})
        transparent_pixels = metadata.get("transparent_pixels")
        if not isinstance(transparent_pixels, int) or transparent_pixels <= 0:
            fail("UE texture material adherence lacks transparent source pixels")
        transparent_total += transparent_pixels
        source_by_signature[(output.get("path"), output.get("sha256"))] = output
    if summary.get("transparent_source_pixel_count") != transparent_total:
        fail("UE texture material adherence transparent source pixel count mismatch")

    seen_bindings: set[str] = set()
    for binding in bindings:
        binding_id = binding.get("binding_id")
        if not binding_id:
            fail("UE texture material adherence binding missing binding_id")
        if binding_id in seen_bindings:
            fail(f"UE texture material adherence duplicate binding_id: {binding_id}")
        seen_bindings.add(binding_id)

        primitive_id = binding.get("primitive_id")
        if primitive_id not in expected_ids:
            fail(
                "UE texture material adherence primitive_id is unexpected: "
                f"{primitive_id}"
            )
        if binding.get("source_policy") != "project_owned_procedural":
            fail(f"UE texture material adherence source_policy mismatch: {binding_id}")
        if binding.get("imported_to_ue") is True:
            fail("UE texture material adherence should not claim UE texture imports")
        if binding.get("material_bound_in_ue") is True:
            fail("UE texture material adherence should not claim UE material bindings")
        if binding.get("binding_status") != "planned_not_imported":
            fail(f"UE texture material adherence binding_status mismatch: {binding_id}")

        signature = (binding.get("source_texture_path"), binding.get("source_sha256"))
        source_output = source_by_signature.get(signature)
        if source_output is None:
            fail(f"UE texture material adherence source output mismatch: {binding_id}")
        if source_output.get("texture_id") != binding.get("texture_id"):
            fail(f"UE texture material adherence texture_id mismatch: {binding_id}")
        if source_output.get("primitive_id") != primitive_id:
            fail(f"UE texture material adherence primitive_id mismatch: {binding_id}")

        metadata = binding.get("source_image_metadata", {})
        transparent_pixels = metadata.get("transparent_pixels")
        if not isinstance(transparent_pixels, int) or transparent_pixels <= 0:
            fail("UE texture material adherence lacks transparent source pixels")
        if metadata != source_output.get("image_metadata", {}):
            fail(
                "UE texture material adherence source image metadata mismatch: "
                f"{binding_id}"
            )
        checks = binding.get("adherence_checks", {})
        for check_name in [
            "source_hash_matches_report",
            "source_alpha_coverage_ok",
            "project_owned_source",
            "ue_import_overclaim_guard",
            "material_binding_overclaim_guard",
        ]:
            if checks.get(check_name) is not True:
                fail(
                    "UE texture material adherence check failed: "
                    f"{binding_id}:{check_name}"
                )


def check_ue_texture_material_import_report_data(report: dict) -> None:
    if report.get("mode") != "texture_material_import_probe":
        fail(
            "UE texture material import mode is unexpected: "
            f"{report.get('mode')}"
        )
    if report.get("inside_unreal") is not True:
        fail("UE texture material import should be generated inside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(
            "UE texture material import primitive set is unexpected: "
            f"{sorted(target_ids)}"
        )

    source_report = report.get("source_reports", {}).get("s21_texture_material_adherence", {})
    if source_report.get("exists") is not True:
        fail("UE texture material import missing S21 adherence report reference")
    if (
        source_report.get("evidence_level")
        != "project_owned_texture_material_adherence_manifest"
    ):
        fail("UE texture material import S21 evidence level is unsupported")

    source_bindings = report.get("source_bindings", [])
    texture_imports = report.get("texture_imports", [])
    material_bindings = report.get("material_bindings", [])
    if source_report.get("binding_count") != len(source_bindings):
        fail("UE texture material import source report binding count is stale")
    if source_report.get("source_output_hash_count") != len(source_bindings):
        fail("UE texture material import source output hash count is stale")
    if len(source_bindings) != len(expected_ids):
        fail("UE texture material import source bindings do not cover expected primitives")

    summary = report["summary"]
    evidence = summary.get("highest_evidence_level")
    supported_evidence = {
        "ue_texture2d_material_binding_assets",
        "ue_texture_material_import_blocked",
    }
    if evidence not in supported_evidence:
        fail("UE texture material import evidence level is unsupported")
    if summary.get("source_policy") != "project_owned_procedural":
        fail("UE texture material import source_policy mismatch")
    if summary.get("frames_rendered") != 0:
        fail("UE texture material import should not claim rendered frames")
    boundary = summary.get("boundary", "")
    if "does not prove" not in boundary or "MRQ output" not in boundary:
        fail("UE texture material import boundary does not preserve render limits")

    source_by_binding: dict[str, dict] = {}
    seen_source_bindings: set[str] = set()
    for source in source_bindings:
        binding_id = source.get("binding_id")
        if not binding_id:
            fail("UE texture material import source binding missing binding_id")
        if binding_id in seen_source_bindings:
            fail(f"UE texture material import duplicate source binding_id: {binding_id}")
        seen_source_bindings.add(binding_id)
        if source.get("primitive_id") not in expected_ids:
            fail(
                "UE texture material import source primitive is unexpected: "
                f"{source.get('primitive_id')}"
            )
        metadata = source.get("source_image_metadata", {})
        if metadata.get("transparent_pixels", 0) <= 0:
            fail("UE texture material import source lacks transparent pixels")
        source_by_binding[binding_id] = source

    seen_imports: set[str] = set()
    imported_texture_count = 0
    for item in texture_imports:
        binding_id = item.get("binding_id")
        if binding_id in seen_imports:
            fail(f"UE texture material import duplicate texture import: {binding_id}")
        seen_imports.add(binding_id)
        source = source_by_binding.get(binding_id)
        if source is None:
            fail(f"UE texture material import source binding missing for: {binding_id}")
        if item.get("source_sha256") != source.get("source_sha256"):
            fail(f"UE texture material import source hash mismatch: {binding_id}")
        if item.get("source_texture_path") != source.get("source_texture_path"):
            fail(f"UE texture material import source path mismatch: {binding_id}")
        if item.get("source_image_metadata") != source.get("source_image_metadata"):
            fail(f"UE texture material import source metadata mismatch: {binding_id}")
        if item.get("texture_id") != source.get("texture_id"):
            fail(f"UE texture material import texture_id mismatch: {binding_id}")
        if item.get("primitive_id") != source.get("primitive_id"):
            fail(f"UE texture material import primitive_id mismatch: {binding_id}")
        if item.get("source_policy") != "project_owned_procedural":
            fail(f"UE texture material import source_policy mismatch: {binding_id}")
        if item.get("texture_asset_path") != source.get("texture_asset_path"):
            fail(f"UE texture material import texture_asset_path mismatch: {binding_id}")
        if item.get("imported_to_ue") is True or item.get("import_status") == "imported_or_loaded":
            if item.get("texture_asset_exists") is not True:
                fail("UE texture material import texture import count overclaims")
            if item.get("asset_class") not in {"Texture2D", "Texture"}:
                fail(f"UE texture material import asset_class mismatch: {binding_id}")
            imported_texture_count += 1

    seen_material_bindings: set[str] = set()
    bound_material_count = 0
    for item in material_bindings:
        binding_id = item.get("binding_id")
        if binding_id in seen_material_bindings:
            fail(f"UE texture material import duplicate material binding: {binding_id}")
        seen_material_bindings.add(binding_id)
        source = source_by_binding.get(binding_id)
        if source is None:
            fail(f"UE texture material import source binding missing for: {binding_id}")
        if item.get("texture_id") != source.get("texture_id"):
            fail(f"UE texture material import material texture_id mismatch: {binding_id}")
        if item.get("primitive_id") != source.get("primitive_id"):
            fail(f"UE texture material import material primitive_id mismatch: {binding_id}")
        if item.get("operation_id") != source.get("operation_id"):
            fail(f"UE texture material import material operation_id mismatch: {binding_id}")
        if item.get("source_policy") != "project_owned_procedural":
            fail(f"UE texture material import material source_policy mismatch: {binding_id}")
        if item.get("texture_asset_path") != source.get("texture_asset_path"):
            fail(f"UE texture material import material texture asset mismatch: {binding_id}")
        if item.get("material_instance_path") != source.get("material_instance_path"):
            fail(f"UE texture material import material instance mismatch: {binding_id}")
        if item.get("texture_parameter") != source.get("texture_parameter"):
            fail(f"UE texture material import texture parameter mismatch: {binding_id}")
        if item.get("material_bound_in_ue") is True or item.get("binding_status") == "texture_parameter_bound":
            if item.get("texture_asset_exists") is not True:
                fail("UE texture material import material binding overclaims texture asset")
            if item.get("parent_material_exists") is not True:
                fail("UE texture material import material binding overclaims parent material")
            if item.get("material_instance_exists") is not True:
                fail("UE texture material import material binding overclaims instance")
            bound_material_count += 1

    if summary.get("texture_import_count") != len(texture_imports):
        fail("UE texture material import texture_import_count mismatch")
    if summary.get("material_binding_count") != len(material_bindings):
        fail("UE texture material import material_binding_count mismatch")
    if summary.get("texture_imports_created") != imported_texture_count:
        fail("UE texture material import texture import count overclaims")
    if summary.get("materials_bound_in_ue") != bound_material_count:
        fail("UE texture material import material binding count overclaims")

    if evidence == "ue_texture2d_material_binding_assets":
        if len(texture_imports) != len(expected_ids):
            fail("UE texture material import success does not cover all textures")
        if len(material_bindings) != len(expected_ids):
            fail("UE texture material import success does not cover all materials")
        if imported_texture_count != len(expected_ids):
            fail("UE texture material import texture import count overclaims")
        if bound_material_count != len(expected_ids):
            fail("UE texture material import material binding count overclaims")
    else:
        blocker = summary.get("primary_blocker")
        if not blocker:
            fail("UE texture material import blocked report lacks primary_blocker")


def check_ue_texture_card_mrq_report_data(report: dict) -> None:
    if report.get("mode") != "texture_card_mrq_probe":
        fail(
            "UE texture card MRQ mode is unexpected: "
            f"{report.get('mode')}"
        )
    if report.get("inside_unreal") is not True:
        fail("UE texture card MRQ should be generated inside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(
            "UE texture card MRQ primitive set is unexpected: "
            f"{sorted(target_ids)}"
        )

    sources = report.get("source_reports", {})
    s22 = sources.get("s22_texture_material_import", {})
    if s22.get("exists") is not True:
        fail("UE texture card MRQ missing S22 material import reference")
    if s22.get("evidence_level") != "ue_texture2d_material_binding_assets":
        fail("UE texture card MRQ S22 evidence level is unsupported")
    if s22.get("texture_imports_created") != 2:
        fail("UE texture card MRQ S22 texture count is stale")
    if s22.get("materials_bound_in_ue") != 2:
        fail("UE texture card MRQ S22 material count is stale")
    source_hashes = s22.get("source_sha256_values", [])
    if len(source_hashes) != 2 or not all(SHA256_PATTERN.fullmatch(str(item)) for item in source_hashes):
        fail("UE texture card MRQ S22 source hash values are stale")

    s19 = sources.get("s19_two_card_fx_library", {})
    if s19.get("exists") is not True:
        fail("UE texture card MRQ missing S19 two-card reference")
    if s19.get("evidence_level") != "two_card_nonblack_render_frame":
        fail("UE texture card MRQ S19 evidence level is unsupported")

    render_level = report.get("render_level", {})
    if render_level.get("exists") is not True:
        fail("UE texture card MRQ render level is missing")
    render_sequence = report.get("render_sequence", {})
    if render_sequence.get("exists") is not True:
        fail("UE texture card MRQ render sequence is missing")
    if render_sequence.get("camera_cut_created") is not True:
        fail("UE texture card MRQ camera cut is missing")

    cards = report.get("cards", [])
    if len(cards) != 2:
        fail("UE texture card MRQ card list does not cover expected primitives")
    seen_cards: set[str] = set()
    applied_count = 0
    card_source_hashes: list[str] = []
    expected_regions = {"cyan_focus", "magenta_slash"}
    expected_material_instances = {
        "fx_manga_focus_burst_v1": "/Game/Amara/Toon/Materials/FX2D/MI_MangaFocusBurst2D_Texture",
        "fx_sword_slash_arc_v1": "/Game/Amara/Toon/Materials/FX2D/MI_SwordSlashArc2D_Texture",
    }
    for card in cards:
        card_id = card.get("card_id")
        if not card_id:
            fail("UE texture card MRQ card missing card_id")
        if card_id in seen_cards:
            fail(f"UE texture card MRQ duplicate card_id: {card_id}")
        seen_cards.add(card_id)
        if card.get("primitive_id") not in expected_ids:
            fail(
                "UE texture card MRQ card primitive is unexpected: "
                f"{card.get('primitive_id')}"
            )
        if card.get("color_region") not in expected_regions:
            fail(
                "UE texture card MRQ card color region is unexpected: "
                f"{card.get('color_region')}"
            )
        source_sha256 = card.get("source_sha256")
        if not isinstance(source_sha256, str) or not SHA256_PATTERN.fullmatch(source_sha256):
            fail("UE texture card MRQ card source hash is invalid")
        card_source_hashes.append(source_sha256)
        expected_material_instance = expected_material_instances[card["primitive_id"]]
        if card.get("material_instance_path") != expected_material_instance:
            fail(
                "UE texture card MRQ material instance path is unexpected: "
                f"{card.get('material_instance_path')}"
            )
        if card.get("material_applied_to_card") is True:
            if card.get("texture_asset_exists") is not True:
                fail("UE texture card MRQ material application overclaims texture asset")
            if card.get("material_instance_exists") is not True:
                fail("UE texture card MRQ material application overclaims material instance")
            if card.get("sequence_binding_created") is not True:
                fail("UE texture card MRQ material application overclaims sequence binding")
            applied_count += 1

    if sorted(card_source_hashes) != sorted(source_hashes):
        fail("UE texture card MRQ S22 source hash values are stale")

    commandline_job = report.get("commandline_job", {})
    if commandline_job.get("executor_class") != "AmaraToonS23TextureCardMRQExecutor":
        fail("UE texture card MRQ executor_class is unexpected")

    outputs = report.get("outputs", {}).get("files", [])
    summary = report["summary"]
    evidence = summary.get("highest_evidence_level")
    supported_evidence = {
        "texture_card_nonblack_render_frame",
        "texture_card_render_hashes",
        "texture_card_render_requested",
        "texture_card_setup_bound",
        "texture_card_render_setup_failed",
    }
    if evidence not in supported_evidence:
        fail("UE texture card MRQ evidence level is unsupported")
    if summary.get("card_count") != len(cards):
        fail("UE texture card MRQ card_count mismatch")
    if summary.get("materials_applied_to_cards") != applied_count:
        fail("UE texture card MRQ material application count overclaims")
    if summary.get("texture_backed_card_count") != applied_count:
        fail("UE texture card MRQ texture-backed card count overclaims")
    if summary.get("frames_rendered") != len(outputs):
        fail("UE texture card MRQ render count overclaims")
    if summary.get("output_hash_count") != len(outputs):
        fail("UE texture card MRQ output hash count mismatch")
    boundary = summary.get("boundary", "")
    if "does not prove" not in boundary or "final" not in boundary:
        fail("UE texture card MRQ boundary does not preserve final-quality limits")

    render_budget = report.get("render_budget", {})
    if render_budget.get("gate_id") != "S23_texture_card_render_budget_manifest":
        fail("UE texture card MRQ render budget gate_id mismatch")
    if render_budget.get("frame_count") != len(outputs):
        fail("UE texture card MRQ render budget frame_count mismatch")
    if render_budget.get("output_file_count") != len(outputs):
        fail("UE texture card MRQ render budget output_file_count mismatch")

    visible_regions: set[str] = set()
    for output in outputs:
        output_hash = output.get("sha256")
        if not isinstance(output_hash, str) or not SHA256_PATTERN.fullmatch(output_hash):
            fail("UE texture card MRQ output hash is invalid")
        analysis = output.get("pixel_analysis", {})
        if analysis.get("visual_evidence_level") == "nonblack_render_frame":
            visible_regions.update(analysis.get("visible_color_regions", []))

    visible_card_count = len(visible_regions & expected_regions)
    if summary.get("visible_card_count") != visible_card_count:
        fail("UE texture card MRQ visible_card_count mismatch")
    if evidence == "texture_card_nonblack_render_frame":
        if len(outputs) <= 0:
            fail("UE texture card MRQ render count overclaims")
        if visible_card_count < 2:
            fail("UE texture card MRQ did not verify both visible texture cards")
        if applied_count < 2:
            fail("UE texture card MRQ material application count overclaims")
    elif evidence in {"texture_card_render_requested", "texture_card_setup_bound", "texture_card_render_setup_failed"}:
        if not summary.get("primary_blocker"):
            fail("UE texture card MRQ blocked/setup report lacks primary_blocker")


def check_documented_output_hashes(
    requirements: list[dict] | None = None,
    root: Path = ROOT,
) -> None:
    requirements = DOCUMENTED_OUTPUT_HASH_REQUIREMENTS if requirements is None else requirements
    for requirement in requirements:
        report_path = requirement["report"]
        report = json.loads((root / report_path).read_text(encoding="utf-8"))
        output_hashes = [
            output["sha256"]
            for output in report.get("outputs", {}).get("files", [])
            if output.get("sha256")
        ]
        if not output_hashes:
            continue
        expected_hash = output_hashes[0]
        for relative_path, minimum_count in requirement["references"].items():
            text = (root / relative_path).read_text(encoding="utf-8")
            actual_count = text.count(expected_hash)
            if actual_count < minimum_count:
                fail(
                    f"documented output hash missing for {report_path} in {relative_path}: "
                    f"{actual_count} < {minimum_count}"
                )
    print(f"DOCUMENTED OUTPUT HASHES OK count={len(requirements)}")


def collect_registered_sha256_values(root: Path = ROOT) -> set[str]:
    registered: set[str] = set()

    def visit(value: object) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                if key == "sha256" and isinstance(item, str) and SHA256_PATTERN.fullmatch(item):
                    registered.add(item)
                else:
                    visit(item)
        elif isinstance(value, list):
            for item in value:
                visit(item)

    for path in root.rglob("*.json"):
        visit(json.loads(path.read_text(encoding="utf-8")))
    return registered


def check_documented_sha256_values_are_registered(root: Path = ROOT) -> None:
    registered = collect_registered_sha256_values(root)
    offenders: list[str] = []
    for path in root.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        for match in SHA256_PATTERN.finditer(text):
            value = match.group(0)
            if value not in registered:
                offenders.append(f"{path.relative_to(root)}:{value}")
    if offenders:
        fail("unregistered SHA-256 values found in docs:\n" + "\n".join(offenders))
    print(f"DOCUMENTED SHA-256 REGISTRY OK count={len(registered)}")


def check_required_files() -> None:
    missing = [
        path
        for path in REQUIRED_FILES
        if not (ROOT / path).is_file() and not (ROOT.parent / path).is_file()
    ]
    if missing:
        fail(f"missing required files: {', '.join(missing)}")
    print(f"FILES OK count={len(REQUIRED_FILES)}")


def check_json_schemas() -> None:
    if jsonschema is None:
        fail("jsonschema is required for full validation; install project dev dependencies")
    primitive_schema = load_json("asset_primitive.schema.json")
    for primitive_path in PRIMITIVE_FIXTURES:
        primitive = load_json(primitive_path)
        jsonschema.Draft202012Validator(primitive_schema).validate(primitive)
        print(f"SCHEMA OK {primitive_path}")
    for schema_path, data_path in SCHEMA_PAIRS:
        schema = load_json(schema_path)
        data = load_json(data_path)
        jsonschema.Draft202012Validator(schema).validate(data)
        print(f"SCHEMA OK {data_path}")


def check_styleboard_link() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    styleboard = load_json("fixtures/toon_styleboard_xuanhuan_v1.json")
    if plan["styleboard_id"] != styleboard["styleboard_id"]:
        fail(
            "operation plan styleboard_id does not match styleboard fixture: "
            f"{plan['styleboard_id']} != {styleboard['styleboard_id']}"
        )
    if plan.get("styleboard_path") != "toon/fixtures/toon_styleboard_xuanhuan_v1.json":
        fail("operation plan styleboard_path does not point at the canonical fixture")
    print("STYLEBOARD LINK OK")


def check_operation_plan_primitives() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    fixture_ids = {
        load_json(primitive_path)["primitive_id"] for primitive_path in PRIMITIVE_FIXTURES
    }
    referenced_ids = {
        operation["primitive_id"]
        for operation in plan["operations"]
        if "primitive_id" in operation
    }
    missing = sorted(referenced_ids - fixture_ids)
    if missing:
        fail(f"operation plan references primitive IDs without fixtures: {', '.join(missing)}")
    print(f"OPERATION PRIMITIVES OK count={len(referenced_ids)}")


def check_ue_sandbox_apply_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_sandbox_apply.latest.json")
    expected_paths = {plan["episode_sequence"]} | {shot["sequence"] for shot in plan["shots"]}
    actual_paths = {asset["asset_path"] for asset in report["sequence_assets"] if asset["exists"]}
    missing_paths = sorted(expected_paths - actual_paths)
    if missing_paths:
        fail(f"UE sandbox apply report is missing sequence assets: {', '.join(missing_paths)}")
    section_ids = {section["shot_id"] for section in report["episode_shot_sections"] if section["created"]}
    expected_shot_ids = {shot["shot_id"] for shot in plan["shots"]}
    missing_sections = sorted(expected_shot_ids - section_ids)
    if missing_sections:
        fail(f"UE sandbox apply report is missing episode shot sections: {', '.join(missing_sections)}")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE sandbox apply report plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE sandbox apply report styleboard_id does not match operation plan styleboard_id")
    if report["status"] != "applied_sequence_sandbox":
        fail(f"UE sandbox apply status is not applied_sequence_sandbox: {report['status']}")
    print(f"UE SANDBOX APPLY OK sequences={len(actual_paths)}")


def check_ue_niagara_primitive_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_niagara_primitives.latest.json")
    expected_ids = {
        operation["primitive_id"]
        for operation in plan["operations"]
        if "primitive_id" in operation
    }
    actual_ids = {
        primitive["primitive_id"]
        for primitive in report["primitive_assets"]
        if primitive["exists"]
    }
    missing_ids = sorted(expected_ids - actual_ids)
    if missing_ids:
        fail(f"UE Niagara primitive report is missing primitive assets: {', '.join(missing_ids)}")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE Niagara primitive report plan_trace_id does not match operation plan trace_id")
    if report["status"] != "placeholder_assets_created":
        fail(f"UE Niagara primitive status is not placeholder_assets_created: {report['status']}")
    print(f"UE NIAGARA PRIMITIVES OK count={len(actual_ids)}")


def check_ue_vfx_cache_bake_apply_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_vfx_cache_bake_apply.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE VFX cache/bake apply report plan_trace_id does not match operation plan trace_id")
    if report["inside_unreal"] is not True:
        fail("UE VFX cache/bake apply report was not generated inside Unreal")
    attempts = report["attempts"]
    capability_ids = {attempt["capability"] for attempt in attempts}
    required_capabilities = {
        "niagara_sim_cache_asset_create",
        "niagara_flipbook_static_mesh_capture",
        "lightweight_or_stateless_emitter_template",
    }
    missing_capabilities = sorted(required_capabilities - capability_ids)
    if missing_capabilities:
        fail(f"UE VFX cache/bake apply report is missing capabilities: {', '.join(missing_capabilities)}")
    if not any(attempt["api_surface_used"] for attempt in attempts):
        fail("UE VFX cache/bake apply report has no API surface evidence")
    for attempt in attempts:
        if attempt["status"] in {"asset_shell_created", "loaded_existing_asset"} and not attempt["target_asset_exists"]:
            fail(f"UE VFX cache/bake apply attempt reports asset status without target asset: {attempt['operation_id']}")
    if report["summary"]["total_attempts"] != len(attempts):
        fail("UE VFX cache/bake apply summary total_attempts does not match attempts length")
    print(f"UE VFX CACHE/BAKE APPLY OK attempts={len(attempts)}")


def check_ue_vfx_preview_capture_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_vfx_preview_capture.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE VFX preview capture report plan_trace_id does not match operation plan trace_id")
    if report["inside_unreal"] is not True:
        fail("UE VFX preview capture report was not generated inside Unreal")
    attempts = report["attempts"]
    capability_ids = {attempt["capability"] for attempt in attempts}
    required_capabilities = {
        "preview_world_create_or_load",
        "niagara_component_spawn_and_tick",
        "niagara_sim_cache_populate_attempt",
        "niagara_flipbook_capture_attempt",
    }
    missing_capabilities = sorted(required_capabilities - capability_ids)
    if missing_capabilities:
        fail(f"UE VFX preview capture report is missing capabilities: {', '.join(missing_capabilities)}")
    if not any(attempt["api_surface_used"] for attempt in attempts):
        fail("UE VFX preview capture report has no API surface evidence")
    if report["summary"]["total_attempts"] != len(attempts):
        fail("UE VFX preview capture summary total_attempts does not match attempts length")
    world = report["preview_world"]
    if world["status"] in {"created", "loaded_existing"} and not world["exists"]:
        fail("UE VFX preview capture report says preview world exists but exists=false")
    print(f"UE VFX PREVIEW CAPTURE OK attempts={len(attempts)}")


def check_ue_niagara_template_source_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_niagara_template_source.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE Niagara template source report plan_trace_id does not match operation plan trace_id")
    if report["inside_unreal"] is not True:
        fail("UE Niagara template source report was not generated inside Unreal")
    attempts = report["attempts"]
    capability_ids = {attempt["capability"] for attempt in attempts}
    required_capabilities = {
        "engine_template_source_load",
        "project_template_system_duplicate",
        "template_component_spawn_and_tick",
        "template_sim_cache_populate_attempt",
        "template_baker_static_mesh_capture_attempt",
    }
    missing_capabilities = sorted(required_capabilities - capability_ids)
    if missing_capabilities:
        fail(f"UE Niagara template source report is missing capabilities: {', '.join(missing_capabilities)}")
    if not any(attempt["api_surface_used"] for attempt in attempts):
        fail("UE Niagara template source report has no API surface evidence")
    if report["summary"]["total_attempts"] != len(attempts):
        fail("UE Niagara template source summary total_attempts does not match attempts length")
    source = report["template_source"]
    if source["status"] in {"loaded", "duplicated_to_project"} and not source["derived_asset_exists"]:
        fail("UE Niagara template source report says derived asset exists but derived_asset_exists=false")
    print(f"UE NIAGARA TEMPLATE SOURCE OK attempts={len(attempts)}")


def check_ue_niagara_capture_diagnostics_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_niagara_capture_diagnostics.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE Niagara capture diagnostics report plan_trace_id does not match operation plan trace_id")
    if report["inside_unreal"] is not True:
        fail("UE Niagara capture diagnostics report was not generated inside Unreal")
    attempts = report["attempts"]
    capability_ids = {attempt["capability"] for attempt in attempts}
    required_capabilities = {
        "component_lifecycle_configure",
        "component_state_snapshot",
        "immediate_default_capture_attempt",
        "immediate_debug_capture_attempt",
        "multiframe_manual_advance_capture_attempt",
    }
    missing_capabilities = sorted(required_capabilities - capability_ids)
    if missing_capabilities:
        fail(f"UE Niagara capture diagnostics report is missing capabilities: {', '.join(missing_capabilities)}")
    if not any(attempt["api_surface_used"] for attempt in attempts):
        fail("UE Niagara capture diagnostics report has no API surface evidence")
    if report["summary"]["total_attempts"] != len(attempts):
        fail("UE Niagara capture diagnostics summary total_attempts does not match attempts length")
    if not report["diagnostics"]["component_methods"]:
        fail("UE Niagara capture diagnostics report has no component method diagnostics")
    if not report["diagnostics"]["capture_function_methods"]:
        fail("UE Niagara capture diagnostics report has no capture function diagnostics")
    snapshot_labels = {
        snapshot.get("label") for snapshot in report["diagnostics"]["state_snapshots"]
    }
    required_snapshot_labels = {
        "before_configure",
        "after_reinitialize",
        "after_activate_before_advance",
        "after_advance_one",
    }
    missing_snapshot_labels = sorted(required_snapshot_labels - snapshot_labels)
    if missing_snapshot_labels:
        fail(f"UE Niagara capture diagnostics report is missing snapshots: {', '.join(missing_snapshot_labels)}")
    print(f"UE NIAGARA CAPTURE DIAGNOSTICS OK attempts={len(attempts)}")


def check_ue_niagara_editor_exec_capture_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_niagara_editor_exec_capture.latest.json")
    commandlet = load_json("ue_niagara_capture_diagnostics.latest.json")
    editor = load_json("ue_niagara_capture_diagnostics.editor_exec.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE Niagara editor-exec capture report plan_trace_id does not match operation plan trace_id")
    if report["mode"] != "niagara_editor_exec_capture_report":
        fail(f"UE Niagara editor-exec capture mode is unexpected: {report['mode']}")
    if report["source_diagnostics"]["commandlet_report_path"] != "toon/ue_niagara_capture_diagnostics.latest.json":
        fail("UE Niagara editor-exec capture commandlet report path is not canonical")
    if report["source_diagnostics"]["editor_exec_report_path"] != "toon/ue_niagara_capture_diagnostics.editor_exec.latest.json":
        fail("UE Niagara editor-exec capture editor report path is not canonical")
    if commandlet["summary"]["max_cache_frame_count"] != report["comparison"]["commandlet_nullrhi"]["max_cache_frame_count"]:
        fail("UE Niagara editor-exec capture commandlet max_cache_frame_count mismatch")
    if editor["summary"]["max_cache_frame_count"] != report["comparison"]["editor_exec_d3d12"]["max_cache_frame_count"]:
        fail("UE Niagara editor-exec capture editor max_cache_frame_count mismatch")
    if editor["summary"]["component_active_after_configure"] is not True:
        fail("UE Niagara editor-exec diagnostics did not keep component active")
    if (editor["summary"]["max_cache_frame_count"] or 0) <= 0:
        fail("UE Niagara editor-exec diagnostics did not produce populated Sim Cache frames")
    if report["log_signals"]["rhi_name"] == "Null":
        fail("UE Niagara editor-exec capture report still records Null RHI")
    if report["log_signals"]["quit_editor_observed"] is not True:
        fail("UE Niagara editor-exec capture report did not observe QUIT_EDITOR")
    if report["summary"]["highest_evidence_level"] != "populated_cache_frames":
        fail("UE Niagara editor-exec capture report did not record populated_cache_frames evidence")
    print(
        "UE NIAGARA EDITOR-EXEC CAPTURE OK "
        f"frames={report['summary']['max_cache_frame_count']} rhi={report['log_signals']['rhi_name']}"
    )


def check_ue_niagara_project_owned_authoring_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_niagara_project_owned_authoring.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE Niagara project-owned authoring report plan_trace_id does not match operation plan trace_id")
    if report["inside_unreal"] is not True:
        fail("UE Niagara project-owned authoring report was not generated inside Unreal")
    if report["mode"] != "niagara_project_owned_authoring_probe":
        fail(f"UE Niagara project-owned authoring mode is unexpected: {report['mode']}")
    attempts = report["attempts"]
    capability_ids = {attempt["capability"] for attempt in attempts}
    required_capabilities = {
        "project_owned_asset_directory",
        "project_owned_niagara_emitter_asset",
        "system_factory_emitters_to_add",
        "project_owned_niagara_system_asset",
        "direct_add_emitter_to_system",
        "niagara_system_compile_readiness",
    }
    missing_capabilities = sorted(required_capabilities - capability_ids)
    if missing_capabilities:
        fail(f"UE Niagara project-owned authoring report is missing capabilities: {', '.join(missing_capabilities)}")
    classes = report["api_surface"]["classes"]
    for class_name in ["NiagaraEmitterFactoryNew", "NiagaraEmitter", "NiagaraSystemFactoryNew", "NiagaraSystem"]:
        if classes[class_name]["exists"] is not True:
            fail(f"UE Niagara project-owned authoring report is missing class surface: {class_name}")
    summary = report["summary"]
    if summary["project_owned_emitter_asset_exists"] is not True:
        fail("UE Niagara project-owned authoring report did not create/load the emitter asset")
    if summary["project_owned_system_asset_exists"] is not True:
        fail("UE Niagara project-owned authoring report did not create/load the system asset")
    if summary["highest_evidence_level"] not in {"project_owned_system_shell", "project_owned_system_with_emitter"}:
        fail(f"UE Niagara project-owned authoring evidence is too weak: {summary['highest_evidence_level']}")
    if (
        summary["highest_evidence_level"] == "project_owned_system_shell"
        and "add_emitter_handle" not in (summary["primary_blocker"] or "")
    ):
        fail("UE Niagara project-owned authoring shell evidence lacks the expected emitter-link blocker")
    print(
        "UE NIAGARA PROJECT AUTHORING OK "
        f"evidence={summary['highest_evidence_level']} emitter_count={summary['system_emitter_count']}"
    )


def check_ue_niagara_project_system_wrapper_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_niagara_project_system_wrapper.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE Niagara project system wrapper report plan_trace_id does not match operation plan trace_id")
    if report["mode"] != "niagara_project_system_wrapper_probe":
        fail(f"UE Niagara project system wrapper mode is unexpected: {report['mode']}")
    plugin = report["plugin"]
    if plugin["name"] != "AmaraToonNiagaraAuthoring":
        fail(f"UE Niagara project system wrapper plugin is unexpected: {plugin['name']}")
    attempts = report["attempts"]
    capability_ids = {attempt["capability"] for attempt in attempts}
    required_capabilities = {
        "project_authoring_plugin_available",
        "wrapper_add_emitter_to_system",
        "wrapper_compile_readiness",
    }
    missing_capabilities = sorted(required_capabilities - capability_ids)
    if missing_capabilities:
        fail(f"UE Niagara project system wrapper report is missing capabilities: {', '.join(missing_capabilities)}")
    summary = report["summary"]
    if summary["highest_evidence_level"] == "wrapper_build_blocked":
        blocker = summary["primary_blocker"] or ""
        if "MSVC" not in blocker and "toolchain" not in blocker:
            fail("UE Niagara project system wrapper build blocker does not identify the toolchain failure")
        if report["inside_unreal"] is True:
            fail("UE Niagara project system wrapper build-blocked report unexpectedly claims inside_unreal=true")
        print(f"UE NIAGARA PROJECT SYSTEM WRAPPER BLOCKED blocker={blocker}")
        return
    if report["inside_unreal"] is not True:
        fail("UE Niagara project system wrapper report was not generated inside Unreal")
    if plugin["python_function_available"] is not True:
        fail("UE Niagara project system wrapper function was not exposed to Python")
    if summary["highest_evidence_level"] != "project_owned_system_with_emitter":
        fail(f"UE Niagara project system wrapper evidence is too weak: {summary['highest_evidence_level']}")
    if summary["project_owned_system_asset_exists"] is not True:
        fail("UE Niagara project system wrapper did not create/load the project-owned system asset")
    if summary["project_owned_emitter_asset_exists"] is not True:
        fail("UE Niagara project system wrapper did not create/load the project-owned emitter asset")
    if summary["system_contains_project_owned_emitter"] is not True:
        fail("UE Niagara project system wrapper did not verify an emitter inside the project-owned system")
    if (summary["system_emitter_count_after"] or 0) <= 0:
        fail("UE Niagara project system wrapper recorded zero emitters after AddEmitterToSystem")
    print(
        "UE NIAGARA PROJECT SYSTEM WRAPPER OK "
        f"emitters={summary['system_emitter_count_after']} handle={summary['added_handle_guid']}"
    )


def check_ue_mrg_manifest_probe_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_mrg_manifest_probe.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE MRG manifest probe plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE MRG manifest probe styleboard_id does not match operation plan styleboard_id")
    if report["mode"] != "mrg_manifest_probe":
        fail(f"UE MRG manifest probe mode is unexpected: {report['mode']}")
    if report["inside_unreal"] is not True:
        fail("UE MRG manifest probe was not generated inside Unreal")
    attempts = report["attempts"]
    capability_ids = {attempt["capability"] for attempt in attempts}
    required_capabilities = {
        "mrg_or_mrq_class_surface",
        "episode_sequence_manifest_binding",
        "render_manifest_contract",
        "callback_surface_or_fallback",
    }
    missing_capabilities = sorted(required_capabilities - capability_ids)
    if missing_capabilities:
        fail(f"UE MRG manifest probe is missing capabilities: {', '.join(missing_capabilities)}")
    summary = report["summary"]
    if summary["highest_evidence_level"] not in {
        "mrg_callback_surface_detected",
        "mrq_manifest_contract_ready",
    }:
        fail(f"UE MRG manifest probe evidence is too weak: {summary['highest_evidence_level']}")
    if summary["manifest_shot_count"] != len(plan["shots"]):
        fail("UE MRG manifest probe shot count does not match operation plan")
    expected_primitive_ids = {
        operation["primitive_id"]
        for operation in plan["operations"]
        if "primitive_id" in operation
    }
    actual_primitive_ids = set(summary["primitive_ids"])
    missing_primitives = sorted(expected_primitive_ids - actual_primitive_ids)
    if missing_primitives:
        fail(f"UE MRG manifest probe is missing primitive ids: {', '.join(missing_primitives)}")
    if report["api_surface"]["classes"]["MoviePipelineQueue"]["exists"] is not True:
        fail("UE MRG manifest probe did not detect MoviePipelineQueue")
    print(
        "UE MRG MANIFEST PROBE OK "
        f"evidence={summary['highest_evidence_level']} shots={summary['manifest_shot_count']}"
    )


def check_ue_image_plate_2d_fx_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_image_plate_2d_fx.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE image plate 2D FX probe plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE image plate 2D FX probe styleboard_id does not match operation plan styleboard_id")
    if report["mode"] != "image_plate_2d_fx_probe":
        fail(f"UE image plate 2D FX probe mode is unexpected: {report['mode']}")
    if report["inside_unreal"] is not True:
        fail("UE image plate 2D FX probe was not generated inside Unreal")
    operation = next(
        (
            item
            for item in plan["operations"]
            if item.get("operation_id") == report["target_operation_id"]
        ),
        None,
    )
    if operation is None:
        fail("UE image plate 2D FX probe target_operation_id is not in the operation plan")
    if report["target_primitive_id"] != operation.get("primitive_id"):
        fail("UE image plate 2D FX probe primitive id does not match its operation")
    expected_start = int(operation["timeline"]["start_frame"])
    expected_end = expected_start + int(operation["timeline"]["duration_frames"])
    target = report["target_shot"]
    binding = report["sequence_binding"]
    if target["frame_start"] != expected_start or target["frame_end"] != expected_end:
        fail("UE image plate 2D FX probe target shot frame range does not match operation timing")
    if binding["section_frame_start"] != expected_start or binding["section_frame_end"] != expected_end:
        fail("UE image plate 2D FX probe sequence binding range does not match operation timing")
    attempts = report["attempts"]
    capability_ids = {attempt["capability"] for attempt in attempts}
    required_capabilities = {
        "preview_world_create_or_load",
        "project_owned_2d_material_asset",
        "image_plate_proxy_actor_spawn",
        "shot_sequence_layer_binding",
        "debug_manifest_contract",
    }
    missing_capabilities = sorted(required_capabilities - capability_ids)
    if missing_capabilities:
        fail(f"UE image plate 2D FX probe is missing capabilities: {', '.join(missing_capabilities)}")
    if report["preview_world"]["exists"] is not True:
        fail("UE image plate 2D FX probe did not create/load the preview world")
    if report["layer_assets"]["material_asset"]["exists"] is not True:
        fail("UE image plate 2D FX probe did not create/load the project-owned material asset")
    if report["layer_assets"]["proxy_actor_spawned"] is not True:
        fail("UE image plate 2D FX probe did not spawn the 2D proxy actor")
    if binding["binding_created"] is not True:
        fail("UE image plate 2D FX probe did not bind the proxy actor to the shot sequence")
    summary = report["summary"]
    if summary["highest_evidence_level"] != "project_owned_2d_layer_sequence_bound":
        fail(f"UE image plate 2D FX probe evidence is too weak: {summary['highest_evidence_level']}")
    if summary["frames_rendered"] != 0:
        fail("UE image plate 2D FX probe should not claim rendered frames")
    print(
        "UE IMAGE PLATE 2D FX PROBE OK "
        f"primitive={report['target_primitive_id']} frames={expected_start}-{expected_end}"
    )


def check_ue_mrq_preview_render_hash_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_mrq_preview_render_hash.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE MRQ preview render hash probe plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE MRQ preview render hash probe styleboard_id does not match operation plan styleboard_id")
    if report["mode"] != "mrq_preview_render_hash_probe":
        fail(f"UE MRQ preview render hash probe mode is unexpected: {report['mode']}")
    if report["inside_unreal"] is not True:
        fail("UE MRQ preview render hash probe was not generated inside Unreal")
    operation = next(
        (
            item
            for item in plan["operations"]
            if item.get("operation_id") == report["target_operation_id"]
        ),
        None,
    )
    if operation is None:
        fail("UE MRQ preview render hash probe target_operation_id is not in the operation plan")
    if report["target_primitive_id"] != operation.get("primitive_id"):
        fail("UE MRQ preview render hash probe primitive id does not match its operation")
    sources = report["source_reports"]
    if sources["s12_mrg_manifest"]["exists"] is not True:
        fail("UE MRQ preview render hash probe is missing S12 source evidence")
    if sources["s13_2d_layer"]["exists"] is not True:
        fail("UE MRQ preview render hash probe is missing S13 source evidence")
    if report["render_level"]["exists"] is not True:
        fail("UE MRQ preview render hash probe did not load the render level")
    sequence = report["render_sequence"]
    if sequence["exists"] is not True:
        fail("UE MRQ preview render hash probe did not create/load a render sequence")
    if sequence["camera_cut_created"] is not True:
        fail("UE MRQ preview render hash probe did not create a camera cut")
    if sequence["proxy_binding_created"] is not True:
        fail("UE MRQ preview render hash probe did not bind the 2D proxy")
    attempts = report["attempts"]
    capability_ids = {attempt["capability"] for attempt in attempts}
    required_capabilities = {
        "render_level_load",
        "render_actor_setup",
        "render_sequence_build",
        "mrq_queue_job_configure",
        "mrq_render_request",
    }
    missing_capabilities = sorted(required_capabilities - capability_ids)
    if missing_capabilities:
        fail(f"UE MRQ preview render hash probe is missing capabilities: {', '.join(missing_capabilities)}")
    queue = report["queue_job"]
    if queue["job_created"] is not True:
        fail("UE MRQ preview render hash probe did not create an MRQ job")
    if queue["render_requested"] is not True:
        fail("UE MRQ preview render hash probe did not request an MRQ render")
    expected_settings = {
        "MoviePipelineOutputSetting",
        "MoviePipelineDeferredPassBase",
        "MoviePipelineImageSequenceOutput_PNG",
    }
    missing_settings = sorted(expected_settings - set(queue["settings"]))
    if missing_settings:
        fail(f"UE MRQ preview render hash probe is missing settings: {', '.join(missing_settings)}")
    summary = report["summary"]
    evidence = summary["highest_evidence_level"]
    if evidence not in {"mrq_preview_render_hashes", "mrq_render_requested_no_completion"}:
        fail(f"UE MRQ preview render hash probe evidence is too weak: {evidence}")
    if summary["render_job_created"] is not True or summary["render_requested"] is not True:
        fail("UE MRQ preview render hash probe summary does not confirm job creation and render request")
    if summary["executor_finished"] is not True:
        fail("UE MRQ preview render hash probe did not reach executor callback/finalization")
    output_files = report["outputs"]["files"]
    if evidence == "mrq_preview_render_hashes":
        if summary["output_hash_count"] <= 0 or not output_files:
            fail("UE MRQ preview render hash probe claims hashes without output files")
        if summary["output_hash_count"] != len(output_files):
            fail("UE MRQ preview render hash count does not match output file list")
    else:
        if summary["output_file_count"] != 0 or summary["output_hash_count"] != 0 or output_files:
            fail("UE MRQ preview no-completion blocker should not list output files")
        if not summary["primary_blocker"]:
            fail("UE MRQ preview no-completion blocker is missing primary_blocker")
    print(
        "UE MRQ PREVIEW RENDER HASH PROBE "
        f"evidence={evidence} outputs={summary['output_hash_count']}"
    )


def check_ue_mrq_commandline_preview_hash_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_mrq_commandline_preview_hash.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE MRQ command-line preview hash probe plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE MRQ command-line preview hash probe styleboard_id does not match operation plan styleboard_id")
    if report["mode"] != "mrq_commandline_preview_hash_probe":
        fail(f"UE MRQ command-line preview hash probe mode is unexpected: {report['mode']}")
    if report["inside_unreal"] is not True:
        fail("UE MRQ command-line preview hash probe was not generated inside Unreal")
    operation = next(
        (
            item
            for item in plan["operations"]
            if item.get("operation_id") == report["target_operation_id"]
        ),
        None,
    )
    if operation is None:
        fail("UE MRQ command-line preview hash probe target_operation_id is not in the operation plan")
    if report["target_primitive_id"] != operation.get("primitive_id"):
        fail("UE MRQ command-line preview hash probe primitive id does not match its operation")
    source = report["source_reports"]["s16_mrq_preview"]
    if source["exists"] is not True:
        fail("UE MRQ command-line preview hash probe is missing S16 source evidence")
    job = report["commandline_job"]
    if job["executor_class"] != "AmaraToonMRQCommandlineExecutor":
        fail(f"UE MRQ command-line preview hash probe executor is unexpected: {job['executor_class']}")
    if not job["sequence"] or "LS_S16_ImagePlate2D_RenderProbe" not in job["sequence"]:
        fail("UE MRQ command-line preview hash probe sequence is unexpected")
    expected_settings = {
        "MoviePipelineOutputSetting",
        "MoviePipelineDeferredPassBase",
        "MoviePipelineImageSequenceOutput_PNG",
    }
    if job["job_created"]:
        missing_settings = sorted(expected_settings - set(job["settings"]))
        if missing_settings:
            fail(f"UE MRQ command-line preview hash probe is missing settings: {', '.join(missing_settings)}")
    summary = report["summary"]
    evidence = summary["highest_evidence_level"]
    if evidence not in {
        "mrq_commandline_preview_render_hashes",
        "mrq_commandline_render_no_output",
        "mrq_commandline_render_requested",
        "mrq_commandline_render_setup_failed",
    }:
        fail(f"UE MRQ command-line preview hash probe evidence is too weak: {evidence}")
    output_files = report["outputs"]["files"]
    if evidence == "mrq_commandline_preview_render_hashes":
        if summary["output_hash_count"] <= 0 or not output_files:
            fail("UE MRQ command-line preview hash probe claims hashes without output files")
        if summary["output_hash_count"] != len(output_files):
            fail("UE MRQ command-line preview hash count does not match output file list")
        check_output_file_hashes(report, "UE MRQ command-line preview")
        for output in output_files:
            if len(output["sha256"]) != 64:
                fail(f"UE MRQ command-line preview output hash is invalid: {output['path']}")
            analysis = output["pixel_analysis"]
            if analysis["decode_status"] != "decoded":
                fail(f"UE MRQ command-line preview output pixel analysis did not decode: {output['path']}")
            if analysis["width"] != job["output_resolution"]["x"] or analysis["height"] != job["output_resolution"]["y"]:
                fail("UE MRQ command-line preview output dimensions do not match job output_resolution")
            if analysis["pixel_count"] != analysis["width"] * analysis["height"]:
                fail("UE MRQ command-line preview output pixel_count is inconsistent")
            if analysis["visual_evidence_level"] not in {"nonblack_render_frame", "black_frame_hash_only"}:
                fail(f"UE MRQ command-line preview visual evidence is unexpected: {analysis['visual_evidence_level']}")
    else:
        if summary["output_hash_count"] != len(output_files):
            fail("UE MRQ command-line preview no-hash report count does not match output file list")
        if not summary["primary_blocker"]:
            fail("UE MRQ command-line preview blocker is missing primary_blocker")
    print(
        "UE MRQ COMMAND-LINE PREVIEW HASH PROBE "
        f"evidence={evidence} outputs={summary['output_hash_count']}"
    )


def check_ue_two_card_fx_library_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_two_card_fx_library.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE two-card FX library probe plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE two-card FX library probe styleboard_id does not match operation plan styleboard_id")
    if report["mode"] != "two_card_fx_library_probe":
        fail(f"UE two-card FX library probe mode is unexpected: {report['mode']}")
    if report["inside_unreal"] is not True:
        fail("UE two-card FX library probe was not generated inside Unreal")
    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    cards = report["cards"]
    actual_ids = {card["primitive_id"] for card in cards}
    if actual_ids != expected_ids:
        fail(f"UE two-card FX library primitive set is unexpected: {sorted(actual_ids)}")
    for card in cards:
        if card["material_asset"]["exists"] is not True:
            fail(f"UE two-card FX library card material missing: {card['primitive_id']}")
        if card["actor"]["spawned"] is not True:
            fail(f"UE two-card FX library card actor missing: {card['primitive_id']}")
        if card["sequence_binding"]["binding_created"] is not True:
            fail(f"UE two-card FX library sequence binding missing: {card['primitive_id']}")
    if report["render_level"]["exists"] is not True:
        fail("UE two-card FX library render level does not exist")
    if report["render_sequence"]["exists"] is not True:
        fail("UE two-card FX library render sequence does not exist")
    if report["render_sequence"]["camera_cut_created"] is not True:
        fail("UE two-card FX library render sequence did not create a camera cut")
    if report["render_sequence"]["card_binding_count"] < 2:
        fail("UE two-card FX library render sequence did not bind both cards")
    job = report["commandline_job"]
    if job["executor_class"] != "AmaraToonS19TwoCardMRQExecutor":
        fail(f"UE two-card FX library executor is unexpected: {job['executor_class']}")
    budget = report["render_budget"]
    if budget["gate_id"] != "S20_render_budget_manifest":
        fail(f"UE two-card FX library render budget gate is unexpected: {budget['gate_id']}")
    summary = report["summary"]
    evidence = summary["highest_evidence_level"]
    if evidence not in {
        "two_card_nonblack_render_frame",
        "two_card_render_hashes",
        "two_card_render_requested",
        "two_card_render_setup_failed",
    }:
        fail(f"UE two-card FX library evidence is too weak: {evidence}")
    output_files = report["outputs"]["files"]
    if evidence in {"two_card_nonblack_render_frame", "two_card_render_hashes"}:
        if summary["output_hash_count"] <= 0 or not output_files:
            fail("UE two-card FX library claims render hashes without output files")
        if summary["output_hash_count"] != len(output_files):
            fail("UE two-card FX library output hash count does not match output file list")
        check_output_file_hashes(report, "UE two-card FX library")
        if budget["measured"] is not True:
            fail("UE two-card FX library render hash evidence is missing measured render budget")
        if budget["frame_count"] != summary["frames_rendered"]:
            fail("UE two-card FX library render budget frame count does not match summary")
        if budget["output_file_count"] != len(output_files):
            fail("UE two-card FX library render budget output file count does not match output files")
        if budget["output_total_bytes"] != sum(item["size_bytes"] for item in output_files):
            fail("UE two-card FX library render budget output bytes do not match output files")
        if not budget["elapsed_seconds"] or not budget["seconds_per_frame"]:
            fail("UE two-card FX library render budget timing is missing")
        if budget["status"] not in {"within_advisory_budget", "over_advisory_budget"}:
            fail(f"UE two-card FX library render budget status is not closed: {budget['status']}")
        check_two_card_render_manifest_file(report)
        if evidence == "two_card_nonblack_render_frame":
            if summary["visible_card_count"] < 2:
                fail("UE two-card FX library nonblack evidence did not verify both cards")
            for output in output_files:
                analysis = output["pixel_analysis"]
                if analysis["visual_evidence_level"] != "nonblack_render_frame":
                    fail(f"UE two-card FX library output is not nonblack: {output['path']}")
    else:
        if not summary["primary_blocker"]:
            fail("UE two-card FX library blocker is missing primary_blocker")
    print(
        "UE TWO-CARD FX LIBRARY PROBE "
        f"evidence={evidence} outputs={summary['output_hash_count']} cards={summary['visible_card_count']}"
    )


def check_ue_texture_source_2d_fx_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    report = load_json("ue_texture_source_2d_fx.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE texture-source 2D FX plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE texture-source 2D FX styleboard_id does not match operation plan styleboard_id")
    if report.get("inside_unreal") is not False:
        fail("UE texture-source 2D FX should be generated outside Unreal")
    generator = report.get("generator", {})
    if generator.get("external_dependencies") != []:
        fail("UE texture-source 2D FX generator should use only project/std-lib sources")

    s19_report = load_json("ue_two_card_fx_library.latest.json")
    source_report = report["source_reports"]["s19_two_card_fx_library"]
    if source_report["exists"] is not True:
        fail("UE texture-source 2D FX missing S19 source report reference")
    if source_report["evidence_level"] != s19_report["summary"]["highest_evidence_level"]:
        fail("UE texture-source 2D FX S19 source evidence level is stale")

    expected_primitives = {
        "fx_manga_focus_burst_v1": load_json("fixtures/fx_manga_focus_burst_v1.json"),
        "fx_sword_slash_arc_v1": load_json("fixtures/fx_sword_slash_arc_v1.json"),
    }
    for primitive_id, primitive in expected_primitives.items():
        if primitive["source"]["license_class"] != "project_owned":
            fail(f"UE texture-source 2D FX primitive is not project_owned: {primitive_id}")

    operations_by_primitive = {
        operation.get("primitive_id"): operation
        for operation in plan["operations"]
        if operation.get("primitive_id") in expected_primitives
    }
    for texture in report["textures"]:
        primitive_id = texture["primitive_id"]
        operation = operations_by_primitive.get(primitive_id)
        if operation is None:
            fail(f"UE texture-source 2D FX primitive is missing from operation plan: {primitive_id}")
        if texture.get("operation_id") != operation["operation_id"]:
            fail(f"UE texture-source 2D FX operation_id mismatch: {primitive_id}")

    check_ue_texture_source_2d_fx_report_data(report)
    summary = report["summary"]
    print(
        "UE TEXTURE-SOURCE 2D FX PROBE "
        f"evidence={summary['highest_evidence_level']} textures={summary['texture_count']} outputs={summary['output_hash_count']}"
    )


def check_ue_texture_material_adherence_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    source_report = load_json("ue_texture_source_2d_fx.latest.json")
    report = load_json("ue_texture_material_adherence.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail(
            "UE texture material adherence plan_trace_id does not match "
            "operation plan trace_id"
        )
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail(
            "UE texture material adherence styleboard_id does not match "
            "operation plan styleboard_id"
        )
    if report.get("inside_unreal") is not False:
        fail("UE texture material adherence should be generated outside Unreal")

    linked_source = report["source_reports"]["s20_texture_source_2d_fx"]
    source_summary = source_report["summary"]
    if linked_source["exists"] is not True:
        fail("UE texture material adherence missing S20 source report reference")
    if linked_source["evidence_level"] != source_summary["highest_evidence_level"]:
        fail("UE texture material adherence S20 source evidence level is stale")
    if linked_source["source_texture_count"] != source_summary["texture_count"]:
        fail("UE texture material adherence S20 source texture count is stale")
    if linked_source["source_output_hash_count"] != source_summary["output_hash_count"]:
        fail("UE texture material adherence S20 source output hash count is stale")

    source_signatures = [
        output_texture_signature(output)
        for output in source_report["outputs"]["files"]
    ]
    adherence_signatures = [
        output_texture_signature(output)
        for output in report["source_outputs"]
    ]
    if adherence_signatures != source_signatures:
        fail("UE texture material adherence source outputs are stale")

    operations_by_primitive = {
        operation.get("primitive_id"): operation
        for operation in plan["operations"]
        if operation.get("primitive_id") in set(report["target_primitive_ids"])
    }
    for binding in report["material_bindings"]:
        primitive_id = binding["primitive_id"]
        operation = operations_by_primitive.get(primitive_id)
        if operation is None:
            fail(
                "UE texture material adherence primitive is missing from "
                f"operation plan: {primitive_id}"
            )
        if binding.get("operation_id") != operation["operation_id"]:
            fail(f"UE texture material adherence operation_id mismatch: {primitive_id}")

    check_ue_texture_material_adherence_report_data(report)
    summary = report["summary"]
    print(
        "UE TEXTURE MATERIAL ADHERENCE PROBE "
        f"evidence={summary['highest_evidence_level']} bindings={summary['binding_count']} "
        f"source_outputs={summary['source_output_hash_count']}"
    )


def material_binding_signature(binding: dict) -> dict:
    return {
        "binding_id": binding.get("binding_id"),
        "texture_id": binding.get("texture_id"),
        "primitive_id": binding.get("primitive_id"),
        "operation_id": binding.get("operation_id"),
        "source_texture_path": binding.get("source_texture_path"),
        "source_sha256": binding.get("source_sha256"),
        "texture_asset_path": binding.get("texture_asset_path"),
        "material_instance_path": binding.get("material_instance_path"),
        "texture_parameter": binding.get("texture_parameter"),
    }


def check_ue_texture_material_import_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    adherence_report = load_json("ue_texture_material_adherence.latest.json")
    report = load_json("ue_texture_material_import.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail(
            "UE texture material import plan_trace_id does not match "
            "operation plan trace_id"
        )
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail(
            "UE texture material import styleboard_id does not match "
            "operation plan styleboard_id"
        )
    if report.get("inside_unreal") is not True:
        fail("UE texture material import should be generated inside Unreal")

    linked_source = report["source_reports"]["s21_texture_material_adherence"]
    source_summary = adherence_report["summary"]
    if linked_source["exists"] is not True:
        fail("UE texture material import missing S21 adherence report reference")
    if linked_source["evidence_level"] != source_summary["highest_evidence_level"]:
        fail("UE texture material import S21 evidence level is stale")
    if linked_source["binding_count"] != source_summary["binding_count"]:
        fail("UE texture material import S21 binding count is stale")
    if linked_source["source_output_hash_count"] != source_summary["source_output_hash_count"]:
        fail("UE texture material import S21 source output count is stale")

    source_signatures = [
        material_binding_signature(binding)
        for binding in adherence_report["material_bindings"]
    ]
    import_source_signatures = [
        material_binding_signature(binding)
        for binding in report["source_bindings"]
    ]
    if import_source_signatures != source_signatures:
        fail("UE texture material import source bindings are stale")

    operations_by_primitive = {
        operation.get("primitive_id"): operation
        for operation in plan["operations"]
        if operation.get("primitive_id") in set(report["target_primitive_ids"])
    }
    for binding in report["source_bindings"]:
        primitive_id = binding["primitive_id"]
        operation = operations_by_primitive.get(primitive_id)
        if operation is None:
            fail(
                "UE texture material import primitive is missing from "
                f"operation plan: {primitive_id}"
            )
        if binding.get("operation_id") != operation["operation_id"]:
            fail(f"UE texture material import operation_id mismatch: {primitive_id}")

    check_ue_texture_material_import_report_data(report)
    summary = report["summary"]
    print(
        "UE TEXTURE MATERIAL IMPORT PROBE "
        f"evidence={summary['highest_evidence_level']} "
        f"textures={summary['texture_imports_created']} "
        f"materials={summary['materials_bound_in_ue']}"
    )


def check_ue_texture_card_mrq_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    s22_report = load_json("ue_texture_material_import.latest.json")
    s19_report = load_json("ue_two_card_fx_library.latest.json")
    report = load_json("ue_texture_card_mrq.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE texture card MRQ plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE texture card MRQ styleboard_id does not match operation plan styleboard_id")
    if report.get("inside_unreal") is not True:
        fail("UE texture card MRQ should be generated inside Unreal")

    linked_s22 = report["source_reports"]["s22_texture_material_import"]
    s22_summary = s22_report["summary"]
    if linked_s22["exists"] is not True:
        fail("UE texture card MRQ missing S22 material import report reference")
    if linked_s22["evidence_level"] != s22_summary["highest_evidence_level"]:
        fail("UE texture card MRQ S22 evidence level is stale")
    if linked_s22["texture_imports_created"] != s22_summary["texture_imports_created"]:
        fail("UE texture card MRQ S22 texture import count is stale")
    if linked_s22["materials_bound_in_ue"] != s22_summary["materials_bound_in_ue"]:
        fail("UE texture card MRQ S22 material binding count is stale")
    expected_hashes = [
        item["source_sha256"]
        for item in s22_report["texture_imports"]
    ]
    if linked_s22["source_sha256_values"] != expected_hashes:
        fail("UE texture card MRQ S22 source hash values are stale")

    linked_s19 = report["source_reports"]["s19_two_card_fx_library"]
    if linked_s19["exists"] is not True:
        fail("UE texture card MRQ missing S19 two-card report reference")
    if linked_s19["evidence_level"] != s19_report["summary"]["highest_evidence_level"]:
        fail("UE texture card MRQ S19 evidence level is stale")

    material_by_primitive = {
        item["primitive_id"]: item
        for item in s22_report["material_bindings"]
    }
    operations_by_primitive = {
        operation.get("primitive_id"): operation
        for operation in plan["operations"]
        if operation.get("primitive_id") in set(report["target_primitive_ids"])
    }
    for card in report["cards"]:
        primitive_id = card["primitive_id"]
        operation = operations_by_primitive.get(primitive_id)
        if operation is None:
            fail(f"UE texture card MRQ primitive missing from operation plan: {primitive_id}")
        if card["operation_id"] != operation["operation_id"]:
            fail(f"UE texture card MRQ operation_id mismatch: {primitive_id}")
        material_binding = material_by_primitive.get(primitive_id)
        if material_binding is None:
            fail(f"UE texture card MRQ missing S22 material binding: {primitive_id}")
        if card["texture_asset_path"] != material_binding["texture_asset_path"]:
            fail(f"UE texture card MRQ texture asset mismatch: {primitive_id}")
        if card["material_instance_path"] != material_binding["material_instance_path"]:
            fail(f"UE texture card MRQ material instance mismatch: {primitive_id}")

    check_ue_texture_card_mrq_report_data(report)
    summary = report["summary"]
    print(
        "UE TEXTURE CARD MRQ PROBE "
        f"evidence={summary['highest_evidence_level']} "
        f"frames={summary['frames_rendered']} "
        f"visible_cards={summary['visible_card_count']}"
    )


def check_ue_texture_card_layer_split_report_data(report: dict) -> None:
    if report.get("mode") != "texture_card_layer_split_probe":
        fail(
            "UE texture card layer split mode is unexpected: "
            f"{report.get('mode')}"
        )
    if report.get("inside_unreal") is not False:
        fail("UE texture card layer split should be generated outside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(
            "UE texture card layer split primitive set is unexpected: "
            f"{sorted(target_ids)}"
        )

    sources = report.get("source_reports", {})
    s23 = sources.get("s23_texture_card_mrq", {})
    if s23.get("exists") is not True:
        fail("UE texture card layer split missing S23 texture card reference")
    if s23.get("evidence_level") != "texture_card_nonblack_render_frame":
        fail("UE texture card layer split S23 evidence level is unsupported")
    if s23.get("frames_rendered") != 1:
        fail("UE texture card layer split S23 frame count is stale")
    if s23.get("output_hash_count") != 1:
        fail("UE texture card layer split S23 output hash count is stale")
    if s23.get("visible_card_count") != 2:
        fail("UE texture card layer split S23 visible card count is stale")

    s19 = sources.get("s19_two_card_fx_library", {})
    if s19.get("exists") is not True:
        fail("UE texture card layer split missing S19 two-card reference")
    if s19.get("evidence_level") != "two_card_nonblack_render_frame":
        fail("UE texture card layer split S19 evidence level is unsupported")
    if s19.get("frames_rendered") != 1:
        fail("UE texture card layer split S19 frame count is stale")
    if s19.get("output_hash_count") != 1:
        fail("UE texture card layer split S19 output hash count is stale")
    if s19.get("visible_card_count") != 2:
        fail("UE texture card layer split S19 visible card count is stale")

    layers = report.get("layers", [])
    roles = {layer.get("layer_role") for layer in layers}
    if len(layers) != 2 or roles != {"beauty", "debug"}:
        fail("UE texture card layer split must contain beauty and debug layers")

    expected_by_role = {
        "beauty": {
            "source_report_key": "s23_texture_card_mrq",
            "source_evidence_level": "texture_card_nonblack_render_frame",
            "render_authority": "mrq_texture_card_proxy",
        },
        "debug": {
            "source_report_key": "s19_two_card_fx_library",
            "source_evidence_level": "two_card_nonblack_render_frame",
            "render_authority": "mrq_debug_card_proxy",
        },
    }
    expected_regions = {"cyan_focus", "magenta_slash"}
    output_hash_count = 0
    for layer in layers:
        role = layer.get("layer_role")
        expected = expected_by_role[role]
        if layer.get("source_report_key") != expected["source_report_key"]:
            fail("UE texture card layer split source report key mismatch")
        if layer.get("source_evidence_level") != expected["source_evidence_level"]:
            fail("UE texture card layer split source evidence level mismatch")
        if layer.get("render_authority") != expected["render_authority"]:
            fail("UE texture card layer split render authority mismatch")
        if set(layer.get("primitive_ids", [])) != expected_ids:
            fail("UE texture card layer split layer primitive set mismatch")
        if set(layer.get("visible_color_regions", [])) != expected_regions:
            fail("UE texture card layer split visible color regions mismatch")
        output_files = layer.get("output_files", [])
        if len(output_files) != 1:
            fail("UE texture card layer split layer output count mismatch")
        for output in output_files:
            output_hash = output.get("sha256")
            if not isinstance(output_hash, str) or not SHA256_PATTERN.fullmatch(output_hash):
                fail("UE texture card layer split output hash is invalid")
            if not output.get("path"):
                fail("UE texture card layer split output path is missing")
            output_hash_count += 1

    summary = report.get("summary", {})
    if summary.get("highest_evidence_level") != "beauty_debug_proxy_split_manifest":
        fail("UE texture card layer split evidence level is unsupported")
    if summary.get("layer_count") != len(layers):
        fail("UE texture card layer split layer_count mismatch")
    if summary.get("beauty_layer_count") != 1 or summary.get("debug_layer_count") != 1:
        fail("UE texture card layer split layer role count mismatch")
    if summary.get("source_frame_count") != 2:
        fail("UE texture card layer split source_frame_count mismatch")
    if summary.get("new_frames_rendered") != 0:
        fail("UE texture card layer split should not claim new rendered frames")
    if summary.get("output_hash_count") != output_hash_count:
        fail("UE texture card layer split output hash count mismatch")
    boundary = summary.get("boundary", "")
    if "does not prove" not in boundary or "render" not in boundary or "final" not in boundary:
        fail("UE texture card layer split boundary does not preserve production limits")


def check_ue_texture_card_layer_split_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    s23_report = load_json("ue_texture_card_mrq.latest.json")
    s19_report = load_json("ue_two_card_fx_library.latest.json")
    report = load_json("ue_texture_card_layer_split.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE texture card layer split plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE texture card layer split styleboard_id does not match operation plan styleboard_id")
    linked_s23 = report["source_reports"]["s23_texture_card_mrq"]
    if linked_s23["evidence_level"] != s23_report["summary"]["highest_evidence_level"]:
        fail("UE texture card layer split S23 evidence level is stale")
    if linked_s23["frames_rendered"] != s23_report["summary"]["frames_rendered"]:
        fail("UE texture card layer split S23 frame count is stale")
    if linked_s23["output_hash_count"] != s23_report["summary"]["output_hash_count"]:
        fail("UE texture card layer split S23 output hash count is stale")
    if linked_s23["visible_card_count"] != s23_report["summary"]["visible_card_count"]:
        fail("UE texture card layer split S23 visible card count is stale")
    linked_s19 = report["source_reports"]["s19_two_card_fx_library"]
    if linked_s19["evidence_level"] != s19_report["summary"]["highest_evidence_level"]:
        fail("UE texture card layer split S19 evidence level is stale")
    if linked_s19["frames_rendered"] != s19_report["summary"]["frames_rendered"]:
        fail("UE texture card layer split S19 frame count is stale")
    if linked_s19["output_hash_count"] != s19_report["summary"]["output_hash_count"]:
        fail("UE texture card layer split S19 output hash count is stale")
    if linked_s19["visible_card_count"] != s19_report["summary"]["visible_card_count"]:
        fail("UE texture card layer split S19 visible card count is stale")
    check_ue_texture_card_layer_split_report_data(report)
    summary = report["summary"]
    print(
        "UE TEXTURE CARD LAYER SPLIT PROBE "
        f"evidence={summary['highest_evidence_level']} "
        f"layers={summary['layer_count']} "
        f"new_frames={summary['new_frames_rendered']}"
    )


def check_ue_flipbook_tile_policy_report_data(report: dict) -> None:
    if report.get("mode") != "flipbook_tile_policy_probe":
        fail(f"UE flipbook tile policy mode is unexpected: {report.get('mode')}")
    if report.get("inside_unreal") is not False:
        fail("UE flipbook tile policy should be generated outside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(f"UE flipbook tile policy primitive set is unexpected: {sorted(target_ids)}")

    sources = report.get("source_reports", {})
    s20 = sources.get("s20_texture_source_2d_fx", {})
    if s20.get("exists") is not True:
        fail("UE flipbook tile policy missing S20 texture-source reference")
    if s20.get("evidence_level") != "project_owned_texture_source_png_hashes":
        fail("UE flipbook tile policy S20 evidence level is unsupported")
    if s20.get("texture_count") != 2:
        fail("UE flipbook tile policy S20 texture count is stale")
    if s20.get("output_hash_count") != 2:
        fail("UE flipbook tile policy S20 output hash count is stale")
    if s20.get("frames_rendered") != 0:
        fail("UE flipbook tile policy S20 should not report rendered frames")
    source_hashes = s20.get("source_sha256_values", [])
    if len(source_hashes) != 2 or len(set(source_hashes)) != 2:
        fail("UE flipbook tile policy S20 source hash list is stale")
    for source_hash in source_hashes:
        if not isinstance(source_hash, str) or not SHA256_PATTERN.fullmatch(source_hash):
            fail("UE flipbook tile policy S20 source hash is invalid")

    s23 = sources.get("s23_texture_card_mrq", {})
    if s23.get("exists") is not True:
        fail("UE flipbook tile policy missing S23 texture-card MRQ reference")
    if s23.get("evidence_level") != "texture_card_nonblack_render_frame":
        fail("UE flipbook tile policy S23 evidence level is unsupported")
    if s23.get("frames_rendered") != 1:
        fail("UE flipbook tile policy S23 frame count is stale")
    if s23.get("output_hash_count") != 1:
        fail("UE flipbook tile policy S23 output hash count is stale")

    s24 = sources.get("s24_texture_card_layer_split", {})
    if s24.get("exists") is not True:
        fail("UE flipbook tile policy missing S24 proxy split reference")
    if s24.get("evidence_level") != "beauty_debug_proxy_split_manifest":
        fail("UE flipbook tile policy S24 evidence level is unsupported")
    if s24.get("new_frames_rendered") != 0:
        fail("UE flipbook tile policy S24 should not report new rendered frames")
    if s24.get("layer_count") != 2:
        fail("UE flipbook tile policy S24 layer count is stale")

    policies = report.get("policies", [])
    if len(policies) != 2:
        fail("UE flipbook tile policy must contain two primitive policies")
    seen_primitives: set[str] = set()
    seen_textures: set[str] = set()
    planned_total = 0
    expected_texture_ids = {"tx_focus_burst_source_v1", "tx_sword_slash_arc_source_v1"}
    for policy in policies:
        primitive_id = policy.get("primitive_id")
        if primitive_id not in expected_ids:
            fail(f"UE flipbook tile policy primitive is unexpected: {primitive_id}")
        if primitive_id in seen_primitives:
            fail(f"UE flipbook tile policy duplicate primitive: {primitive_id}")
        seen_primitives.add(primitive_id)

        texture_id = policy.get("source_texture_id")
        if texture_id not in expected_texture_ids:
            fail(f"UE flipbook tile policy source texture is unexpected: {texture_id}")
        if texture_id in seen_textures:
            fail(f"UE flipbook tile policy duplicate source texture: {texture_id}")
        seen_textures.add(texture_id)

        source_sha = policy.get("source_sha256")
        if source_sha not in source_hashes:
            fail("UE flipbook tile policy S20 source hash mismatch")
        if policy.get("generated_atlas") is not False:
            fail("UE flipbook tile policy must not claim generated atlas evidence")
        if policy.get("playback_policy") != "planned_not_verified":
            fail("UE flipbook tile policy playback policy is unsupported")

        dimensions = policy.get("source_dimensions", {})
        grid = policy.get("tile_grid", {})
        tile_size = policy.get("tile_size", {})
        width = dimensions.get("width")
        height = dimensions.get("height")
        columns = grid.get("columns")
        rows = grid.get("rows")
        tile_width = tile_size.get("width")
        tile_height = tile_size.get("height")
        values = [width, height, columns, rows, tile_width, tile_height]
        if any(not isinstance(value, int) or value <= 0 for value in values):
            fail("UE flipbook tile policy dimensions must be positive integers")
        if columns * tile_width != width or rows * tile_height != height:
            fail("UE flipbook tile policy tile grid does not cover source dimensions")

        planned_frame_count = policy.get("planned_frame_count")
        planned_fps = policy.get("planned_fps")
        if not isinstance(planned_frame_count, int) or planned_frame_count <= 0:
            fail("UE flipbook tile policy planned frame count is invalid")
        if planned_frame_count > columns * rows:
            fail("UE flipbook tile policy planned frame count exceeds tile capacity")
        if not isinstance(planned_fps, int) or planned_fps <= 0:
            fail("UE flipbook tile policy planned fps is invalid")
        planned_total += planned_frame_count

        if not str(policy.get("atlas_asset_path", "")).startswith("/Game/Amara/Toon/"):
            fail("UE flipbook tile policy atlas asset path must stay in Amara sandbox")
        if not policy.get("material_parameter_target"):
            fail("UE flipbook tile policy material parameter target is missing")
        boundary = policy.get("boundary", "")
        if "no atlas" not in boundary or "no playback" not in boundary or "no rendered" not in boundary:
            fail("UE flipbook tile policy boundary does not preserve policy-only limits")

    if seen_primitives != expected_ids:
        fail("UE flipbook tile policy primitive coverage mismatch")
    if seen_textures != expected_texture_ids:
        fail("UE flipbook tile policy source texture coverage mismatch")

    summary = report.get("summary", {})
    if summary.get("highest_evidence_level") != "flipbook_tile_policy_manifest":
        fail("UE flipbook tile policy evidence level is unsupported")
    if summary.get("policy_count") != len(policies):
        fail("UE flipbook tile policy policy_count mismatch")
    if summary.get("source_texture_count") != len(seen_textures):
        fail("UE flipbook tile policy source_texture_count mismatch")
    if summary.get("source_hash_count") != len(set(source_hashes)):
        fail("UE flipbook tile policy source_hash_count mismatch")
    if summary.get("planned_total_frame_count") != planned_total:
        fail("UE flipbook tile policy planned_total_frame_count mismatch")
    if summary.get("generated_atlas_count") != 0:
        fail("UE flipbook tile policy must not claim generated atlas evidence")
    if summary.get("playback_verified") is not False:
        fail("UE flipbook tile policy must not claim playback evidence")
    if summary.get("new_frames_rendered") != 0:
        fail("UE flipbook tile policy should not claim new rendered frames")
    boundary = summary.get("boundary", "")
    if "does not prove" not in boundary or "playback" not in boundary or "final" not in boundary:
        fail("UE flipbook tile policy boundary does not preserve production limits")


def check_ue_flipbook_tile_policy_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    s20_report = load_json("ue_texture_source_2d_fx.latest.json")
    s23_report = load_json("ue_texture_card_mrq.latest.json")
    s24_report = load_json("ue_texture_card_layer_split.latest.json")
    report = load_json("ue_flipbook_tile_policy.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE flipbook tile policy plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE flipbook tile policy styleboard_id does not match operation plan styleboard_id")

    source_outputs = s20_report["outputs"]["files"]
    expected_hashes = [item["sha256"] for item in source_outputs]
    linked_s20 = report["source_reports"]["s20_texture_source_2d_fx"]
    if linked_s20["evidence_level"] != s20_report["summary"]["highest_evidence_level"]:
        fail("UE flipbook tile policy S20 evidence level is stale")
    if linked_s20["texture_count"] != s20_report["summary"]["texture_count"]:
        fail("UE flipbook tile policy S20 texture count is stale")
    if linked_s20["output_hash_count"] != s20_report["summary"]["output_hash_count"]:
        fail("UE flipbook tile policy S20 output hash count is stale")
    if linked_s20["frames_rendered"] != s20_report["summary"]["frames_rendered"]:
        fail("UE flipbook tile policy S20 frame count is stale")
    if linked_s20["source_sha256_values"] != expected_hashes:
        fail("UE flipbook tile policy S20 source hash list is stale")

    linked_s23 = report["source_reports"]["s23_texture_card_mrq"]
    if linked_s23["evidence_level"] != s23_report["summary"]["highest_evidence_level"]:
        fail("UE flipbook tile policy S23 evidence level is stale")
    if linked_s23["frames_rendered"] != s23_report["summary"]["frames_rendered"]:
        fail("UE flipbook tile policy S23 frame count is stale")
    if linked_s23["output_hash_count"] != s23_report["summary"]["output_hash_count"]:
        fail("UE flipbook tile policy S23 output hash count is stale")

    linked_s24 = report["source_reports"]["s24_texture_card_layer_split"]
    if linked_s24["evidence_level"] != s24_report["summary"]["highest_evidence_level"]:
        fail("UE flipbook tile policy S24 evidence level is stale")
    if linked_s24["new_frames_rendered"] != s24_report["summary"]["new_frames_rendered"]:
        fail("UE flipbook tile policy S24 new frame count is stale")
    if linked_s24["layer_count"] != s24_report["summary"]["layer_count"]:
        fail("UE flipbook tile policy S24 layer count is stale")

    by_texture = {item["texture_id"]: item for item in source_outputs}
    for policy in report["policies"]:
        source = by_texture.get(policy["source_texture_id"])
        if source is None:
            fail("UE flipbook tile policy source texture missing from S20 output")
        if policy["primitive_id"] != source["primitive_id"]:
            fail("UE flipbook tile policy primitive_id does not match S20 source")
        if policy["source_sha256"] != source["sha256"]:
            fail("UE flipbook tile policy S20 source hash mismatch")
        metadata = source["image_metadata"]
        if policy["source_dimensions"]["width"] != metadata["width"]:
            fail("UE flipbook tile policy source width is stale")
        if policy["source_dimensions"]["height"] != metadata["height"]:
            fail("UE flipbook tile policy source height is stale")

    check_ue_flipbook_tile_policy_report_data(report)
    summary = report["summary"]
    print(
        "UE FLIPBOOK TILE POLICY PROBE "
        f"evidence={summary['highest_evidence_level']} "
        f"policies={summary['policy_count']} "
        f"generated_atlas={summary['generated_atlas_count']}"
    )


def atlas_output_signature(output: dict) -> dict:
    return {
        "atlas_id": output.get("atlas_id"),
        "texture_id": output.get("texture_id"),
        "primitive_id": output.get("primitive_id"),
        "source_texture_id": output.get("source_texture_id"),
        "path": output.get("path"),
        "size_bytes": output.get("size_bytes"),
        "sha256": output.get("sha256"),
    }


def check_ue_flipbook_atlas_source_report_data(report: dict) -> None:
    if report.get("mode") != "flipbook_atlas_source_probe":
        fail(f"UE flipbook atlas source mode is unexpected: {report.get('mode')}")
    if report.get("inside_unreal") is not False:
        fail("UE flipbook atlas source should be generated outside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(f"UE flipbook atlas source primitive set is unexpected: {sorted(target_ids)}")

    sources = report.get("source_reports", {})
    s20 = sources.get("s20_texture_source_2d_fx", {})
    if s20.get("exists") is not True:
        fail("UE flipbook atlas source missing S20 texture-source reference")
    if s20.get("evidence_level") != "project_owned_texture_source_png_hashes":
        fail("UE flipbook atlas source S20 evidence level is unsupported")
    if s20.get("texture_count") != 2:
        fail("UE flipbook atlas source S20 texture count is stale")
    if s20.get("output_hash_count") != 2:
        fail("UE flipbook atlas source S20 output hash count is stale")
    if s20.get("frames_rendered") != 0:
        fail("UE flipbook atlas source S20 should not report rendered frames")
    source_hashes = s20.get("source_sha256_values", [])
    if len(source_hashes) != 2 or len(set(source_hashes)) != 2:
        fail("UE flipbook atlas source S20 source hash list is stale")
    for source_hash in source_hashes:
        if not isinstance(source_hash, str) or not SHA256_PATTERN.fullmatch(source_hash):
            fail("UE flipbook atlas source S20 source hash is invalid")

    s25 = sources.get("s25_flipbook_tile_policy", {})
    if s25.get("exists") is not True:
        fail("UE flipbook atlas source missing S25 tile-policy reference")
    if s25.get("evidence_level") != "flipbook_tile_policy_manifest":
        fail("UE flipbook atlas source S25 evidence level is unsupported")
    if s25.get("policy_count") != 2:
        fail("UE flipbook atlas source S25 policy count is stale")
    if s25.get("source_hash_count") != 2:
        fail("UE flipbook atlas source S25 source hash count is stale")
    if s25.get("generated_atlas_count") != 0:
        fail("UE flipbook atlas source S25 should not already claim generated atlases")
    if s25.get("playback_verified") is not False:
        fail("UE flipbook atlas source S25 should not claim playback")
    if s25.get("new_frames_rendered") != 0:
        fail("UE flipbook atlas source S25 should not claim new rendered frames")

    atlases = report.get("atlases", [])
    outputs = report.get("outputs", {}).get("files", [])
    if len(atlases) != 2:
        fail("UE flipbook atlas source must contain two atlas entries")
    if len(outputs) != len(atlases):
        fail("UE flipbook atlas source output file count does not match atlases")

    expected_texture_ids = {"tx_focus_burst_source_v1", "tx_sword_slash_arc_source_v1"}
    seen_atlas_ids: set[str] = set()
    seen_primitives: set[str] = set()
    seen_textures: set[str] = set()
    atlas_output_signatures: list[dict] = []
    for atlas in atlases:
        atlas_id = atlas.get("atlas_id")
        if not atlas_id:
            fail("UE flipbook atlas source atlas missing atlas_id")
        if atlas_id in seen_atlas_ids:
            fail(f"UE flipbook atlas source duplicate atlas_id: {atlas_id}")
        seen_atlas_ids.add(atlas_id)

        primitive_id = atlas.get("primitive_id")
        if primitive_id not in expected_ids:
            fail(f"UE flipbook atlas source primitive is unexpected: {primitive_id}")
        if primitive_id in seen_primitives:
            fail(f"UE flipbook atlas source duplicate primitive: {primitive_id}")
        seen_primitives.add(primitive_id)

        texture_id = atlas.get("source_texture_id")
        if texture_id not in expected_texture_ids:
            fail(f"UE flipbook atlas source source texture is unexpected: {texture_id}")
        if texture_id in seen_textures:
            fail(f"UE flipbook atlas source duplicate source texture: {texture_id}")
        seen_textures.add(texture_id)

        source_sha = atlas.get("source_sha256")
        policy_source_sha = atlas.get("policy_source_sha256")
        if source_sha not in source_hashes:
            fail("UE flipbook atlas source S20 source hash mismatch")
        if policy_source_sha != source_sha:
            fail("UE flipbook atlas source policy source hash mismatch")
        if not str(atlas.get("policy_id", "")).startswith("fbp_"):
            fail(f"UE flipbook atlas source policy_id is unsupported: {atlas_id}")
        if atlas.get("generated_from_policy") is not True:
            fail(f"UE flipbook atlas source must be generated from S25 policy: {atlas_id}")
        if atlas.get("source_policy") != "project_owned_s20_source_derived":
            fail(f"UE flipbook atlas source source_policy mismatch: {atlas_id}")

        for key, label in [
            ("ue_imported", "UE import"),
            ("playback_verified", "playback"),
            ("baker_output", "Flipbook Baker"),
            ("mrq_output", "MRQ output"),
        ]:
            if atlas.get(key) is not False:
                fail(f"UE flipbook atlas source overclaims {label}: {atlas_id}")

        grid = atlas.get("tile_grid", {})
        tile_size = atlas.get("tile_size", {})
        columns = grid.get("columns")
        rows = grid.get("rows")
        tile_width = tile_size.get("width")
        tile_height = tile_size.get("height")
        values = [columns, rows, tile_width, tile_height]
        if any(not isinstance(value, int) or value <= 0 for value in values):
            fail("UE flipbook atlas source tile dimensions must be positive integers")
        planned_frame_count = atlas.get("planned_frame_count")
        planned_fps = atlas.get("planned_fps")
        if not isinstance(planned_frame_count, int) or planned_frame_count <= 0:
            fail("UE flipbook atlas source planned frame count is invalid")
        if planned_frame_count > columns * rows:
            fail("UE flipbook atlas source planned frame count exceeds tile capacity")
        if not isinstance(planned_fps, int) or planned_fps <= 0:
            fail("UE flipbook atlas source planned fps is invalid")

        output = atlas.get("output_file", {})
        if output.get("atlas_id") != atlas_id:
            fail(f"UE flipbook atlas source output atlas_id mismatch: {atlas_id}")
        if output.get("texture_id") not in {atlas_id, None}:
            fail(f"UE flipbook atlas source output texture_id mismatch: {atlas_id}")
        if output.get("primitive_id") != primitive_id:
            fail(f"UE flipbook atlas source output primitive_id mismatch: {atlas_id}")
        if output.get("source_texture_id") != texture_id:
            fail(f"UE flipbook atlas source output source_texture_id mismatch: {atlas_id}")
        check_texture_source_output_file(output, "UE flipbook atlas source")
        metadata = output.get("image_metadata", {})
        if metadata.get("width") != columns * tile_width:
            fail(f"UE flipbook atlas source output width does not match tile policy: {atlas_id}")
        if metadata.get("height") != rows * tile_height:
            fail(f"UE flipbook atlas source output height does not match tile policy: {atlas_id}")
        atlas_output_signatures.append(atlas_output_signature(output))

        boundary = atlas.get("boundary", "")
        for term in ["no UE import", "no material playback", "no Baker", "no MRQ", "no final"]:
            if term not in boundary:
                fail(f"UE flipbook atlas source boundary missing {term}: {atlas_id}")

    if seen_primitives != expected_ids:
        fail("UE flipbook atlas source primitive coverage mismatch")
    if seen_textures != expected_texture_ids:
        fail("UE flipbook atlas source texture coverage mismatch")

    report_output_signatures = [atlas_output_signature(output) for output in outputs]
    if report_output_signatures != atlas_output_signatures:
        fail("UE flipbook atlas source output file list does not match atlas entries")

    summary = report.get("summary", {})
    if summary.get("highest_evidence_level") != "flipbook_atlas_source_png_hashes":
        fail("UE flipbook atlas source evidence level is unsupported")
    if summary.get("atlas_count") != len(atlases):
        fail("UE flipbook atlas source atlas_count mismatch")
    if summary.get("source_policy_count") != len(atlases):
        fail("UE flipbook atlas source source_policy_count mismatch")
    if summary.get("output_hash_count") != len(outputs):
        fail("UE flipbook atlas source output_hash_count mismatch")
    if summary.get("generated_atlas_count") != len(atlases):
        fail("UE flipbook atlas source generated_atlas_count mismatch")
    for key, label in [
        ("playback_verified", "playback"),
        ("ue_imported", "UE import"),
        ("baker_output", "Flipbook Baker"),
    ]:
        if summary.get(key) is not False:
            fail(f"UE flipbook atlas source summary overclaims {label}")
    if summary.get("mrq_frames_rendered") != 0:
        fail("UE flipbook atlas source should not claim MRQ rendered frames")
    if summary.get("new_frames_rendered") != 0:
        fail("UE flipbook atlas source should not claim new rendered frames")
    boundary = summary.get("boundary", "")
    for term in ["does not prove", "UE import", "material playback", "Flipbook Baker", "MRQ", "final toon quality"]:
        if term not in boundary:
            fail(f"UE flipbook atlas source summary boundary missing {term}")

    remaining_gates = " ".join(report.get("remaining_gates", []))
    for required_gate in ["Import", "playback", "MRQ"]:
        if required_gate not in remaining_gates:
            fail(f"UE flipbook atlas source remaining gate missing: {required_gate}")


def check_ue_flipbook_atlas_source_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    s20_report = load_json("ue_texture_source_2d_fx.latest.json")
    s25_report = load_json("ue_flipbook_tile_policy.latest.json")
    report = load_json("ue_flipbook_atlas_source.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE flipbook atlas source plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE flipbook atlas source styleboard_id does not match operation plan styleboard_id")

    source_outputs = s20_report["outputs"]["files"]
    expected_hashes = [item["sha256"] for item in source_outputs]
    linked_s20 = report["source_reports"]["s20_texture_source_2d_fx"]
    if linked_s20["evidence_level"] != s20_report["summary"]["highest_evidence_level"]:
        fail("UE flipbook atlas source S20 evidence level is stale")
    if linked_s20["texture_count"] != s20_report["summary"]["texture_count"]:
        fail("UE flipbook atlas source S20 texture count is stale")
    if linked_s20["output_hash_count"] != s20_report["summary"]["output_hash_count"]:
        fail("UE flipbook atlas source S20 output hash count is stale")
    if linked_s20["frames_rendered"] != s20_report["summary"]["frames_rendered"]:
        fail("UE flipbook atlas source S20 frame count is stale")
    if linked_s20["source_sha256_values"] != expected_hashes:
        fail("UE flipbook atlas source S20 source hash list is stale")

    linked_s25 = report["source_reports"]["s25_flipbook_tile_policy"]
    if linked_s25["evidence_level"] != s25_report["summary"]["highest_evidence_level"]:
        fail("UE flipbook atlas source S25 evidence level is stale")
    if linked_s25["policy_count"] != s25_report["summary"]["policy_count"]:
        fail("UE flipbook atlas source S25 policy count is stale")
    if linked_s25["source_hash_count"] != s25_report["summary"]["source_hash_count"]:
        fail("UE flipbook atlas source S25 source hash count is stale")
    if linked_s25["generated_atlas_count"] != s25_report["summary"]["generated_atlas_count"]:
        fail("UE flipbook atlas source S25 generated atlas count is stale")
    if linked_s25["playback_verified"] != s25_report["summary"]["playback_verified"]:
        fail("UE flipbook atlas source S25 playback status is stale")
    if linked_s25["new_frames_rendered"] != s25_report["summary"]["new_frames_rendered"]:
        fail("UE flipbook atlas source S25 new frame count is stale")

    by_texture = {item["texture_id"]: item for item in source_outputs}
    by_policy = {item["policy_id"]: item for item in s25_report["policies"]}
    for atlas in report["atlases"]:
        source = by_texture.get(atlas["source_texture_id"])
        if source is None:
            fail("UE flipbook atlas source source texture missing from S20 output")
        policy = by_policy.get(atlas["policy_id"])
        if policy is None:
            fail("UE flipbook atlas source policy missing from S25 report")
        if atlas["primitive_id"] != source["primitive_id"]:
            fail("UE flipbook atlas source primitive_id does not match S20 source")
        if atlas["primitive_id"] != policy["primitive_id"]:
            fail("UE flipbook atlas source primitive_id does not match S25 policy")
        if atlas["source_sha256"] != source["sha256"]:
            fail("UE flipbook atlas source S20 source hash mismatch")
        if atlas["policy_source_sha256"] != policy["source_sha256"]:
            fail("UE flipbook atlas source policy source hash mismatch")
        if atlas["tile_grid"] != policy["tile_grid"]:
            fail("UE flipbook atlas source tile grid is stale")
        if atlas["tile_size"] != policy["tile_size"]:
            fail("UE flipbook atlas source tile size is stale")
        if atlas["planned_frame_count"] != policy["planned_frame_count"]:
            fail("UE flipbook atlas source planned frame count is stale")
        if atlas["planned_fps"] != policy["planned_fps"]:
            fail("UE flipbook atlas source planned fps is stale")

    check_ue_flipbook_atlas_source_report_data(report)
    summary = report["summary"]
    print(
        "UE FLIPBOOK ATLAS SOURCE PROBE "
        f"evidence={summary['highest_evidence_level']} "
        f"atlases={summary['atlas_count']} "
        f"playback={summary['playback_verified']}"
    )


REQUIRED_FLIPBOOK_SCALARS = {
    "FlipbookColumns",
    "FlipbookRows",
    "FlipbookFrameCount",
    "FlipbookFPS",
}

EXPECTED_FLIPBOOK_SCALARS_BY_PRIMITIVE = {
    "fx_manga_focus_burst_v1": {
        "FlipbookColumns": 4,
        "FlipbookRows": 4,
        "FlipbookFrameCount": 8,
        "FlipbookFPS": 12,
    },
    "fx_sword_slash_arc_v1": {
        "FlipbookColumns": 4,
        "FlipbookRows": 4,
        "FlipbookFrameCount": 6,
        "FlipbookFPS": 12,
    },
}


def scalar_parameters_match_policy(parameters: dict, source: dict, label: str) -> None:
    missing = sorted(REQUIRED_FLIPBOOK_SCALARS - set(parameters))
    if missing:
        fail(f"UE flipbook atlas material import scalar parameter missing: {label}:{','.join(missing)}")
    expected = {
        "FlipbookColumns": source["tile_grid"]["columns"],
        "FlipbookRows": source["tile_grid"]["rows"],
        "FlipbookFrameCount": source["planned_frame_count"],
        "FlipbookFPS": source["planned_fps"],
    }
    for name, value in expected.items():
        if parameters.get(name) != value:
            fail(f"UE flipbook atlas material import scalar parameter mismatch: {label}:{name}")


def check_ue_flipbook_atlas_material_import_report_data(report: dict) -> None:
    if report.get("mode") != "flipbook_atlas_material_import_probe":
        fail(
            "UE flipbook atlas material import mode is unexpected: "
            f"{report.get('mode')}"
        )
    if report.get("inside_unreal") is not True:
        fail("UE flipbook atlas material import should be generated inside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(
            "UE flipbook atlas material import primitive set is unexpected: "
            f"{sorted(target_ids)}"
        )

    source_report = report.get("source_reports", {}).get("s26_flipbook_atlas_source", {})
    if source_report.get("exists") is not True:
        fail("UE flipbook atlas material import missing S26 atlas source reference")
    if source_report.get("evidence_level") != "flipbook_atlas_source_png_hashes":
        fail("UE flipbook atlas material import S26 evidence level is unsupported")
    if source_report.get("atlas_count") != 2:
        fail("UE flipbook atlas material import S26 atlas count is stale")
    if source_report.get("generated_atlas_count") != 2:
        fail("UE flipbook atlas material import S26 generated atlas count is stale")
    if source_report.get("output_hash_count") != 2:
        fail("UE flipbook atlas material import S26 output hash count is stale")
    if source_report.get("ue_imported") is not False:
        fail("UE flipbook atlas material import S26 should not already claim UE import")
    if source_report.get("playback_verified") is not False:
        fail("UE flipbook atlas material import S26 should not claim playback")
    if source_report.get("baker_output") is not False:
        fail("UE flipbook atlas material import S26 should not claim Baker output")
    if source_report.get("mrq_frames_rendered") != 0:
        fail("UE flipbook atlas material import S26 should not claim MRQ frames")
    atlas_hashes = source_report.get("atlas_sha256_values", [])
    if len(atlas_hashes) != 2 or len(set(atlas_hashes)) != 2:
        fail("UE flipbook atlas material import S26 atlas hash list is stale")
    for value in atlas_hashes:
        if not isinstance(value, str) or not SHA256_PATTERN.fullmatch(value):
            fail("UE flipbook atlas material import S26 atlas hash is invalid")

    source_bindings = report.get("source_bindings", [])
    texture_imports = report.get("texture_imports", [])
    material_bindings = report.get("material_bindings", [])
    if len(source_bindings) != len(expected_ids):
        fail("UE flipbook atlas material import source bindings do not cover expected primitives")
    if len(texture_imports) != len(source_bindings):
        fail("UE flipbook atlas material import texture import count does not match sources")
    if len(material_bindings) != len(source_bindings):
        fail("UE flipbook atlas material import material binding count does not match sources")

    api = report.get("api_surface", {})
    required_classes = [
        "AssetImportTask",
        "TextureFactory",
        "MaterialFactoryNew",
        "MaterialInstanceConstantFactoryNew",
        "MaterialEditingLibrary",
    ]
    for class_name in required_classes:
        if api.get("classes", {}).get(class_name) is not True:
            fail(f"UE flipbook atlas material import missing API class: {class_name}")
    required_methods = [
        "AssetTools.import_asset_tasks",
        "MaterialEditingLibrary.set_material_instance_texture_parameter_value",
        "MaterialEditingLibrary.set_material_instance_scalar_parameter_value",
    ]
    for method_name in required_methods:
        if api.get("methods", {}).get(method_name) is not True:
            fail(f"UE flipbook atlas material import missing API method: {method_name}")

    source_by_binding: dict[str, dict] = {}
    seen_sources: set[str] = set()
    for source in source_bindings:
        binding_id = source.get("binding_id")
        if not binding_id:
            fail("UE flipbook atlas material import source binding missing binding_id")
        if binding_id in seen_sources:
            fail(f"UE flipbook atlas material import duplicate source binding: {binding_id}")
        seen_sources.add(binding_id)
        if source.get("primitive_id") not in expected_ids:
            fail(
                "UE flipbook atlas material import source primitive is unexpected: "
                f"{source.get('primitive_id')}"
            )
        if source.get("source_policy") != "project_owned_s20_source_derived":
            fail(f"UE flipbook atlas material import source_policy mismatch: {binding_id}")
        if source.get("source_sha256") not in atlas_hashes:
            fail(f"UE flipbook atlas material import atlas source hash mismatch: {binding_id}")
        metadata = source.get("source_image_metadata", {})
        if metadata.get("format") != "png" or metadata.get("non_transparent_pixels", 0) <= 0:
            fail(f"UE flipbook atlas material import source metadata is invalid: {binding_id}")
        if not str(source.get("texture_asset_path", "")).startswith("/Game/Amara/Toon/"):
            fail(f"UE flipbook atlas material import texture asset path is outside sandbox: {binding_id}")
        if not str(source.get("material_instance_path", "")).startswith("/Game/Amara/Toon/"):
            fail(f"UE flipbook atlas material import material asset path is outside sandbox: {binding_id}")
        if source.get("texture_parameter") != "FlipbookTexture":
            fail(f"UE flipbook atlas material import texture parameter mismatch: {binding_id}")
        scalar_parameters_match_policy(source.get("scalar_parameters", {}), source, binding_id)
        source_by_binding[binding_id] = source

    seen_imports: set[str] = set()
    imported_count = 0
    for item in texture_imports:
        binding_id = item.get("binding_id")
        if binding_id in seen_imports:
            fail(f"UE flipbook atlas material import duplicate texture import: {binding_id}")
        seen_imports.add(binding_id)
        source = source_by_binding.get(binding_id)
        if source is None:
            fail(f"UE flipbook atlas material import source binding missing for import: {binding_id}")
        for key in [
            "atlas_id",
            "primitive_id",
            "source_texture_id",
            "source_policy",
            "source_atlas_path",
            "source_sha256",
            "source_image_metadata",
            "texture_asset_path",
        ]:
            if item.get(key) != source.get(key):
                if key == "source_sha256":
                    fail(
                        "UE flipbook atlas material import atlas source hash "
                        f"mismatch: {binding_id}"
                    )
                fail(f"UE flipbook atlas material import texture import {key} mismatch: {binding_id}")
        if item.get("source_sha256") not in atlas_hashes:
            fail(f"UE flipbook atlas material import atlas source hash mismatch: {binding_id}")
        if item.get("imported_to_ue") is True or item.get("import_status") == "imported_or_loaded":
            if item.get("texture_asset_exists") is not True:
                fail("UE flipbook atlas material import texture import overclaims asset")
            if item.get("asset_class") not in {"Texture2D", "Texture"}:
                fail(f"UE flipbook atlas material import asset_class mismatch: {binding_id}")
            imported_count += 1

    seen_materials: set[str] = set()
    bound_count = 0
    atlas_parameter_count = 0
    for item in material_bindings:
        binding_id = item.get("binding_id")
        if binding_id in seen_materials:
            fail(f"UE flipbook atlas material import duplicate material binding: {binding_id}")
        seen_materials.add(binding_id)
        source = source_by_binding.get(binding_id)
        if source is None:
            fail(f"UE flipbook atlas material import source binding missing for material: {binding_id}")
        for key in [
            "atlas_id",
            "primitive_id",
            "source_texture_id",
            "source_policy",
            "texture_asset_path",
            "material_instance_path",
            "texture_parameter",
        ]:
            if item.get(key) != source.get(key):
                fail(f"UE flipbook atlas material import material {key} mismatch: {binding_id}")
        scalar_parameters_match_policy(item.get("scalar_parameters", {}), source, binding_id)
        if item.get("playback_verified") is not False:
            fail(f"UE flipbook atlas material import overclaims playback: {binding_id}")
        if item.get("mrq_output") is not False:
            fail(f"UE flipbook atlas material import overclaims MRQ output: {binding_id}")
        if item.get("texture_parameter_bound") is True:
            if item.get("texture_asset_exists") is not True:
                fail("UE flipbook atlas material import texture binding overclaims texture asset")
            atlas_parameter_count += 1
        if item.get("scalar_parameters_bound") is True:
            atlas_parameter_count += 1
        if item.get("material_bound_in_ue") is True or item.get("binding_status") == "atlas_parameters_bound":
            if item.get("parent_material_exists") is not True:
                fail("UE flipbook atlas material import binding overclaims parent material")
            if item.get("material_instance_exists") is not True:
                fail("UE flipbook atlas material import binding overclaims material instance")
            bound_count += 1

    summary = report.get("summary", {})
    if summary.get("highest_evidence_level") != "ue_flipbook_atlas_texture_material_binding_assets":
        fail("UE flipbook atlas material import evidence level is unsupported")
    if summary.get("source_policy") != "project_owned_s20_source_derived":
        fail("UE flipbook atlas material import source_policy mismatch")
    if summary.get("atlas_texture_import_count") != len(texture_imports):
        fail("UE flipbook atlas material import atlas_texture_import_count mismatch")
    if summary.get("material_binding_count") != len(material_bindings):
        fail("UE flipbook atlas material import material_binding_count mismatch")
    if summary.get("texture_imports_created") != imported_count:
        fail("UE flipbook atlas material import texture import count overclaims")
    if summary.get("materials_bound_in_ue") != bound_count:
        fail("UE flipbook atlas material import material binding count overclaims")
    if summary.get("atlas_parameter_binding_count") != len(material_bindings):
        fail("UE flipbook atlas material import atlas parameter binding count mismatch")
    if summary.get("playback_verified") is not False:
        fail("UE flipbook atlas material import summary overclaims playback")
    if summary.get("frames_rendered") != 0:
        fail("UE flipbook atlas material import should not claim rendered frames")
    if summary.get("mrq_frames_rendered") != 0:
        fail("UE flipbook atlas material import should not claim MRQ rendered frames")
    boundary = summary.get("boundary", "")
    for term in ["does not prove", "flipbook playback", "MRQ output", "final toon quality"]:
        if term not in boundary:
            fail(f"UE flipbook atlas material import summary boundary missing {term}")

    remaining_gates = " ".join(report.get("remaining_gates", []))
    for required_gate in ["preview cards", "playback", "MRQ"]:
        if required_gate not in remaining_gates:
            fail(f"UE flipbook atlas material import remaining gate missing: {required_gate}")


def check_ue_flipbook_atlas_material_import_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    s26_report = load_json("ue_flipbook_atlas_source.latest.json")
    report = load_json("ue_flipbook_atlas_material_import.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE flipbook atlas material import plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE flipbook atlas material import styleboard_id does not match operation plan styleboard_id")
    if report.get("inside_unreal") is not True:
        fail("UE flipbook atlas material import should be generated inside Unreal")

    linked_s26 = report["source_reports"]["s26_flipbook_atlas_source"]
    s26_summary = s26_report["summary"]
    if linked_s26["evidence_level"] != s26_summary["highest_evidence_level"]:
        fail("UE flipbook atlas material import S26 evidence level is stale")
    for key in [
        "atlas_count",
        "generated_atlas_count",
        "output_hash_count",
        "ue_imported",
        "playback_verified",
        "baker_output",
        "mrq_frames_rendered",
    ]:
        if linked_s26[key] != s26_summary[key]:
            fail(f"UE flipbook atlas material import S26 {key} is stale")
    atlas_hashes = [atlas["output_file"]["sha256"] for atlas in s26_report["atlases"]]
    if linked_s26["atlas_sha256_values"] != atlas_hashes:
        fail("UE flipbook atlas material import S26 atlas hash list is stale")

    by_atlas = {atlas["atlas_id"]: atlas for atlas in s26_report["atlases"]}
    for source in report["source_bindings"]:
        atlas = by_atlas.get(source["atlas_id"])
        if atlas is None:
            fail("UE flipbook atlas material import source atlas missing from S26 report")
        if source["primitive_id"] != atlas["primitive_id"]:
            fail("UE flipbook atlas material import primitive_id does not match S26 atlas")
        if source["source_texture_id"] != atlas["source_texture_id"]:
            fail("UE flipbook atlas material import source texture does not match S26 atlas")
        if source["source_atlas_path"] != atlas["output_file"]["path"]:
            fail("UE flipbook atlas material import atlas source path is stale")
        if source["source_sha256"] != atlas["output_file"]["sha256"]:
            fail("UE flipbook atlas material import atlas source hash mismatch")
        if source["source_image_metadata"] != atlas["output_file"]["image_metadata"]:
            fail("UE flipbook atlas material import atlas image metadata is stale")
        if source["tile_grid"] != atlas["tile_grid"]:
            fail("UE flipbook atlas material import tile grid is stale")
        if source["tile_size"] != atlas["tile_size"]:
            fail("UE flipbook atlas material import tile size is stale")
        if source["planned_frame_count"] != atlas["planned_frame_count"]:
            fail("UE flipbook atlas material import planned frame count is stale")
        if source["planned_fps"] != atlas["planned_fps"]:
            fail("UE flipbook atlas material import planned fps is stale")

    check_ue_flipbook_atlas_material_import_report_data(report)
    summary = report["summary"]
    print(
        "UE FLIPBOOK ATLAS MATERIAL IMPORT PROBE "
        f"evidence={summary['highest_evidence_level']} "
        f"textures={summary['texture_imports_created']} "
        f"materials={summary['materials_bound_in_ue']} "
        f"playback={summary['playback_verified']}"
    )


def check_ue_flipbook_atlas_card_mrq_report_data(report: dict) -> None:
    if report.get("mode") != "flipbook_atlas_card_mrq_probe":
        fail(
            "UE flipbook atlas card MRQ mode is unexpected: "
            f"{report.get('mode')}"
        )
    if report.get("inside_unreal") is not True:
        fail("UE flipbook atlas card MRQ should be generated inside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(
            "UE flipbook atlas card MRQ primitive set is unexpected: "
            f"{sorted(target_ids)}"
        )

    source_report = report.get("source_reports", {}).get("s27_flipbook_atlas_material_import", {})
    if source_report.get("exists") is not True:
        fail("UE flipbook atlas card MRQ missing S27 atlas material import reference")
    if source_report.get("evidence_level") != "ue_flipbook_atlas_texture_material_binding_assets":
        fail("UE flipbook atlas card MRQ S27 evidence level is unsupported")
    if source_report.get("texture_imports_created") != 2:
        fail("UE flipbook atlas card MRQ S27 texture import count is stale")
    if source_report.get("materials_bound_in_ue") != 2:
        fail("UE flipbook atlas card MRQ S27 material binding count is stale")
    if source_report.get("atlas_parameter_binding_count") != 2:
        fail("UE flipbook atlas card MRQ S27 parameter binding count is stale")
    if source_report.get("playback_verified") is not False:
        fail("UE flipbook atlas card MRQ S27 should not claim playback")
    if source_report.get("frames_rendered") != 0:
        fail("UE flipbook atlas card MRQ S27 should not claim rendered frames")
    if source_report.get("mrq_frames_rendered") != 0:
        fail("UE flipbook atlas card MRQ S27 should not claim MRQ frames")
    atlas_hashes = source_report.get("atlas_sha256_values", [])
    if len(atlas_hashes) != 2 or len(set(atlas_hashes)) != 2:
        fail("UE flipbook atlas card MRQ S27 atlas hash list is stale")
    for value in atlas_hashes:
        if not isinstance(value, str) or not SHA256_PATTERN.fullmatch(value):
            fail("UE flipbook atlas card MRQ S27 atlas hash is invalid")

    render_level = report.get("render_level", {})
    if render_level.get("exists") is not True:
        fail("UE flipbook atlas card MRQ render level is missing")
    render_sequence = report.get("render_sequence", {})
    if render_sequence.get("exists") is not True:
        fail("UE flipbook atlas card MRQ render sequence is missing")
    if render_sequence.get("camera_cut_created") is not True:
        fail("UE flipbook atlas card MRQ camera cut is missing")

    cards = report.get("cards", [])
    if len(cards) != len(expected_ids):
        fail("UE flipbook atlas card MRQ card list does not cover expected primitives")
    expected_regions = {
        "fx_manga_focus_burst_v1": "cyan_focus",
        "fx_sword_slash_arc_v1": "magenta_slash",
    }
    seen_cards: set[str] = set()
    seen_primitives: set[str] = set()
    card_hashes: list[str] = []
    applied_count = 0
    for card in cards:
        card_id = card.get("card_id")
        if not card_id:
            fail("UE flipbook atlas card MRQ card missing card_id")
        if card_id in seen_cards:
            fail(f"UE flipbook atlas card MRQ duplicate card_id: {card_id}")
        seen_cards.add(card_id)
        primitive_id = card.get("primitive_id")
        if primitive_id not in expected_ids:
            fail(f"UE flipbook atlas card MRQ card primitive is unexpected: {primitive_id}")
        if primitive_id in seen_primitives:
            fail(f"UE flipbook atlas card MRQ duplicate primitive: {primitive_id}")
        seen_primitives.add(primitive_id)
        if card.get("color_region") != expected_regions[primitive_id]:
            fail(f"UE flipbook atlas card MRQ card color region is unexpected: {card.get('color_region')}")
        source_sha256 = card.get("source_sha256")
        if not isinstance(source_sha256, str) or not SHA256_PATTERN.fullmatch(source_sha256):
            fail("UE flipbook atlas card MRQ card source hash is invalid")
        if source_sha256 not in atlas_hashes:
            fail("UE flipbook atlas card MRQ S27 atlas hash mismatch")
        card_hashes.append(source_sha256)
        if not str(card.get("texture_asset_path", "")).startswith("/Game/Amara/Toon/"):
            fail("UE flipbook atlas card MRQ texture asset path is outside sandbox")
        if not str(card.get("material_instance_path", "")).startswith("/Game/Amara/Toon/"):
            fail("UE flipbook atlas card MRQ material asset path is outside sandbox")
        scalar_params = card.get("scalar_parameters", {})
        missing = sorted(REQUIRED_FLIPBOOK_SCALARS - set(scalar_params))
        if missing:
            fail(f"UE flipbook atlas card MRQ scalar parameter missing: {card_id}:{','.join(missing)}")
        expected_scalars = EXPECTED_FLIPBOOK_SCALARS_BY_PRIMITIVE[primitive_id]
        for name, value in expected_scalars.items():
            if scalar_params.get(name) != value:
                fail(f"UE flipbook atlas card MRQ scalar parameter mismatch: {card_id}:{name}")
        if card.get("playback_verified") is not False:
            fail(f"UE flipbook atlas card MRQ overclaims playback: {card_id}")
        if card.get("frame_index_driven") is not False:
            fail(f"UE flipbook atlas card MRQ overclaims frame-index animation: {card_id}")
        if card.get("material_applied_to_card") is True:
            if card.get("texture_asset_exists") is not True:
                fail("UE flipbook atlas card MRQ material application overclaims texture asset")
            if card.get("material_instance_exists") is not True:
                fail("UE flipbook atlas card MRQ material application overclaims material instance")
            if card.get("sequence_binding_created") is not True:
                fail("UE flipbook atlas card MRQ material application overclaims sequence binding")
            applied_count += 1

    if sorted(card_hashes) != sorted(atlas_hashes):
        fail("UE flipbook atlas card MRQ S27 atlas hash list is stale")

    commandline_job = report.get("commandline_job", {})
    if commandline_job.get("executor_class") != "AmaraToonS28FlipbookAtlasCardMRQExecutor":
        fail("UE flipbook atlas card MRQ executor_class is unexpected")

    outputs = report.get("outputs", {}).get("files", [])
    summary = report.get("summary", {})
    evidence = summary.get("highest_evidence_level")
    supported_evidence = {
        "flipbook_atlas_card_nonblack_render_frame",
        "flipbook_atlas_card_render_hashes",
        "flipbook_atlas_card_render_requested",
        "flipbook_atlas_card_setup_bound",
        "flipbook_atlas_card_render_setup_failed",
    }
    if evidence not in supported_evidence:
        fail("UE flipbook atlas card MRQ evidence level is unsupported")
    if summary.get("card_count") != len(cards):
        fail("UE flipbook atlas card MRQ card_count mismatch")
    if summary.get("materials_applied_to_cards") != applied_count:
        fail("UE flipbook atlas card MRQ material application count overclaims")
    if summary.get("atlas_backed_card_count") != applied_count:
        fail("UE flipbook atlas card MRQ atlas-backed card count overclaims")
    if summary.get("frames_rendered") != len(outputs):
        fail("UE flipbook atlas card MRQ render count overclaims")
    if summary.get("mrq_frames_rendered") != len(outputs):
        fail("UE flipbook atlas card MRQ render count overclaims")
    if summary.get("output_hash_count") != len(outputs):
        fail("UE flipbook atlas card MRQ output hash count mismatch")
    if summary.get("playback_verified") is not False:
        fail("UE flipbook atlas card MRQ summary overclaims playback")
    if summary.get("frame_index_driven") is not False:
        fail("UE flipbook atlas card MRQ summary overclaims frame-index animation")
    boundary = summary.get("boundary", "")
    for term in ["does not prove", "flipbook playback", "frame-index", "final toon quality"]:
        if term not in boundary:
            fail(f"UE flipbook atlas card MRQ boundary missing {term}")

    render_budget = report.get("render_budget", {})
    if render_budget.get("gate_id") != "S28_flipbook_atlas_card_render_budget_manifest":
        fail("UE flipbook atlas card MRQ render budget gate_id mismatch")
    if render_budget.get("frame_count") != len(outputs):
        fail("UE flipbook atlas card MRQ render budget frame_count mismatch")
    if render_budget.get("output_file_count") != len(outputs):
        fail("UE flipbook atlas card MRQ render budget output_file_count mismatch")

    visible_regions: set[str] = set()
    for output in outputs:
        output_hash = output.get("sha256")
        if not isinstance(output_hash, str) or not SHA256_PATTERN.fullmatch(output_hash):
            fail("UE flipbook atlas card MRQ output hash is invalid")
        analysis = output.get("pixel_analysis", {})
        if analysis.get("visual_evidence_level") == "nonblack_render_frame":
            visible_regions.update(analysis.get("visible_color_regions", []))

    expected_region_set = set(expected_regions.values())
    visible_card_count = len(visible_regions & expected_region_set)
    if summary.get("visible_card_count") != visible_card_count:
        fail("UE flipbook atlas card MRQ visible_card_count mismatch")
    if evidence == "flipbook_atlas_card_nonblack_render_frame":
        if len(outputs) <= 0:
            fail("UE flipbook atlas card MRQ render count overclaims")
        if visible_card_count < 2:
            fail("UE flipbook atlas card MRQ did not verify both visible atlas cards")
        if applied_count < 2:
            fail("UE flipbook atlas card MRQ material application count overclaims")
    elif evidence in {
        "flipbook_atlas_card_render_requested",
        "flipbook_atlas_card_setup_bound",
        "flipbook_atlas_card_render_setup_failed",
    }:
        if not summary.get("primary_blocker"):
            fail("UE flipbook atlas card MRQ blocked/setup report lacks primary_blocker")


def check_ue_flipbook_atlas_card_mrq_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    s27_report = load_json("ue_flipbook_atlas_material_import.latest.json")
    report = load_json("ue_flipbook_atlas_card_mrq.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE flipbook atlas card MRQ plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE flipbook atlas card MRQ styleboard_id does not match operation plan styleboard_id")
    if report.get("inside_unreal") is not True:
        fail("UE flipbook atlas card MRQ should be generated inside Unreal")

    linked_s27 = report["source_reports"]["s27_flipbook_atlas_material_import"]
    s27_summary = s27_report["summary"]
    if linked_s27["evidence_level"] != s27_summary["highest_evidence_level"]:
        fail("UE flipbook atlas card MRQ S27 evidence level is stale")
    for key in [
        "texture_imports_created",
        "materials_bound_in_ue",
        "atlas_parameter_binding_count",
        "playback_verified",
        "frames_rendered",
        "mrq_frames_rendered",
    ]:
        if linked_s27[key] != s27_summary[key]:
            fail(f"UE flipbook atlas card MRQ S27 {key} is stale")
    atlas_hashes = [item["source_sha256"] for item in s27_report["texture_imports"]]
    if linked_s27["atlas_sha256_values"] != atlas_hashes:
        fail("UE flipbook atlas card MRQ S27 atlas hash list is stale")

    s27_by_primitive = {
        item["primitive_id"]: item
        for item in s27_report["material_bindings"]
    }
    s27_import_by_primitive = {
        item["primitive_id"]: item
        for item in s27_report["texture_imports"]
    }
    for card in report["cards"]:
        primitive_id = card["primitive_id"]
        material = s27_by_primitive.get(primitive_id)
        texture = s27_import_by_primitive.get(primitive_id)
        if material is None or texture is None:
            fail("UE flipbook atlas card MRQ S27 primitive binding is missing")
        if card["texture_asset_path"] != material["texture_asset_path"]:
            fail("UE flipbook atlas card MRQ texture asset path is stale")
        if card["material_instance_path"] != material["material_instance_path"]:
            fail("UE flipbook atlas card MRQ material instance path is stale")
        if card["scalar_parameters"] != material["scalar_parameters"]:
            fail("UE flipbook atlas card MRQ scalar parameters are stale")
        if card["source_sha256"] != texture["source_sha256"]:
            fail("UE flipbook atlas card MRQ S27 atlas hash mismatch")
        if card["source_image_metadata"] != texture["source_image_metadata"]:
            fail("UE flipbook atlas card MRQ atlas image metadata is stale")

    check_ue_flipbook_atlas_card_mrq_report_data(report)
    summary = report["summary"]
    print(
        "UE FLIPBOOK ATLAS CARD MRQ PROBE "
        f"evidence={summary['highest_evidence_level']} "
        f"frames={summary['frames_rendered']} "
        f"visible_cards={summary['visible_card_count']} "
        f"playback={summary['playback_verified']}"
    )


REQUIRED_FRAME_INDEX_MATERIAL_SCALARS = REQUIRED_FLIPBOOK_SCALARS | {"FrameIndex"}
SUPPORTED_FRAME_INDEX_EVIDENCE = {
    "ue_flipbook_atlas_frame_index_material_graph_bound",
    "ue_flipbook_atlas_frame_index_material_graph_blocked",
}


def check_ue_flipbook_atlas_frame_index_material_report_data(report: dict) -> None:
    if report.get("mode") != "flipbook_atlas_frame_index_material_probe":
        fail(
            "UE flipbook atlas frame-index material mode is unexpected: "
            f"{report.get('mode')}"
        )
    if report.get("inside_unreal") is not True:
        fail("UE flipbook atlas frame-index material should be generated inside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(
            "UE flipbook atlas frame-index material primitive set is unexpected: "
            f"{sorted(target_ids)}"
        )

    sources = report.get("source_reports", {})
    s27 = sources.get("s27_flipbook_atlas_material_import", {})
    if s27.get("exists") is not True:
        fail("UE flipbook atlas frame-index material missing S27 atlas material import reference")
    if s27.get("evidence_level") != "ue_flipbook_atlas_texture_material_binding_assets":
        fail("UE flipbook atlas frame-index material S27 evidence level is unsupported")
    for key, expected in [
        ("texture_imports_created", 2),
        ("materials_bound_in_ue", 2),
        ("atlas_parameter_binding_count", 2),
        ("frames_rendered", 0),
        ("mrq_frames_rendered", 0),
    ]:
        if s27.get(key) != expected:
            fail(f"UE flipbook atlas frame-index material S27 {key} is stale")
    if s27.get("playback_verified") is not False:
        fail("UE flipbook atlas frame-index material S27 should not claim playback")
    atlas_hashes = s27.get("atlas_sha256_values", [])
    if len(atlas_hashes) != 2 or len(set(atlas_hashes)) != 2:
        fail("UE flipbook atlas frame-index material S27 atlas hash list is stale")
    for value in atlas_hashes:
        if not isinstance(value, str) or not SHA256_PATTERN.fullmatch(value):
            fail("UE flipbook atlas frame-index material S27 atlas hash is invalid")

    s28 = sources.get("s28_flipbook_atlas_card_mrq", {})
    if s28.get("exists") is not True:
        fail("UE flipbook atlas frame-index material missing S28 atlas card MRQ reference")
    if s28.get("evidence_level") != "flipbook_atlas_card_nonblack_render_frame":
        fail("UE flipbook atlas frame-index material S28 evidence level is unsupported")
    if s28.get("frames_rendered") != 1 or s28.get("mrq_frames_rendered") != 1:
        fail("UE flipbook atlas frame-index material S28 render count is stale")
    if s28.get("visible_card_count") != 2:
        fail("UE flipbook atlas frame-index material S28 visible card count is stale")
    if s28.get("playback_verified") is not False:
        fail("UE flipbook atlas frame-index material S28 should not claim playback")
    if s28.get("frame_index_driven") is not False:
        fail("UE flipbook atlas frame-index material S28 should not claim frame-index animation")
    output_hashes = s28.get("output_hash_values", [])
    if len(output_hashes) != 1:
        fail("UE flipbook atlas frame-index material S28 output hash list is stale")
    for value in output_hashes:
        if not isinstance(value, str) or not SHA256_PATTERN.fullmatch(value):
            fail("UE flipbook atlas frame-index material S28 output hash is invalid")

    api = report.get("api_surface", {})
    for class_name in [
        "MaterialEditingLibrary",
        "MaterialExpressionScalarParameter",
        "MaterialExpressionTextureSampleParameter2D",
    ]:
        if api.get("classes", {}).get(class_name) is not True:
            fail(f"UE flipbook atlas frame-index material missing API class: {class_name}")
    for method_name in [
        "MaterialEditingLibrary.create_material_expression",
        "MaterialEditingLibrary.connect_material_property",
        "MaterialEditingLibrary.set_material_instance_scalar_parameter_value",
    ]:
        if api.get("methods", {}).get(method_name) is not True:
            fail(f"UE flipbook atlas frame-index material missing API method: {method_name}")

    materials = report.get("frame_index_materials", [])
    if len(materials) != len(expected_ids):
        fail("UE flipbook atlas frame-index material list does not cover expected primitives")
    seen_bindings: set[str] = set()
    seen_primitives: set[str] = set()
    graph_bound_count = 0
    parameter_count = 0
    for item in materials:
        binding_id = item.get("binding_id")
        if not binding_id:
            fail("UE flipbook atlas frame-index material missing binding_id")
        if binding_id in seen_bindings:
            fail(f"UE flipbook atlas frame-index material duplicate binding: {binding_id}")
        seen_bindings.add(binding_id)
        primitive_id = item.get("primitive_id")
        if primitive_id not in expected_ids:
            fail(f"UE flipbook atlas frame-index material primitive is unexpected: {primitive_id}")
        if primitive_id in seen_primitives:
            fail(f"UE flipbook atlas frame-index material duplicate primitive: {primitive_id}")
        seen_primitives.add(primitive_id)
        if item.get("source_sha256") not in atlas_hashes:
            fail("UE flipbook atlas frame-index material S27 atlas hash mismatch")
        for key in [
            "texture_asset_path",
            "source_material_instance_path",
            "frame_index_parent_material_path",
            "frame_index_material_instance_path",
        ]:
            if not str(item.get(key, "")).startswith("/Game/Amara/Toon/"):
                fail(f"UE flipbook atlas frame-index material path is outside sandbox: {key}")
        if item.get("texture_parameter") != "FlipbookTexture":
            fail(f"UE flipbook atlas frame-index material texture parameter mismatch: {binding_id}")
        if item.get("frame_index_parameter") != "FrameIndex":
            fail(f"UE flipbook atlas frame-index material frame index parameter mismatch: {binding_id}")
        scalar_params = item.get("scalar_parameters", {})
        missing = sorted(REQUIRED_FRAME_INDEX_MATERIAL_SCALARS - set(scalar_params))
        if missing:
            fail(
                "UE flipbook atlas frame-index material scalar parameter missing: "
                f"{binding_id}:{','.join(missing)}"
            )
        expected_scalars = EXPECTED_FLIPBOOK_SCALARS_BY_PRIMITIVE[primitive_id]
        for name, value in expected_scalars.items():
            if scalar_params.get(name) != value:
                fail(
                    "UE flipbook atlas frame-index material scalar parameter mismatch: "
                    f"{binding_id}:{name}"
                )
        if not isinstance(scalar_params.get("FrameIndex"), (int, float)):
            fail(f"UE flipbook atlas frame-index material FrameIndex is invalid: {binding_id}")
        planned_indices = item.get("frame_indices_planned", [])
        if not isinstance(planned_indices, list) or len(planned_indices) < 2:
            fail(f"UE flipbook atlas frame-index material lacks planned frame-index samples: {binding_id}")
        for index in planned_indices:
            if not isinstance(index, int) or index < 0 or index >= expected_scalars["FlipbookFrameCount"]:
                fail(f"UE flipbook atlas frame-index material planned frame index is invalid: {binding_id}")
        if item.get("playback_verified") is not False:
            fail(f"UE flipbook atlas frame-index material overclaims playback: {binding_id}")
        if item.get("frames_rendered") != 0:
            fail(f"UE flipbook atlas frame-index material render overclaim: {binding_id}")
        if item.get("mrq_output") is not False:
            fail(f"UE flipbook atlas frame-index material MRQ overclaim: {binding_id}")
        if item.get("frame_index_parameter_bound") is True:
            if item.get("frame_index_material_instance_exists") is not True:
                fail("UE flipbook atlas frame-index material parameter binding overclaims material instance")
            parameter_count += 1
        if item.get("uv_graph_created") is True or item.get("graph_status") == "frame_index_uv_graph_bound":
            if item.get("frame_index_parent_material_exists") is not True:
                fail("UE flipbook atlas frame-index material graph overclaims parent material")
            if item.get("texture_asset_exists") is not True:
                fail("UE flipbook atlas frame-index material graph overclaims texture asset")
            if item.get("source_material_instance_exists") is not True:
                fail("UE flipbook atlas frame-index material graph overclaims source material")
            graph_bound_count += 1

    summary = report.get("summary", {})
    evidence = summary.get("highest_evidence_level")
    if evidence not in SUPPORTED_FRAME_INDEX_EVIDENCE:
        fail("UE flipbook atlas frame-index material evidence level is unsupported")
    if summary.get("frame_index_material_count") != len(materials):
        fail("UE flipbook atlas frame-index material count mismatch")
    if summary.get("frame_index_graph_bound_count") != graph_bound_count:
        fail("UE flipbook atlas frame-index material graph count overclaims")
    if summary.get("frame_index_parameter_binding_count") != parameter_count:
        fail("UE flipbook atlas frame-index material parameter count overclaims")
    if summary.get("playback_verified") is not False:
        fail("UE flipbook atlas frame-index material summary overclaims playback")
    if summary.get("frames_rendered") != 0:
        fail("UE flipbook atlas frame-index material render overclaim")
    if summary.get("mrq_frames_rendered") != 0:
        fail("UE flipbook atlas frame-index material MRQ render overclaim")
    boundary = summary.get("boundary", "")
    for term in ["does not prove", "flipbook playback", "rendered frame-index", "final toon quality"]:
        if term not in boundary:
            fail(f"UE flipbook atlas frame-index material boundary missing {term}")
    if evidence == "ue_flipbook_atlas_frame_index_material_graph_bound":
        if graph_bound_count < 2 or parameter_count < 2:
            fail("UE flipbook atlas frame-index material graph evidence is incomplete")
        if summary.get("primary_blocker") is not None:
            fail("UE flipbook atlas frame-index material graph-bound report should not have blocker")
    elif evidence == "ue_flipbook_atlas_frame_index_material_graph_blocked":
        if not summary.get("primary_blocker"):
            fail("UE flipbook atlas frame-index material blocked report lacks primary_blocker")


def check_ue_flipbook_atlas_frame_index_material_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    s27_report = load_json("ue_flipbook_atlas_material_import.latest.json")
    s28_report = load_json("ue_flipbook_atlas_card_mrq.latest.json")
    report = load_json("ue_flipbook_atlas_frame_index_material.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE flipbook atlas frame-index material plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE flipbook atlas frame-index material styleboard_id does not match operation plan styleboard_id")

    linked_s27 = report["source_reports"]["s27_flipbook_atlas_material_import"]
    s27_summary = s27_report["summary"]
    if linked_s27["evidence_level"] != s27_summary["highest_evidence_level"]:
        fail("UE flipbook atlas frame-index material S27 evidence level is stale")
    for key in [
        "texture_imports_created",
        "materials_bound_in_ue",
        "atlas_parameter_binding_count",
        "playback_verified",
        "frames_rendered",
        "mrq_frames_rendered",
    ]:
        if linked_s27[key] != s27_summary[key]:
            fail(f"UE flipbook atlas frame-index material S27 {key} is stale")
    expected_atlas_hashes = [item["source_sha256"] for item in s27_report["texture_imports"]]
    if linked_s27["atlas_sha256_values"] != expected_atlas_hashes:
        fail("UE flipbook atlas frame-index material S27 atlas hash list is stale")

    linked_s28 = report["source_reports"]["s28_flipbook_atlas_card_mrq"]
    s28_summary = s28_report["summary"]
    if linked_s28["evidence_level"] != s28_summary["highest_evidence_level"]:
        fail("UE flipbook atlas frame-index material S28 evidence level is stale")
    for key in [
        "frames_rendered",
        "mrq_frames_rendered",
        "visible_card_count",
        "playback_verified",
        "frame_index_driven",
    ]:
        if linked_s28[key] != s28_summary[key]:
            fail(f"UE flipbook atlas frame-index material S28 {key} is stale")
    expected_output_hashes = [item["sha256"] for item in s28_report["outputs"]["files"]]
    if linked_s28["output_hash_values"] != expected_output_hashes:
        fail("UE flipbook atlas frame-index material S28 output hash list is stale")

    by_material = {item["primitive_id"]: item for item in s27_report["material_bindings"]}
    by_texture = {item["primitive_id"]: item for item in s27_report["texture_imports"]}
    for item in report["frame_index_materials"]:
        primitive_id = item["primitive_id"]
        material = by_material.get(primitive_id)
        texture = by_texture.get(primitive_id)
        if material is None or texture is None:
            fail("UE flipbook atlas frame-index material S27 primitive binding is missing")
        if item["atlas_id"] != material["atlas_id"]:
            fail("UE flipbook atlas frame-index material atlas_id is stale")
        if item["source_texture_id"] != material["source_texture_id"]:
            fail("UE flipbook atlas frame-index material source_texture_id is stale")
        if item["texture_asset_path"] != material["texture_asset_path"]:
            fail("UE flipbook atlas frame-index material texture asset is stale")
        if item["source_material_instance_path"] != material["material_instance_path"]:
            fail("UE flipbook atlas frame-index material source material instance is stale")
        for name, value in material["scalar_parameters"].items():
            if item["scalar_parameters"].get(name) != value:
                fail("UE flipbook atlas frame-index material scalar parameters are stale")
        if item["source_sha256"] != texture["source_sha256"]:
            fail("UE flipbook atlas frame-index material S27 atlas hash mismatch")
        if item["source_atlas_path"] != texture["source_atlas_path"]:
            fail("UE flipbook atlas frame-index material source atlas path is stale")
        if item["source_image_metadata"] != texture["source_image_metadata"]:
            fail("UE flipbook atlas frame-index material source image metadata is stale")

    check_ue_flipbook_atlas_frame_index_material_report_data(report)
    summary = report["summary"]
    print(
        "UE FLIPBOOK ATLAS FRAME-INDEX MATERIAL PROBE "
        f"evidence={summary['highest_evidence_level']} "
        f"materials={summary['frame_index_material_count']} "
        f"graphs={summary['frame_index_graph_bound_count']} "
        f"playback={summary['playback_verified']}"
    )


SUPPORTED_FRAME_INDEX_STATE_MRQ_EVIDENCE = {
    "flipbook_atlas_frame_index_state_delta_mrq_frames",
    "flipbook_atlas_frame_index_state_mrq_render_blocked",
}


def _valid_frame_index_values(values: list, expected_ids: set[str]) -> bool:
    if not isinstance(values, list) or len(values) < 2:
        return False
    for value in values:
        if not isinstance(value, int) or value < 0:
            return False
        for primitive_id in expected_ids:
            if value >= EXPECTED_FLIPBOOK_SCALARS_BY_PRIMITIVE[primitive_id]["FlipbookFrameCount"]:
                return False
    return True


def check_ue_flipbook_atlas_frame_index_state_mrq_report_data(report: dict) -> None:
    if report.get("mode") != "flipbook_atlas_frame_index_state_mrq_probe":
        fail(
            "UE flipbook atlas frame-index state MRQ mode is unexpected: "
            f"{report.get('mode')}"
        )
    if report.get("inside_unreal") is not True:
        fail("UE flipbook atlas frame-index state MRQ should be generated inside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(
            "UE flipbook atlas frame-index state MRQ primitive set is unexpected: "
            f"{sorted(target_ids)}"
        )

    sources = report.get("source_reports", {})
    s29 = sources.get("s29_flipbook_atlas_frame_index_material", {})
    if s29.get("exists") is not True:
        fail("UE flipbook atlas frame-index state MRQ missing S29 material reference")
    if s29.get("evidence_level") != "ue_flipbook_atlas_frame_index_material_graph_bound":
        fail("UE flipbook atlas frame-index state MRQ S29 evidence level is unsupported")
    for key, expected in [
        ("frame_index_material_count", 2),
        ("frame_index_graph_bound_count", 2),
        ("frame_index_parameter_binding_count", 2),
        ("frames_rendered", 0),
        ("mrq_frames_rendered", 0),
    ]:
        if s29.get(key) != expected:
            fail(f"UE flipbook atlas frame-index state MRQ S29 graph evidence is stale: {key}")
    if s29.get("playback_verified") is not False:
        fail("UE flipbook atlas frame-index state MRQ S29 should not claim playback")

    sequence = report.get("render_sequence", {})
    if sequence.get("exists") is not True:
        fail("UE flipbook atlas frame-index state MRQ render sequence is missing")
    if sequence.get("camera_cut_created") is not True:
        fail("UE flipbook atlas frame-index state MRQ camera cut is missing")
    if sequence.get("card_binding_count") != 2:
        fail("UE flipbook atlas frame-index state MRQ card binding count is unexpected")

    states = report.get("frame_index_states", [])
    if not isinstance(states, list) or len(states) < 2:
        fail("UE flipbook atlas frame-index state MRQ needs at least two frame-index states")
    seen_state_ids: set[str] = set()
    state_hashes: list[str] = []
    state_values: list[int] = []
    rendered_state_count = 0
    for state in states:
        state_id = state.get("state_id")
        if not state_id:
            fail("UE flipbook atlas frame-index state MRQ missing state_id")
        if state_id in seen_state_ids:
            fail(f"UE flipbook atlas frame-index state MRQ duplicate state: {state_id}")
        seen_state_ids.add(state_id)
        frame_index = state.get("frame_index")
        if not isinstance(frame_index, int) or frame_index < 0:
            fail(f"UE flipbook atlas frame-index state MRQ invalid frame index: {state_id}")
        for primitive_id in expected_ids:
            if frame_index >= EXPECTED_FLIPBOOK_SCALARS_BY_PRIMITIVE[primitive_id]["FlipbookFrameCount"]:
                fail(f"UE flipbook atlas frame-index state MRQ frame index exceeds frame count: {state_id}")
        state_values.append(frame_index)
        material_values = state.get("material_parameter_values", {})
        if set(material_values) != expected_ids:
            fail(f"UE flipbook atlas frame-index state MRQ material values miss primitive: {state_id}")
        for primitive_id, value in material_values.items():
            if value != frame_index:
                fail(f"UE flipbook atlas frame-index state MRQ material value mismatch: {state_id}:{primitive_id}")
        if state.get("rendered") is True:
            rendered_state_count += 1
        output_hash = state.get("output_sha256")
        if output_hash is not None:
            if not isinstance(output_hash, str) or not SHA256_PATTERN.fullmatch(output_hash):
                fail(f"UE flipbook atlas frame-index state MRQ state hash is invalid: {state_id}")
            state_hashes.append(output_hash)

    files = report.get("outputs", {}).get("files", [])
    file_hashes: list[str] = []
    file_values: list[int] = []
    for output in files:
        output_hash = output.get("sha256")
        if not isinstance(output_hash, str) or not SHA256_PATTERN.fullmatch(output_hash):
            fail("UE flipbook atlas frame-index state MRQ output hash is invalid")
        frame_index = output.get("frame_index")
        if not isinstance(frame_index, int):
            fail("UE flipbook atlas frame-index state MRQ output lacks frame_index")
        file_values.append(frame_index)
        file_hashes.append(output_hash)
        if output.get("frame_index_state_id") not in seen_state_ids:
            fail("UE flipbook atlas frame-index state MRQ output references unknown state")
        analysis = output.get("pixel_analysis", {})
        if analysis.get("decode_status") != "decoded":
            fail("UE flipbook atlas frame-index state MRQ output pixel analysis is unavailable")
        if analysis.get("visual_evidence_level") != "nonblack_render_frame":
            fail("UE flipbook atlas frame-index state MRQ output is not nonblack")
        if int(analysis.get("non_black_pixels", 0)) <= 0:
            fail("UE flipbook atlas frame-index state MRQ output has no nonblack pixels")
        regions = set(analysis.get("visible_color_regions", []))
        if regions != {"cyan_focus", "magenta_slash"}:
            fail("UE flipbook atlas frame-index state MRQ output did not show both color regions")

    delta = report.get("delta_analysis", {})
    unique_hash_count = len(set(file_hashes))
    if delta.get("unique_output_hash_count") != unique_hash_count:
        fail("UE flipbook atlas frame-index state MRQ hash delta count is stale")
    if delta.get("frame_index_values") != sorted(set(file_values)):
        fail("UE flipbook atlas frame-index state MRQ frame-index value list is stale")
    if files and unique_hash_count < 2:
        fail("UE flipbook atlas frame-index state MRQ hash delta is missing")

    summary = report.get("summary", {})
    evidence = summary.get("highest_evidence_level")
    if evidence not in SUPPORTED_FRAME_INDEX_STATE_MRQ_EVIDENCE:
        fail("UE flipbook atlas frame-index state MRQ evidence level is unsupported")
    if summary.get("frame_index_states_rendered") != rendered_state_count:
        fail("UE flipbook atlas frame-index state MRQ rendered state count mismatch")
    if summary.get("frame_index_values_rendered") != sorted(set(state_values)):
        fail("UE flipbook atlas frame-index state MRQ summary frame-index values are stale")
    if not _valid_frame_index_values(summary.get("frame_index_values_rendered", []), expected_ids):
        fail("UE flipbook atlas frame-index state MRQ summary frame-index values are invalid")
    if summary.get("frames_rendered") != len(files):
        fail("UE flipbook atlas frame-index state MRQ frame count mismatch")
    if summary.get("mrq_frames_rendered") != len(files):
        fail("UE flipbook atlas frame-index state MRQ MRQ frame count mismatch")
    if summary.get("output_hash_count") != len(file_hashes):
        fail("UE flipbook atlas frame-index state MRQ output hash count mismatch")
    if summary.get("unique_output_hash_count") != unique_hash_count:
        fail("UE flipbook atlas frame-index state MRQ unique hash count mismatch")
    if summary.get("sequencer_animation_verified") is not False:
        fail("UE flipbook atlas frame-index state MRQ overclaims Sequencer animation")
    if summary.get("render_layer_aov_output") is not False:
        fail("UE flipbook atlas frame-index state MRQ overclaims render layers/AOV")
    boundary = summary.get("boundary", "")
    for term in ["does not prove", "continuous Sequencer-driven animation", "final toon quality"]:
        if term not in boundary:
            fail(f"UE flipbook atlas frame-index state MRQ boundary missing {term}")

    if evidence == "flipbook_atlas_frame_index_state_delta_mrq_frames":
        if len(files) < 2 or rendered_state_count < 2:
            fail("UE flipbook atlas frame-index state MRQ positive evidence lacks frames")
        if summary.get("frame_index_state_delta_verified") is not True:
            fail("UE flipbook atlas frame-index state MRQ summary lacks state delta verification")
        if delta.get("hash_delta_verified") is not True:
            fail("UE flipbook atlas frame-index state MRQ hash delta is not verified")
        if summary.get("playback_verified") is not True:
            fail("UE flipbook atlas frame-index state MRQ playback flag is not verified")
        if summary.get("visible_card_count") != 2:
            fail("UE flipbook atlas frame-index state MRQ visible card count is incomplete")
        if summary.get("primary_blocker") is not None:
            fail("UE flipbook atlas frame-index state MRQ positive evidence should not have blocker")
    elif evidence == "flipbook_atlas_frame_index_state_mrq_render_blocked":
        if summary.get("playback_verified") is not False:
            fail("UE flipbook atlas frame-index state MRQ blocked evidence overclaims playback")
        if not summary.get("primary_blocker"):
            fail("UE flipbook atlas frame-index state MRQ blocked evidence lacks primary_blocker")


def check_ue_flipbook_atlas_frame_index_state_mrq_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    s29_report = load_json("ue_flipbook_atlas_frame_index_material.latest.json")
    report = load_json("ue_flipbook_atlas_frame_index_state_mrq.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE flipbook atlas frame-index state MRQ plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE flipbook atlas frame-index state MRQ styleboard_id does not match operation plan styleboard_id")

    linked_s29 = report["source_reports"]["s29_flipbook_atlas_frame_index_material"]
    s29_summary = s29_report["summary"]
    if linked_s29["evidence_level"] != s29_summary["highest_evidence_level"]:
        fail("UE flipbook atlas frame-index state MRQ S29 evidence level is stale")
    for key in [
        "frame_index_material_count",
        "frame_index_graph_bound_count",
        "frame_index_parameter_binding_count",
        "playback_verified",
        "frames_rendered",
        "mrq_frames_rendered",
    ]:
        if linked_s29[key] != s29_summary[key]:
            fail(f"UE flipbook atlas frame-index state MRQ S29 {key} is stale")

    if report["summary"].get("highest_evidence_level") == "flipbook_atlas_frame_index_state_delta_mrq_frames":
        check_output_file_hashes(report, "UE flipbook atlas frame-index state MRQ")
    check_ue_flipbook_atlas_frame_index_state_mrq_report_data(report)
    summary = report["summary"]
    print(
        "UE FLIPBOOK ATLAS FRAME-INDEX STATE MRQ PROBE "
        f"evidence={summary['highest_evidence_level']} "
        f"frames={summary['frames_rendered']} "
        f"unique_hashes={summary['unique_output_hash_count']} "
        f"playback={summary['playback_verified']}"
    )


SUPPORTED_RUNTIME_PLAYBACK_MRQ_EVIDENCE = {
    "flipbook_atlas_runtime_frame_index_playback_mrq_frames",
    "flipbook_atlas_runtime_playback_mrq_render_blocked",
}


def _check_runtime_playback_sources(report: dict) -> None:
    sources = report.get("source_reports", {})
    s29 = sources.get("s29_flipbook_atlas_frame_index_material", {})
    if s29.get("exists") is not True:
        fail("UE flipbook atlas runtime playback MRQ missing S29 material reference")
    if s29.get("evidence_level") != "ue_flipbook_atlas_frame_index_material_graph_bound":
        fail("UE flipbook atlas runtime playback MRQ S29 evidence level is unsupported")
    for key, expected in [
        ("frame_index_material_count", 2),
        ("frame_index_graph_bound_count", 2),
        ("frame_index_parameter_binding_count", 2),
        ("playback_verified", False),
        ("frames_rendered", 0),
        ("mrq_frames_rendered", 0),
    ]:
        if s29.get(key) != expected:
            fail(f"UE flipbook atlas runtime playback MRQ S29 evidence is stale: {key}")

    s30 = sources.get("s30_flipbook_atlas_frame_index_state_mrq", {})
    if s30.get("exists") is not True:
        fail("UE flipbook atlas runtime playback MRQ missing S30 state-delta reference")
    if s30.get("evidence_level") != "flipbook_atlas_frame_index_state_delta_mrq_frames":
        fail("UE flipbook atlas runtime playback MRQ S30 evidence level is unsupported")
    for key in ["frames_rendered", "mrq_frames_rendered", "unique_output_hash_count"]:
        if int(s30.get(key, 0)) < 2:
            fail(f"UE flipbook atlas runtime playback MRQ S30 evidence is incomplete: {key}")
    if s30.get("frame_index_state_delta_verified") is not True:
        fail("UE flipbook atlas runtime playback MRQ S30 state delta is not verified")
    if s30.get("playback_verified") is not True:
        fail("UE flipbook atlas runtime playback MRQ S30 playback flag is not verified")
    if s30.get("sequencer_animation_verified") is not False:
        fail("UE flipbook atlas runtime playback MRQ S30 overclaims Sequencer animation")
    if s30.get("render_layer_aov_output") is not False:
        fail("UE flipbook atlas runtime playback MRQ S30 overclaims render layers/AOV")


def check_ue_flipbook_atlas_runtime_playback_mrq_report_data(report: dict) -> None:
    if report.get("mode") != "flipbook_atlas_runtime_playback_mrq_probe":
        fail(
            "UE flipbook atlas runtime playback MRQ mode is unexpected: "
            f"{report.get('mode')}"
        )
    if report.get("inside_unreal") is not True:
        fail("UE flipbook atlas runtime playback MRQ should be generated inside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(
            "UE flipbook atlas runtime playback MRQ primitive set is unexpected: "
            f"{sorted(target_ids)}"
        )
    _check_runtime_playback_sources(report)

    sequence = report.get("render_sequence", {})
    if sequence.get("exists") is not True:
        fail("UE flipbook atlas runtime playback MRQ render sequence is missing")
    if sequence.get("camera_cut_created") is not True:
        fail("UE flipbook atlas runtime playback MRQ camera cut is missing")
    if sequence.get("card_binding_count") != 2:
        fail("UE flipbook atlas runtime playback MRQ card binding count is unexpected")
    if sequence.get("runtime_material_card_count") != 2:
        fail("UE flipbook atlas runtime playback MRQ runtime material card count is unexpected")
    if sequence.get("frame_index_source") != "material_time_node_runtime_playback":
        fail("UE flipbook atlas runtime playback MRQ frame-index source is unsupported")

    materials = report.get("runtime_playback_materials", [])
    if not isinstance(materials, list) or len(materials) != 2:
        fail("UE flipbook atlas runtime playback MRQ needs two runtime materials")
    material_ids = set()
    for material in materials:
        primitive_id = material.get("primitive_id")
        if primitive_id not in expected_ids:
            fail("UE flipbook atlas runtime playback MRQ material primitive is unexpected")
        material_ids.add(primitive_id)
        if material.get("runtime_material_exists") is not True:
            fail("UE flipbook atlas runtime playback MRQ runtime material is missing")
        if material.get("runtime_material_bound_in_ue") is not True:
            fail("UE flipbook atlas runtime playback MRQ runtime material is not bound")
        if material.get("material_applied_to_card") is not True:
            fail("UE flipbook atlas runtime playback MRQ runtime material was not applied to card")
        if material.get("time_driven_frame_index_graph") is not True:
            fail("UE flipbook atlas runtime playback MRQ material is not time-driven")
        graph_nodes = set(material.get("graph_nodes", []))
        if "MaterialExpressionTime" not in graph_nodes:
            fail("UE flipbook atlas runtime playback MRQ material lacks Time node")
        if "MaterialExpressionCustom.RuntimeFrameIndexAtlasUV" not in graph_nodes:
            fail("UE flipbook atlas runtime playback MRQ material lacks runtime atlas UV node")
        scalars = material.get("scalar_parameters", {})
        for key in ["FlipbookColumns", "FlipbookRows", "FlipbookFrameCount", "FlipbookFPS"]:
            if not isinstance(scalars.get(key), (int, float)) or scalars[key] <= 0:
                fail(f"UE flipbook atlas runtime playback MRQ invalid scalar: {primitive_id}:{key}")
        if int(scalars["FlipbookFrameCount"]) != EXPECTED_FLIPBOOK_SCALARS_BY_PRIMITIVE[primitive_id]["FlipbookFrameCount"]:
            fail("UE flipbook atlas runtime playback MRQ frame count does not match policy")
    if material_ids != expected_ids:
        fail("UE flipbook atlas runtime playback MRQ material primitive set is incomplete")

    job = report.get("commandline_job", {})
    if job.get("executor_class") != "AmaraToonS31RuntimePlaybackMRQExecutor":
        fail("UE flipbook atlas runtime playback MRQ executor class is unexpected")
    if job.get("single_mrq_job") is not True:
        fail("UE flipbook atlas runtime playback MRQ should render in one MRQ job")
    if job.get("job_created") is not True or job.get("render_requested") is not True:
        fail("UE flipbook atlas runtime playback MRQ render was not requested")

    files = report.get("outputs", {}).get("files", [])
    file_hashes: list[str] = []
    frame_indices: list[int] = []
    for output in files:
        output_hash = output.get("sha256")
        if not isinstance(output_hash, str) or not SHA256_PATTERN.fullmatch(output_hash):
            fail("UE flipbook atlas runtime playback MRQ output hash is invalid")
        file_hashes.append(output_hash)
        frame_index = output.get("frame_index_estimate")
        if not isinstance(frame_index, int) or frame_index < 0:
            fail("UE flipbook atlas runtime playback MRQ output lacks frame index estimate")
        frame_indices.append(frame_index)
        analysis = output.get("pixel_analysis", {})
        if analysis.get("decode_status") != "decoded":
            fail("UE flipbook atlas runtime playback MRQ output pixel analysis is unavailable")
        if analysis.get("visual_evidence_level") != "nonblack_render_frame":
            fail("UE flipbook atlas runtime playback MRQ output is not nonblack")
        if int(analysis.get("non_black_pixels", 0)) <= 0:
            fail("UE flipbook atlas runtime playback MRQ output has no nonblack pixels")
        if set(analysis.get("visible_color_regions", [])) != {"cyan_focus", "magenta_slash"}:
            fail("UE flipbook atlas runtime playback MRQ output did not show both color regions")

    playback = report.get("playback_analysis", {})
    unique_hash_count = len(set(file_hashes))
    if playback.get("frame_index_source") != "material_time_node_runtime_playback":
        fail("UE flipbook atlas runtime playback MRQ playback source is unsupported")
    if playback.get("single_mrq_job_verified") is not True and files:
        fail("UE flipbook atlas runtime playback MRQ single-job evidence is missing")
    if playback.get("unique_output_hash_count") != unique_hash_count:
        fail("UE flipbook atlas runtime playback MRQ unique hash count is stale")
    if playback.get("frame_index_values") != sorted(set(frame_indices)):
        fail("UE flipbook atlas runtime playback MRQ frame-index values are stale")
    if files and unique_hash_count < 2:
        fail("UE flipbook atlas runtime playback MRQ hash delta is missing")
    if files and len(set(frame_indices)) < 2:
        fail("UE flipbook atlas runtime playback MRQ frame-index delta is missing")

    summary = report.get("summary", {})
    evidence = summary.get("highest_evidence_level")
    if evidence not in SUPPORTED_RUNTIME_PLAYBACK_MRQ_EVIDENCE:
        fail("UE flipbook atlas runtime playback MRQ evidence level is unsupported")
    if summary.get("frames_rendered") != len(files):
        fail("UE flipbook atlas runtime playback MRQ frame count mismatch")
    if summary.get("mrq_frames_rendered") != len(files):
        fail("UE flipbook atlas runtime playback MRQ MRQ frame count mismatch")
    if summary.get("output_hash_count") != len(file_hashes):
        fail("UE flipbook atlas runtime playback MRQ output hash count mismatch")
    if summary.get("unique_output_hash_count") != unique_hash_count:
        fail("UE flipbook atlas runtime playback MRQ unique hash count mismatch")
    if summary.get("sequencer_animation_verified") is not False:
        fail("UE flipbook atlas runtime playback MRQ overclaims Sequencer animation")
    if summary.get("render_layer_aov_output") is not False:
        fail("UE flipbook atlas runtime playback MRQ overclaims render layers/AOV")
    boundary = summary.get("boundary", "")
    for term in ["does not prove", "Sequencer-driven parameter animation", "final toon quality"]:
        if term not in boundary:
            fail(f"UE flipbook atlas runtime playback MRQ boundary missing {term}")

    if evidence == "flipbook_atlas_runtime_frame_index_playback_mrq_frames":
        if len(files) < 2:
            fail("UE flipbook atlas runtime playback MRQ positive evidence lacks frames")
        if summary.get("runtime_playback_verified") is not True:
            fail("UE flipbook atlas runtime playback MRQ runtime playback is not verified")
        if summary.get("single_mrq_job_verified") is not True:
            fail("UE flipbook atlas runtime playback MRQ single MRQ job is not verified")
        if playback.get("hash_delta_verified") is not True:
            fail("UE flipbook atlas runtime playback MRQ hash delta is not verified")
        if len(set(frame_indices)) < 2:
            fail("UE flipbook atlas runtime playback MRQ frame-index delta is not verified")
        if summary.get("visible_card_count") != 2:
            fail("UE flipbook atlas runtime playback MRQ visible card count is incomplete")
        if summary.get("primary_blocker") is not None:
            fail("UE flipbook atlas runtime playback MRQ positive evidence should not have blocker")
    elif evidence == "flipbook_atlas_runtime_playback_mrq_render_blocked":
        if summary.get("runtime_playback_verified") is not False:
            fail("UE flipbook atlas runtime playback MRQ blocked evidence overclaims playback")
        if not summary.get("primary_blocker"):
            fail("UE flipbook atlas runtime playback MRQ blocked evidence lacks primary_blocker")


def check_ue_flipbook_atlas_runtime_playback_mrq_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    s29_report = load_json("ue_flipbook_atlas_frame_index_material.latest.json")
    s30_report = load_json("ue_flipbook_atlas_frame_index_state_mrq.latest.json")
    report = load_json("ue_flipbook_atlas_runtime_playback_mrq.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE flipbook atlas runtime playback MRQ plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE flipbook atlas runtime playback MRQ styleboard_id does not match operation plan styleboard_id")

    linked_s29 = report["source_reports"]["s29_flipbook_atlas_frame_index_material"]
    s29_summary = s29_report["summary"]
    if linked_s29["evidence_level"] != s29_summary["highest_evidence_level"]:
        fail("UE flipbook atlas runtime playback MRQ S29 evidence level is stale")
    for key in [
        "frame_index_material_count",
        "frame_index_graph_bound_count",
        "frame_index_parameter_binding_count",
        "playback_verified",
        "frames_rendered",
        "mrq_frames_rendered",
    ]:
        if linked_s29[key] != s29_summary[key]:
            fail(f"UE flipbook atlas runtime playback MRQ S29 {key} is stale")

    linked_s30 = report["source_reports"]["s30_flipbook_atlas_frame_index_state_mrq"]
    s30_summary = s30_report["summary"]
    for link_key, summary_key in [
        ("evidence_level", "highest_evidence_level"),
        ("frames_rendered", "frames_rendered"),
        ("mrq_frames_rendered", "mrq_frames_rendered"),
        ("unique_output_hash_count", "unique_output_hash_count"),
        ("frame_index_state_delta_verified", "frame_index_state_delta_verified"),
        ("playback_verified", "playback_verified"),
        ("sequencer_animation_verified", "sequencer_animation_verified"),
        ("render_layer_aov_output", "render_layer_aov_output"),
    ]:
        if linked_s30[link_key] != s30_summary[summary_key]:
            fail(f"UE flipbook atlas runtime playback MRQ S30 {link_key} is stale")

    if report["summary"].get("highest_evidence_level") == "flipbook_atlas_runtime_frame_index_playback_mrq_frames":
        check_output_file_hashes(report, "UE flipbook atlas runtime playback MRQ")
    check_ue_flipbook_atlas_runtime_playback_mrq_report_data(report)
    summary = report["summary"]
    print(
        "UE FLIPBOOK ATLAS RUNTIME PLAYBACK MRQ PROBE "
        f"evidence={summary['highest_evidence_level']} "
        f"frames={summary['frames_rendered']} "
        f"unique_hashes={summary['unique_output_hash_count']} "
        f"runtime_playback={summary['runtime_playback_verified']}"
    )


SUPPORTED_SEQUENCER_PARAMETER_MRQ_EVIDENCE = {
    "flipbook_atlas_sequencer_parameter_mrq_frames",
    "flipbook_atlas_sequencer_parameter_mrq_api_blocked",
    "flipbook_atlas_sequencer_parameter_mrq_render_blocked",
}


def _check_sequencer_parameter_sources(report: dict) -> None:
    sources = report.get("source_reports", {})
    s29 = sources.get("s29_flipbook_atlas_frame_index_material", {})
    if s29.get("exists") is not True:
        fail("UE flipbook atlas Sequencer parameter MRQ missing S29 material reference")
    if s29.get("evidence_level") != "ue_flipbook_atlas_frame_index_material_graph_bound":
        fail("UE flipbook atlas Sequencer parameter MRQ S29 evidence level is unsupported")
    for key, expected in [
        ("frame_index_material_count", 2),
        ("frame_index_graph_bound_count", 2),
        ("frame_index_parameter_binding_count", 2),
        ("playback_verified", False),
        ("frames_rendered", 0),
        ("mrq_frames_rendered", 0),
    ]:
        if s29.get(key) != expected:
            fail(f"UE flipbook atlas Sequencer parameter MRQ S29 evidence is stale: {key}")

    s31 = sources.get("s31_flipbook_atlas_runtime_playback_mrq", {})
    if s31.get("exists") is not True:
        fail("UE flipbook atlas Sequencer parameter MRQ missing S31 runtime playback reference")
    if s31.get("evidence_level") != "flipbook_atlas_runtime_frame_index_playback_mrq_frames":
        fail("UE flipbook atlas Sequencer parameter MRQ S31 evidence level is unsupported")
    for key in ["frames_rendered", "mrq_frames_rendered", "unique_output_hash_count"]:
        if int(s31.get(key, 0)) < 2:
            fail(f"UE flipbook atlas Sequencer parameter MRQ S31 evidence is incomplete: {key}")
    if s31.get("runtime_playback_verified") is not True:
        fail("UE flipbook atlas Sequencer parameter MRQ S31 runtime playback is not verified")
    if s31.get("single_mrq_job_verified") is not True:
        fail("UE flipbook atlas Sequencer parameter MRQ S31 single-job evidence is not verified")
    if s31.get("sequencer_animation_verified") is not False:
        fail("UE flipbook atlas Sequencer parameter MRQ S31 overclaims Sequencer animation")
    if s31.get("render_layer_aov_output") is not False:
        fail("UE flipbook atlas Sequencer parameter MRQ S31 overclaims render layers/AOV")


def _check_sequencer_parameter_track(track: dict, expected_ids: set[str]) -> tuple[str, list[int]]:
    primitive_id = track.get("primitive_id")
    if primitive_id not in expected_ids:
        fail("UE flipbook atlas Sequencer material parameter track primitive is unexpected")
    if track.get("track_class") not in {
        "MovieSceneComponentMaterialTrack",
        "MovieSceneMaterialTrack",
    }:
        fail("UE flipbook atlas Sequencer material parameter track class is unsupported")
    if track.get("section_class") not in {
        "MovieSceneParameterSection",
        "MovieSceneComponentMaterialParameterSection",
    }:
        fail("UE flipbook atlas Sequencer material parameter section class is unsupported")
    if track.get("parameter_name") != "FrameIndex":
        fail("UE flipbook atlas Sequencer material parameter name is unsupported")
    if track.get("frame_index_keyframes_created") is not True:
        fail("UE flipbook atlas Sequencer material parameter keyframes are missing")
    if not isinstance(track.get("material_index"), int) or track["material_index"] < 0:
        fail("UE flipbook atlas Sequencer material parameter material_index is invalid")

    values: list[int] = []
    keyframes = track.get("keyframes", [])
    if not isinstance(keyframes, list) or len(keyframes) < 2:
        fail("UE flipbook atlas Sequencer material parameter keyframes are missing")
    for keyframe in keyframes:
        frame_number = keyframe.get("frame_number")
        value = keyframe.get("value")
        if not isinstance(frame_number, int) or frame_number < 0:
            fail("UE flipbook atlas Sequencer material parameter keyframe frame is invalid")
        if not isinstance(value, (int, float)) or value < 0:
            fail("UE flipbook atlas Sequencer material parameter keyframe value is invalid")
        int_value = int(value)
        if int_value != value:
            fail("UE flipbook atlas Sequencer material parameter keyframe value must be frame index integer")
        if int_value >= EXPECTED_FLIPBOOK_SCALARS_BY_PRIMITIVE[primitive_id]["FlipbookFrameCount"]:
            fail("UE flipbook atlas Sequencer material parameter keyframe exceeds frame count")
        values.append(int_value)
    if set(values) != {0, 1}:
        fail("UE flipbook atlas Sequencer material parameter keyframes must include FrameIndex 0 and 1")
    if int(track.get("keyframe_count", len(keyframes))) != len(keyframes):
        fail("UE flipbook atlas Sequencer material parameter keyframe count is stale")
    return primitive_id, values


def check_ue_flipbook_atlas_sequencer_parameter_mrq_report_data(report: dict) -> None:
    if report.get("mode") != "flipbook_atlas_sequencer_parameter_mrq_probe":
        fail(
            "UE flipbook atlas Sequencer parameter MRQ mode is unexpected: "
            f"{report.get('mode')}"
        )
    if report.get("inside_unreal") is not True:
        fail("UE flipbook atlas Sequencer parameter MRQ should be generated inside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(
            "UE flipbook atlas Sequencer parameter MRQ primitive set is unexpected: "
            f"{sorted(target_ids)}"
        )
    _check_sequencer_parameter_sources(report)

    summary = report.get("summary", {})
    evidence = summary.get("highest_evidence_level")
    if evidence not in SUPPORTED_SEQUENCER_PARAMETER_MRQ_EVIDENCE:
        fail("UE flipbook atlas Sequencer parameter MRQ evidence level is unsupported")
    if summary.get("runtime_data_channel_receipt") is not False:
        fail("UE flipbook atlas Sequencer parameter MRQ overclaims Data Channel receipt")
    if summary.get("visible_niagara") is not False:
        fail("UE flipbook atlas Sequencer parameter MRQ overclaims visible Niagara")
    if summary.get("render_layer_aov_output") is not False:
        fail("UE flipbook atlas Sequencer parameter MRQ overclaims render layers/AOV")
    if summary.get("final_toon_quality_verified") is not False:
        fail("UE flipbook atlas Sequencer parameter MRQ overclaims final toon quality")
    boundary = summary.get("boundary", "")
    for term in ["does not prove", "runtime Data Channel receipt", "visible Niagara", "final toon quality"]:
        if term not in boundary:
            fail(f"UE flipbook atlas Sequencer parameter MRQ boundary missing {term}")

    sequence = report.get("render_sequence", {})
    if evidence == "flipbook_atlas_sequencer_parameter_mrq_frames":
        if sequence.get("exists") is not True:
            fail("UE flipbook atlas Sequencer parameter MRQ render sequence is missing")
        if sequence.get("camera_cut_created") is not True:
            fail("UE flipbook atlas Sequencer parameter MRQ camera cut is missing")
        if sequence.get("card_binding_count") != 2:
            fail("UE flipbook atlas Sequencer parameter MRQ card binding count is unexpected")
        if int(sequence.get("sequencer_material_parameter_tracks", 0)) < 2:
            fail("UE flipbook atlas Sequencer material parameter tracks are missing")
        if sequence.get("frame_index_keyframes_created") is not True:
            fail("UE flipbook atlas Sequencer material parameter keyframes are missing")
        if sequence.get("frame_index_parameter") != "FrameIndex":
            fail("UE flipbook atlas Sequencer material parameter name is unsupported")
        if sequence.get("frame_index_source") != "sequencer_material_parameter_track":
            fail("UE flipbook atlas Sequencer parameter MRQ frame-index source is unsupported")

        tracks = report.get("sequencer_material_parameter_tracks", [])
        if not isinstance(tracks, list) or len(tracks) < 2:
            fail("UE flipbook atlas Sequencer material parameter tracks are missing")
        track_ids: set[str] = set()
        track_values: list[int] = []
        for track in tracks:
            primitive_id, values = _check_sequencer_parameter_track(track, expected_ids)
            track_ids.add(primitive_id)
            track_values.extend(values)
        if track_ids != expected_ids:
            fail("UE flipbook atlas Sequencer material parameter track primitive set is incomplete")
        if len(set(track_values)) < 2:
            fail("UE flipbook atlas Sequencer parameter MRQ frame-index delta is missing")

        job = report.get("commandline_job", {})
        if job.get("executor_class") != "AmaraToonS32SequencerParameterMRQExecutor":
            fail("UE flipbook atlas Sequencer parameter MRQ executor class is unexpected")
        if job.get("single_mrq_job") is not True:
            fail("UE flipbook atlas Sequencer parameter MRQ should render in one MRQ job")
        if job.get("job_created") is not True or job.get("render_requested") is not True:
            fail("UE flipbook atlas Sequencer parameter MRQ render was not requested")

        files = report.get("outputs", {}).get("files", [])
        file_hashes: list[str] = []
        frame_indices: list[int] = []
        for output in files:
            output_hash = output.get("sha256")
            if not isinstance(output_hash, str) or not SHA256_PATTERN.fullmatch(output_hash):
                fail("UE flipbook atlas Sequencer parameter MRQ output hash is invalid")
            file_hashes.append(output_hash)
            frame_index = output.get("frame_index_estimate")
            if not isinstance(frame_index, int) or frame_index < 0:
                fail("UE flipbook atlas Sequencer parameter MRQ output lacks frame index estimate")
            frame_indices.append(frame_index)
            analysis = output.get("pixel_analysis", {})
            if analysis.get("decode_status") != "decoded":
                fail("UE flipbook atlas Sequencer parameter MRQ output pixel analysis is unavailable")
            if analysis.get("visual_evidence_level") != "nonblack_render_frame":
                fail("UE flipbook atlas Sequencer parameter MRQ output is not nonblack")
            if int(analysis.get("non_black_pixels", 0)) <= 0:
                fail("UE flipbook atlas Sequencer parameter MRQ output has no nonblack pixels")
            if set(analysis.get("visible_color_regions", [])) != {"cyan_focus", "magenta_slash"}:
                fail("UE flipbook atlas Sequencer parameter MRQ output did not show both color regions")

        playback = report.get("sequencer_playback_analysis", {})
        unique_hash_count = len(set(file_hashes))
        if playback.get("frame_index_source") != "sequencer_material_parameter_track":
            fail("UE flipbook atlas Sequencer parameter MRQ playback source is unsupported")
        if playback.get("material_parameter_keyframes_verified") is not True:
            fail("UE flipbook atlas Sequencer material parameter keyframe evidence is missing")
        if playback.get("single_mrq_job_verified") is not True and files:
            fail("UE flipbook atlas Sequencer parameter MRQ single-job evidence is missing")
        if playback.get("unique_output_hash_count") != unique_hash_count:
            fail("UE flipbook atlas Sequencer parameter MRQ unique hash count is stale")
        if playback.get("frame_index_values") != sorted(set(frame_indices)):
            fail("UE flipbook atlas Sequencer parameter MRQ frame-index values are stale")
        if files and unique_hash_count < 2:
            fail("UE flipbook atlas Sequencer parameter MRQ hash delta is missing")
        if files and len(set(frame_indices)) < 2:
            fail("UE flipbook atlas Sequencer parameter MRQ frame-index delta is missing")

        if len(files) < 2:
            fail("UE flipbook atlas Sequencer parameter MRQ positive evidence lacks frames")
        if summary.get("frames_rendered") != len(files):
            fail("UE flipbook atlas Sequencer parameter MRQ frame count mismatch")
        if summary.get("mrq_frames_rendered") != len(files):
            fail("UE flipbook atlas Sequencer parameter MRQ MRQ frame count mismatch")
        if summary.get("output_hash_count") != len(file_hashes):
            fail("UE flipbook atlas Sequencer parameter MRQ output hash count mismatch")
        if summary.get("unique_output_hash_count") != unique_hash_count:
            fail("UE flipbook atlas Sequencer parameter MRQ unique hash count mismatch")
        if summary.get("sequencer_animation_verified") is not True:
            fail("UE flipbook atlas Sequencer parameter MRQ does not verify Sequencer animation")
        if summary.get("material_parameter_keyframes_verified") is not True:
            fail("UE flipbook atlas Sequencer material parameter keyframe summary is missing")
        if summary.get("single_mrq_job_verified") is not True:
            fail("UE flipbook atlas Sequencer parameter MRQ single-job summary is missing")
        if summary.get("visible_card_count") != 2:
            fail("UE flipbook atlas Sequencer parameter MRQ visible card count is incomplete")
        if playback.get("hash_delta_verified") is not True:
            fail("UE flipbook atlas Sequencer parameter MRQ hash delta is not verified")
        if summary.get("primary_blocker") is not None:
            fail("UE flipbook atlas Sequencer parameter MRQ positive evidence should not have blocker")
    else:
        if summary.get("sequencer_animation_verified") is not False:
            fail("UE flipbook atlas Sequencer parameter MRQ blocked evidence overclaims Sequencer animation")
        if (
            evidence == "flipbook_atlas_sequencer_parameter_mrq_api_blocked"
            and summary.get("material_parameter_keyframes_verified") is not False
        ):
            fail("UE flipbook atlas Sequencer parameter MRQ blocked evidence overclaims material keyframes")
        if (
            evidence == "flipbook_atlas_sequencer_parameter_mrq_render_blocked"
            and summary.get("material_parameter_keyframes_verified") is not True
        ):
            fail("UE flipbook atlas Sequencer parameter MRQ render-blocked evidence lacks material keyframes")
        if evidence == "flipbook_atlas_sequencer_parameter_mrq_render_blocked":
            if int(sequence.get("sequencer_material_parameter_tracks", 0)) < 2:
                fail("UE flipbook atlas Sequencer material parameter render-blocked tracks are missing")
            if sequence.get("frame_index_keyframes_created") is not True:
                fail("UE flipbook atlas Sequencer material parameter render-blocked keyframes are missing")
            tracks = report.get("sequencer_material_parameter_tracks", [])
            if not isinstance(tracks, list) or len(tracks) < 2:
                fail("UE flipbook atlas Sequencer material parameter render-blocked track records are missing")
            track_ids: set[str] = set()
            for track in tracks:
                primitive_id, _values = _check_sequencer_parameter_track(track, expected_ids)
                track_ids.add(primitive_id)
            if track_ids != expected_ids:
                fail("UE flipbook atlas Sequencer material parameter render-blocked primitive set is incomplete")
        if not summary.get("primary_blocker"):
            fail("UE flipbook atlas Sequencer parameter MRQ blocked evidence lacks primary_blocker")


def check_ue_flipbook_atlas_sequencer_parameter_mrq_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    s29_report = load_json("ue_flipbook_atlas_frame_index_material.latest.json")
    s31_report = load_json("ue_flipbook_atlas_runtime_playback_mrq.latest.json")
    report = load_json("ue_flipbook_atlas_sequencer_parameter_mrq.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE flipbook atlas Sequencer parameter MRQ plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE flipbook atlas Sequencer parameter MRQ styleboard_id does not match operation plan styleboard_id")

    linked_s29 = report["source_reports"]["s29_flipbook_atlas_frame_index_material"]
    s29_summary = s29_report["summary"]
    if linked_s29["evidence_level"] != s29_summary["highest_evidence_level"]:
        fail("UE flipbook atlas Sequencer parameter MRQ S29 evidence level is stale")
    for key in [
        "frame_index_material_count",
        "frame_index_graph_bound_count",
        "frame_index_parameter_binding_count",
        "playback_verified",
        "frames_rendered",
        "mrq_frames_rendered",
    ]:
        if linked_s29[key] != s29_summary[key]:
            fail(f"UE flipbook atlas Sequencer parameter MRQ S29 {key} is stale")

    linked_s31 = report["source_reports"]["s31_flipbook_atlas_runtime_playback_mrq"]
    s31_summary = s31_report["summary"]
    for link_key, summary_key in [
        ("evidence_level", "highest_evidence_level"),
        ("frames_rendered", "frames_rendered"),
        ("mrq_frames_rendered", "mrq_frames_rendered"),
        ("unique_output_hash_count", "unique_output_hash_count"),
        ("runtime_playback_verified", "runtime_playback_verified"),
        ("single_mrq_job_verified", "single_mrq_job_verified"),
        ("sequencer_animation_verified", "sequencer_animation_verified"),
        ("render_layer_aov_output", "render_layer_aov_output"),
    ]:
        if linked_s31[link_key] != s31_summary[summary_key]:
            fail(f"UE flipbook atlas Sequencer parameter MRQ S31 {link_key} is stale")

    if report["summary"].get("highest_evidence_level") == "flipbook_atlas_sequencer_parameter_mrq_frames":
        check_output_file_hashes(report, "UE flipbook atlas Sequencer parameter MRQ")
    check_ue_flipbook_atlas_sequencer_parameter_mrq_report_data(report)
    summary = report["summary"]
    print(
        "UE FLIPBOOK ATLAS SEQUENCER PARAMETER MRQ PROBE "
        f"evidence={summary['highest_evidence_level']} "
        f"frames={summary['frames_rendered']} "
        f"unique_hashes={summary['unique_output_hash_count']} "
        f"sequencer={summary['sequencer_animation_verified']}"
    )


def _check_render_budget_block(block: dict, label: str, expected_gate_id: str, expected_frames: int) -> None:
    if not isinstance(block, dict):
        fail(f"UE flipbook atlas render budget {label} render budget is missing")
    if block.get("gate_id") != expected_gate_id:
        fail(f"UE flipbook atlas render budget {label} render budget gate_id mismatch")
    if block.get("measured") is not True:
        fail(f"UE flipbook atlas render budget {label} render budget is not measured")
    if block.get("status") != "within_advisory_budget":
        fail(f"UE flipbook atlas render budget {label} status is not within advisory budget")
    if block.get("frame_count") != expected_frames:
        fail(f"UE flipbook atlas render budget {label} frame_count mismatch")
    if block.get("output_file_count") != expected_frames:
        fail(f"UE flipbook atlas render budget {label} output_file_count mismatch")
    for key in ["elapsed_seconds", "seconds_per_frame"]:
        value = block.get(key)
        if not isinstance(value, (int, float)) or value <= 0:
            fail(f"UE flipbook atlas render budget {label} render budget missing {key}")
    output_total = block.get("output_total_bytes")
    if not isinstance(output_total, int) or output_total <= 0:
        fail(f"UE flipbook atlas render budget {label} output_total_bytes is invalid")
    thresholds = block.get("advisory_thresholds", {})
    max_spf = thresholds.get("max_seconds_per_frame")
    max_bpf = thresholds.get("max_bytes_per_frame")
    if not isinstance(max_spf, (int, float)) or max_spf <= 0:
        fail(f"UE flipbook atlas render budget {label} max_seconds_per_frame is invalid")
    if not isinstance(max_bpf, (int, float)) or max_bpf <= 0:
        fail(f"UE flipbook atlas render budget {label} max_bytes_per_frame is invalid")
    if block["seconds_per_frame"] > max_spf:
        fail(f"UE flipbook atlas render budget {label} exceeds seconds-per-frame threshold")
    if output_total / expected_frames > max_bpf:
        fail(f"UE flipbook atlas render budget {label} exceeds bytes-per-frame threshold")


def _check_flipbook_atlas_render_budget_sources(report: dict) -> tuple[dict, dict]:
    sources = report.get("source_reports", {})
    s31 = sources.get("s31_flipbook_atlas_runtime_playback_mrq", {})
    if s31.get("exists") is not True:
        fail("UE flipbook atlas render budget missing S31 source report")
    if s31.get("evidence_level") != "flipbook_atlas_runtime_frame_index_playback_mrq_frames":
        fail("UE flipbook atlas render budget S31 evidence level is unsupported")
    for key in ["frames_rendered", "mrq_frames_rendered", "output_hash_count", "unique_output_hash_count"]:
        if int(s31.get(key, 0)) < 2:
            fail(f"UE flipbook atlas render budget S31 evidence is incomplete: {key}")
    if s31.get("runtime_playback_verified") is not True:
        fail("UE flipbook atlas render budget S31 runtime playback is not verified")
    if s31.get("single_mrq_job_verified") is not True:
        fail("UE flipbook atlas render budget S31 single-job evidence is missing")
    if s31.get("sequencer_animation_verified") is not False:
        fail("UE flipbook atlas render budget S31 overclaims Sequencer animation")
    if s31.get("render_layer_aov_output") is not False:
        fail("UE flipbook atlas render budget S31 overclaims render layers/AOV")
    _check_render_budget_block(
        s31.get("render_budget"),
        "S31",
        "S31_flipbook_atlas_runtime_playback_render_budget_manifest",
        int(s31["frames_rendered"]),
    )

    s32 = sources.get("s32_flipbook_atlas_sequencer_parameter_mrq", {})
    if s32.get("exists") is not True:
        fail("UE flipbook atlas render budget missing S32 source report")
    if s32.get("evidence_level") != "flipbook_atlas_sequencer_parameter_mrq_frames":
        fail("UE flipbook atlas render budget S32 evidence level is unsupported")
    for key in ["frames_rendered", "mrq_frames_rendered", "output_hash_count", "unique_output_hash_count"]:
        if int(s32.get(key, 0)) < 2:
            fail(f"UE flipbook atlas render budget S32 evidence is incomplete: {key}")
    if s32.get("sequencer_animation_verified") is not True:
        fail("UE flipbook atlas render budget S32 Sequencer animation is not verified")
    if s32.get("material_parameter_keyframes_verified") is not True:
        fail("UE flipbook atlas render budget S32 material parameter keyframes are not verified")
    if s32.get("single_mrq_job_verified") is not True:
        fail("UE flipbook atlas render budget S32 single-job evidence is missing")
    if s32.get("runtime_data_channel_receipt") is not False:
        fail("UE flipbook atlas render budget S32 overclaims Data Channel receipt")
    if s32.get("visible_niagara") is not False:
        fail("UE flipbook atlas render budget S32 overclaims visible Niagara")
    if s32.get("render_layer_aov_output") is not False:
        fail("UE flipbook atlas render budget S32 overclaims render layers/AOV")
    if s32.get("final_toon_quality_verified") is not False:
        fail("UE flipbook atlas render budget S32 overclaims final toon quality")
    _check_render_budget_block(
        s32.get("render_budget"),
        "S32",
        "S32_flipbook_atlas_sequencer_parameter_render_budget_manifest",
        int(s32["frames_rendered"]),
    )
    return s31, s32


def check_ue_flipbook_atlas_render_budget_report_data(report: dict) -> None:
    if report.get("mode") != "flipbook_atlas_render_budget_probe":
        fail(
            "UE flipbook atlas render budget mode is unexpected: "
            f"{report.get('mode')}"
        )
    if report.get("inside_unreal") is not False:
        fail("UE flipbook atlas render budget should be generated outside Unreal")

    expected_ids = {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}
    target_ids = set(report.get("target_primitive_ids", []))
    if target_ids != expected_ids:
        fail(
            "UE flipbook atlas render budget primitive set is unexpected: "
            f"{sorted(target_ids)}"
        )
    s31, s32 = _check_flipbook_atlas_render_budget_sources(report)

    output_records = report.get("output_records", [])
    if not isinstance(output_records, list) or not output_records:
        fail("UE flipbook atlas render budget output records are missing")
    file_hashes: list[str] = []
    total_output_bytes = 0
    allowed_sources = {
        "s31_flipbook_atlas_runtime_playback_mrq",
        "s32_flipbook_atlas_sequencer_parameter_mrq",
    }
    for item in output_records:
        if item.get("source_report_key") not in allowed_sources:
            fail("UE flipbook atlas render budget output record source is unsupported")
        output_hash = item.get("sha256")
        if not isinstance(output_hash, str) or not SHA256_PATTERN.fullmatch(output_hash):
            fail("UE flipbook atlas render budget output hash is invalid")
        file_hashes.append(output_hash)
        size_bytes = item.get("size_bytes")
        if not isinstance(size_bytes, int) or size_bytes <= 0:
            fail("UE flipbook atlas render budget output size is invalid")
        total_output_bytes += size_bytes
        if not isinstance(item.get("frame_number"), int) or item["frame_number"] < 0:
            fail("UE flipbook atlas render budget output frame number is invalid")
        if not isinstance(item.get("frame_index_estimate"), int) or item["frame_index_estimate"] < 0:
            fail("UE flipbook atlas render budget output frame index estimate is invalid")
        if set(item.get("visible_color_regions", [])) != {"cyan_focus", "magenta_slash"}:
            fail("UE flipbook atlas render budget output did not preserve visible regions")

    expected_frames = int(s31["frames_rendered"]) + int(s32["frames_rendered"])
    expected_mrq_frames = int(s31["mrq_frames_rendered"]) + int(s32["mrq_frames_rendered"])
    expected_hash_count = int(s31["output_hash_count"]) + int(s32["output_hash_count"])
    expected_bytes = int(s31["render_budget"]["output_total_bytes"]) + int(s32["render_budget"]["output_total_bytes"])
    expected_elapsed = round(float(s31["render_budget"]["elapsed_seconds"]) + float(s32["render_budget"]["elapsed_seconds"]), 3)
    unique_hash_count = len(set(file_hashes))

    if len(output_records) != expected_hash_count:
        fail("UE flipbook atlas render budget output record count mismatch")
    if total_output_bytes != expected_bytes:
        fail("UE flipbook atlas render budget output_total_bytes does not match output records")

    budget = report.get("render_budget", {})
    if budget.get("gate_id") != "S33_flipbook_atlas_render_budget_manifest":
        fail("UE flipbook atlas render budget gate_id mismatch")
    if budget.get("status") != "within_advisory_budget":
        fail("UE flipbook atlas render budget status is not within advisory budget")
    if budget.get("measured") is not True:
        fail("UE flipbook atlas render budget is not measured")
    if budget.get("source_gate_count") != 2:
        fail("UE flipbook atlas render budget source_gate_count mismatch")
    if budget.get("frame_count") != expected_frames:
        fail("UE flipbook atlas render budget frame_count mismatch")
    if budget.get("mrq_job_count") != 2:
        fail("UE flipbook atlas render budget mrq_job_count mismatch")
    if budget.get("output_file_count") != expected_hash_count:
        fail("UE flipbook atlas render budget output_file_count mismatch")
    if budget.get("output_hash_count") != expected_hash_count:
        fail("UE flipbook atlas render budget output_hash_count mismatch")
    if budget.get("unique_output_hash_count") != unique_hash_count:
        fail("UE flipbook atlas render budget unique_output_hash_count mismatch")
    if budget.get("output_total_bytes") != expected_bytes:
        fail("UE flipbook atlas render budget output_total_bytes mismatch")
    if round(float(budget.get("elapsed_seconds", 0)), 3) != expected_elapsed:
        fail("UE flipbook atlas render budget elapsed_seconds mismatch")
    avg = budget.get("average_seconds_per_frame")
    if not isinstance(avg, (int, float)) or avg <= 0:
        fail("UE flipbook atlas render budget average_seconds_per_frame is invalid")
    thresholds = budget.get("advisory_thresholds", {})
    if not isinstance(thresholds.get("max_seconds_per_frame"), (int, float)):
        fail("UE flipbook atlas render budget advisory threshold is missing")

    summary = report.get("summary", {})
    if summary.get("highest_evidence_level") != "flipbook_atlas_render_budget_manifest":
        fail("UE flipbook atlas render budget evidence level is unsupported")
    if summary.get("source_gate_count") != 2:
        fail("UE flipbook atlas render budget summary source_gate_count mismatch")
    if summary.get("frames_rendered") != expected_frames:
        fail("UE flipbook atlas render budget summary frame count mismatch")
    if summary.get("mrq_frames_rendered") != expected_mrq_frames:
        fail("UE flipbook atlas render budget summary MRQ frame count mismatch")
    if summary.get("mrq_job_count") != 2:
        fail("UE flipbook atlas render budget summary MRQ job count mismatch")
    if summary.get("output_hash_count") != expected_hash_count:
        fail("UE flipbook atlas render budget summary output hash count mismatch")
    if summary.get("unique_output_hash_count") != unique_hash_count:
        fail("UE flipbook atlas render budget summary unique hash count mismatch")
    if summary.get("output_total_bytes") != expected_bytes:
        fail("UE flipbook atlas render budget summary output_total_bytes mismatch")
    if summary.get("measured_render_budget") is not True:
        fail("UE flipbook atlas render budget summary is not measured")
    if summary.get("within_advisory_budget") is not True:
        fail("UE flipbook atlas render budget summary is not within advisory budget")
    if summary.get("new_frames_rendered") != 0:
        fail("UE flipbook atlas render budget should not render new frames")
    if summary.get("runtime_data_channel_receipt") is not False:
        fail("UE flipbook atlas render budget overclaims Data Channel receipt")
    if summary.get("visible_niagara") is not False:
        fail("UE flipbook atlas render budget overclaims visible Niagara")
    if summary.get("render_layer_aov_output") is not False:
        fail("UE flipbook atlas render budget overclaims render layers/AOV")
    if summary.get("final_toon_quality_verified") is not False:
        fail("UE flipbook atlas render budget overclaims final toon quality")
    boundary = summary.get("boundary", "")
    for term in ["does not prove", "runtime Data Channel receipt", "visible Niagara", "final toon quality"]:
        if term not in boundary:
            fail(f"UE flipbook atlas render budget boundary missing {term}")
    if not report.get("remaining_gates"):
        fail("UE flipbook atlas render budget remaining gates are missing")


def check_ue_flipbook_atlas_render_budget_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    s31_report = load_json("ue_flipbook_atlas_runtime_playback_mrq.latest.json")
    s32_report = load_json("ue_flipbook_atlas_sequencer_parameter_mrq.latest.json")
    report = load_json("ue_flipbook_atlas_render_budget.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE flipbook atlas render budget plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE flipbook atlas render budget styleboard_id does not match operation plan styleboard_id")

    linked_s31 = report["source_reports"]["s31_flipbook_atlas_runtime_playback_mrq"]
    s31_summary = s31_report["summary"]
    for link_key, summary_key in [
        ("evidence_level", "highest_evidence_level"),
        ("frames_rendered", "frames_rendered"),
        ("mrq_frames_rendered", "mrq_frames_rendered"),
        ("output_hash_count", "output_hash_count"),
        ("unique_output_hash_count", "unique_output_hash_count"),
        ("runtime_playback_verified", "runtime_playback_verified"),
        ("single_mrq_job_verified", "single_mrq_job_verified"),
        ("sequencer_animation_verified", "sequencer_animation_verified"),
        ("render_layer_aov_output", "render_layer_aov_output"),
    ]:
        if linked_s31[link_key] != s31_summary[summary_key]:
            fail(f"UE flipbook atlas render budget S31 {link_key} is stale")
    if linked_s31["render_budget"] != s31_report["render_budget"]:
        fail("UE flipbook atlas render budget S31 render budget is stale")

    linked_s32 = report["source_reports"]["s32_flipbook_atlas_sequencer_parameter_mrq"]
    s32_summary = s32_report["summary"]
    for link_key, summary_key in [
        ("evidence_level", "highest_evidence_level"),
        ("frames_rendered", "frames_rendered"),
        ("mrq_frames_rendered", "mrq_frames_rendered"),
        ("output_hash_count", "output_hash_count"),
        ("unique_output_hash_count", "unique_output_hash_count"),
        ("sequencer_animation_verified", "sequencer_animation_verified"),
        ("material_parameter_keyframes_verified", "material_parameter_keyframes_verified"),
        ("single_mrq_job_verified", "single_mrq_job_verified"),
        ("runtime_data_channel_receipt", "runtime_data_channel_receipt"),
        ("visible_niagara", "visible_niagara"),
        ("render_layer_aov_output", "render_layer_aov_output"),
        ("final_toon_quality_verified", "final_toon_quality_verified"),
    ]:
        if linked_s32[link_key] != s32_summary[summary_key]:
            fail(f"UE flipbook atlas render budget S32 {link_key} is stale")
    if linked_s32["render_budget"] != s32_report["render_budget"]:
        fail("UE flipbook atlas render budget S32 render budget is stale")

    check_ue_flipbook_atlas_render_budget_report_data(report)
    summary = report["summary"]
    print(
        "UE FLIPBOOK ATLAS RENDER BUDGET PROBE "
        f"evidence={summary['highest_evidence_level']} "
        f"frames={summary['frames_rendered']} "
        f"jobs={summary['mrq_job_count']} "
        f"bytes={summary['output_total_bytes']}"
    )


def check_ue_ndc_toon_impact_bridge_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    primitive = load_json("fixtures/ndc_toon_impact_v1.json")
    report = load_json("ue_ndc_toon_impact_bridge.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE NDC toon impact bridge plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE NDC toon impact bridge styleboard_id does not match operation plan styleboard_id")
    if report["mode"] != "ndc_toon_impact_bridge_probe":
        fail(f"UE NDC toon impact bridge mode is unexpected: {report['mode']}")
    if report["inside_unreal"] is not True:
        fail("UE NDC toon impact bridge report was not generated inside Unreal")
    target = report["target"]
    if target["primitive_id"] != primitive["primitive_id"]:
        fail("UE NDC toon impact bridge primitive_id does not match fixture")
    operation = next((item for item in plan["operations"] if item.get("primitive_id") == primitive["primitive_id"]), None)
    if operation is None:
        fail("UE NDC toon impact bridge primitive is missing from operation plan")
    shot = next((item for item in plan["shots"] if item["shot_id"] == operation["shot_id"]), None)
    if shot is None:
        fail("UE NDC toon impact bridge target shot is missing from operation plan")
    if target["operation_id"] != operation["operation_id"]:
        fail("UE NDC toon impact bridge target operation_id does not match operation plan")
    if target["shot_id"] != operation["shot_id"]:
        fail("UE NDC toon impact bridge target shot_id does not match operation plan")
    if target["sequence"] != shot["sequence"]:
        fail("UE NDC toon impact bridge target sequence does not match operation plan shot")
    contract = report["payload_contract"]
    expected_count = primitive["inputs"]["event_count"]["default"]
    if contract["expected_event_count"] != expected_count:
        fail("UE NDC toon impact bridge expected_event_count does not match fixture default")
    payloads = contract["payloads"]
    if len(payloads) != expected_count:
        fail("UE NDC toon impact bridge payload count does not match fixture default")
    required_payload_keys = {
        "payload_id",
        "event_index",
        "frame",
        "position",
        "normal",
        "hit_class",
        "palette",
        "intensity",
        "source_operation_id",
    }
    seen_payload_ids: set[str] = set()
    for payload in payloads:
        missing = sorted(required_payload_keys - set(payload))
        if missing:
            fail(f"UE NDC toon impact bridge payload missing keys: {', '.join(missing)}")
        if payload["payload_id"] in seen_payload_ids:
            fail(f"UE NDC toon impact bridge duplicate payload_id: {payload['payload_id']}")
        seen_payload_ids.add(payload["payload_id"])
        if payload["source_operation_id"] != operation["operation_id"]:
            fail("UE NDC toon impact bridge payload source_operation_id is unexpected")
        if payload["hit_class"] not in primitive["inputs"]["hit_class"]["enum"]:
            fail("UE NDC toon impact bridge payload hit_class is not allowed by fixture")
        if payload["palette"] not in primitive["inputs"]["palette"]["enum"]:
            fail("UE NDC toon impact bridge payload palette is not allowed by fixture")
    frame_range = contract["frame_range"]
    if frame_range["start"] != int(operation["timeline"]["start_frame"]):
        fail("UE NDC toon impact bridge frame_range start does not match operation timeline")
    if frame_range["end"] != int(operation["timeline"]["start_frame"]) + int(operation["timeline"]["duration_frames"]):
        fail("UE NDC toon impact bridge frame_range end does not match operation timeline")
    attempts = report["attempts"]
    capabilities = {attempt["capability"] for attempt in attempts}
    required_capabilities = {
        "ndc_api_surface_probe",
        "ndc_payload_contract",
        "ndc_listener_asset_create_or_blocker",
        "shot_sequence_payload_binding_manifest",
    }
    missing_capabilities = sorted(required_capabilities - capabilities)
    if missing_capabilities:
        fail(f"UE NDC toon impact bridge report is missing capabilities: {', '.join(missing_capabilities)}")
    if report["binding_manifest"]["target_sequence"] != shot["sequence"]:
        fail("UE NDC toon impact bridge binding manifest target_sequence is unexpected")
    if report["binding_manifest"]["payload_count"] != expected_count:
        fail("UE NDC toon impact bridge binding manifest payload_count is unexpected")
    check_ndc_binding_manifest_file(report, expected_count)
    summary = report["summary"]
    evidence = summary["highest_evidence_level"]
    if evidence not in {
        "ndc_listener_asset_written",
        "ndc_api_surface_detected",
        "ndc_payload_contract_bound",
        "ndc_listener_setup_blocked",
    }:
        fail(f"UE NDC toon impact bridge evidence is too weak: {evidence}")
    if summary["payload_count"] != expected_count:
        fail("UE NDC toon impact bridge summary payload_count is unexpected")
    if evidence == "ndc_listener_asset_written":
        if report["listener_asset"]["exists"] is not True:
            fail("UE NDC toon impact bridge claims listener asset written but asset is missing")
    else:
        if not summary["primary_blocker"]:
            fail("UE NDC toon impact bridge blocker is missing primary_blocker")
    print(
        "UE NDC TOON IMPACT BRIDGE "
        f"evidence={evidence} payloads={summary['payload_count']}"
    )


def check_ue_fbx_cache_sequence_ingest_report() -> None:
    plan = load_json("fixtures/operation_plan.three_shot_vfx.sample.json")
    cache = load_json("fixtures/fbx_cache_sequence_ingest.sample.json")
    report = load_json("ue_fbx_cache_sequence_ingest.latest.json")
    if report["plan_trace_id"] != plan["trace_id"]:
        fail("UE FBX/cache sequence ingest plan_trace_id does not match operation plan trace_id")
    if report["styleboard_id"] != plan["styleboard_id"]:
        fail("UE FBX/cache sequence ingest styleboard_id does not match operation plan styleboard_id")
    if report["mode"] != "fbx_cache_sequence_ingest_probe":
        fail(f"UE FBX/cache sequence ingest mode is unexpected: {report['mode']}")
    if report["inside_unreal"] is not True:
        fail("UE FBX/cache sequence ingest report was not generated inside Unreal")
    shot = next((item for item in plan["shots"] if item["shot_id"] == cache["shot_id"]), None)
    if shot is None:
        fail("FBX/cache ingest fixture shot_id is not in the operation plan")
    target = report["target_shot"]
    if target["shot_id"] != cache["shot_id"]:
        fail("UE FBX/cache sequence ingest target shot does not match fixture shot_id")
    if target["sequence"] != cache["sequence"] or target["sequence"] != shot["sequence"]:
        fail("UE FBX/cache sequence ingest target sequence does not match fixture and plan")
    if target["frame_start"] != shot["frame_start"] or target["frame_end"] != shot["frame_end"]:
        fail("UE FBX/cache sequence ingest target frame range does not match operation plan shot")
    source_cache = report["source_cache"]
    if source_cache["cache_id"] != cache["cache_id"]:
        fail("UE FBX/cache sequence ingest cache_id does not match fixture")
    if source_cache["fixture_exists"] is not True:
        fail("UE FBX/cache sequence ingest fixture was not found")
    if len(source_cache["sha256"]) != 64:
        fail("UE FBX/cache sequence ingest source hash is missing")
    if source_cache["frame_range"] != cache["frame_range"]:
        fail("UE FBX/cache sequence ingest frame range does not match fixture")
    attempts = report["attempts"]
    capability_ids = {attempt["capability"] for attempt in attempts}
    required_capabilities = {
        "source_cache_hash",
        "preview_world_create_or_load",
        "character_proxy_actor_spawn",
        "camera_cache_actor_spawn",
        "shot_sequence_ingest_binding",
        "ingest_manifest_contract",
    }
    missing_capabilities = sorted(required_capabilities - capability_ids)
    if missing_capabilities:
        fail(f"UE FBX/cache sequence ingest report is missing capabilities: {', '.join(missing_capabilities)}")
    if report["preview_world"]["exists"] is not True:
        fail("UE FBX/cache sequence ingest did not create/load the preview world")
    actors = report["ingested_actors"]
    if actors["character_proxy"]["spawned"] is not True:
        fail("UE FBX/cache sequence ingest did not spawn the character proxy")
    if actors["camera_proxy"]["spawned"] is not True:
        fail("UE FBX/cache sequence ingest did not spawn the camera proxy")
    if len(actors["fx_attach_points"]) != len(cache["fx_attach_points"]):
        fail("UE FBX/cache sequence ingest attach-point count does not match fixture")
    binding = report["sequence_binding"]
    if binding["target_sequence"] != shot["sequence"]:
        fail("UE FBX/cache sequence ingest sequence binding target is unexpected")
    if binding["bindings_created"] is not True or binding["binding_count"] < 2:
        fail("UE FBX/cache sequence ingest did not bind both proxy actors to the shot sequence")
    if binding["source_hash_written"] is not True:
        fail("UE FBX/cache sequence ingest did not write the source hash manifest")
    if not binding["rollback_entries"]:
        fail("UE FBX/cache sequence ingest did not record rollback entries")
    summary = report["summary"]
    if summary["highest_evidence_level"] != "proxy_cache_sequence_bound":
        fail(f"UE FBX/cache sequence ingest evidence is too weak: {summary['highest_evidence_level']}")
    if summary["frames_rendered"] != 0:
        fail("UE FBX/cache sequence ingest should not claim rendered frames")
    print(
        "UE FBX/CACHE SEQUENCE INGEST OK "
        f"cache={source_cache['cache_id']} bindings={binding['binding_count']}"
    )


def source_ids() -> set[str]:
    ids: set[str] = set()
    for line in (ROOT / "source-registry.md").read_text(encoding="utf-8").splitlines():
        match = SOURCE_ID_PATTERN.match(line)
        if match:
            ids.add(match.group(1))
    return ids


def check_claim_evidence_ids(ids: set[str]) -> None:
    claims = load_json("claim-register.seed.json")["claims"]
    missing: list[str] = []
    for claim in claims:
        for evidence_id in claim["evidence_ids"]:
            if evidence_id not in ids:
                missing.append(f"{claim['claim_id']}:{evidence_id}")
    if missing:
        fail(f"missing claim evidence ids: {', '.join(missing)}")
    print(f"CLAIMS OK count={len(claims)}")


def check_candidate_source_ids(ids: set[str]) -> None:
    candidates = load_json("vfx_candidate_registry.seed.json")["candidates"]
    missing: list[str] = []
    for candidate in candidates:
        for source_id in candidate["source_ids"]:
            if source_id not in ids:
                missing.append(f"{candidate['candidate_id']}:{source_id}")
    if missing:
        fail(f"missing candidate source ids: {', '.join(missing)}")
    print(f"CANDIDATES OK count={len(candidates)}")


def check_coverage() -> None:
    corpus = "\n".join(path.read_text(encoding="utf-8") for path in all_text_files())
    for name, pattern in COVERAGE_PATTERNS.items():
        count = len(re.findall(pattern, corpus))
        if count == 0:
            fail(f"coverage pattern missing: {name}")
        print(f"COVERAGE OK {name} matches={count}")


def check_placeholders() -> None:
    offenders: list[str] = []
    for path in all_text_files():
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if PLACEHOLDER_PATTERN.search(line):
                offenders.append(f"{path.relative_to(ROOT)}:{lineno}:{line.strip()}")
    if offenders:
        fail("placeholder markers found:\n" + "\n".join(offenders))
    print("PLACEHOLDERS OK")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the toon research package.")
    parser.add_argument(
        "--no-schema",
        action="store_true",
        help="Skip JSON Schema validation; still parses JSON and runs consistency checks.",
    )
    args = parser.parse_args()

    check_required_files()
    if args.no_schema:
        load_json("asset_primitive.schema.json")
        for primitive_path in PRIMITIVE_FIXTURES:
            load_json(primitive_path)
            print(f"JSON PARSE OK {primitive_path}")
        for schema_path, data_path in SCHEMA_PAIRS:
            load_json(schema_path)
            load_json(data_path)
            print(f"JSON PARSE OK {data_path}")
    else:
        check_json_schemas()
    check_styleboard_link()
    check_operation_plan_primitives()
    check_ue_sandbox_apply_report()
    check_ue_niagara_primitive_report()
    check_ue_vfx_cache_bake_apply_report()
    check_ue_vfx_preview_capture_report()
    check_ue_niagara_template_source_report()
    check_ue_niagara_capture_diagnostics_report()
    check_ue_niagara_editor_exec_capture_report()
    check_ue_niagara_project_owned_authoring_report()
    check_ue_niagara_project_system_wrapper_report()
    check_ue_mrg_manifest_probe_report()
    check_ue_image_plate_2d_fx_report()
    check_ue_mrq_preview_render_hash_report()
    check_ue_mrq_commandline_preview_hash_report()
    check_ue_two_card_fx_library_report()
    check_ue_texture_source_2d_fx_report()
    check_ue_texture_material_adherence_report()
    check_ue_texture_material_import_report()
    check_ue_texture_card_mrq_report()
    check_ue_texture_card_layer_split_report()
    check_ue_flipbook_tile_policy_report()
    check_ue_flipbook_atlas_source_report()
    check_ue_flipbook_atlas_material_import_report()
    check_ue_flipbook_atlas_card_mrq_report()
    check_ue_flipbook_atlas_frame_index_material_report()
    check_ue_flipbook_atlas_frame_index_state_mrq_report()
    check_ue_flipbook_atlas_runtime_playback_mrq_report()
    check_ue_flipbook_atlas_sequencer_parameter_mrq_report()
    check_ue_flipbook_atlas_render_budget_report()
    check_ue_ndc_toon_impact_bridge_report()
    check_ue_fbx_cache_sequence_ingest_report()
    ids = source_ids()
    check_claim_evidence_ids(ids)
    check_candidate_source_ids(ids)
    check_markdown_local_links(markdown_link_validation_root())
    check_documented_output_hashes()
    check_documented_sha256_values_are_registered()
    check_coverage()
    check_placeholders()
    print("TOON PACKAGE VALID")
    return 0


if __name__ == "__main__":
    sys.exit(main())
