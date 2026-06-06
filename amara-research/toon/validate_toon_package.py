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
    "ue_ndc_toon_impact_bridge.schema.json",
    "ue_ndc_toon_impact_bridge.latest.json",
    "ue_fbx_cache_sequence_ingest.schema.json",
    "ue_fbx_cache_sequence_ingest.latest.json",
    "vfx_candidate_registry.schema.json",
    "vfx_candidate_registry.seed.json",
    "probe_local_ue_environment.py",
    "scripts/toon_generate_texture_source_2d_fx.py",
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
    missing = [path for path in REQUIRED_FILES if not (ROOT / path).is_file()]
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
