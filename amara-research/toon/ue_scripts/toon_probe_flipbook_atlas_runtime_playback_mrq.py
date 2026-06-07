"""Create the S31 runtime playback MRQ setup.

This probe turns the S29 frame-index atlas materials into runtime time-driven
materials, applies them to two 2D cards, and writes setup evidence. The
command-line MRQ executor renders frames 0..2 in one job and augments the
report with PNG/hash/pixel evidence.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
from pathlib import Path
from typing import Any

import unreal


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.append(str(SCRIPT_DIR))

import toon_probe_flipbook_atlas_frame_index_state_mrq as s30  # noqa: E402


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_S29 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_frame_index_material.latest.json")
DEFAULT_S30 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_frame_index_state_mrq.latest.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_runtime_playback_mrq.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s31")

PREVIEW_DIR = "/Game/Amara/Toon/Preview"
PREVIEW_WORLD_PATH = f"{PREVIEW_DIR}/LV_FlipbookAtlasRuntimePlaybackMRQProbe"
SEQUENCE_DIR = "/Game/Amara/Toon/Sequencer"
SEQUENCE_NAME = "LS_S31_FlipbookAtlasRuntimePlaybackMRQProbe"
SEQUENCE_PATH = f"{SEQUENCE_DIR}/{SEQUENCE_NAME}"
CAMERA_ACTOR_LABEL = "Amara_Toon_S31_RenderCam"
MATERIAL_DIR = "/Game/Amara/Toon/Materials/FX2D"
TEXTURE_PARAMETER = "FlipbookTexture"
RUNTIME_FRAME_INDEX_SOURCE = "material_time_node_runtime_playback"
RUNTIME_PLAYBACK_FPS = 24

TARGET_PRIMITIVE_IDS = [
    "fx_manga_focus_burst_v1",
    "fx_sword_slash_arc_v1",
]

CARD_SPECS = [
    {
        "primitive_id": "fx_manga_focus_burst_v1",
        "card_id": "runtime_focus_burst_card",
        "actor_label": "Amara_Toon_S31_FocusBurst_RuntimePlaybackCard",
        "location": {"x": 0.0, "y": -135.0, "z": 180.0},
        "rotation": {"pitch": 0.0, "yaw": 0.0, "roll": 0.0},
        "scale": {"x": 2.6, "y": 1.35, "z": 1.0},
        "color_region": "cyan_focus",
    },
    {
        "primitive_id": "fx_sword_slash_arc_v1",
        "card_id": "runtime_sword_slash_card",
        "actor_label": "Amara_Toon_S31_SwordSlash_RuntimePlaybackCard",
        "location": {"x": 0.0, "y": 135.0, "z": 180.0},
        "rotation": {"pitch": 0.0, "yaw": -34.0, "roll": 0.0},
        "scale": {"x": 3.15, "y": 0.42, "z": 1.0},
        "color_region": "magenta_slash",
    },
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s29_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_FRAME_INDEX_MATERIAL", str(DEFAULT_S29)))


def s30_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_FRAME_INDEX_STATE_MRQ", str(DEFAULT_S30)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_RUNTIME_PLAYBACK_MRQ_OUTPUT", str(DEFAULT_OUTPUT)))


def output_root() -> Path:
    return Path(os.environ.get("AMARA_TOON_S31_OUTPUT_ROOT", str(OUTPUT_ROOT)))


def output_manifest(root: Path) -> Path:
    return root / "s31_runtime_playback_mrq_manifest.json"


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def class_exists(name: str) -> bool:
    return hasattr(unreal, name)


def method_exists(class_name: str, method_name: str) -> bool:
    return class_exists(class_name) and hasattr(getattr(unreal, class_name), method_name)


def split_asset_path(asset_path: str) -> tuple[str, str]:
    directory, name = asset_path.rsplit("/", 1)
    return directory, name


def runtime_role(frame_index_path: str) -> str:
    leaf = frame_index_path.rsplit("/", 1)[-1]
    if leaf.startswith("MI_"):
        leaf = leaf[3:]
    if leaf.startswith("M_"):
        leaf = leaf[2:]
    return leaf.replace("_FrameIndex", "_RuntimePlayback")


def runtime_parent_path(frame_index_path: str) -> str:
    role = runtime_role(frame_index_path)
    return f"{MATERIAL_DIR}/M_{role}"


def runtime_instance_path(frame_index_path: str) -> str:
    role = runtime_role(frame_index_path)
    return f"{MATERIAL_DIR}/MI_{role}"


def load_asset(asset_path: str):
    return s30.load_asset(asset_path)


def asset_exists(asset_path: str | None) -> bool:
    return s30.asset_exists(asset_path)


def ensure_directory(directory: str) -> None:
    s30.ensure_directory(directory)


def make_custom_input(name: str):
    input_type = getattr(unreal, "CustomInput", None)
    if input_type is None:
        raise RuntimeError("CustomInput API is unavailable.")
    custom_input = input_type()
    try:
        custom_input.set_editor_property("input_name", name)
    except Exception:
        custom_input.input_name = name
    return custom_input


def connect_expression(source: Any, source_output: str, target: Any, target_input: str) -> None:
    unreal.MaterialEditingLibrary.connect_material_expressions(
        source,
        source_output,
        target,
        target_input,
    )


def create_scalar_parameter(material: Any, name: str, default_value: float, x: int, y: int):
    expression = unreal.MaterialEditingLibrary.create_material_expression(
        material,
        unreal.MaterialExpressionScalarParameter,
        node_pos_x=x,
        node_pos_y=y,
    )
    try:
        expression.set_editor_property("parameter_name", name)
    except Exception:
        expression.parameter_name = name
    try:
        expression.set_editor_property("default_value", float(default_value))
    except Exception:
        expression.default_value = float(default_value)
    return expression


def create_texture_sample(material: Any, texture: Any):
    sample = unreal.MaterialEditingLibrary.create_material_expression(
        material,
        unreal.MaterialExpressionTextureSampleParameter2D,
        node_pos_x=-240,
        node_pos_y=-120,
    )
    try:
        sample.set_editor_property("parameter_name", TEXTURE_PARAMETER)
    except Exception:
        sample.parameter_name = TEXTURE_PARAMETER
    if texture is not None:
        try:
            sample.set_editor_property("texture", texture)
        except Exception:
            sample.texture = texture
    return sample


def configure_material_basics(material: Any, sample: Any) -> None:
    try:
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    except Exception:
        pass
    try:
        material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    except Exception:
        pass
    try:
        material_property = getattr(unreal.MaterialProperty, "MP_EMISSIVE_COLOR")
        unreal.MaterialEditingLibrary.disconnect_material_property(material, material_property)
        unreal.MaterialEditingLibrary.connect_material_property(sample, "RGB", material_property)
    except Exception:
        pass
    try:
        opacity_property = getattr(unreal.MaterialProperty, "MP_OPACITY")
        unreal.MaterialEditingLibrary.disconnect_material_property(material, opacity_property)
        unreal.MaterialEditingLibrary.connect_material_property(sample, "A", opacity_property)
    except Exception:
        pass


def build_runtime_uv_graph(material: Any, sample: Any, scalar_nodes: dict[str, Any]) -> tuple[bool, list[str], str | None]:
    graph_nodes = [
        "MaterialExpressionTextureSampleParameter2D",
        "MaterialExpressionTime",
        "MaterialExpressionCustom.RuntimeFrameIndexAtlasUV",
    ]
    try:
        texcoord = unreal.MaterialEditingLibrary.create_material_expression(
            material,
            unreal.MaterialExpressionTextureCoordinate,
            node_pos_x=-1040,
            node_pos_y=-120,
        )
        time_node = unreal.MaterialEditingLibrary.create_material_expression(
            material,
            unreal.MaterialExpressionTime,
            node_pos_x=-1040,
            node_pos_y=80,
        )
        custom = unreal.MaterialEditingLibrary.create_material_expression(
            material,
            unreal.MaterialExpressionCustom,
            node_pos_x=-640,
            node_pos_y=-120,
        )
        custom.set_editor_property(
            "code",
            (
                "float safeColumns = max(FlipbookColumns, 1.0);\n"
                "float safeRows = max(FlipbookRows, 1.0);\n"
                "float safeFrameCount = max(FlipbookFrameCount, 1.0);\n"
                "float safeFrame = floor(fmod(max(PlaybackTime, 0.0) * max(FlipbookFPS, 1.0), safeFrameCount));\n"
                "float col = fmod(safeFrame, safeColumns);\n"
                "float row = floor(safeFrame / safeColumns);\n"
                "return (UV + float2(col, row)) / float2(safeColumns, safeRows);"
            ),
        )
        try:
            custom.set_editor_property("description", "RuntimeFrameIndexAtlasUV")
        except Exception:
            pass
        custom.set_editor_property(
            "inputs",
            [
                make_custom_input("UV"),
                make_custom_input("PlaybackTime"),
                make_custom_input("FlipbookFPS"),
                make_custom_input("FlipbookFrameCount"),
                make_custom_input("FlipbookColumns"),
                make_custom_input("FlipbookRows"),
            ],
        )
        output_type = getattr(unreal, "CustomMaterialOutputType", None)
        if output_type is not None and hasattr(output_type, "CMOT_FLOAT2"):
            try:
                custom.set_editor_property("output_type", output_type.CMOT_FLOAT2)
            except Exception:
                pass
        connect_expression(texcoord, "", custom, "UV")
        connect_expression(time_node, "", custom, "PlaybackTime")
        connect_expression(scalar_nodes["FlipbookFPS"], "", custom, "FlipbookFPS")
        connect_expression(scalar_nodes["FlipbookFrameCount"], "", custom, "FlipbookFrameCount")
        connect_expression(scalar_nodes["FlipbookColumns"], "", custom, "FlipbookColumns")
        connect_expression(scalar_nodes["FlipbookRows"], "", custom, "FlipbookRows")
        connect_expression(custom, "", sample, "Coordinates")
        graph_nodes.append("MaterialExpressionTextureCoordinate")
        return True, graph_nodes, None
    except Exception as exc:
        return False, graph_nodes, error_text(exc)


def set_material_scalar(instance: Any, parameter_name: str, value: float) -> str | None:
    try:
        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
            instance,
            parameter_name,
            float(value),
        )
        return None
    except Exception as exc:
        first_error = error_text(exc)
    try:
        instance.set_scalar_parameter_value_editor_only(parameter_name, float(value))
        return None
    except Exception as exc:
        return f"{first_error}; fallback={error_text(exc)}"


def set_material_texture(instance: Any, texture: Any) -> str | None:
    try:
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(
            instance,
            TEXTURE_PARAMETER,
            texture,
        )
        return None
    except Exception as exc:
        first_error = error_text(exc)
    try:
        instance.set_texture_parameter_value_editor_only(TEXTURE_PARAMETER, texture)
        return None
    except Exception as exc:
        return f"{first_error}; fallback={error_text(exc)}"


def create_runtime_material(binding: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    parent_path = runtime_parent_path(binding["frame_index_parent_material_path"])
    instance_path = runtime_instance_path(binding["frame_index_material_instance_path"])
    texture = load_asset(binding["texture_asset_path"])
    scalar_values = {
        "FlipbookColumns": binding["scalar_parameters"]["FlipbookColumns"],
        "FlipbookRows": binding["scalar_parameters"]["FlipbookRows"],
        "FlipbookFrameCount": binding["scalar_parameters"]["FlipbookFrameCount"],
        "FlipbookFPS": RUNTIME_PLAYBACK_FPS,
    }
    material_report = {
        "primitive_id": binding["primitive_id"],
        "source_frame_index_material_instance_path": binding["frame_index_material_instance_path"],
        "runtime_parent_material_path": parent_path,
        "runtime_material_instance_path": instance_path,
        "runtime_material_exists": False,
        "runtime_material_bound_in_ue": False,
        "material_applied_to_card": False,
        "time_driven_frame_index_graph": False,
        "graph_nodes": [],
        "scalar_parameters": scalar_values,
        "blocker": None,
        "error": None,
    }
    api_used = [
        "MaterialFactoryNew",
        "MaterialExpressionTime",
        "MaterialExpressionCustom",
        "MaterialEditingLibrary.connect_material_expressions",
    ]
    try:
        ensure_directory(MATERIAL_DIR)
        parent_dir, parent_name = split_asset_path(parent_path)
        if asset_exists(parent_path):
            unreal.EditorAssetLibrary.delete_asset(parent_path)
        parent = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            parent_name,
            parent_dir,
            unreal.Material,
            unreal.MaterialFactoryNew(),
        )
        if parent is None:
            raise RuntimeError("MaterialFactoryNew returned no parent material.")
        sample = create_texture_sample(parent, texture)
        scalar_nodes = {
            name: create_scalar_parameter(parent, name, value, -960, -20 + (index * 120))
            for index, (name, value) in enumerate(scalar_values.items())
        }
        uv_ok, graph_nodes, blocker = build_runtime_uv_graph(parent, sample, scalar_nodes)
        configure_material_basics(parent, sample)
        try:
            unreal.MaterialEditingLibrary.layout_material_expressions(parent)
        except Exception:
            pass
        try:
            unreal.MaterialEditingLibrary.recompile_material(parent)
        except Exception:
            pass
        unreal.EditorAssetLibrary.save_loaded_asset(parent, only_if_is_dirty=False)

        instance_dir, instance_name = split_asset_path(instance_path)
        if asset_exists(instance_path):
            unreal.EditorAssetLibrary.delete_asset(instance_path)
        instance = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            instance_name,
            instance_dir,
            unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew(),
        )
        if instance is None:
            raise RuntimeError("MaterialInstanceConstantFactoryNew returned no material instance.")
        try:
            instance.set_editor_property("parent", parent)
        except Exception:
            pass
        errors = []
        if texture is not None:
            error = set_material_texture(instance, texture)
            if error:
                errors.append(f"{TEXTURE_PARAMETER}:{error}")
        for name, value in scalar_values.items():
            error = set_material_scalar(instance, name, value)
            if error:
                errors.append(f"{name}:{error}")
        unreal.EditorAssetLibrary.save_loaded_asset(instance, only_if_is_dirty=False)
        material_report.update({
            "runtime_material_exists": asset_exists(instance_path),
            "runtime_material_bound_in_ue": not errors and asset_exists(instance_path),
            "time_driven_frame_index_graph": uv_ok,
            "graph_nodes": graph_nodes,
            "blocker": blocker or ("; ".join(errors) if errors else None),
        })
    except Exception as exc:
        material_report["error"] = error_text(exc)
        material_report["blocker"] = material_report["error"]
    return material_report, s30.make_attempt(
        f"s31_002_runtime_material_{binding['primitive_id']}",
        "flipbook_atlas_runtime_material_graph_build",
        "succeeded" if material_report["runtime_material_bound_in_ue"] and material_report["time_driven_frame_index_graph"] else "failed",
        "runtime_time_driven_atlas_material_graph" if material_report["runtime_material_bound_in_ue"] and material_report["time_driven_frame_index_graph"] else "api_call_failed",
        api_used,
        instance_path,
        material_report,
        material_report["blocker"],
    )


def runtime_binding_for_card(material_report: dict[str, Any], s29_binding: dict[str, Any]) -> dict[str, Any]:
    return {
        "primitive_id": material_report["primitive_id"],
        "source_texture_id": s29_binding["source_texture_id"],
        "frame_index_parent_material_path": material_report["runtime_parent_material_path"],
        "frame_index_material_instance_path": material_report["runtime_material_instance_path"],
        "frame_index_parameter": "RuntimeTime",
        "scalar_parameters": material_report["scalar_parameters"],
    }


def patch_s30_globals() -> None:
    s30.PREVIEW_WORLD_PATH = PREVIEW_WORLD_PATH
    s30.SEQUENCE_NAME = SEQUENCE_NAME
    s30.SEQUENCE_PATH = SEQUENCE_PATH
    s30.CAMERA_ACTOR_LABEL = CAMERA_ACTOR_LABEL
    s30.CARD_SPECS = CARD_SPECS


def build_report() -> dict[str, Any]:
    patch_s30_globals()
    plan = load_json(plan_path())
    s29 = load_json(s29_path())
    s30_report = load_json(s30_path())
    attempts: list[dict[str, Any]] = []
    root = output_root()
    render_level, level_attempt = s30.ensure_preview_world()
    attempts.append(level_attempt)
    s30.destroy_probe_actors()
    mesh, mesh_path = s30.load_plane_mesh()
    camera, camera_report = s30.spawn_camera()
    s29_by_primitive = s30.frame_index_material_by_primitive(s29)

    runtime_materials = []
    runtime_by_primitive: dict[str, dict[str, Any]] = {}
    for primitive_id in TARGET_PRIMITIVE_IDS:
        material_report, attempt = create_runtime_material(s29_by_primitive[primitive_id])
        runtime_materials.append(material_report)
        runtime_by_primitive[primitive_id] = runtime_binding_for_card(
            material_report,
            s29_by_primitive[primitive_id],
        )
        attempts.append(attempt)

    card_actor_pairs: list[tuple[Any, dict[str, Any]]] = []
    for spec in CARD_SPECS:
        operation = s30.operation_by_primitive(plan, spec["primitive_id"])
        actor, card = s30.spawn_card_actor(
            spec,
            operation,
            runtime_by_primitive[spec["primitive_id"]],
            mesh,
            mesh_path,
        )
        for material_report in runtime_materials:
            if material_report["primitive_id"] == spec["primitive_id"]:
                material_report["material_applied_to_card"] = bool(card["material_applied_to_card"])
        card_actor_pairs.append((actor, card))
        attempts.append(s30.make_attempt(
            f"s31_003_card_{spec['card_id']}",
            "flipbook_atlas_runtime_playback_card_spawn_and_material_apply",
            "succeeded" if card["material_applied_to_card"] else "failed",
            "runtime_material_instance_applied_to_card" if card["material_applied_to_card"] else "api_call_failed",
            ["EditorLevelLibrary.spawn_actor_from_class", "StaticMeshComponent.set_material"],
            card["frame_index_material_instance_path"],
            card,
            None if card["material_applied_to_card"] else "Card actor, mesh, or runtime material instance was unavailable.",
        ))
    sequence_report, sequence_attempt = s30.create_render_sequence(card_actor_pairs, camera)
    sequence_report["frame_start"] = 0
    sequence_report["frame_end"] = 3
    sequence_report["runtime_material_card_count"] = sum(1 for _actor, card in card_actor_pairs if card.get("material_applied_to_card"))
    sequence_report["frame_index_source"] = RUNTIME_FRAME_INDEX_SOURCE
    attempts.append(sequence_attempt)
    try:
        unreal.EditorLevelLibrary.save_current_level()
    except Exception:
        pass

    s29_summary = s29["summary"]
    s30_summary = s30_report["summary"]
    boundary = (
        "Runtime time-driven atlas playback MRQ setup only; does not prove "
        "Sequencer-driven parameter animation, runtime Data Channel receipt, "
        "visible Niagara, true render layers, AOV output, production "
        "compositing quality, or final toon quality."
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_runtime_playback_mrq_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": TARGET_PRIMITIVE_IDS,
        "source_reports": {
            "s29_flipbook_atlas_frame_index_material": {
                "path": str(s29_path()).replace("\\", "/"),
                "exists": True,
                "evidence_level": s29_summary["highest_evidence_level"],
                "frame_index_material_count": s29_summary["frame_index_material_count"],
                "frame_index_graph_bound_count": s29_summary["frame_index_graph_bound_count"],
                "frame_index_parameter_binding_count": s29_summary["frame_index_parameter_binding_count"],
                "playback_verified": s29_summary["playback_verified"],
                "frames_rendered": s29_summary["frames_rendered"],
                "mrq_frames_rendered": s29_summary["mrq_frames_rendered"],
            },
            "s30_flipbook_atlas_frame_index_state_mrq": {
                "path": str(s30_path()).replace("\\", "/"),
                "exists": True,
                "evidence_level": s30_summary["highest_evidence_level"],
                "frames_rendered": s30_summary["frames_rendered"],
                "mrq_frames_rendered": s30_summary["mrq_frames_rendered"],
                "unique_output_hash_count": s30_summary["unique_output_hash_count"],
                "frame_index_state_delta_verified": s30_summary["frame_index_state_delta_verified"],
                "playback_verified": s30_summary["playback_verified"],
                "sequencer_animation_verified": s30_summary["sequencer_animation_verified"],
                "render_layer_aov_output": s30_summary["render_layer_aov_output"],
            },
        },
        "render_level": render_level,
        "render_sequence": sequence_report,
        "camera": camera_report,
        "cards": [card for _actor, card in card_actor_pairs],
        "api_surface": {
            "classes": {
                "MaterialExpressionTime": class_exists("MaterialExpressionTime"),
                "MaterialExpressionCustom": class_exists("MaterialExpressionCustom"),
                "MaterialExpressionTextureCoordinate": class_exists("MaterialExpressionTextureCoordinate"),
                "MaterialExpressionTextureSampleParameter2D": class_exists("MaterialExpressionTextureSampleParameter2D"),
                "MaterialExpressionScalarParameter": class_exists("MaterialExpressionScalarParameter"),
            },
            "methods": {
                "MaterialEditingLibrary.create_material_expression": method_exists("MaterialEditingLibrary", "create_material_expression"),
                "MaterialEditingLibrary.connect_material_expressions": method_exists("MaterialEditingLibrary", "connect_material_expressions"),
                "MaterialEditingLibrary.set_material_instance_scalar_parameter_value": method_exists("MaterialEditingLibrary", "set_material_instance_scalar_parameter_value"),
                "MaterialEditingLibrary.set_material_instance_texture_parameter_value": method_exists("MaterialEditingLibrary", "set_material_instance_texture_parameter_value"),
            },
        },
        "runtime_playback_materials": runtime_materials,
        "commandline_job": {
            "executor_class": "AmaraToonS31RuntimePlaybackMRQExecutor",
            "map": PREVIEW_WORLD_PATH,
            "sequence": f"{SEQUENCE_PATH}.{SEQUENCE_NAME}",
            "output_directory": str(root).replace("\\", "/"),
            "file_name_format": "s31_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "settings": [],
            "job_created": False,
            "render_requested": False,
            "executor_finished": False,
            "executor_success": None,
            "single_mrq_job": True,
            "frame_range": {"start": 0, "end": 3},
            "error": None,
        },
        "outputs": {
            "output_root": str(root).replace("\\", "/"),
            "manifest_path": str(output_manifest(root)).replace("\\", "/"),
            "files": [],
        },
        "playback_analysis": {
            "frame_index_source": RUNTIME_FRAME_INDEX_SOURCE,
            "sequence_display_rate": 24,
            "runtime_playback_fps": RUNTIME_PLAYBACK_FPS,
            "frame_index_values": [],
            "hash_delta_verified": False,
            "pixel_delta_verified": False,
            "single_mrq_job_verified": False,
            "unique_output_hash_count": 0,
        },
        "attempts": attempts,
        "summary": {
            "highest_evidence_level": "flipbook_atlas_runtime_playback_mrq_render_blocked",
            "frames_rendered": 0,
            "mrq_frames_rendered": 0,
            "output_hash_count": 0,
            "unique_output_hash_count": 0,
            "visible_card_count": 0,
            "runtime_playback_verified": False,
            "single_mrq_job_verified": False,
            "sequencer_animation_verified": False,
            "render_layer_aov_output": False,
            "boundary": boundary,
            "primary_blocker": "S31 command-line MRQ executor has not run yet.",
        },
        "remaining_gates": [
            "Run the S31 command-line MRQ executor and record at least two unique runtime playback outputs.",
            "Promote verified runtime playback into true beauty/debug render-layer or AOV output.",
            "Repeat with Data Channel impact or project-owned visible Niagara.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara S31 runtime playback MRQ setup wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
