"""Import S26 atlas PNG sources and bind flipbook material parameters.

Run with UnrealEditor-Cmd or UnrealEditor using -ExecutePythonScript. This S27
probe consumes the S26 flipbook atlas source report, imports or loads the atlas
Texture2D assets, creates material instances, and binds texture/scalar
parameters. It does not render frames, drive playback, use Flipbook Baker, or
claim final toon quality.
"""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_ATLAS_SOURCE = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_source.latest.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_material_import.latest.json")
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


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_MATERIAL_IMPORT_OUTPUT", str(DEFAULT_OUTPUT)))


def atlas_source_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_FLIPBOOK_ATLAS_SOURCE", str(DEFAULT_ATLAS_SOURCE)))


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def class_exists(name: str) -> bool:
    return hasattr(unreal, name)


def method_exists(class_name: str, method_name: str) -> bool:
    return class_exists(class_name) and hasattr(getattr(unreal, class_name), method_name)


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


def split_asset_path(asset_path: str) -> tuple[str, str]:
    directory, _, name = asset_path.rpartition("/")
    if not directory or not name:
        raise ValueError(f"Invalid UE asset path: {asset_path}")
    return directory, name


def parent_material_path(material_instance_path: str) -> str:
    directory, name = split_asset_path(material_instance_path)
    if name.startswith("MI_"):
        return f"{directory}/M_{name[3:]}"
    return f"{directory}/M_{name}_Parent"


def role_name(primitive_id: str) -> str:
    if primitive_id == "fx_manga_focus_burst_v1":
        return "MangaFocusBurst"
    if primitive_id == "fx_sword_slash_arc_v1":
        return "SwordSlashArc"
    raise ValueError(f"Unsupported primitive_id: {primitive_id}")


def texture_role_name(primitive_id: str) -> str:
    if primitive_id == "fx_manga_focus_burst_v1":
        return "FocusBurst"
    if primitive_id == "fx_sword_slash_arc_v1":
        return "SwordSlashArc"
    raise ValueError(f"Unsupported primitive_id: {primitive_id}")


def scalar_parameters(atlas: dict[str, Any]) -> dict[str, int]:
    return {
        "FlipbookColumns": int(atlas["tile_grid"]["columns"]),
        "FlipbookRows": int(atlas["tile_grid"]["rows"]),
        "FlipbookFrameCount": int(atlas["planned_frame_count"]),
        "FlipbookFPS": int(atlas["planned_fps"]),
    }


def binding_from_atlas(atlas: dict[str, Any]) -> dict[str, Any]:
    primitive_id = atlas["primitive_id"]
    material_role = role_name(primitive_id)
    texture_role = texture_role_name(primitive_id)
    atlas_output = atlas["output_file"]
    return {
        "binding_id": f"atlasbind_{primitive_id}",
        "atlas_id": atlas["atlas_id"],
        "primitive_id": primitive_id,
        "source_texture_id": atlas["source_texture_id"],
        "source_policy": "project_owned_s20_source_derived",
        "source_atlas_path": atlas_output["path"],
        "source_sha256": atlas_output["sha256"],
        "source_image_metadata": copy.deepcopy(atlas_output["image_metadata"]),
        "tile_grid": copy.deepcopy(atlas["tile_grid"]),
        "tile_size": copy.deepcopy(atlas["tile_size"]),
        "planned_frame_count": atlas["planned_frame_count"],
        "planned_fps": atlas["planned_fps"],
        "texture_asset_path": f"/Game/Amara/Toon/Textures/FX/Flipbooks/TX_{texture_role}_Atlas",
        "material_instance_path": f"/Game/Amara/Toon/Materials/FX2D/MI_{material_role}2D_Flipbook",
        "texture_parameter": TEXTURE_PARAMETER,
        "scalar_parameters": scalar_parameters(atlas),
    }


def check_source_file(binding: dict[str, Any]) -> str | None:
    source_path = Path(binding["source_atlas_path"])
    if not source_path.is_file():
        return f"Source atlas file missing: {source_path}"
    digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
    if digest != binding["source_sha256"]:
        return f"Source atlas hash mismatch: {source_path} {digest}"
    return None


def source_fields(binding: dict[str, Any]) -> dict[str, Any]:
    return {
        "binding_id": binding["binding_id"],
        "atlas_id": binding["atlas_id"],
        "primitive_id": binding["primitive_id"],
        "source_texture_id": binding["source_texture_id"],
        "source_policy": "project_owned_s20_source_derived",
        "source_atlas_path": binding["source_atlas_path"],
        "source_sha256": binding["source_sha256"],
        "source_image_metadata": copy.deepcopy(binding["source_image_metadata"]),
        "tile_grid": copy.deepcopy(binding["tile_grid"]),
        "tile_size": copy.deepcopy(binding["tile_size"]),
        "planned_frame_count": binding["planned_frame_count"],
        "planned_fps": binding["planned_fps"],
        "texture_asset_path": binding["texture_asset_path"],
        "material_instance_path": binding["material_instance_path"],
        "texture_parameter": binding["texture_parameter"],
        "scalar_parameters": copy.deepcopy(binding["scalar_parameters"]),
    }


def import_or_load_texture(binding: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    texture_path = binding["texture_asset_path"]
    source_error = check_source_file(binding)
    base = source_fields(binding)
    if source_error:
        report = {
            **base,
            "texture_asset_exists": asset_exists(texture_path),
            "asset_class": object_class_name(load_asset(texture_path)),
            "import_status": "failed",
            "imported_to_ue": False,
            "imported_object_paths": [],
            "blocker": source_error,
            "error": source_error,
        }
        return None, report

    directory, name = split_asset_path(texture_path)
    ensure_directory(directory)
    status = "loaded_existing" if asset_exists(texture_path) else "failed"
    texture = load_asset(texture_path)
    if texture is None:
        try:
            task = unreal.AssetImportTask()
            task.set_editor_property("filename", binding["source_atlas_path"])
            task.set_editor_property("destination_path", directory)
            task.set_editor_property("destination_name", name)
            task.set_editor_property("automated", True)
            task.set_editor_property("replace_existing", True)
            task.set_editor_property("save", True)
            if class_exists("TextureFactory"):
                task.set_editor_property("factory", unreal.TextureFactory())
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
            texture = load_asset(texture_path)
            status = "imported" if texture is not None else "failed"
        except Exception as exc:
            status = "failed"
            texture = None
            source_error = error_text(exc)
    if texture is not None:
        try:
            unreal.EditorAssetLibrary.save_loaded_asset(texture, only_if_is_dirty=False)
        except Exception:
            pass
    imported = texture is not None
    return texture, {
        **base,
        "texture_asset_exists": asset_exists(texture_path),
        "asset_class": object_class_name(texture),
        "import_status": "imported_or_loaded" if imported else status,
        "imported_to_ue": imported,
        "imported_object_paths": [object_path(texture)] if object_path(texture) else [],
        "blocker": None if imported else source_error or "Atlas texture import returned no asset.",
        "error": None if imported else source_error or "Atlas texture import returned no asset.",
    }


def get_material_expression(material: Any, expression_class: Any, parameter_name: str):
    if material is None or not class_exists("MaterialEditingLibrary"):
        return None
    try:
        for expression in unreal.MaterialEditingLibrary.get_material_expressions(material):
            if not isinstance(expression, expression_class):
                continue
            if str(expression.get_editor_property("parameter_name")) == parameter_name:
                return expression
    except Exception:
        return None
    return None


def ensure_scalar_parameter_expression(material: Any, parameter_name: str, value: int, node_pos_y: int) -> str | None:
    if not class_exists("MaterialEditingLibrary") or not class_exists("MaterialExpressionScalarParameter"):
        return "MaterialExpressionScalarParameter API is unavailable."
    try:
        expression = get_material_expression(
            material,
            unreal.MaterialExpressionScalarParameter,
            parameter_name,
        )
        if expression is None:
            expression = unreal.MaterialEditingLibrary.create_material_expression(
                material,
                unreal.MaterialExpressionScalarParameter,
                node_pos_x=-760,
                node_pos_y=node_pos_y,
            )
            expression.set_editor_property("parameter_name", parameter_name)
        try:
            expression.set_editor_property("default_value", float(value))
        except Exception:
            pass
    except Exception as exc:
        return error_text(exc)
    return None


def create_or_load_parent_material(
    path: str,
    texture: Any,
    texture_parameter: str,
    scalar_values: dict[str, int],
) -> tuple[Any, str | None]:
    directory, name = split_asset_path(path)
    ensure_directory(directory)
    material = load_asset(path)
    if material is None:
        try:
            material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                name,
                directory,
                unreal.Material,
                unreal.MaterialFactoryNew(),
            )
        except Exception as exc:
            return None, error_text(exc)
    if material is None:
        return None, "MaterialFactoryNew returned no material."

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

    setup_errors: list[str] = []
    if class_exists("MaterialEditingLibrary") and class_exists("MaterialExpressionTextureSampleParameter2D"):
        try:
            sample = get_material_expression(
                material,
                unreal.MaterialExpressionTextureSampleParameter2D,
                texture_parameter,
            )
            if sample is None:
                sample = unreal.MaterialEditingLibrary.create_material_expression(
                    material,
                    unreal.MaterialExpressionTextureSampleParameter2D,
                    node_pos_x=-420,
                    node_pos_y=0,
                )
                sample.set_editor_property("parameter_name", texture_parameter)
            if texture is not None:
                sample.set_editor_property("texture", texture)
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
        except Exception as exc:
            setup_errors.append(error_text(exc))

    for index, parameter_name in enumerate(SCALAR_PARAMETERS):
        error = ensure_scalar_parameter_expression(
            material,
            parameter_name,
            int(scalar_values[parameter_name]),
            180 + index * 120,
        )
        if error:
            setup_errors.append(f"{parameter_name}:{error}")

    try:
        unreal.MaterialEditingLibrary.layout_material_expressions(material)
    except Exception:
        pass
    try:
        unreal.MaterialEditingLibrary.recompile_material(material)
    except Exception:
        pass
    try:
        unreal.EditorAssetLibrary.save_loaded_asset(material, only_if_is_dirty=False)
    except Exception:
        pass
    return material, "; ".join(setup_errors) if setup_errors else None


def set_material_scalar(instance: Any, parameter_name: str, value: int) -> str | None:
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


def create_or_load_material_instance(
    path: str,
    parent_material: Any,
    texture: Any,
    texture_parameter: str,
    scalar_values: dict[str, int],
) -> tuple[Any, bool, list[str], str | None]:
    directory, name = split_asset_path(path)
    ensure_directory(directory)
    instance = load_asset(path)
    if instance is None:
        try:
            factory = unreal.MaterialInstanceConstantFactoryNew()
            try:
                factory.set_editor_property("initial_parent", parent_material)
            except Exception:
                pass
            instance = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                name,
                directory,
                unreal.MaterialInstanceConstant,
                factory,
            )
        except Exception as exc:
            return None, False, [], error_text(exc)
    if instance is None:
        return None, False, [], "MaterialInstanceConstantFactoryNew returned no instance."
    try:
        instance.set_editor_property("parent", parent_material)
    except Exception:
        pass

    errors: list[str] = []
    texture_bound = False
    if texture is not None:
        try:
            unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(
                instance,
                texture_parameter,
                texture,
            )
            texture_bound = True
        except Exception as exc:
            first_error = error_text(exc)
            try:
                instance.set_texture_parameter_value_editor_only(texture_parameter, texture)
                texture_bound = True
            except Exception as fallback_exc:
                errors.append(f"{first_error}; fallback={error_text(fallback_exc)}")

    scalar_bound_names: list[str] = []
    for parameter_name in SCALAR_PARAMETERS:
        error = set_material_scalar(instance, parameter_name, int(scalar_values[parameter_name]))
        if error is None:
            scalar_bound_names.append(parameter_name)
        else:
            errors.append(f"{parameter_name}:{error}")
    try:
        unreal.EditorAssetLibrary.save_loaded_asset(instance, only_if_is_dirty=False)
    except Exception:
        pass
    return instance, texture_bound, scalar_bound_names, "; ".join(errors) if errors else None


def bind_material(binding: dict[str, Any], texture: Any) -> dict[str, Any]:
    parent_path = parent_material_path(binding["material_instance_path"])
    setup_notes: list[str] = []
    parent, parent_error = create_or_load_parent_material(
        parent_path,
        texture,
        binding["texture_parameter"],
        binding["scalar_parameters"],
    )
    setup_notes.append("parent_material_loaded" if parent is not None else "parent_material_unavailable")
    if parent_error:
        setup_notes.append(f"parent_material_setup_note:{parent_error}")

    if parent is not None:
        instance, texture_bound, scalar_bound_names, instance_error = create_or_load_material_instance(
            binding["material_instance_path"],
            parent,
            texture,
            binding["texture_parameter"],
            binding["scalar_parameters"],
        )
    else:
        instance, texture_bound, scalar_bound_names, instance_error = None, False, [], parent_error

    scalar_parameters_bound = set(scalar_bound_names) == set(SCALAR_PARAMETERS)
    bound = texture_bound and scalar_parameters_bound and instance is not None
    setup_notes.append("material_instance_loaded" if instance is not None else "material_instance_unavailable")
    setup_notes.append("flipbook_texture_parameter_bound" if texture_bound else "flipbook_texture_parameter_unbound")
    setup_notes.append(
        "flipbook_scalar_parameters_bound"
        if scalar_parameters_bound
        else f"flipbook_scalar_parameters_unbound:{','.join(sorted(set(SCALAR_PARAMETERS) - set(scalar_bound_names)))}"
    )

    error = instance_error or parent_error
    blocker = None if bound else error or "Atlas material texture/scalar parameters were not fully bound."
    return {
        "binding_id": binding["binding_id"],
        "atlas_id": binding["atlas_id"],
        "primitive_id": binding["primitive_id"],
        "source_texture_id": binding["source_texture_id"],
        "source_policy": "project_owned_s20_source_derived",
        "texture_asset_path": binding["texture_asset_path"],
        "texture_asset_exists": asset_exists(binding["texture_asset_path"]),
        "parent_material_path": parent_path,
        "parent_material_exists": asset_exists(parent_path),
        "material_instance_path": binding["material_instance_path"],
        "material_instance_exists": asset_exists(binding["material_instance_path"]),
        "texture_parameter": binding["texture_parameter"],
        "scalar_parameters": copy.deepcopy(binding["scalar_parameters"]),
        "texture_parameter_bound": texture_bound,
        "scalar_parameters_bound": scalar_parameters_bound,
        "material_bound_in_ue": bound,
        "binding_status": "atlas_parameters_bound" if bound else "failed",
        "playback_verified": False,
        "mrq_output": False,
        "setup_notes": setup_notes,
        "blocker": blocker,
        "error": blocker,
    }


def source_report(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "path": str(path).replace("\\", "/"),
        "exists": True,
        "evidence_level": summary["highest_evidence_level"],
        "atlas_count": summary["atlas_count"],
        "generated_atlas_count": summary["generated_atlas_count"],
        "output_hash_count": summary["output_hash_count"],
        "ue_imported": summary["ue_imported"],
        "playback_verified": summary["playback_verified"],
        "baker_output": summary["baker_output"],
        "mrq_frames_rendered": summary["mrq_frames_rendered"],
        "atlas_sha256_values": [
            atlas["output_file"]["sha256"]
            for atlas in report["atlases"]
        ],
    }


def api_surface() -> dict[str, Any]:
    return {
        "classes": {
            "AssetImportTask": class_exists("AssetImportTask"),
            "TextureFactory": class_exists("TextureFactory"),
            "MaterialFactoryNew": class_exists("MaterialFactoryNew"),
            "MaterialInstanceConstantFactoryNew": class_exists("MaterialInstanceConstantFactoryNew"),
            "MaterialEditingLibrary": class_exists("MaterialEditingLibrary"),
            "MaterialExpressionTextureSampleParameter2D": class_exists("MaterialExpressionTextureSampleParameter2D"),
            "MaterialExpressionScalarParameter": class_exists("MaterialExpressionScalarParameter"),
        },
        "methods": {
            "AssetTools.import_asset_tasks": method_exists("AssetTools", "import_asset_tasks"),
            "MaterialEditingLibrary.set_material_instance_texture_parameter_value": method_exists(
                "MaterialEditingLibrary",
                "set_material_instance_texture_parameter_value",
            ),
            "MaterialEditingLibrary.set_material_instance_scalar_parameter_value": method_exists(
                "MaterialEditingLibrary",
                "set_material_instance_scalar_parameter_value",
            ),
        },
    }


def build_summary(texture_imports: list[dict[str, Any]], material_bindings: list[dict[str, Any]]) -> dict[str, Any]:
    imported_count = sum(
        1
        for item in texture_imports
        if item["imported_to_ue"] is True and item["texture_asset_exists"] is True
    )
    bound_count = sum(
        1
        for item in material_bindings
        if item["material_bound_in_ue"] is True
        and item["texture_parameter_bound"] is True
        and item["scalar_parameters_bound"] is True
        and item["texture_asset_exists"] is True
        and item["parent_material_exists"] is True
        and item["material_instance_exists"] is True
    )
    complete = imported_count == len(texture_imports) and bound_count == len(material_bindings)
    blocker = None
    if not complete:
        errors = [
            item.get("error")
            for item in texture_imports + material_bindings
            if item.get("error")
        ]
        blocker = errors[0] if errors else "Atlas Texture2D import/material binding evidence is incomplete."
    return {
        "highest_evidence_level": (
            "ue_flipbook_atlas_texture_material_binding_assets"
            if complete
            else "ue_flipbook_atlas_material_import_blocked"
        ),
        "source_policy": "project_owned_s20_source_derived",
        "atlas_texture_import_count": len(texture_imports),
        "material_binding_count": len(material_bindings),
        "texture_imports_created": imported_count,
        "materials_bound_in_ue": bound_count,
        "atlas_parameter_binding_count": bound_count,
        "playback_verified": False,
        "frames_rendered": 0,
        "mrq_frames_rendered": 0,
        "boundary": (
            "UE atlas Texture2D import and material parameter binding only; "
            "does not prove flipbook playback, MRQ output, runtime Data Channel "
            "receipt, visible Niagara, true render layers, AOV output, production "
            "compositing quality, or final toon quality."
        ),
        "primary_blocker": blocker,
    }


def main() -> None:
    plan = load_json(DEFAULT_PLAN)
    atlas_report = load_json(atlas_source_path())
    bindings = [binding_from_atlas(atlas) for atlas in atlas_report["atlases"]]
    texture_imports: list[dict[str, Any]] = []
    material_bindings: list[dict[str, Any]] = []
    attempts: list[dict[str, Any]] = []

    for binding in bindings:
        texture, import_report = import_or_load_texture(binding)
        texture_imports.append(import_report)
        material_report = bind_material(binding, texture)
        material_bindings.append(material_report)
        attempts.append(
            {
                "binding_id": binding["binding_id"],
                "texture_import_status": import_report["import_status"],
                "texture_asset_exists": import_report["texture_asset_exists"],
                "material_binding_status": material_report["binding_status"],
                "material_instance_exists": material_report["material_instance_exists"],
                "texture_parameter_bound": material_report["texture_parameter_bound"],
                "scalar_parameters_bound": material_report["scalar_parameters_bound"],
                "playback_verified": False,
                "mrq_output": False,
                "error": import_report.get("error") or material_report.get("error"),
            }
        )

    report = {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_material_import_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": atlas_report["target_primitive_ids"],
        "source_reports": {
            "s26_flipbook_atlas_source": source_report(atlas_source_path(), atlas_report),
        },
        "api_surface": api_surface(),
        "source_bindings": [source_fields(binding) for binding in bindings],
        "texture_imports": texture_imports,
        "material_bindings": material_bindings,
        "summary": build_summary(texture_imports, material_bindings),
        "remaining_gates": [
            "Place atlas-backed material instances on preview cards.",
            "Drive flipbook frame index over time and verify material playback.",
            "Render command-line MRQ PNG/hash evidence for atlas playback.",
        ],
        "attempts": attempts,
    }

    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara toon S27 flipbook atlas material import probe wrote {path}")


main()
