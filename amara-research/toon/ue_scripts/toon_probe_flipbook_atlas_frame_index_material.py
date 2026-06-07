"""Create S29 frame-index material-graph evidence for atlas flipbooks.

This probe upgrades S27 atlas material binding toward a frame-indexed material
graph. It does not render or verify playback. If Unreal Python cannot author
the UV graph reliably, the report records a blocked graph setup without
claiming playback or MRQ output.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_S27 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_material_import.latest.json")
DEFAULT_S28 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_card_mrq.latest.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_frame_index_material.latest.json")

FRAME_INDEX_PARAMETER = "FrameIndex"
TEXTURE_PARAMETER = "FlipbookTexture"
SCALAR_PARAMETERS = [
    "FlipbookColumns",
    "FlipbookRows",
    "FlipbookFrameCount",
    "FlipbookFPS",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s27_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_MATERIAL_IMPORT", str(DEFAULT_S27)))


def s28_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_CARD_MRQ", str(DEFAULT_S28)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_FRAME_INDEX_MATERIAL_OUTPUT", str(DEFAULT_OUTPUT)))


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def class_exists(name: str) -> bool:
    return hasattr(unreal, name)


def method_exists(class_name: str, method_name: str) -> bool:
    return class_exists(class_name) and hasattr(getattr(unreal, class_name), method_name)


def split_asset_path(asset_path: str) -> tuple[str, str]:
    directory, name = asset_path.rsplit("/", 1)
    return directory, name


def asset_path_variants(asset_path: str) -> list[str]:
    leaf = asset_path.rsplit("/", 1)[-1]
    variants = [asset_path]
    if "." not in leaf:
        variants.append(f"{asset_path}.{leaf}")
    return variants


def load_asset(asset_path: str):
    if not asset_path:
        return None
    for candidate in asset_path_variants(asset_path):
        try:
            if unreal.EditorAssetLibrary.does_asset_exist(candidate):
                asset = unreal.EditorAssetLibrary.load_asset(candidate)
                if asset is not None:
                    return asset
        except Exception:
            pass
        try:
            if hasattr(unreal, "load_asset"):
                asset = unreal.load_asset(candidate)
                if asset is not None:
                    return asset
        except Exception:
            pass
    return None


def asset_exists(asset_path: str | None) -> bool:
    if not asset_path:
        return False
    try:
        if bool(unreal.EditorAssetLibrary.does_asset_exist(asset_path)):
            return True
    except Exception:
        pass
    return load_asset(asset_path) is not None


def object_class_name(obj: Any) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_class().get_name()
    except Exception:
        return type(obj).__name__


def object_path(obj: Any) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_path_name()
    except Exception:
        return None


def ensure_directory(directory: str) -> None:
    if not unreal.EditorAssetLibrary.does_directory_exist(directory):
        unreal.EditorAssetLibrary.make_directory(directory)


def get_material_expression(material: Any, expression_class: Any, parameter_name: str):
    if material is None or not class_exists("MaterialEditingLibrary"):
        return None
    try:
        for expression in unreal.MaterialEditingLibrary.get_material_expressions(material):
            if not isinstance(expression, expression_class):
                continue
            try:
                if str(expression.get_editor_property("parameter_name")) == parameter_name:
                    return expression
            except Exception:
                continue
    except Exception:
        return None
    return None


def ensure_scalar_parameter_expression(
    material: Any,
    parameter_name: str,
    value: float,
    node_pos_x: int,
    node_pos_y: int,
):
    if not class_exists("MaterialEditingLibrary") or not class_exists("MaterialExpressionScalarParameter"):
        raise RuntimeError("MaterialExpressionScalarParameter API is unavailable.")
    expression = get_material_expression(
        material,
        unreal.MaterialExpressionScalarParameter,
        parameter_name,
    )
    if expression is None:
        expression = unreal.MaterialEditingLibrary.create_material_expression(
            material,
            unreal.MaterialExpressionScalarParameter,
            node_pos_x=node_pos_x,
            node_pos_y=node_pos_y,
        )
        expression.set_editor_property("parameter_name", parameter_name)
    try:
        expression.set_editor_property("default_value", float(value))
    except Exception:
        pass
    return expression


def create_or_load_material(path: str):
    directory, name = split_asset_path(path)
    ensure_directory(directory)
    material = load_asset(path)
    if material is None:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name,
            directory,
            unreal.Material,
            unreal.MaterialFactoryNew(),
        )
    if material is None:
        raise RuntimeError("MaterialFactoryNew returned no material.")
    try:
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    except Exception:
        pass
    try:
        material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    except Exception:
        pass
    try:
        material.set_editor_property("two_sided", True)
    except Exception:
        pass
    return material


def create_texture_sample(material: Any, texture: Any):
    if not class_exists("MaterialEditingLibrary") or not class_exists("MaterialExpressionTextureSampleParameter2D"):
        raise RuntimeError("MaterialExpressionTextureSampleParameter2D API is unavailable.")
    sample = get_material_expression(
        material,
        unreal.MaterialExpressionTextureSampleParameter2D,
        TEXTURE_PARAMETER,
    )
    if sample is None:
        sample = unreal.MaterialEditingLibrary.create_material_expression(
            material,
            unreal.MaterialExpressionTextureSampleParameter2D,
            node_pos_x=-260,
            node_pos_y=0,
        )
        sample.set_editor_property("parameter_name", TEXTURE_PARAMETER)
    if texture is not None:
        sample.set_editor_property("texture", texture)
    return sample


def connect_sample_to_material(material: Any, sample: Any) -> None:
    for property_name in ("MP_EMISSIVE_COLOR", "MP_BASE_COLOR"):
        material_property = getattr(unreal.MaterialProperty, property_name)
        try:
            unreal.MaterialEditingLibrary.disconnect_material_property(material, material_property)
        except Exception:
            pass
        unreal.MaterialEditingLibrary.connect_material_property(sample, "RGB", material_property)
    try:
        opacity_property = getattr(unreal.MaterialProperty, "MP_OPACITY")
        unreal.MaterialEditingLibrary.disconnect_material_property(material, opacity_property)
        unreal.MaterialEditingLibrary.connect_material_property(sample, "A", opacity_property)
    except Exception:
        pass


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


def try_connect_expression(source: Any, source_output: str, target: Any, target_input: str) -> None:
    if not method_exists("MaterialEditingLibrary", "connect_material_expressions"):
        raise RuntimeError("MaterialEditingLibrary.connect_material_expressions API is unavailable.")
    unreal.MaterialEditingLibrary.connect_material_expressions(
        source,
        source_output,
        target,
        target_input,
    )


def try_build_uv_graph(material: Any, sample: Any, scalar_nodes: dict[str, Any]) -> tuple[bool, list[str], str | None]:
    graph_nodes = [
        "MaterialExpressionTextureSampleParameter2D",
        "MaterialExpressionScalarParameter.FrameIndex",
    ]
    if not class_exists("MaterialExpressionCustom"):
        return False, graph_nodes, "MaterialExpressionCustom API is unavailable."
    if not class_exists("MaterialExpressionTextureCoordinate"):
        return False, graph_nodes, "MaterialExpressionTextureCoordinate API is unavailable."
    try:
        texcoord = unreal.MaterialEditingLibrary.create_material_expression(
            material,
            unreal.MaterialExpressionTextureCoordinate,
            node_pos_x=-980,
            node_pos_y=-120,
        )
        custom = unreal.MaterialEditingLibrary.create_material_expression(
            material,
            unreal.MaterialExpressionCustom,
            node_pos_x=-620,
            node_pos_y=-120,
        )
        custom.set_editor_property(
            "code",
            (
                "float safeColumns = max(FlipbookColumns, 1.0);\n"
                "float safeRows = max(FlipbookRows, 1.0);\n"
                "float safeFrame = floor(max(FrameIndex, 0.0));\n"
                "float col = fmod(safeFrame, safeColumns);\n"
                "float row = floor(safeFrame / safeColumns);\n"
                "return (UV + float2(col, row)) / float2(safeColumns, safeRows);"
            ),
        )
        try:
            custom.set_editor_property("description", "FrameIndexAtlasUV")
        except Exception:
            pass
        try:
            custom.set_editor_property(
                "inputs",
                [
                    make_custom_input("UV"),
                    make_custom_input("FrameIndex"),
                    make_custom_input("FlipbookColumns"),
                    make_custom_input("FlipbookRows"),
                ],
            )
        except Exception as exc:
            return False, graph_nodes, f"Could not create custom node inputs: {error_text(exc)}"
        output_type = getattr(unreal, "CustomMaterialOutputType", None)
        if output_type is not None and hasattr(output_type, "CMOT_FLOAT2"):
            try:
                custom.set_editor_property("output_type", output_type.CMOT_FLOAT2)
            except Exception:
                pass
        try_connect_expression(texcoord, "", custom, "UV")
        try_connect_expression(scalar_nodes[FRAME_INDEX_PARAMETER], "", custom, "FrameIndex")
        try_connect_expression(scalar_nodes["FlipbookColumns"], "", custom, "FlipbookColumns")
        try_connect_expression(scalar_nodes["FlipbookRows"], "", custom, "FlipbookRows")
        try_connect_expression(custom, "", sample, "Coordinates")
        graph_nodes.extend([
            "MaterialExpressionTextureCoordinate",
            "MaterialExpressionCustom.FrameIndexAtlasUV",
        ])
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


def create_or_load_material_instance(path: str, parent_material: Any, texture: Any, scalar_values: dict[str, float]):
    directory, name = split_asset_path(path)
    ensure_directory(directory)
    instance = load_asset(path)
    if instance is None:
        instance = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name,
            directory,
            unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew(),
        )
    if instance is None:
        raise RuntimeError("MaterialInstanceConstantFactoryNew returned no material instance.")
    try:
        instance.set_editor_property("parent", parent_material)
    except Exception:
        pass
    errors = []
    if texture is not None:
        error = set_material_texture(instance, texture)
        if error:
            errors.append(f"{TEXTURE_PARAMETER}:{error}")
    for parameter_name, value in scalar_values.items():
        error = set_material_scalar(instance, parameter_name, value)
        if error:
            errors.append(f"{parameter_name}:{error}")
    try:
        unreal.EditorAssetLibrary.save_loaded_asset(instance, only_if_is_dirty=False)
    except Exception:
        pass
    return instance, errors


def api_surface() -> dict[str, Any]:
    classes = {
        "MaterialEditingLibrary": class_exists("MaterialEditingLibrary"),
        "MaterialFactoryNew": class_exists("MaterialFactoryNew"),
        "MaterialInstanceConstantFactoryNew": class_exists("MaterialInstanceConstantFactoryNew"),
        "MaterialExpressionTextureCoordinate": class_exists("MaterialExpressionTextureCoordinate"),
        "MaterialExpressionCustom": class_exists("MaterialExpressionCustom"),
        "MaterialExpressionTextureSampleParameter2D": class_exists("MaterialExpressionTextureSampleParameter2D"),
        "MaterialExpressionScalarParameter": class_exists("MaterialExpressionScalarParameter"),
        "CustomInput": class_exists("CustomInput"),
    }
    methods = {
        "MaterialEditingLibrary.create_material_expression": method_exists("MaterialEditingLibrary", "create_material_expression"),
        "MaterialEditingLibrary.connect_material_expressions": method_exists("MaterialEditingLibrary", "connect_material_expressions"),
        "MaterialEditingLibrary.connect_material_property": method_exists("MaterialEditingLibrary", "connect_material_property"),
        "MaterialEditingLibrary.set_material_instance_scalar_parameter_value": method_exists("MaterialEditingLibrary", "set_material_instance_scalar_parameter_value"),
        "MaterialEditingLibrary.set_material_instance_texture_parameter_value": method_exists("MaterialEditingLibrary", "set_material_instance_texture_parameter_value"),
    }
    return {"classes": classes, "methods": methods}


def material_role_name(primitive_id: str) -> str:
    if primitive_id == "fx_manga_focus_burst_v1":
        return "MangaFocusBurst"
    return "SwordSlashArc"


def planned_indices(frame_count: int) -> list[int]:
    if frame_count <= 1:
        return [0, 0]
    return [0, min(1, frame_count - 1)]


def build_material_record(
    material_binding: dict[str, Any],
    texture_import: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    primitive_id = material_binding["primitive_id"]
    role = material_role_name(primitive_id)
    parent_path = f"/Game/Amara/Toon/Materials/FX2D/M_{role}2D_FrameIndex"
    instance_path = f"/Game/Amara/Toon/Materials/FX2D/MI_{role}2D_FrameIndex"
    scalar_values = dict(material_binding["scalar_parameters"])
    scalar_values[FRAME_INDEX_PARAMETER] = 0
    texture = load_asset(material_binding["texture_asset_path"])
    source_instance = load_asset(material_binding["material_instance_path"])

    graph_error = None
    instance_errors: list[str] = []
    uv_graph_created = False
    graph_nodes: list[str] = []
    parent_material = None
    frame_instance = None
    try:
        parent_material = create_or_load_material(parent_path)
        sample = create_texture_sample(parent_material, texture)
        connect_sample_to_material(parent_material, sample)
        scalar_nodes: dict[str, Any] = {}
        for index, parameter_name in enumerate(SCALAR_PARAMETERS + [FRAME_INDEX_PARAMETER]):
            scalar_nodes[parameter_name] = ensure_scalar_parameter_expression(
                parent_material,
                parameter_name,
                float(scalar_values[parameter_name]),
                -880,
                80 + index * 90,
            )
        uv_graph_created, graph_nodes, graph_error = try_build_uv_graph(parent_material, sample, scalar_nodes)
        try:
            unreal.MaterialEditingLibrary.layout_material_expressions(parent_material)
        except Exception:
            pass
        try:
            unreal.MaterialEditingLibrary.recompile_material(parent_material)
        except Exception:
            pass
        try:
            unreal.EditorAssetLibrary.save_loaded_asset(parent_material, only_if_is_dirty=False)
        except Exception:
            pass
        frame_instance, instance_errors = create_or_load_material_instance(
            instance_path,
            parent_material,
            texture,
            scalar_values,
        )
    except Exception as exc:
        graph_error = error_text(exc)

    material_exists = asset_exists(parent_path)
    instance_exists = asset_exists(instance_path)
    texture_exists = asset_exists(material_binding["texture_asset_path"])
    graph_bound = bool(uv_graph_created and material_exists and instance_exists and texture_exists)
    parameter_bound = bool(instance_exists and not instance_errors)
    blocker = None
    if not graph_bound:
        blocker = graph_error or "Frame-index UV graph did not bind."
    if instance_errors:
        blocker = "; ".join(instance_errors) if blocker is None else blocker + "; " + "; ".join(instance_errors)

    record = {
        "binding_id": f"frameidx_{primitive_id}",
        "primitive_id": primitive_id,
        "atlas_id": material_binding["atlas_id"],
        "source_texture_id": material_binding["source_texture_id"],
        "source_sha256": texture_import["source_sha256"],
        "source_atlas_path": texture_import["source_atlas_path"],
        "source_image_metadata": texture_import["source_image_metadata"],
        "texture_asset_path": material_binding["texture_asset_path"],
        "texture_asset_exists": texture_exists,
        "source_material_instance_path": material_binding["material_instance_path"],
        "source_material_instance_exists": source_instance is not None or asset_exists(material_binding["material_instance_path"]),
        "frame_index_parent_material_path": parent_path,
        "frame_index_parent_material_exists": material_exists,
        "frame_index_parent_material_object_path": object_path(parent_material),
        "frame_index_parent_material_class": object_class_name(parent_material),
        "frame_index_material_instance_path": instance_path,
        "frame_index_material_instance_exists": instance_exists,
        "frame_index_material_instance_object_path": object_path(frame_instance),
        "frame_index_material_instance_class": object_class_name(frame_instance),
        "texture_parameter": TEXTURE_PARAMETER,
        "frame_index_parameter": FRAME_INDEX_PARAMETER,
        "scalar_parameters": scalar_values,
        "frame_indices_planned": planned_indices(int(material_binding["scalar_parameters"]["FlipbookFrameCount"])),
        "uv_graph_created": graph_bound,
        "frame_index_parameter_bound": parameter_bound,
        "tile_grid_parameter_bound": parameter_bound,
        "material_bound_in_ue": graph_bound and parameter_bound,
        "graph_status": "frame_index_uv_graph_bound" if graph_bound else "frame_index_uv_graph_blocked",
        "graph_nodes": graph_nodes,
        "playback_verified": False,
        "frames_rendered": 0,
        "mrq_output": False,
        "blocker": blocker,
        "error": blocker,
    }
    attempt = {
        "binding_id": record["binding_id"],
        "primitive_id": primitive_id,
        "frame_index_parent_material_exists": material_exists,
        "frame_index_material_instance_exists": instance_exists,
        "uv_graph_created": record["uv_graph_created"],
        "frame_index_parameter_bound": parameter_bound,
        "graph_status": record["graph_status"],
        "blocker": blocker,
    }
    return record, attempt


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s27 = load_json(s27_path())
    s28 = load_json(s28_path())
    material_by_primitive = {
        item["primitive_id"]: item
        for item in s27["material_bindings"]
    }
    texture_by_primitive = {
        item["primitive_id"]: item
        for item in s27["texture_imports"]
    }

    frame_index_materials = []
    attempts = []
    for primitive_id in ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"]:
        record, attempt = build_material_record(
            material_by_primitive[primitive_id],
            texture_by_primitive[primitive_id],
        )
        frame_index_materials.append(record)
        attempts.append(attempt)

    graph_count = sum(1 for item in frame_index_materials if item["uv_graph_created"])
    parameter_count = sum(1 for item in frame_index_materials if item["frame_index_parameter_bound"])
    blocker = next((item["blocker"] for item in frame_index_materials if item["blocker"]), None)
    evidence = (
        "ue_flipbook_atlas_frame_index_material_graph_bound"
        if graph_count == len(frame_index_materials) and parameter_count == len(frame_index_materials)
        else "ue_flipbook_atlas_frame_index_material_graph_blocked"
    )
    boundary = (
        "Frame-index atlas material graph setup only; does not prove "
        "flipbook playback, rendered frame-index animation, runtime Data "
        "Channel receipt, visible Niagara, true render layers, AOV output, "
        "production compositing quality, or final toon quality."
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_frame_index_material_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s27_flipbook_atlas_material_import": {
                "path": str(s27_path()).replace("\\", "/"),
                "exists": True,
                "evidence_level": s27["summary"]["highest_evidence_level"],
                "texture_imports_created": s27["summary"]["texture_imports_created"],
                "materials_bound_in_ue": s27["summary"]["materials_bound_in_ue"],
                "atlas_parameter_binding_count": s27["summary"]["atlas_parameter_binding_count"],
                "playback_verified": s27["summary"]["playback_verified"],
                "frames_rendered": s27["summary"]["frames_rendered"],
                "mrq_frames_rendered": s27["summary"]["mrq_frames_rendered"],
                "atlas_sha256_values": [
                    item["source_sha256"]
                    for item in s27["texture_imports"]
                ],
            },
            "s28_flipbook_atlas_card_mrq": {
                "path": str(s28_path()).replace("\\", "/"),
                "exists": True,
                "evidence_level": s28["summary"]["highest_evidence_level"],
                "frames_rendered": s28["summary"]["frames_rendered"],
                "mrq_frames_rendered": s28["summary"]["mrq_frames_rendered"],
                "visible_card_count": s28["summary"]["visible_card_count"],
                "playback_verified": s28["summary"]["playback_verified"],
                "frame_index_driven": s28["summary"]["frame_index_driven"],
                "output_hash_values": [
                    item["sha256"]
                    for item in s28["outputs"]["files"]
                ],
            },
        },
        "api_surface": api_surface(),
        "frame_index_materials": frame_index_materials,
        "attempts": attempts,
        "summary": {
            "highest_evidence_level": evidence,
            "frame_index_material_count": len(frame_index_materials),
            "frame_index_graph_bound_count": graph_count,
            "frame_index_parameter_binding_count": parameter_count,
            "playback_verified": False,
            "frames_rendered": 0,
            "mrq_frames_rendered": 0,
            "boundary": boundary,
            "primary_blocker": None if evidence.endswith("_graph_bound") else blocker,
        },
        "remaining_gates": [
            "Render two or more MRQ frames while changing FrameIndex.",
            "Verify per-frame output hash or pixel deltas before claiming playback.",
            "Promote verified playback into a true beauty/debug render-layer or AOV gate.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara S29 frame-index material probe wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
