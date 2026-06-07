from __future__ import annotations

import copy
import hashlib
import inspect
import json
import re
import struct
import zlib
from pathlib import Path

import pytest

import validate_toon_package as validator


def _report_for(path: Path, sha256: str) -> dict:
    return {
        "outputs": {
            "files": [
                {
                    "path": str(path),
                    "size_bytes": path.stat().st_size,
                    "sha256": sha256,
                }
            ]
        }
    }


def _png_bytes(width: int, height: int, rgba: tuple[int, int, int, int]) -> bytes:
    signature = b"\x89PNG\r\n\x1a\n"

    def chunk(kind: bytes, data: bytes) -> bytes:
        checksum = zlib.crc32(kind + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", checksum)

    raw_rows = b"".join(b"\x00" + bytes(rgba) * width for _ in range(height))
    return b"".join(
        [
            signature,
            chunk(
                b"IHDR",
                struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0),
            ),
            chunk(b"IDAT", zlib.compress(raw_rows)),
            chunk(b"IEND", b""),
        ]
    )


def _texture_output_for(
    path: Path,
    texture_id: str,
    primitive_id: str,
    rgba: tuple[int, int, int, int],
) -> dict:
    width = 16
    height = 16
    path.write_bytes(_png_bytes(width, height, rgba))
    return {
        "texture_id": texture_id,
        "primitive_id": primitive_id,
        "path": str(path),
        "written": True,
        "size_bytes": path.stat().st_size,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "image_metadata": {
            "format": "png",
            "width": width,
            "height": height,
            "pixel_count": width * height,
            "transparent_pixels": 0,
            "non_transparent_pixels": width * height,
            "unique_color_count": 1,
        },
    }


def _texture_source_report_for(tmp_path: Path) -> dict:
    focus_output = _texture_output_for(
        tmp_path / "tx_focus_burst_source_v1.png",
        "tx_focus_burst_source_v1",
        "fx_manga_focus_burst_v1",
        (0, 216, 255, 255),
    )
    slash_output = _texture_output_for(
        tmp_path / "tx_sword_slash_arc_source_v1.png",
        "tx_sword_slash_arc_source_v1",
        "fx_sword_slash_arc_v1",
        (255, 32, 160, 255),
    )
    return {
        "mode": "texture_source_2d_fx_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_policy": "project_owned_procedural",
        "source_reports": {
            "s19_two_card_fx_library": {
                "path": "toon/ue_two_card_fx_library.latest.json",
                "exists": True,
                "evidence_level": "two_card_nonblack_render_frame",
            }
        },
        "textures": [
            {
                "texture_id": "tx_focus_burst_source_v1",
                "primitive_id": "fx_manga_focus_burst_v1",
                "operation_id": "op_dash_focus_lines",
                "role": "manga_focus_burst_source",
                "source_policy": "project_owned_procedural_source",
                "intended_ue_asset": {
                    "texture_asset_path": "/Game/Amara/Toon/Textures/FX/TX_FocusBurst_Source",
                    "material_asset_path": "/Game/Amara/Toon/Materials/FX2D/M_MangaFocusBurst2D_Texture",
                    "imported_to_ue": False,
                },
                "output_file": focus_output,
            },
            {
                "texture_id": "tx_sword_slash_arc_source_v1",
                "primitive_id": "fx_sword_slash_arc_v1",
                "operation_id": "op_slash_arc",
                "role": "sword_slash_arc_source",
                "source_policy": "project_owned_procedural_source",
                "intended_ue_asset": {
                    "texture_asset_path": "/Game/Amara/Toon/Textures/FX/TX_SwordSlashArc_Source",
                    "material_asset_path": "/Game/Amara/Toon/Materials/FX2D/M_SwordSlashArc2D_Texture",
                    "imported_to_ue": False,
                },
                "output_file": slash_output,
            },
        ],
        "outputs": {
            "output_root": str(tmp_path),
            "files": [copy.deepcopy(focus_output), copy.deepcopy(slash_output)],
        },
        "summary": {
            "highest_evidence_level": "project_owned_texture_source_png_hashes",
            "texture_count": 2,
            "output_hash_count": 2,
            "source_policy": "project_owned_procedural",
            "frames_rendered": 0,
            "conclusion": "S20 generated project-owned procedural PNG texture sources for two debug 2D FX primitives.",
            "boundary": "This is source PNG/hash evidence only. It does not prove UE Texture2D import, flipbook playback, beauty/debug split, final compositing, visible Niagara, MRQ output, or final toon quality.",
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Import the PNG sources into UE as Texture2D assets.",
            "Bind imported textures to material instances and rerun the S19 MRQ card gate.",
            "Add beauty/debug render-layer separation before claiming production quality.",
        ],
    }


def test_output_file_hash_check_accepts_matching_sha256(tmp_path: Path) -> None:
    output = tmp_path / "frame.png"
    output.write_bytes(b"amara-toon-frame")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()

    validator.check_output_file_hashes(_report_for(output, digest), "test gate")


def test_output_file_hash_check_rejects_mismatched_sha256(tmp_path: Path) -> None:
    output = tmp_path / "frame.png"
    output.write_bytes(b"amara-toon-frame")
    report = _report_for(output, "0" * 64)

    with pytest.raises(SystemExit, match="hash mismatch"):
        validator.check_output_file_hashes(report, "test gate")


def test_texture_source_2d_fx_report_accepts_project_owned_png_hashes(
    tmp_path: Path,
) -> None:
    validator.check_ue_texture_source_2d_fx_report_data(
        _texture_source_report_for(tmp_path)
    )


def test_texture_source_2d_fx_report_rejects_missing_written_output(
    tmp_path: Path,
) -> None:
    report = _texture_source_report_for(tmp_path)
    missing_output = tmp_path / "missing_texture.png"
    report["textures"][0]["output_file"]["path"] = str(missing_output)
    report["outputs"]["files"][0]["path"] = str(missing_output)

    with pytest.raises(SystemExit, match="texture output missing"):
        validator.check_ue_texture_source_2d_fx_report_data(report)


def test_texture_source_2d_fx_report_rejects_duplicate_texture_ids(
    tmp_path: Path,
) -> None:
    report = _texture_source_report_for(tmp_path)
    report["textures"][1]["texture_id"] = report["textures"][0]["texture_id"]

    with pytest.raises(SystemExit, match="duplicate texture_id"):
        validator.check_ue_texture_source_2d_fx_report_data(report)


def test_texture_source_2d_fx_report_rejects_missing_primitive_id(
    tmp_path: Path,
) -> None:
    report = _texture_source_report_for(tmp_path)
    report["textures"][0].pop("primitive_id")

    with pytest.raises(SystemExit, match="missing primitive_id"):
        validator.check_ue_texture_source_2d_fx_report_data(report)


def test_texture_source_2d_fx_report_rejects_missing_transparent_pixels(
    tmp_path: Path,
) -> None:
    report = _texture_source_report_for(tmp_path)
    report["textures"][0]["output_file"]["image_metadata"].pop("transparent_pixels")
    report["outputs"]["files"][0]["image_metadata"].pop("transparent_pixels")

    with pytest.raises(SystemExit, match="transparent_pixels"):
        validator.check_ue_texture_source_2d_fx_report_data(report)


def test_texture_source_2d_fx_report_rejects_ue_import_overclaim(
    tmp_path: Path,
) -> None:
    report = _texture_source_report_for(tmp_path)
    report["summary"]["highest_evidence_level"] = "texture_imported_to_ue"

    with pytest.raises(SystemExit, match="overclaims"):
        validator.check_ue_texture_source_2d_fx_report_data(report)


def test_texture_material_adherence_report_accepts_source_bound_manifest(
    tmp_path: Path,
) -> None:
    check = _texture_material_adherence_validator()
    check(_texture_material_adherence_report_for(tmp_path))


def test_texture_material_adherence_report_rejects_missing_source_transparency(
    tmp_path: Path,
) -> None:
    check = _texture_material_adherence_validator()
    report = _texture_material_adherence_report_for(tmp_path)
    report["material_bindings"][0]["source_image_metadata"]["transparent_pixels"] = 0

    with pytest.raises(SystemExit, match="transparent source pixels"):
        check(report)


def test_texture_material_adherence_report_rejects_source_metadata_mismatch(
    tmp_path: Path,
) -> None:
    check = _texture_material_adherence_validator()
    report = _texture_material_adherence_report_for(tmp_path)
    report["material_bindings"][0]["source_image_metadata"]["transparent_pixels"] = 2

    with pytest.raises(SystemExit, match="source image metadata mismatch"):
        check(report)


def test_texture_material_adherence_report_rejects_stale_source_report_counts(
    tmp_path: Path,
) -> None:
    check = _texture_material_adherence_validator()
    report = _texture_material_adherence_report_for(tmp_path)
    report["source_reports"]["s20_texture_source_2d_fx"]["source_output_hash_count"] = 99

    with pytest.raises(SystemExit, match="source report output hash count is stale"):
        check(report)


def test_texture_material_adherence_report_rejects_ue_binding_overclaim(
    tmp_path: Path,
) -> None:
    check = _texture_material_adherence_validator()
    report = _texture_material_adherence_report_for(tmp_path)
    report["summary"]["materials_bound_in_ue"] = 2

    with pytest.raises(SystemExit, match="should not claim UE material bindings"):
        check(report)


def test_texture_material_adherence_gate_is_wired_into_package_validation() -> None:
    assert "ue_texture_material_adherence.schema.json" in validator.REQUIRED_FILES
    assert "ue_texture_material_adherence.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_texture_material_adherence.py" in validator.REQUIRED_FILES
    assert (
        "ue_texture_material_adherence.schema.json",
        "ue_texture_material_adherence.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert callable(
        getattr(validator, "check_ue_texture_material_adherence_report", None)
    )
    assert (
        "check_ue_texture_material_adherence_report()"
        in inspect.getsource(validator.main)
    )


def test_texture_material_import_report_accepts_ue_bound_assets(tmp_path: Path) -> None:
    check = _texture_material_import_validator()
    check(_texture_material_import_report_for(tmp_path))


def test_texture_material_import_report_rejects_stale_source_hash(
    tmp_path: Path,
) -> None:
    check = _texture_material_import_validator()
    report = _texture_material_import_report_for(tmp_path)
    report["texture_imports"][0]["source_sha256"] = "f" * 64

    with pytest.raises(SystemExit, match="source hash mismatch"):
        check(report)


def test_texture_material_import_report_rejects_asset_count_overclaim(
    tmp_path: Path,
) -> None:
    check = _texture_material_import_validator()
    report = _texture_material_import_report_for(tmp_path)
    report["texture_imports"][0]["texture_asset_exists"] = False

    with pytest.raises(SystemExit, match="texture import count overclaims"):
        check(report)


def test_texture_material_import_report_rejects_rendered_frame_overclaim(
    tmp_path: Path,
) -> None:
    check = _texture_material_import_validator()
    report = _texture_material_import_report_for(tmp_path)
    report["summary"]["frames_rendered"] = 1

    with pytest.raises(SystemExit, match="should not claim rendered frames"):
        check(report)


def test_texture_material_import_gate_is_wired_into_package_validation() -> None:
    assert "ue_texture_material_import.schema.json" in validator.REQUIRED_FILES
    assert "ue_texture_material_import.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_texture_material_import.py" in validator.REQUIRED_FILES
    assert (
        "ue_texture_material_import.schema.json",
        "ue_texture_material_import.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert callable(getattr(validator, "check_ue_texture_material_import_report", None))
    assert (
        "check_ue_texture_material_import_report()"
        in inspect.getsource(validator.main)
    )


def test_texture_card_mrq_report_accepts_texture_backed_render(tmp_path: Path) -> None:
    check = _texture_card_mrq_validator()
    check(_texture_card_mrq_report_for(tmp_path))


def test_texture_card_mrq_report_rejects_stale_s22_source_hash(
    tmp_path: Path,
) -> None:
    check = _texture_card_mrq_validator()
    report = _texture_card_mrq_report_for(tmp_path)
    report["source_reports"]["s22_texture_material_import"]["source_sha256_values"][0] = "e" * 64

    with pytest.raises(SystemExit, match="S22 source hash values are stale"):
        check(report)


def test_texture_card_mrq_report_rejects_material_application_overclaim(
    tmp_path: Path,
) -> None:
    check = _texture_card_mrq_validator()
    report = _texture_card_mrq_report_for(tmp_path)
    report["cards"][0]["material_instance_exists"] = False

    with pytest.raises(SystemExit, match="material application overclaims"):
        check(report)


def test_texture_card_mrq_report_rejects_render_count_overclaim(
    tmp_path: Path,
) -> None:
    check = _texture_card_mrq_validator()
    report = _texture_card_mrq_report_for(tmp_path)
    report["outputs"]["files"] = []

    with pytest.raises(SystemExit, match="render count overclaims"):
        check(report)


def test_texture_card_mrq_gate_is_wired_into_package_validation() -> None:
    assert "ue_texture_card_mrq.schema.json" in validator.REQUIRED_FILES
    assert "ue_texture_card_mrq.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_texture_card_mrq.py" in validator.REQUIRED_FILES
    assert "UE58McpProbe/Content/Python/AmaraToonS23TextureCardMRQExecutor.py" in validator.REQUIRED_FILES
    assert (
        "ue_texture_card_mrq.schema.json",
        "ue_texture_card_mrq.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert callable(getattr(validator, "check_ue_texture_card_mrq_report", None))
    assert "check_ue_texture_card_mrq_report()" in inspect.getsource(validator.main)


def test_texture_card_layer_split_report_accepts_beauty_debug_proxy_pair(
    tmp_path: Path,
) -> None:
    check = _texture_card_layer_split_validator()
    check(_texture_card_layer_split_report_for(tmp_path))


def test_texture_card_layer_split_report_rejects_stale_s23_evidence(
    tmp_path: Path,
) -> None:
    check = _texture_card_layer_split_validator()
    report = _texture_card_layer_split_report_for(tmp_path)
    report["source_reports"]["s23_texture_card_mrq"]["evidence_level"] = "texture_card_setup_bound"

    with pytest.raises(SystemExit, match="S23 evidence level is unsupported"):
        check(report)


def test_texture_card_layer_split_report_rejects_source_render_overclaim(
    tmp_path: Path,
) -> None:
    check = _texture_card_layer_split_validator()
    report = _texture_card_layer_split_report_for(tmp_path)
    report["summary"]["new_frames_rendered"] = 2

    with pytest.raises(SystemExit, match="should not claim new rendered frames"):
        check(report)


def test_texture_card_layer_split_report_rejects_missing_debug_layer(
    tmp_path: Path,
) -> None:
    check = _texture_card_layer_split_validator()
    report = _texture_card_layer_split_report_for(tmp_path)
    report["layers"] = [report["layers"][0]]

    with pytest.raises(SystemExit, match="must contain beauty and debug layers"):
        check(report)


def test_texture_card_layer_split_gate_is_wired_into_package_validation() -> None:
    assert "ue_texture_card_layer_split.schema.json" in validator.REQUIRED_FILES
    assert "ue_texture_card_layer_split.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_texture_card_layer_split.py" in validator.REQUIRED_FILES
    assert (
        "ue_texture_card_layer_split.schema.json",
        "ue_texture_card_layer_split.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert callable(getattr(validator, "check_ue_texture_card_layer_split_report", None))
    assert "check_ue_texture_card_layer_split_report()" in inspect.getsource(validator.main)


def _flipbook_tile_policy_validator():
    check = getattr(validator, "check_ue_flipbook_tile_policy_report_data", None)
    assert callable(check), "missing S25 flipbook tile policy validator"
    return check


def _flipbook_tile_policy_report_for(tmp_path: Path) -> dict:
    s20 = _texture_source_report_for(tmp_path)
    s23 = _texture_card_mrq_report_for(tmp_path)
    s24 = _texture_card_layer_split_report_for(tmp_path)
    source_outputs = s20["outputs"]["files"]
    policies = []
    for index, source_output in enumerate(source_outputs):
        primitive_id = source_output["primitive_id"]
        texture_id = source_output["texture_id"]
        policies.append(
            {
                "policy_id": f"fbp_{texture_id}_planned_v1",
                "primitive_id": primitive_id,
                "source_texture_id": texture_id,
                "source_sha256": source_output["sha256"],
                "source_dimensions": {
                    "width": source_output["image_metadata"]["width"],
                    "height": source_output["image_metadata"]["height"],
                },
                "tile_grid": {"columns": 4, "rows": 4},
                "tile_size": {"width": 4, "height": 4},
                "planned_frame_count": 8 if index == 0 else 6,
                "planned_fps": 12,
                "playback_policy": "planned_not_verified",
                "generated_atlas": False,
                "atlas_asset_path": (
                    f"/Game/Amara/Toon/Textures/FX/Flipbooks/"
                    f"{texture_id}_Atlas_Planned"
                ),
                "material_parameter_target": "FlipbookTexture",
                "boundary": (
                    "Flipbook tile policy only; no atlas generated, no UE import, "
                    "no playback evidence, and no rendered frame."
                ),
            }
        )
    return {
        "mode": "flipbook_tile_policy_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "inside_unreal": False,
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s20_texture_source_2d_fx": {
                "exists": True,
                "path": "toon/ue_texture_source_2d_fx.latest.json",
                "evidence_level": s20["summary"]["highest_evidence_level"],
                "texture_count": s20["summary"]["texture_count"],
                "output_hash_count": s20["summary"]["output_hash_count"],
                "frames_rendered": s20["summary"]["frames_rendered"],
                "source_sha256_values": [item["sha256"] for item in source_outputs],
            },
            "s23_texture_card_mrq": {
                "exists": True,
                "path": "toon/ue_texture_card_mrq.latest.json",
                "evidence_level": s23["summary"]["highest_evidence_level"],
                "frames_rendered": s23["summary"]["frames_rendered"],
                "output_hash_count": s23["summary"]["output_hash_count"],
            },
            "s24_texture_card_layer_split": {
                "exists": True,
                "path": "toon/ue_texture_card_layer_split.latest.json",
                "evidence_level": s24["summary"]["highest_evidence_level"],
                "new_frames_rendered": s24["summary"]["new_frames_rendered"],
                "layer_count": s24["summary"]["layer_count"],
            },
        },
        "policies": policies,
        "summary": {
            "highest_evidence_level": "flipbook_tile_policy_manifest",
            "policy_count": 2,
            "source_texture_count": 2,
            "source_hash_count": 2,
            "planned_total_frame_count": 14,
            "generated_atlas_count": 0,
            "playback_verified": False,
            "new_frames_rendered": 0,
            "boundary": (
                "Flipbook tile policy manifest only; does not prove generated atlas "
                "texture, Flipbook Baker output, UE material playback, MRQ output, "
                "runtime Data Channel receipt, visible Niagara, true render layers, "
                "AOV output, production compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Generate project-owned flipbook atlas textures from the planned tile policy.",
            "Import atlas textures into UE and bind material playback parameters.",
            "Render MRQ evidence with flipbook playback and update the S24 proxy split.",
        ],
    }


def test_flipbook_tile_policy_report_accepts_source_bound_policy_manifest(
    tmp_path: Path,
) -> None:
    check = _flipbook_tile_policy_validator()
    check(_flipbook_tile_policy_report_for(tmp_path))


def test_flipbook_tile_policy_report_rejects_stale_s20_source_hash(
    tmp_path: Path,
) -> None:
    check = _flipbook_tile_policy_validator()
    report = _flipbook_tile_policy_report_for(tmp_path)
    report["policies"][0]["source_sha256"] = "f" * 64

    with pytest.raises(SystemExit, match="S20 source hash"):
        check(report)


def test_flipbook_tile_policy_report_rejects_generated_atlas_overclaim(
    tmp_path: Path,
) -> None:
    check = _flipbook_tile_policy_validator()
    report = _flipbook_tile_policy_report_for(tmp_path)
    report["policies"][0]["generated_atlas"] = True

    with pytest.raises(SystemExit, match="generated atlas"):
        check(report)


def test_flipbook_tile_policy_report_rejects_playback_overclaim(
    tmp_path: Path,
) -> None:
    check = _flipbook_tile_policy_validator()
    report = _flipbook_tile_policy_report_for(tmp_path)
    report["summary"]["playback_verified"] = True

    with pytest.raises(SystemExit, match="playback"):
        check(report)


def test_flipbook_tile_policy_gate_is_wired_into_package_validation() -> None:
    assert "ue_flipbook_tile_policy.schema.json" in validator.REQUIRED_FILES
    assert "ue_flipbook_tile_policy.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_flipbook_tile_policy.py" in validator.REQUIRED_FILES
    assert (
        "ue_flipbook_tile_policy.schema.json",
        "ue_flipbook_tile_policy.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert callable(getattr(validator, "check_ue_flipbook_tile_policy_report", None))
    assert "check_ue_flipbook_tile_policy_report()" in inspect.getsource(validator.main)


def _flipbook_atlas_source_validator():
    check = getattr(validator, "check_ue_flipbook_atlas_source_report_data", None)
    assert callable(check), "missing S26 flipbook atlas source validator"
    return check


def _atlas_output_for(
    path: Path,
    atlas_id: str,
    primitive_id: str,
    source_texture_id: str,
    rgba: tuple[int, int, int, int],
) -> dict:
    output = _texture_output_for(path, atlas_id, primitive_id, rgba)
    output["atlas_id"] = atlas_id
    output["source_texture_id"] = source_texture_id
    return output


def _flipbook_atlas_source_report_for(tmp_path: Path) -> dict:
    s20 = _texture_source_report_for(tmp_path)
    s25 = _flipbook_tile_policy_report_for(tmp_path)
    source_reports = {
        "s20_texture_source_2d_fx": s25["source_reports"]["s20_texture_source_2d_fx"],
        "s25_flipbook_tile_policy": {
            "exists": True,
            "path": "toon/ue_flipbook_tile_policy.latest.json",
            "evidence_level": s25["summary"]["highest_evidence_level"],
            "policy_count": s25["summary"]["policy_count"],
            "source_hash_count": s25["summary"]["source_hash_count"],
            "generated_atlas_count": s25["summary"]["generated_atlas_count"],
            "playback_verified": s25["summary"]["playback_verified"],
            "new_frames_rendered": s25["summary"]["new_frames_rendered"],
        },
    }
    source_by_texture = {
        output["texture_id"]: output for output in s20["outputs"]["files"]
    }
    atlases = []
    rgba_by_primitive = {
        "fx_manga_focus_burst_v1": (0, 216, 255, 255),
        "fx_sword_slash_arc_v1": (255, 32, 160, 255),
    }
    for policy in s25["policies"]:
        source = source_by_texture[policy["source_texture_id"]]
        atlas_id = f"fba_{policy['source_texture_id']}_source_v1"
        output_file = _atlas_output_for(
            tmp_path / f"{atlas_id}.png",
            atlas_id,
            policy["primitive_id"],
            policy["source_texture_id"],
            rgba_by_primitive[policy["primitive_id"]],
        )
        atlases.append(
            {
                "atlas_id": atlas_id,
                "primitive_id": policy["primitive_id"],
                "source_texture_id": policy["source_texture_id"],
                "policy_id": policy["policy_id"],
                "source_sha256": source["sha256"],
                "policy_source_sha256": policy["source_sha256"],
                "tile_grid": copy.deepcopy(policy["tile_grid"]),
                "tile_size": copy.deepcopy(policy["tile_size"]),
                "planned_frame_count": policy["planned_frame_count"],
                "planned_fps": policy["planned_fps"],
                "generated_from_policy": True,
                "source_policy": "project_owned_s20_source_derived",
                "ue_imported": False,
                "playback_verified": False,
                "baker_output": False,
                "mrq_output": False,
                "output_file": output_file,
                "boundary": (
                    "Atlas PNG/hash evidence only; no UE import, no material "
                    "playback, no Baker output, no MRQ output, and no final quality."
                ),
            }
        )
    return {
        "mode": "flipbook_atlas_source_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "inside_unreal": False,
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": source_reports,
        "atlases": atlases,
        "outputs": {
            "output_root": str(tmp_path),
            "files": [atlas["output_file"] for atlas in atlases],
        },
        "summary": {
            "highest_evidence_level": "flipbook_atlas_source_png_hashes",
            "atlas_count": 2,
            "source_policy_count": 2,
            "output_hash_count": 2,
            "generated_atlas_count": 2,
            "playback_verified": False,
            "ue_imported": False,
            "baker_output": False,
            "mrq_frames_rendered": 0,
            "new_frames_rendered": 0,
            "boundary": (
                "Generated flipbook atlas source PNG/hash evidence only; does not "
                "prove UE import, material playback, Flipbook Baker output, MRQ "
                "output, runtime Data Channel receipt, visible Niagara, true render "
                "layers, AOV output, production compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Import generated atlas textures into UE.",
            "Bind atlas playback parameters to material instances.",
            "Render MRQ evidence for atlas playback.",
        ],
    }


def test_flipbook_atlas_source_report_accepts_generated_source_png_hashes(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_source_validator()
    check(_flipbook_atlas_source_report_for(tmp_path))


def test_flipbook_atlas_source_report_rejects_stale_s25_policy_hash(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_source_validator()
    report = _flipbook_atlas_source_report_for(tmp_path)
    report["atlases"][0]["policy_source_sha256"] = "f" * 64

    with pytest.raises(SystemExit, match="policy source hash"):
        check(report)


def test_flipbook_atlas_source_report_rejects_missing_output_hash(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_source_validator()
    report = _flipbook_atlas_source_report_for(tmp_path)
    report["atlases"][0]["output_file"]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="texture output hash mismatch"):
        check(report)


def test_flipbook_atlas_source_report_rejects_playback_overclaim(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_source_validator()
    report = _flipbook_atlas_source_report_for(tmp_path)
    report["atlases"][0]["playback_verified"] = True

    with pytest.raises(SystemExit, match="playback"):
        check(report)


def test_flipbook_atlas_source_gate_is_wired_into_package_validation() -> None:
    assert "ue_flipbook_atlas_source.schema.json" in validator.REQUIRED_FILES
    assert "ue_flipbook_atlas_source.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_generate_flipbook_atlas_source.py" in validator.REQUIRED_FILES
    assert (
        "ue_flipbook_atlas_source.schema.json",
        "ue_flipbook_atlas_source.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert callable(getattr(validator, "check_ue_flipbook_atlas_source_report", None))
    assert "check_ue_flipbook_atlas_source_report()" in inspect.getsource(validator.main)


def _flipbook_atlas_material_import_validator():
    check = getattr(
        validator,
        "check_ue_flipbook_atlas_material_import_report_data",
        None,
    )
    assert callable(check), "missing S27 flipbook atlas material import validator"
    return check


def _flipbook_atlas_material_import_report_for(tmp_path: Path) -> dict:
    s26 = _flipbook_atlas_source_report_for(tmp_path)
    source_reports = {
        "s26_flipbook_atlas_source": {
            "exists": True,
            "path": "toon/ue_flipbook_atlas_source.latest.json",
            "evidence_level": s26["summary"]["highest_evidence_level"],
            "atlas_count": s26["summary"]["atlas_count"],
            "generated_atlas_count": s26["summary"]["generated_atlas_count"],
            "output_hash_count": s26["summary"]["output_hash_count"],
            "ue_imported": s26["summary"]["ue_imported"],
            "playback_verified": s26["summary"]["playback_verified"],
            "baker_output": s26["summary"]["baker_output"],
            "mrq_frames_rendered": s26["summary"]["mrq_frames_rendered"],
            "atlas_sha256_values": [
                atlas["output_file"]["sha256"] for atlas in s26["atlases"]
            ],
        },
    }
    source_bindings = []
    texture_imports = []
    material_bindings = []
    for atlas in s26["atlases"]:
        primitive_id = atlas["primitive_id"]
        texture_role_name = (
            "FocusBurst"
            if primitive_id == "fx_manga_focus_burst_v1"
            else "SwordSlashArc"
        )
        material_role_name = (
            "MangaFocusBurst"
            if primitive_id == "fx_manga_focus_burst_v1"
            else "SwordSlashArc"
        )
        binding_id = f"atlasbind_{primitive_id}"
        texture_asset_path = f"/Game/Amara/Toon/Textures/FX/Flipbooks/TX_{texture_role_name}_Atlas"
        material_instance_path = (
            f"/Game/Amara/Toon/Materials/FX2D/MI_{material_role_name}2D_Flipbook"
        )
        scalar_parameters = {
            "FlipbookColumns": atlas["tile_grid"]["columns"],
            "FlipbookRows": atlas["tile_grid"]["rows"],
            "FlipbookFrameCount": atlas["planned_frame_count"],
            "FlipbookFPS": atlas["planned_fps"],
        }
        source_binding = {
            "binding_id": binding_id,
            "atlas_id": atlas["atlas_id"],
            "primitive_id": primitive_id,
            "source_texture_id": atlas["source_texture_id"],
            "source_policy": "project_owned_s20_source_derived",
            "source_atlas_path": atlas["output_file"]["path"],
            "source_sha256": atlas["output_file"]["sha256"],
            "source_image_metadata": copy.deepcopy(atlas["output_file"]["image_metadata"]),
            "tile_grid": copy.deepcopy(atlas["tile_grid"]),
            "tile_size": copy.deepcopy(atlas["tile_size"]),
            "planned_frame_count": atlas["planned_frame_count"],
            "planned_fps": atlas["planned_fps"],
            "texture_asset_path": texture_asset_path,
            "material_instance_path": material_instance_path,
            "texture_parameter": "FlipbookTexture",
            "scalar_parameters": scalar_parameters,
        }
        source_bindings.append(source_binding)
        texture_imports.append(
            {
                "binding_id": binding_id,
                "atlas_id": atlas["atlas_id"],
                "primitive_id": primitive_id,
                "source_texture_id": atlas["source_texture_id"],
                "source_policy": "project_owned_s20_source_derived",
                "source_atlas_path": atlas["output_file"]["path"],
                "source_sha256": atlas["output_file"]["sha256"],
                "source_image_metadata": copy.deepcopy(atlas["output_file"]["image_metadata"]),
                "texture_asset_path": texture_asset_path,
                "texture_asset_exists": True,
                "asset_class": "Texture2D",
                "import_status": "imported_or_loaded",
                "imported_to_ue": True,
                "imported_object_paths": [
                    f"{texture_asset_path}.{texture_asset_path.rsplit('/', 1)[-1]}"
                ],
                "blocker": None,
                "error": None,
            }
        )
        material_bindings.append(
            {
                "binding_id": binding_id,
                "atlas_id": atlas["atlas_id"],
                "primitive_id": primitive_id,
                "source_texture_id": atlas["source_texture_id"],
                "source_policy": "project_owned_s20_source_derived",
                "texture_asset_path": texture_asset_path,
                "texture_asset_exists": True,
                "parent_material_path": (
                    f"/Game/Amara/Toon/Materials/FX2D/M_{material_role_name}2D_Flipbook"
                ),
                "parent_material_exists": True,
                "material_instance_path": material_instance_path,
                "material_instance_exists": True,
                "texture_parameter": "FlipbookTexture",
                "scalar_parameters": scalar_parameters,
                "texture_parameter_bound": True,
                "scalar_parameters_bound": True,
                "material_bound_in_ue": True,
                "binding_status": "atlas_parameters_bound",
                "playback_verified": False,
                "mrq_output": False,
                "setup_notes": [
                    "parent_material_loaded",
                    "material_instance_loaded",
                    "flipbook_texture_parameter_bound",
                    "flipbook_scalar_parameters_bound",
                ],
                "blocker": None,
                "error": None,
            }
        )
    return {
        "mode": "flipbook_atlas_material_import_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "inside_unreal": True,
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": source_reports,
        "api_surface": {
            "classes": {
                "AssetImportTask": True,
                "TextureFactory": True,
                "MaterialFactoryNew": True,
                "MaterialInstanceConstantFactoryNew": True,
                "MaterialEditingLibrary": True,
                "MaterialExpressionTextureSampleParameter2D": True,
                "MaterialExpressionScalarParameter": True,
            },
            "methods": {
                "AssetTools.import_asset_tasks": True,
                "MaterialEditingLibrary.set_material_instance_texture_parameter_value": True,
                "MaterialEditingLibrary.set_material_instance_scalar_parameter_value": True,
            },
        },
        "source_bindings": source_bindings,
        "texture_imports": texture_imports,
        "material_bindings": material_bindings,
        "summary": {
            "highest_evidence_level": "ue_flipbook_atlas_texture_material_binding_assets",
            "source_policy": "project_owned_s20_source_derived",
            "atlas_texture_import_count": 2,
            "material_binding_count": 2,
            "texture_imports_created": 2,
            "materials_bound_in_ue": 2,
            "atlas_parameter_binding_count": 2,
            "playback_verified": False,
            "frames_rendered": 0,
            "mrq_frames_rendered": 0,
            "boundary": (
                "UE atlas Texture2D import and material parameter binding only; "
                "does not prove flipbook playback, MRQ output, runtime Data "
                "Channel receipt, visible Niagara, true render layers, AOV "
                "output, production compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Place atlas-backed material instances on preview cards.",
            "Drive flipbook frame index over time and verify material playback.",
            "Render command-line MRQ PNG/hash evidence for atlas playback.",
        ],
        "attempts": [],
    }


def test_flipbook_atlas_material_import_accepts_ue_atlas_binding_assets(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_material_import_validator()
    check(_flipbook_atlas_material_import_report_for(tmp_path))


def test_flipbook_atlas_material_import_rejects_stale_s26_atlas_hash(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_material_import_validator()
    report = _flipbook_atlas_material_import_report_for(tmp_path)
    report["texture_imports"][0]["source_sha256"] = "e" * 64

    with pytest.raises(SystemExit, match="atlas source hash"):
        check(report)


def test_flipbook_atlas_material_import_rejects_missing_scalar_binding(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_material_import_validator()
    report = _flipbook_atlas_material_import_report_for(tmp_path)
    del report["material_bindings"][0]["scalar_parameters"]["FlipbookFPS"]

    with pytest.raises(SystemExit, match="scalar"):
        check(report)


def test_flipbook_atlas_material_import_rejects_playback_overclaim(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_material_import_validator()
    report = _flipbook_atlas_material_import_report_for(tmp_path)
    report["summary"]["playback_verified"] = True

    with pytest.raises(SystemExit, match="playback"):
        check(report)


def test_flipbook_atlas_material_import_gate_is_wired_into_package_validation() -> None:
    assert "ue_flipbook_atlas_material_import.schema.json" in validator.REQUIRED_FILES
    assert "ue_flipbook_atlas_material_import.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_flipbook_atlas_material_import.py" in validator.REQUIRED_FILES
    assert (
        "ue_flipbook_atlas_material_import.schema.json",
        "ue_flipbook_atlas_material_import.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert callable(
        getattr(validator, "check_ue_flipbook_atlas_material_import_report", None)
    )
    assert "check_ue_flipbook_atlas_material_import_report()" in inspect.getsource(
        validator.main
    )


def _flipbook_atlas_card_mrq_validator():
    check = getattr(
        validator,
        "check_ue_flipbook_atlas_card_mrq_report_data",
        None,
    )
    assert callable(check), "missing S28 flipbook atlas card MRQ validator"
    return check


def _flipbook_atlas_card_mrq_report_for(tmp_path: Path) -> dict:
    s27 = _flipbook_atlas_material_import_report_for(tmp_path)
    atlas_hashes = [
        item["source_sha256"]
        for item in s27["texture_imports"]
    ]
    cards = []
    for item in s27["material_bindings"]:
        primitive_id = item["primitive_id"]
        cards.append(
            {
                "card_id": (
                    "atlas_focus_burst_card"
                    if primitive_id == "fx_manga_focus_burst_v1"
                    else "atlas_sword_slash_card"
                ),
                "atlas_id": item["atlas_id"],
                "primitive_id": primitive_id,
                "source_texture_id": item["source_texture_id"],
                "actor_label": (
                    "Amara_Toon_S28_FocusBurst_AtlasCard"
                    if primitive_id == "fx_manga_focus_burst_v1"
                    else "Amara_Toon_S28_SwordSlash_AtlasCard"
                ),
                "texture_asset_path": item["texture_asset_path"],
                "texture_asset_exists": True,
                "source_atlas_path": next(
                    source["source_atlas_path"]
                    for source in s27["texture_imports"]
                    if source["primitive_id"] == primitive_id
                ),
                "source_sha256": next(
                    source["source_sha256"]
                    for source in s27["texture_imports"]
                    if source["primitive_id"] == primitive_id
                ),
                "source_image_metadata": next(
                    copy.deepcopy(source["source_image_metadata"])
                    for source in s27["texture_imports"]
                    if source["primitive_id"] == primitive_id
                ),
                "material_instance_path": item["material_instance_path"],
                "material_instance_exists": True,
                "scalar_parameters": copy.deepcopy(item["scalar_parameters"]),
                "material_applied_to_card": True,
                "sequence_binding_created": True,
                "playback_verified": False,
                "frame_index_driven": False,
                "color_region": (
                    "cyan_focus"
                    if primitive_id == "fx_manga_focus_burst_v1"
                    else "magenta_slash"
                ),
            }
        )

    return {
        "mode": "flipbook_atlas_card_mrq_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "inside_unreal": True,
        "engine_version": "5.8.0",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s27_flipbook_atlas_material_import": {
                "exists": True,
                "path": "toon/ue_flipbook_atlas_material_import.latest.json",
                "evidence_level": s27["summary"]["highest_evidence_level"],
                "texture_imports_created": s27["summary"]["texture_imports_created"],
                "materials_bound_in_ue": s27["summary"]["materials_bound_in_ue"],
                "atlas_parameter_binding_count": s27["summary"]["atlas_parameter_binding_count"],
                "playback_verified": s27["summary"]["playback_verified"],
                "frames_rendered": s27["summary"]["frames_rendered"],
                "mrq_frames_rendered": s27["summary"]["mrq_frames_rendered"],
                "atlas_sha256_values": atlas_hashes,
            },
        },
        "render_level": {
            "asset_path": "/Game/Amara/Toon/Preview/LV_FlipbookAtlasCardMRQProbe",
            "exists": True,
        },
        "render_sequence": {
            "asset_path": "/Game/Amara/Toon/Sequencer/LS_S28_FlipbookAtlasCardMRQProbe",
            "exists": True,
            "camera_cut_created": True,
            "card_binding_count": 2,
        },
        "cards": cards,
        "commandline_job": {
            "executor_class": "AmaraToonS28FlipbookAtlasCardMRQExecutor",
            "output_resolution": {"x": 640, "y": 360},
            "job_created": True,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": True,
        },
        "render_budget": {
            "gate_id": "S28_flipbook_atlas_card_render_budget_manifest",
            "measured": True,
            "frame_count": 1,
            "output_file_count": 1,
            "output_total_bytes": 456,
        },
        "outputs": {
            "output_root": str(tmp_path),
            "manifest_path": str(tmp_path / "s28_flipbook_atlas_card_render_manifest.json"),
            "files": [
                {
                    "path": str(tmp_path / "s28_frame.png"),
                    "size_bytes": 456,
                    "sha256": "c" * 64,
                    "pixel_analysis": {
                        "decode_status": "decoded",
                        "width": 640,
                        "height": 360,
                        "non_black_pixels": 2000,
                        "unique_color_count": 20,
                        "visible_color_regions": ["cyan_focus", "magenta_slash"],
                        "visual_evidence_level": "nonblack_render_frame",
                    },
                }
            ],
        },
        "summary": {
            "highest_evidence_level": "flipbook_atlas_card_nonblack_render_frame",
            "card_count": 2,
            "atlas_backed_card_count": 2,
            "visible_card_count": 2,
            "frames_rendered": 1,
            "mrq_frames_rendered": 1,
            "output_hash_count": 1,
            "materials_applied_to_cards": 2,
            "playback_verified": False,
            "frame_index_driven": False,
            "boundary": (
                "Static atlas-backed 2D card MRQ evidence only; does not prove "
                "flipbook playback, frame-index animation, runtime Data Channel "
                "receipt, visible Niagara, true render layers, AOV output, "
                "production compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
    }


def test_flipbook_atlas_card_mrq_accepts_static_atlas_render(tmp_path: Path) -> None:
    check = _flipbook_atlas_card_mrq_validator()
    check(_flipbook_atlas_card_mrq_report_for(tmp_path))


def test_flipbook_atlas_card_mrq_rejects_stale_s27_atlas_hash(tmp_path: Path) -> None:
    check = _flipbook_atlas_card_mrq_validator()
    report = _flipbook_atlas_card_mrq_report_for(tmp_path)
    report["cards"][0]["source_sha256"] = "e" * 64

    with pytest.raises(SystemExit, match="S27 atlas hash"):
        check(report)


def test_flipbook_atlas_card_mrq_rejects_material_application_overclaim(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_card_mrq_validator()
    report = _flipbook_atlas_card_mrq_report_for(tmp_path)
    report["cards"][0]["material_instance_exists"] = False

    with pytest.raises(SystemExit, match="material application"):
        check(report)


def test_flipbook_atlas_card_mrq_rejects_playback_overclaim(tmp_path: Path) -> None:
    check = _flipbook_atlas_card_mrq_validator()
    report = _flipbook_atlas_card_mrq_report_for(tmp_path)
    report["summary"]["playback_verified"] = True

    with pytest.raises(SystemExit, match="playback"):
        check(report)


def test_flipbook_atlas_card_mrq_rejects_render_count_overclaim(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_card_mrq_validator()
    report = _flipbook_atlas_card_mrq_report_for(tmp_path)
    report["summary"]["frames_rendered"] = 2

    with pytest.raises(SystemExit, match="render count"):
        check(report)


def test_flipbook_atlas_card_mrq_gate_is_wired_into_package_validation() -> None:
    assert "ue_flipbook_atlas_card_mrq.schema.json" in validator.REQUIRED_FILES
    assert "ue_flipbook_atlas_card_mrq.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_flipbook_atlas_card_mrq.py" in validator.REQUIRED_FILES
    assert "UE58McpProbe/Content/Python/AmaraToonS28FlipbookAtlasCardMRQExecutor.py" in validator.REQUIRED_FILES
    assert (
        "ue_flipbook_atlas_card_mrq.schema.json",
        "ue_flipbook_atlas_card_mrq.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert callable(
        getattr(validator, "check_ue_flipbook_atlas_card_mrq_report", None)
    )
    assert "check_ue_flipbook_atlas_card_mrq_report()" in inspect.getsource(
        validator.main
    )


def _flipbook_atlas_frame_index_material_validator():
    check = getattr(
        validator,
        "check_ue_flipbook_atlas_frame_index_material_report_data",
        None,
    )
    assert callable(check), "missing S29 flipbook atlas frame-index material validator"
    return check


def _flipbook_atlas_frame_index_material_report_for(tmp_path: Path) -> dict:
    s27 = _flipbook_atlas_material_import_report_for(tmp_path)
    s28 = _flipbook_atlas_card_mrq_report_for(tmp_path)
    s28_hashes = [item["sha256"] for item in s28["outputs"]["files"]]
    materials = []
    for item in s27["material_bindings"]:
        primitive_id = item["primitive_id"]
        material_role_name = (
            "MangaFocusBurst"
            if primitive_id == "fx_manga_focus_burst_v1"
            else "SwordSlashArc"
        )
        texture = next(
            source
            for source in s27["texture_imports"]
            if source["primitive_id"] == primitive_id
        )
        scalar_parameters = copy.deepcopy(item["scalar_parameters"])
        scalar_parameters["FrameIndex"] = 0
        materials.append(
            {
                "binding_id": f"frameidx_{primitive_id}",
                "primitive_id": primitive_id,
                "atlas_id": item["atlas_id"],
                "source_texture_id": item["source_texture_id"],
                "source_sha256": texture["source_sha256"],
                "source_atlas_path": texture["source_atlas_path"],
                "source_image_metadata": copy.deepcopy(texture["source_image_metadata"]),
                "texture_asset_path": item["texture_asset_path"],
                "texture_asset_exists": True,
                "source_material_instance_path": item["material_instance_path"],
                "source_material_instance_exists": True,
                "frame_index_parent_material_path": (
                    f"/Game/Amara/Toon/Materials/FX2D/M_{material_role_name}2D_FrameIndex"
                ),
                "frame_index_parent_material_exists": True,
                "frame_index_material_instance_path": (
                    f"/Game/Amara/Toon/Materials/FX2D/MI_{material_role_name}2D_FrameIndex"
                ),
                "frame_index_material_instance_exists": True,
                "texture_parameter": "FlipbookTexture",
                "frame_index_parameter": "FrameIndex",
                "scalar_parameters": scalar_parameters,
                "frame_indices_planned": [0, 1],
                "uv_graph_created": True,
                "frame_index_parameter_bound": True,
                "tile_grid_parameter_bound": True,
                "material_bound_in_ue": True,
                "graph_status": "frame_index_uv_graph_bound",
                "graph_nodes": [
                    "MaterialExpressionTextureCoordinate",
                    "MaterialExpressionScalarParameter.FrameIndex",
                    "MaterialExpressionTextureSampleParameter2D",
                ],
                "playback_verified": False,
                "frames_rendered": 0,
                "mrq_output": False,
                "blocker": None,
                "error": None,
            }
        )

    return {
        "mode": "flipbook_atlas_frame_index_material_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "inside_unreal": True,
        "engine_version": "5.8.0",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s27_flipbook_atlas_material_import": {
                "exists": True,
                "path": "toon/ue_flipbook_atlas_material_import.latest.json",
                "evidence_level": s27["summary"]["highest_evidence_level"],
                "texture_imports_created": s27["summary"]["texture_imports_created"],
                "materials_bound_in_ue": s27["summary"]["materials_bound_in_ue"],
                "atlas_parameter_binding_count": s27["summary"]["atlas_parameter_binding_count"],
                "playback_verified": s27["summary"]["playback_verified"],
                "frames_rendered": s27["summary"]["frames_rendered"],
                "mrq_frames_rendered": s27["summary"]["mrq_frames_rendered"],
                "atlas_sha256_values": [
                    texture["source_sha256"]
                    for texture in s27["texture_imports"]
                ],
            },
            "s28_flipbook_atlas_card_mrq": {
                "exists": True,
                "path": "toon/ue_flipbook_atlas_card_mrq.latest.json",
                "evidence_level": s28["summary"]["highest_evidence_level"],
                "frames_rendered": s28["summary"]["frames_rendered"],
                "mrq_frames_rendered": s28["summary"]["mrq_frames_rendered"],
                "visible_card_count": s28["summary"]["visible_card_count"],
                "playback_verified": s28["summary"]["playback_verified"],
                "frame_index_driven": s28["summary"]["frame_index_driven"],
                "output_hash_values": s28_hashes,
            },
        },
        "api_surface": {
            "classes": {
                "MaterialEditingLibrary": True,
                "MaterialExpressionTextureCoordinate": True,
                "MaterialExpressionScalarParameter": True,
                "MaterialExpressionTextureSampleParameter2D": True,
            },
            "methods": {
                "MaterialEditingLibrary.create_material_expression": True,
                "MaterialEditingLibrary.connect_material_expressions": True,
                "MaterialEditingLibrary.connect_material_property": True,
                "MaterialEditingLibrary.set_material_instance_scalar_parameter_value": True,
            },
        },
        "frame_index_materials": materials,
        "summary": {
            "highest_evidence_level": "ue_flipbook_atlas_frame_index_material_graph_bound",
            "frame_index_material_count": 2,
            "frame_index_graph_bound_count": 2,
            "frame_index_parameter_binding_count": 2,
            "playback_verified": False,
            "frames_rendered": 0,
            "mrq_frames_rendered": 0,
            "boundary": (
                "Frame-index atlas material graph setup only; does not prove "
                "flipbook playback, rendered frame-index animation, runtime "
                "Data Channel receipt, visible Niagara, true render layers, "
                "AOV output, production compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Render two or more MRQ frames while changing FrameIndex.",
            "Verify per-frame output hash or pixel deltas before claiming playback.",
            "Promote verified playback into a true beauty/debug render-layer or AOV gate.",
        ],
    }


def test_flipbook_atlas_frame_index_material_accepts_graph_bound_setup(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_frame_index_material_validator()
    check(_flipbook_atlas_frame_index_material_report_for(tmp_path))


def test_flipbook_atlas_frame_index_material_rejects_invalid_s28_hash(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_frame_index_material_validator()
    report = _flipbook_atlas_frame_index_material_report_for(tmp_path)
    report["source_reports"]["s28_flipbook_atlas_card_mrq"]["output_hash_values"][0] = "not-a-sha"

    with pytest.raises(SystemExit, match="S28 output hash"):
        check(report)


def test_flipbook_atlas_frame_index_material_rejects_playback_overclaim(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_frame_index_material_validator()
    report = _flipbook_atlas_frame_index_material_report_for(tmp_path)
    report["summary"]["playback_verified"] = True

    with pytest.raises(SystemExit, match="playback"):
        check(report)


def test_flipbook_atlas_frame_index_material_rejects_render_overclaim(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_frame_index_material_validator()
    report = _flipbook_atlas_frame_index_material_report_for(tmp_path)
    report["summary"]["frames_rendered"] = 1

    with pytest.raises(SystemExit, match="render"):
        check(report)


def test_flipbook_atlas_frame_index_material_gate_is_wired_into_package_validation() -> None:
    assert "ue_flipbook_atlas_frame_index_material.schema.json" in validator.REQUIRED_FILES
    assert "ue_flipbook_atlas_frame_index_material.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_flipbook_atlas_frame_index_material.py" in validator.REQUIRED_FILES
    assert (
        "ue_flipbook_atlas_frame_index_material.schema.json",
        "ue_flipbook_atlas_frame_index_material.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert callable(
        getattr(validator, "check_ue_flipbook_atlas_frame_index_material_report", None)
    )
    assert "check_ue_flipbook_atlas_frame_index_material_report()" in inspect.getsource(
        validator.main
    )


def _flipbook_atlas_frame_index_state_mrq_validator():
    check = getattr(
        validator,
        "check_ue_flipbook_atlas_frame_index_state_mrq_report_data",
        None,
    )
    assert callable(check), "missing S30 flipbook atlas frame-index state MRQ validator"
    return check


def _decoded_pixel_analysis(
    non_black_pixels: int = 4200,
    unique_color_count: int = 512,
) -> dict:
    return {
        "decode_status": "decoded",
        "width": 640,
        "height": 360,
        "pixel_count": 640 * 360,
        "non_black_pixels": non_black_pixels,
        "unique_color_count": unique_color_count,
        "visual_evidence_level": "nonblack_render_frame",
        "color_region_counts": {
            "cyan_focus": 900,
            "magenta_slash": 750,
            "other_nonblack": max(0, non_black_pixels - 1650),
        },
        "visible_color_regions": ["cyan_focus", "magenta_slash"],
        "reason": None,
    }


def _flipbook_atlas_frame_index_state_mrq_report_for(tmp_path: Path) -> dict:
    s29 = _flipbook_atlas_frame_index_material_report_for(tmp_path)
    outputs = [
        {
            "path": str(tmp_path / "s30_frame_index_0000.png"),
            "size_bytes": 32123,
            "sha256": "a" * 64,
            "frame_index": 0,
            "frame_index_state_id": "frame_index_state_000",
            "frame_number": 0,
            "pixel_analysis": _decoded_pixel_analysis(4200, 512),
        },
        {
            "path": str(tmp_path / "s30_frame_index_0001.png"),
            "size_bytes": 34234,
            "sha256": "b" * 64,
            "frame_index": 1,
            "frame_index_state_id": "frame_index_state_001",
            "frame_number": 1,
            "pixel_analysis": _decoded_pixel_analysis(5600, 790),
        },
    ]
    state_records = []
    for output in outputs:
        state_records.append(
            {
                "state_id": output["frame_index_state_id"],
                "frame_number": output["frame_number"],
                "frame_index": output["frame_index"],
                "rendered": True,
                "output_sha256": output["sha256"],
                "visible_card_count": 2,
                "material_parameter_values": {
                    "fx_manga_focus_burst_v1": output["frame_index"],
                    "fx_sword_slash_arc_v1": output["frame_index"],
                },
            }
        )

    return {
        "mode": "flipbook_atlas_frame_index_state_mrq_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "inside_unreal": True,
        "engine_version": "5.8.0",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s29_flipbook_atlas_frame_index_material": {
                "exists": True,
                "path": "toon/ue_flipbook_atlas_frame_index_material.latest.json",
                "evidence_level": s29["summary"]["highest_evidence_level"],
                "frame_index_material_count": s29["summary"]["frame_index_material_count"],
                "frame_index_graph_bound_count": s29["summary"]["frame_index_graph_bound_count"],
                "frame_index_parameter_binding_count": s29["summary"]["frame_index_parameter_binding_count"],
                "playback_verified": s29["summary"]["playback_verified"],
                "frames_rendered": s29["summary"]["frames_rendered"],
                "mrq_frames_rendered": s29["summary"]["mrq_frames_rendered"],
            },
        },
        "render_level": {
            "asset_path": "/Game/Amara/Toon/Preview/LV_FlipbookAtlasFrameIndexMRQProbe",
            "exists": True,
        },
        "render_sequence": {
            "asset_path": "/Game/Amara/Toon/Sequencer/LS_S30_FlipbookAtlasFrameIndexMRQProbe",
            "exists": True,
            "frame_start": 0,
            "frame_end": 2,
            "camera_cut_created": True,
            "card_binding_count": 2,
        },
        "frame_index_states": state_records,
        "commandline_job": {
            "executor_class": "AmaraToonS30FrameIndexStateMRQExecutor",
            "job_created": True,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": True,
        },
        "outputs": {
            "output_root": str(tmp_path).replace("\\", "/"),
            "manifest_path": str(tmp_path / "s30_frame_index_state_mrq_manifest.json").replace("\\", "/"),
            "files": outputs,
        },
        "delta_analysis": {
            "hash_delta_verified": True,
            "pixel_delta_verified": True,
            "unique_output_hash_count": 2,
            "frame_index_values": [0, 1],
            "state_pair_count": 1,
        },
        "summary": {
            "highest_evidence_level": "flipbook_atlas_frame_index_state_delta_mrq_frames",
            "frame_index_states_rendered": 2,
            "frame_index_values_rendered": [0, 1],
            "frames_rendered": 2,
            "mrq_frames_rendered": 2,
            "output_hash_count": 2,
            "unique_output_hash_count": 2,
            "visible_card_count": 2,
            "frame_index_state_delta_verified": True,
            "playback_verified": True,
            "sequencer_animation_verified": False,
            "render_layer_aov_output": False,
            "boundary": (
                "FrameIndex state-delta MRQ evidence only; does not prove "
                "continuous Sequencer-driven animation, runtime Data Channel "
                "receipt, visible Niagara, true render layers, AOV output, "
                "production compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Drive FrameIndex from Sequencer or a runtime parameter collection.",
            "Promote verified playback into true beauty/debug render-layer or AOV output.",
        ],
    }


def test_flipbook_atlas_frame_index_state_mrq_accepts_hash_delta_playback(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_frame_index_state_mrq_validator()
    check(_flipbook_atlas_frame_index_state_mrq_report_for(tmp_path))


def test_flipbook_atlas_frame_index_state_mrq_rejects_missing_s29_graph(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_frame_index_state_mrq_validator()
    report = _flipbook_atlas_frame_index_state_mrq_report_for(tmp_path)
    report["source_reports"]["s29_flipbook_atlas_frame_index_material"][
        "frame_index_graph_bound_count"
    ] = 1

    with pytest.raises(SystemExit, match="S29 graph"):
        check(report)


def test_flipbook_atlas_frame_index_state_mrq_rejects_duplicate_output_hashes(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_frame_index_state_mrq_validator()
    report = _flipbook_atlas_frame_index_state_mrq_report_for(tmp_path)
    report["outputs"]["files"][1]["sha256"] = report["outputs"]["files"][0]["sha256"]
    report["frame_index_states"][1]["output_sha256"] = report["outputs"]["files"][0]["sha256"]
    report["delta_analysis"]["unique_output_hash_count"] = 1
    report["summary"]["unique_output_hash_count"] = 1

    with pytest.raises(SystemExit, match="hash delta"):
        check(report)


def test_flipbook_atlas_frame_index_state_mrq_rejects_sequencer_animation_overclaim(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_frame_index_state_mrq_validator()
    report = _flipbook_atlas_frame_index_state_mrq_report_for(tmp_path)
    report["summary"]["sequencer_animation_verified"] = True

    with pytest.raises(SystemExit, match="Sequencer"):
        check(report)


def test_flipbook_atlas_frame_index_state_mrq_gate_is_wired_into_package_validation() -> None:
    assert "ue_flipbook_atlas_frame_index_state_mrq.schema.json" in validator.REQUIRED_FILES
    assert "ue_flipbook_atlas_frame_index_state_mrq.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_flipbook_atlas_frame_index_state_mrq.py" in validator.REQUIRED_FILES
    assert "UE58McpProbe/Content/Python/AmaraToonS30FrameIndexStateMRQExecutor.py" in validator.REQUIRED_FILES
    assert (
        "ue_flipbook_atlas_frame_index_state_mrq.schema.json",
        "ue_flipbook_atlas_frame_index_state_mrq.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert callable(
        getattr(validator, "check_ue_flipbook_atlas_frame_index_state_mrq_report", None)
    )
    assert "check_ue_flipbook_atlas_frame_index_state_mrq_report()" in inspect.getsource(
        validator.main
    )


def test_flipbook_atlas_frame_index_state_mrq_executor_uses_runtime_material_state() -> None:
    source = Path(
        "UE58McpProbe/Content/Python/AmaraToonS30FrameIndexStateMRQExecutor.py"
    ).read_text(encoding="utf-8")

    assert "EditorAssetLibrary" not in source
    assert "MaterialEditingLibrary" not in source
    assert "create_dynamic_material_instance" in source
    assert "set_scalar_parameter_value" in source


def _flipbook_atlas_runtime_playback_mrq_validator():
    check = getattr(
        validator,
        "check_ue_flipbook_atlas_runtime_playback_mrq_report_data",
        None,
    )
    assert callable(check), "missing S31 flipbook atlas runtime playback MRQ validator"
    return check


def _flipbook_atlas_runtime_playback_mrq_report_for(tmp_path: Path) -> dict:
    s29 = _flipbook_atlas_frame_index_material_report_for(tmp_path)
    s30 = _flipbook_atlas_frame_index_state_mrq_report_for(tmp_path)
    outputs = [
        {
            "path": str(tmp_path / "s31_runtime_playback_0000.png"),
            "size_bytes": 32123,
            "sha256": "c" * 64,
            "frame_number": 0,
            "frame_index_estimate": 0,
            "pixel_analysis": _decoded_pixel_analysis(4300, 512),
        },
        {
            "path": str(tmp_path / "s31_runtime_playback_0001.png"),
            "size_bytes": 32223,
            "sha256": "c" * 64,
            "frame_number": 1,
            "frame_index_estimate": 0,
            "pixel_analysis": _decoded_pixel_analysis(4300, 512),
        },
        {
            "path": str(tmp_path / "s31_runtime_playback_0002.png"),
            "size_bytes": 35234,
            "sha256": "d" * 64,
            "frame_number": 2,
            "frame_index_estimate": 1,
            "pixel_analysis": _decoded_pixel_analysis(5700, 790),
        },
    ]
    materials = []
    for item in s29["frame_index_materials"]:
        materials.append(
            {
                "primitive_id": item["primitive_id"],
                "source_frame_index_material_instance_path": item[
                    "frame_index_material_instance_path"
                ],
                "runtime_parent_material_path": item[
                    "frame_index_parent_material_path"
                ].replace("_FrameIndex", "_RuntimePlayback"),
                "runtime_material_instance_path": item[
                    "frame_index_material_instance_path"
                ].replace("_FrameIndex", "_RuntimePlayback"),
                "runtime_material_exists": True,
                "runtime_material_bound_in_ue": True,
                "material_applied_to_card": True,
                "time_driven_frame_index_graph": True,
                "graph_nodes": [
                    "MaterialExpressionTime",
                    "MaterialExpressionCustom.RuntimeFrameIndexAtlasUV",
                ],
                "scalar_parameters": {
                    "FlipbookColumns": item["scalar_parameters"]["FlipbookColumns"],
                    "FlipbookRows": item["scalar_parameters"]["FlipbookRows"],
                    "FlipbookFrameCount": item["scalar_parameters"]["FlipbookFrameCount"],
                    "FlipbookFPS": item["scalar_parameters"]["FlipbookFPS"],
                },
            }
        )

    return {
        "mode": "flipbook_atlas_runtime_playback_mrq_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "inside_unreal": True,
        "engine_version": "5.8.0",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s29_flipbook_atlas_frame_index_material": {
                "exists": True,
                "path": "toon/ue_flipbook_atlas_frame_index_material.latest.json",
                "evidence_level": s29["summary"]["highest_evidence_level"],
                "frame_index_material_count": s29["summary"]["frame_index_material_count"],
                "frame_index_graph_bound_count": s29["summary"]["frame_index_graph_bound_count"],
                "frame_index_parameter_binding_count": s29["summary"]["frame_index_parameter_binding_count"],
                "playback_verified": s29["summary"]["playback_verified"],
                "frames_rendered": s29["summary"]["frames_rendered"],
                "mrq_frames_rendered": s29["summary"]["mrq_frames_rendered"],
            },
            "s30_flipbook_atlas_frame_index_state_mrq": {
                "exists": True,
                "path": "toon/ue_flipbook_atlas_frame_index_state_mrq.latest.json",
                "evidence_level": s30["summary"]["highest_evidence_level"],
                "frames_rendered": s30["summary"]["frames_rendered"],
                "mrq_frames_rendered": s30["summary"]["mrq_frames_rendered"],
                "unique_output_hash_count": s30["summary"]["unique_output_hash_count"],
                "frame_index_state_delta_verified": s30["summary"]["frame_index_state_delta_verified"],
                "playback_verified": s30["summary"]["playback_verified"],
                "sequencer_animation_verified": s30["summary"]["sequencer_animation_verified"],
                "render_layer_aov_output": s30["summary"]["render_layer_aov_output"],
            },
        },
        "render_level": {
            "asset_path": "/Game/Amara/Toon/Preview/LV_FlipbookAtlasRuntimePlaybackMRQProbe",
            "exists": True,
        },
        "render_sequence": {
            "asset_path": "/Game/Amara/Toon/Sequencer/LS_S31_FlipbookAtlasRuntimePlaybackMRQProbe",
            "exists": True,
            "frame_start": 0,
            "frame_end": 3,
            "camera_cut_created": True,
            "card_binding_count": 2,
            "runtime_material_card_count": 2,
            "frame_index_source": "material_time_node_runtime_playback",
        },
        "runtime_playback_materials": materials,
        "commandline_job": {
            "executor_class": "AmaraToonS31RuntimePlaybackMRQExecutor",
            "job_created": True,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": True,
            "single_mrq_job": True,
            "frame_range": {"start": 0, "end": 3},
        },
        "outputs": {
            "output_root": str(tmp_path).replace("\\", "/"),
            "manifest_path": str(tmp_path / "s31_runtime_playback_mrq_manifest.json").replace("\\", "/"),
            "files": outputs,
        },
        "playback_analysis": {
            "frame_index_source": "material_time_node_runtime_playback",
            "sequence_display_rate": 24,
            "runtime_playback_fps": 12,
            "frame_index_values": [0, 1],
            "hash_delta_verified": True,
            "pixel_delta_verified": True,
            "single_mrq_job_verified": True,
            "unique_output_hash_count": 2,
        },
        "summary": {
            "highest_evidence_level": "flipbook_atlas_runtime_frame_index_playback_mrq_frames",
            "frames_rendered": 3,
            "mrq_frames_rendered": 3,
            "output_hash_count": 3,
            "unique_output_hash_count": 2,
            "visible_card_count": 2,
            "runtime_playback_verified": True,
            "single_mrq_job_verified": True,
            "sequencer_animation_verified": False,
            "render_layer_aov_output": False,
            "boundary": (
                "Runtime time-driven atlas playback MRQ evidence only; does not "
                "prove Sequencer-driven parameter animation, runtime Data Channel "
                "receipt, visible Niagara, true render layers, AOV output, "
                "production compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Promote verified runtime playback into true beauty/debug render-layer or AOV output.",
            "Repeat with Data Channel impact or project-owned visible Niagara.",
        ],
    }


def test_flipbook_atlas_runtime_playback_mrq_accepts_single_job_runtime_playback(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_runtime_playback_mrq_validator()
    check(_flipbook_atlas_runtime_playback_mrq_report_for(tmp_path))


def test_flipbook_atlas_runtime_playback_mrq_rejects_missing_s30_delta(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_runtime_playback_mrq_validator()
    report = _flipbook_atlas_runtime_playback_mrq_report_for(tmp_path)
    report["source_reports"]["s30_flipbook_atlas_frame_index_state_mrq"][
        "frame_index_state_delta_verified"
    ] = False

    with pytest.raises(SystemExit, match="S30"):
        check(report)


def test_flipbook_atlas_runtime_playback_mrq_rejects_missing_frame_index_delta(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_runtime_playback_mrq_validator()
    report = _flipbook_atlas_runtime_playback_mrq_report_for(tmp_path)
    for output in report["outputs"]["files"]:
        output["frame_index_estimate"] = 0
    report["playback_analysis"]["frame_index_values"] = [0]

    with pytest.raises(SystemExit, match="frame-index delta"):
        check(report)


def test_flipbook_atlas_runtime_playback_mrq_rejects_sequencer_overclaim(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_runtime_playback_mrq_validator()
    report = _flipbook_atlas_runtime_playback_mrq_report_for(tmp_path)
    report["summary"]["sequencer_animation_verified"] = True

    with pytest.raises(SystemExit, match="Sequencer"):
        check(report)


def test_flipbook_atlas_runtime_playback_mrq_gate_is_wired_into_package_validation() -> None:
    assert "ue_flipbook_atlas_runtime_playback_mrq.schema.json" in validator.REQUIRED_FILES
    assert "ue_flipbook_atlas_runtime_playback_mrq.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_flipbook_atlas_runtime_playback_mrq.py" in validator.REQUIRED_FILES
    assert "UE58McpProbe/Content/Python/AmaraToonS31RuntimePlaybackMRQExecutor.py" in validator.REQUIRED_FILES
    assert (
        "ue_flipbook_atlas_runtime_playback_mrq.schema.json",
        "ue_flipbook_atlas_runtime_playback_mrq.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert callable(
        getattr(validator, "check_ue_flipbook_atlas_runtime_playback_mrq_report", None)
    )
    assert "check_ue_flipbook_atlas_runtime_playback_mrq_report()" in inspect.getsource(
        validator.main
    )


def test_flipbook_atlas_runtime_playback_mrq_executor_uses_single_job_runtime_material() -> None:
    source = Path(
        "UE58McpProbe/Content/Python/AmaraToonS31RuntimePlaybackMRQExecutor.py"
    ).read_text(encoding="utf-8")

    assert "EditorAssetLibrary" not in source
    assert "MaterialEditingLibrary" not in source
    assert "allocate_new_job" in source
    assert "single_mrq_job" in source
    assert "custom_start_frame = 0" in source
    assert "custom_end_frame = 3" in source


def _flipbook_atlas_sequencer_parameter_mrq_validator():
    check = getattr(
        validator,
        "check_ue_flipbook_atlas_sequencer_parameter_mrq_report_data",
        None,
    )
    assert callable(check), "missing S32 flipbook atlas Sequencer parameter MRQ validator"
    return check


def _flipbook_atlas_sequencer_parameter_mrq_report_for(tmp_path: Path) -> dict:
    s29 = _flipbook_atlas_frame_index_material_report_for(tmp_path)
    s31 = _flipbook_atlas_runtime_playback_mrq_report_for(tmp_path)
    outputs = [
        {
            "path": str(tmp_path / "s32_sequencer_parameter_0000.png"),
            "size_bytes": 32123,
            "sha256": "e" * 64,
            "frame_number": 0,
            "frame_index_estimate": 0,
            "pixel_analysis": _decoded_pixel_analysis(4300, 512),
        },
        {
            "path": str(tmp_path / "s32_sequencer_parameter_0001.png"),
            "size_bytes": 35234,
            "sha256": "f" * 64,
            "frame_number": 1,
            "frame_index_estimate": 1,
            "pixel_analysis": _decoded_pixel_analysis(5700, 790),
        },
    ]
    tracks = []
    for item in s29["frame_index_materials"]:
        tracks.append(
            {
                "primitive_id": item["primitive_id"],
                "actor_label": f"Amara_Toon_S32_{item['primitive_id']}_SequencerCard",
                "binding_id": f"binding-{item['primitive_id']}",
                "track_class": "MovieSceneComponentMaterialTrack",
                "section_class": "MovieSceneParameterSection",
                "material_index": 0,
                "parameter_name": "FrameIndex",
                "keyframes": [
                    {"frame_number": 0, "value": 0.0},
                    {"frame_number": 1, "value": 1.0},
                ],
                "keyframe_count": 2,
                "frame_index_keyframes_created": True,
                "api_surface_used": [
                    "LevelSequence.add_possessable",
                    "MovieSceneBindingProxy.add_track",
                    "MovieSceneParameterSection.add_scalar_parameter_key",
                ],
            }
        )

    return {
        "mode": "flipbook_atlas_sequencer_parameter_mrq_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "inside_unreal": True,
        "engine_version": "5.8.0",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s29_flipbook_atlas_frame_index_material": {
                "exists": True,
                "path": "toon/ue_flipbook_atlas_frame_index_material.latest.json",
                "evidence_level": s29["summary"]["highest_evidence_level"],
                "frame_index_material_count": s29["summary"]["frame_index_material_count"],
                "frame_index_graph_bound_count": s29["summary"]["frame_index_graph_bound_count"],
                "frame_index_parameter_binding_count": s29["summary"]["frame_index_parameter_binding_count"],
                "playback_verified": s29["summary"]["playback_verified"],
                "frames_rendered": s29["summary"]["frames_rendered"],
                "mrq_frames_rendered": s29["summary"]["mrq_frames_rendered"],
            },
            "s31_flipbook_atlas_runtime_playback_mrq": {
                "exists": True,
                "path": "toon/ue_flipbook_atlas_runtime_playback_mrq.latest.json",
                "evidence_level": s31["summary"]["highest_evidence_level"],
                "frames_rendered": s31["summary"]["frames_rendered"],
                "mrq_frames_rendered": s31["summary"]["mrq_frames_rendered"],
                "unique_output_hash_count": s31["summary"]["unique_output_hash_count"],
                "runtime_playback_verified": s31["summary"]["runtime_playback_verified"],
                "single_mrq_job_verified": s31["summary"]["single_mrq_job_verified"],
                "sequencer_animation_verified": s31["summary"]["sequencer_animation_verified"],
                "render_layer_aov_output": s31["summary"]["render_layer_aov_output"],
            },
        },
        "render_level": {
            "asset_path": "/Game/Amara/Toon/Preview/LV_FlipbookAtlasSequencerParameterMRQProbe",
            "exists": True,
        },
        "render_sequence": {
            "asset_path": "/Game/Amara/Toon/Sequencer/LS_S32_FlipbookAtlasSequencerParameterMRQProbe",
            "exists": True,
            "frame_start": 0,
            "frame_end": 2,
            "camera_cut_created": True,
            "card_binding_count": 2,
            "sequencer_material_parameter_tracks": 2,
            "frame_index_keyframes_created": True,
            "frame_index_parameter": "FrameIndex",
            "frame_index_source": "sequencer_material_parameter_track",
        },
        "sequencer_material_parameter_tracks": tracks,
        "commandline_job": {
            "executor_class": "AmaraToonS32SequencerParameterMRQExecutor",
            "job_created": True,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": True,
            "single_mrq_job": True,
            "frame_range": {"start": 0, "end": 2},
        },
        "outputs": {
            "output_root": str(tmp_path).replace("\\", "/"),
            "manifest_path": str(tmp_path / "s32_sequencer_parameter_mrq_manifest.json").replace("\\", "/"),
            "files": outputs,
        },
        "sequencer_playback_analysis": {
            "frame_index_source": "sequencer_material_parameter_track",
            "sequence_display_rate": 24,
            "frame_index_values": [0, 1],
            "hash_delta_verified": True,
            "pixel_delta_verified": True,
            "material_parameter_keyframes_verified": True,
            "single_mrq_job_verified": True,
            "unique_output_hash_count": 2,
        },
        "summary": {
            "highest_evidence_level": "flipbook_atlas_sequencer_parameter_mrq_frames",
            "frames_rendered": 2,
            "mrq_frames_rendered": 2,
            "output_hash_count": 2,
            "unique_output_hash_count": 2,
            "visible_card_count": 2,
            "sequencer_animation_verified": True,
            "material_parameter_keyframes_verified": True,
            "single_mrq_job_verified": True,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "render_layer_aov_output": False,
            "final_toon_quality_verified": False,
            "boundary": (
                "Sequencer-driven material parameter MRQ evidence only; does "
                "not prove runtime Data Channel receipt, visible Niagara, true "
                "render layers, AOV output, production compositing quality, or "
                "final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Promote verified Sequencer material-parameter playback into true beauty/debug render-layer or AOV output.",
            "Repeat with Data Channel impact or project-owned visible Niagara.",
        ],
    }


def test_flipbook_atlas_sequencer_parameter_mrq_accepts_keyed_material_parameter_playback(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_sequencer_parameter_mrq_validator()
    check(_flipbook_atlas_sequencer_parameter_mrq_report_for(tmp_path))


def test_flipbook_atlas_sequencer_parameter_mrq_rejects_missing_s31_runtime_playback(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_sequencer_parameter_mrq_validator()
    report = _flipbook_atlas_sequencer_parameter_mrq_report_for(tmp_path)
    report["source_reports"]["s31_flipbook_atlas_runtime_playback_mrq"][
        "runtime_playback_verified"
    ] = False

    with pytest.raises(SystemExit, match="S31"):
        check(report)


def test_flipbook_atlas_sequencer_parameter_mrq_rejects_missing_frame_index_keyframes(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_sequencer_parameter_mrq_validator()
    report = _flipbook_atlas_sequencer_parameter_mrq_report_for(tmp_path)
    report["render_sequence"]["sequencer_material_parameter_tracks"] = 1
    report["sequencer_material_parameter_tracks"][1]["keyframes"] = []

    with pytest.raises(SystemExit, match="Sequencer material parameter"):
        check(report)


def test_flipbook_atlas_sequencer_parameter_mrq_rejects_missing_frame_index_delta(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_sequencer_parameter_mrq_validator()
    report = _flipbook_atlas_sequencer_parameter_mrq_report_for(tmp_path)
    for output in report["outputs"]["files"]:
        output["frame_index_estimate"] = 0
    report["sequencer_playback_analysis"]["frame_index_values"] = [0]

    with pytest.raises(SystemExit, match="frame-index delta"):
        check(report)


def test_flipbook_atlas_sequencer_parameter_mrq_rejects_downstream_overclaims(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_sequencer_parameter_mrq_validator()
    overclaim_fields = [
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "Niagara"),
        ("render_layer_aov_output", "render layers/AOV"),
        ("final_toon_quality_verified", "final toon quality"),
    ]
    for field, message in overclaim_fields:
        report = _flipbook_atlas_sequencer_parameter_mrq_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_flipbook_atlas_sequencer_parameter_mrq_gate_is_wired_into_package_validation() -> None:
    assert "ue_flipbook_atlas_sequencer_parameter_mrq.schema.json" in validator.REQUIRED_FILES
    assert "ue_flipbook_atlas_sequencer_parameter_mrq.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_flipbook_atlas_sequencer_parameter_mrq.py" in validator.REQUIRED_FILES
    assert "UE58McpProbe/Content/Python/AmaraToonS32SequencerParameterMRQExecutor.py" in validator.REQUIRED_FILES
    assert (
        "ue_flipbook_atlas_sequencer_parameter_mrq.schema.json",
        "ue_flipbook_atlas_sequencer_parameter_mrq.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert callable(
        getattr(validator, "check_ue_flipbook_atlas_sequencer_parameter_mrq_report", None)
    )
    assert "check_ue_flipbook_atlas_sequencer_parameter_mrq_report()" in inspect.getsource(
        validator.main
    )


def test_flipbook_atlas_sequencer_parameter_probe_creates_material_parameter_tracks() -> None:
    source = Path(
        "toon/ue_scripts/toon_probe_flipbook_atlas_sequencer_parameter_mrq.py"
    ).read_text(encoding="utf-8")

    assert "MovieSceneComponentMaterialTrack" in source
    assert "add_scalar_parameter_key" in source
    assert "FrameIndex" in source
    assert "material_time_node_runtime_playback" not in source


def test_flipbook_atlas_sequencer_parameter_mrq_executor_uses_single_job_sequence_only() -> None:
    source = Path(
        "UE58McpProbe/Content/Python/AmaraToonS32SequencerParameterMRQExecutor.py"
    ).read_text(encoding="utf-8")

    assert "create_dynamic_material_instance" not in source
    assert "set_scalar_parameter_value" not in source
    assert "allocate_new_job" in source
    assert "single_mrq_job" in source
    assert "custom_start_frame = 0" in source
    assert "custom_end_frame = 2" in source


def test_flipbook_atlas_sequencer_parameter_mrq_executor_is_registered_for_command_line() -> None:
    source = Path("UE58McpProbe/Content/Python/init_unreal.py").read_text(encoding="utf-8")

    assert "import AmaraToonS32SequencerParameterMRQExecutor" in source
    assert "s32sequencerparameter" in source
    assert (
        "AmaraToonS32SequencerParameterMRQExecutor.AmaraToonS32SequencerParameterMRQExecutor"
        in source
    )


def _flipbook_atlas_render_budget_validator():
    check = getattr(
        validator,
        "check_ue_flipbook_atlas_render_budget_report_data",
        None,
    )
    assert callable(check), "missing S33 flipbook atlas render budget validator"
    return check


def _render_budget_for(
    *,
    gate_id: str,
    elapsed_seconds: float,
    frame_count: int,
    output_total_bytes: int,
) -> dict:
    seconds_per_frame = round(elapsed_seconds / frame_count, 3)
    return {
        "gate_id": gate_id,
        "status": "within_advisory_budget",
        "measured": True,
        "started_at": "2026-06-07T00:00:00+00:00",
        "finished_at": "2026-06-07T00:00:01+00:00",
        "elapsed_seconds": elapsed_seconds,
        "frame_count": frame_count,
        "seconds_per_frame": seconds_per_frame,
        "output_file_count": frame_count,
        "output_total_bytes": output_total_bytes,
        "advisory_thresholds": {
            "max_seconds_per_frame": 120.0,
            "max_bytes_per_frame": 5000000,
        },
        "budget_verdict": (
            f"{frame_count} frame(s) rendered in {elapsed_seconds:.3f}s "
            f"({seconds_per_frame:.3f}s/frame), {output_total_bytes} output bytes."
        ),
    }


def _flipbook_atlas_render_budget_report_for(tmp_path: Path) -> dict:
    s31 = _flipbook_atlas_runtime_playback_mrq_report_for(tmp_path)
    s32 = _flipbook_atlas_sequencer_parameter_mrq_report_for(tmp_path)
    s31["render_budget"] = _render_budget_for(
        gate_id="S31_flipbook_atlas_runtime_playback_render_budget_manifest",
        elapsed_seconds=0.541,
        frame_count=len(s31["outputs"]["files"]),
        output_total_bytes=sum(item["size_bytes"] for item in s31["outputs"]["files"]),
    )
    s32["render_budget"] = _render_budget_for(
        gate_id="S32_flipbook_atlas_sequencer_parameter_render_budget_manifest",
        elapsed_seconds=0.489,
        frame_count=len(s32["outputs"]["files"]),
        output_total_bytes=sum(item["size_bytes"] for item in s32["outputs"]["files"]),
    )
    source_reports = {
        "s31_flipbook_atlas_runtime_playback_mrq": {
            "exists": True,
            "path": "toon/ue_flipbook_atlas_runtime_playback_mrq.latest.json",
            "evidence_level": s31["summary"]["highest_evidence_level"],
            "frames_rendered": s31["summary"]["frames_rendered"],
            "mrq_frames_rendered": s31["summary"]["mrq_frames_rendered"],
            "output_hash_count": s31["summary"]["output_hash_count"],
            "unique_output_hash_count": s31["summary"]["unique_output_hash_count"],
            "runtime_playback_verified": s31["summary"]["runtime_playback_verified"],
            "single_mrq_job_verified": s31["summary"]["single_mrq_job_verified"],
            "sequencer_animation_verified": s31["summary"]["sequencer_animation_verified"],
            "render_layer_aov_output": s31["summary"]["render_layer_aov_output"],
            "render_budget": s31["render_budget"],
        },
        "s32_flipbook_atlas_sequencer_parameter_mrq": {
            "exists": True,
            "path": "toon/ue_flipbook_atlas_sequencer_parameter_mrq.latest.json",
            "evidence_level": s32["summary"]["highest_evidence_level"],
            "frames_rendered": s32["summary"]["frames_rendered"],
            "mrq_frames_rendered": s32["summary"]["mrq_frames_rendered"],
            "output_hash_count": s32["summary"]["output_hash_count"],
            "unique_output_hash_count": s32["summary"]["unique_output_hash_count"],
            "sequencer_animation_verified": s32["summary"]["sequencer_animation_verified"],
            "material_parameter_keyframes_verified": s32["summary"]["material_parameter_keyframes_verified"],
            "single_mrq_job_verified": s32["summary"]["single_mrq_job_verified"],
            "runtime_data_channel_receipt": s32["summary"]["runtime_data_channel_receipt"],
            "visible_niagara": s32["summary"]["visible_niagara"],
            "render_layer_aov_output": s32["summary"]["render_layer_aov_output"],
            "final_toon_quality_verified": s32["summary"]["final_toon_quality_verified"],
            "render_budget": s32["render_budget"],
        },
    }
    output_records = []
    for source_key, source_report in [
        ("s31_flipbook_atlas_runtime_playback_mrq", s31),
        ("s32_flipbook_atlas_sequencer_parameter_mrq", s32),
    ]:
        for item in source_report["outputs"]["files"]:
            output_records.append(
                {
                    "source_report_key": source_key,
                    "path": item["path"],
                    "sha256": item["sha256"],
                    "size_bytes": item["size_bytes"],
                    "frame_number": item["frame_number"],
                    "frame_index_estimate": item["frame_index_estimate"],
                    "visible_color_regions": item["pixel_analysis"]["visible_color_regions"],
                }
            )
    total_elapsed = round(
        sum(entry["render_budget"]["elapsed_seconds"] for entry in source_reports.values()),
        3,
    )
    total_frames = sum(entry["frames_rendered"] for entry in source_reports.values())
    total_bytes = sum(entry["render_budget"]["output_total_bytes"] for entry in source_reports.values())

    return {
        "generated_at": "2026-06-08T00:00:00+00:00",
        "inside_unreal": False,
        "mode": "flipbook_atlas_render_budget_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": source_reports,
        "output_records": output_records,
        "render_budget": {
            "gate_id": "S33_flipbook_atlas_render_budget_manifest",
            "status": "within_advisory_budget",
            "measured": True,
            "source_gate_count": 2,
            "frame_count": total_frames,
            "mrq_job_count": 2,
            "output_file_count": len(output_records),
            "output_hash_count": len(output_records),
            "unique_output_hash_count": len({item["sha256"] for item in output_records}),
            "output_total_bytes": total_bytes,
            "elapsed_seconds": total_elapsed,
            "average_seconds_per_frame": round(total_elapsed / total_frames, 3),
            "max_seconds_per_frame": 0.271,
            "advisory_thresholds": {
                "max_seconds_per_frame": 120.0,
                "max_bytes_per_frame": 5000000,
            },
        },
        "summary": {
            "highest_evidence_level": "flipbook_atlas_render_budget_manifest",
            "source_gate_count": 2,
            "frames_rendered": total_frames,
            "mrq_frames_rendered": total_frames,
            "mrq_job_count": 2,
            "output_hash_count": len(output_records),
            "unique_output_hash_count": len({item["sha256"] for item in output_records}),
            "output_total_bytes": total_bytes,
            "measured_render_budget": True,
            "within_advisory_budget": True,
            "new_frames_rendered": 0,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "render_layer_aov_output": False,
            "final_toon_quality_verified": False,
            "boundary": (
                "Render budget manifest over S31/S32 MRQ playback evidence only; "
                "does not prove runtime Data Channel receipt, visible Niagara, true "
                "render layers, AOV output, production compositing quality, or final "
                "toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Promote S31/S32 playback output into true beauty/debug render-layer or AOV output.",
            "Repeat the budget manifest with runtime Data Channel impact-frame evidence.",
        ],
    }


def test_flipbook_atlas_render_budget_accepts_s31_s32_budget_manifest(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_render_budget_validator()
    check(_flipbook_atlas_render_budget_report_for(tmp_path))


def test_flipbook_atlas_render_budget_rejects_missing_source_budget(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_render_budget_validator()
    report = _flipbook_atlas_render_budget_report_for(tmp_path)
    del report["source_reports"]["s31_flipbook_atlas_runtime_playback_mrq"]["render_budget"][
        "elapsed_seconds"
    ]

    with pytest.raises(SystemExit, match="render budget"):
        check(report)


def test_flipbook_atlas_render_budget_rejects_stale_source_evidence(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_render_budget_validator()
    report = _flipbook_atlas_render_budget_report_for(tmp_path)
    report["source_reports"]["s31_flipbook_atlas_runtime_playback_mrq"][
        "runtime_playback_verified"
    ] = False

    with pytest.raises(SystemExit, match="S31"):
        check(report)


def test_flipbook_atlas_render_budget_rejects_output_total_mismatch(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_render_budget_validator()
    report = _flipbook_atlas_render_budget_report_for(tmp_path)
    report["render_budget"]["output_total_bytes"] += 1

    with pytest.raises(SystemExit, match="output_total_bytes"):
        check(report)


def test_flipbook_atlas_render_budget_rejects_downstream_overclaims(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_render_budget_validator()
    overclaim_fields = [
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "Niagara"),
        ("render_layer_aov_output", "render layers/AOV"),
        ("final_toon_quality_verified", "final toon quality"),
    ]
    for field, message in overclaim_fields:
        report = _flipbook_atlas_render_budget_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_flipbook_atlas_render_budget_gate_is_wired_into_package_validation() -> None:
    assert "ue_flipbook_atlas_render_budget.schema.json" in validator.REQUIRED_FILES
    assert "ue_flipbook_atlas_render_budget.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_flipbook_atlas_render_budget.py" in validator.REQUIRED_FILES
    assert (
        "ue_flipbook_atlas_render_budget.schema.json",
        "ue_flipbook_atlas_render_budget.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "flipbook-atlas-render-budget-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_flipbook_atlas_render_budget_report", None)
    )
    assert "check_ue_flipbook_atlas_render_budget_report()" in inspect.getsource(
        validator.main
    )


def _texture_material_adherence_validator():
    check = getattr(validator, "check_ue_texture_material_adherence_report_data", None)
    assert callable(check), "missing S21 material adherence validator"
    return check


def _texture_material_adherence_report_for(tmp_path: Path) -> dict:
    source_report = _texture_source_report_for(tmp_path)
    source_outputs = []
    bindings = []
    for texture in source_report["textures"]:
        source_output = copy.deepcopy(texture["output_file"])
        metadata = source_output["image_metadata"]
        metadata["transparent_pixels"] = 1
        metadata["non_transparent_pixels"] = metadata["pixel_count"] - 1
        source_outputs.append(source_output)
        bindings.append(
            {
                "binding_id": f"matbind_{texture['primitive_id']}",
                "texture_id": texture["texture_id"],
                "primitive_id": texture["primitive_id"],
                "operation_id": texture["operation_id"],
                "source_policy": "project_owned_procedural",
                "source_texture_path": source_output["path"],
                "source_sha256": source_output["sha256"],
                "source_image_metadata": copy.deepcopy(metadata),
                "texture_asset_path": f"/Game/Amara/FX/Textures/T_{texture['texture_id']}",
                "material_instance_path": (
                    f"/Game/Amara/FX/Materials/MI_{texture['primitive_id']}"
                ),
                "texture_parameter": "FXTexture",
                "imported_to_ue": False,
                "material_bound_in_ue": False,
                "binding_status": "planned_not_imported",
                "adherence_checks": {
                    "source_hash_matches_report": True,
                    "source_alpha_coverage_ok": True,
                    "project_owned_source": True,
                    "ue_import_overclaim_guard": True,
                    "material_binding_overclaim_guard": True,
                },
            }
        )

    return {
        "mode": "texture_material_adherence_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "inside_unreal": False,
        "target_primitive_ids": source_report["target_primitive_ids"],
        "source_reports": {
            "s20_texture_source_2d_fx": {
                "exists": True,
                "evidence_level": source_report["summary"]["highest_evidence_level"],
                "source_texture_count": source_report["summary"]["texture_count"],
                "source_output_hash_count": source_report["summary"]["output_hash_count"],
            }
        },
        "material_bindings": bindings,
        "source_outputs": source_outputs,
        "summary": {
            "highest_evidence_level": (
                "project_owned_texture_material_adherence_manifest"
            ),
            "source_policy": "project_owned_procedural",
            "binding_count": len(bindings),
            "source_texture_count": len(source_report["textures"]),
            "source_output_hash_count": len(source_outputs),
            "transparent_source_pixel_count": sum(
                output["image_metadata"]["transparent_pixels"]
                for output in source_outputs
            ),
            "texture_imports_created": 0,
            "materials_bound_in_ue": 0,
            "frames_rendered": 0,
            "boundary": (
                "Source-bound material adherence only; does not prove UE Texture2D import, "
                "material instance binding, Sequencer placement, or rendered-frame quality."
            ),
        },
    }


def _texture_material_import_validator():
    check = getattr(validator, "check_ue_texture_material_import_report_data", None)
    assert callable(check), "missing S22 material import validator"
    return check


def _texture_material_import_report_for(tmp_path: Path) -> dict:
    adherence_report = _texture_material_adherence_report_for(tmp_path)
    asset_paths = {
        "fx_manga_focus_burst_v1": {
            "texture": "/Game/Amara/Toon/Textures/FX/TX_FocusBurst_Source",
            "parent_material": "/Game/Amara/Toon/Materials/FX2D/M_MangaFocusBurst2D_Texture",
            "material_instance": "/Game/Amara/Toon/Materials/FX2D/MI_MangaFocusBurst2D_Texture",
        },
        "fx_sword_slash_arc_v1": {
            "texture": "/Game/Amara/Toon/Textures/FX/TX_SwordSlashArc_Source",
            "parent_material": "/Game/Amara/Toon/Materials/FX2D/M_SwordSlashArc2D_Texture",
            "material_instance": "/Game/Amara/Toon/Materials/FX2D/MI_SwordSlashArc2D_Texture",
        },
    }
    texture_imports = []
    material_bindings = []
    source_bindings = []
    for binding in adherence_report["material_bindings"]:
        paths = asset_paths[binding["primitive_id"]]
        source_binding = copy.deepcopy(binding)
        source_binding["texture_asset_path"] = paths["texture"]
        source_binding["material_instance_path"] = paths["material_instance"]
        source_bindings.append(source_binding)
        texture_imports.append(
            {
                "binding_id": binding["binding_id"],
                "texture_id": binding["texture_id"],
                "primitive_id": binding["primitive_id"],
                "operation_id": binding["operation_id"],
                "source_policy": "project_owned_procedural",
                "source_texture_path": binding["source_texture_path"],
                "source_sha256": binding["source_sha256"],
                "source_image_metadata": copy.deepcopy(binding["source_image_metadata"]),
                "texture_asset_path": paths["texture"],
                "texture_asset_exists": True,
                "asset_class": "Texture2D",
                "import_status": "imported_or_loaded",
                "imported_to_ue": True,
            }
        )
        material_bindings.append(
            {
                "binding_id": binding["binding_id"],
                "texture_id": binding["texture_id"],
                "primitive_id": binding["primitive_id"],
                "operation_id": binding["operation_id"],
                "source_policy": "project_owned_procedural",
                "texture_asset_path": paths["texture"],
                "texture_asset_exists": True,
                "parent_material_path": paths["parent_material"],
                "parent_material_exists": True,
                "material_instance_path": paths["material_instance"],
                "material_instance_exists": True,
                "texture_parameter": binding["texture_parameter"],
                "material_bound_in_ue": True,
                "binding_status": "texture_parameter_bound",
            }
        )

    return {
        "mode": "texture_material_import_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "inside_unreal": True,
        "engine_version": "5.8.0",
        "target_primitive_ids": adherence_report["target_primitive_ids"],
        "source_reports": {
            "s21_texture_material_adherence": {
                "exists": True,
                "evidence_level": (
                    adherence_report["summary"]["highest_evidence_level"]
                ),
                "binding_count": adherence_report["summary"]["binding_count"],
                "source_output_hash_count": (
                    adherence_report["summary"]["source_output_hash_count"]
                ),
            }
        },
        "api_surface": {
            "classes": {
                "AssetImportTask": True,
                "TextureFactory": True,
                "MaterialFactoryNew": True,
                "MaterialInstanceConstantFactoryNew": True,
                "MaterialEditingLibrary": True,
            }
        },
        "texture_imports": texture_imports,
        "material_bindings": material_bindings,
        "source_bindings": source_bindings,
        "summary": {
            "highest_evidence_level": "ue_texture2d_material_binding_assets",
            "source_policy": "project_owned_procedural",
            "texture_import_count": len(texture_imports),
            "material_binding_count": len(material_bindings),
            "texture_imports_created": len(texture_imports),
            "materials_bound_in_ue": len(material_bindings),
            "frames_rendered": 0,
            "boundary": (
                "UE Texture2D import and material instance texture binding only; "
                "does not prove Sequencer placement, MRQ output, flipbook playback, "
                "or final toon compositing."
            ),
        },
    }


def _texture_card_mrq_validator():
    check = getattr(validator, "check_ue_texture_card_mrq_report_data", None)
    assert callable(check), "missing S23 texture card MRQ validator"
    return check


def _texture_card_mrq_report_for(tmp_path: Path) -> dict:
    s22 = _texture_material_import_report_for(tmp_path)
    source_hashes = [
        item["source_sha256"]
        for item in s22["texture_imports"]
    ]
    cards = []
    for item in s22["material_bindings"]:
        cards.append(
            {
                "card_id": (
                    "focus_burst_card"
                    if item["primitive_id"] == "fx_manga_focus_burst_v1"
                    else "sword_slash_card"
                ),
                "primitive_id": item["primitive_id"],
                "operation_id": item["operation_id"],
                "actor_label": (
                    "Amara_Toon_S23_FocusBurst_TextureCard"
                    if item["primitive_id"] == "fx_manga_focus_burst_v1"
                    else "Amara_Toon_S23_SwordSlash_TextureCard"
                ),
                "texture_asset_path": item["texture_asset_path"],
                "texture_asset_exists": True,
                "source_sha256": next(
                    source["source_sha256"]
                    for source in s22["texture_imports"]
                    if source["primitive_id"] == item["primitive_id"]
                ),
                "material_instance_path": item["material_instance_path"],
                "material_instance_exists": True,
                "material_applied_to_card": True,
                "sequence_binding_created": True,
                "color_region": (
                    "cyan_focus"
                    if item["primitive_id"] == "fx_manga_focus_burst_v1"
                    else "magenta_slash"
                ),
            }
        )

    return {
        "mode": "texture_card_mrq_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "inside_unreal": True,
        "engine_version": "5.8.0",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s22_texture_material_import": {
                "exists": True,
                "evidence_level": s22["summary"]["highest_evidence_level"],
                "texture_imports_created": s22["summary"]["texture_imports_created"],
                "materials_bound_in_ue": s22["summary"]["materials_bound_in_ue"],
                "source_sha256_values": source_hashes,
            },
            "s19_two_card_fx_library": {
                "exists": True,
                "evidence_level": "two_card_nonblack_render_frame",
            },
        },
        "render_level": {
            "asset_path": "/Game/Amara/Toon/Preview/LV_TextureCardMRQProbe",
            "exists": True,
        },
        "render_sequence": {
            "asset_path": "/Game/Amara/Toon/Sequencer/LS_S23_TextureCardMRQProbe",
            "exists": True,
            "camera_cut_created": True,
            "card_binding_count": 2,
        },
        "cards": cards,
        "commandline_job": {
            "executor_class": "AmaraToonS23TextureCardMRQExecutor",
            "output_resolution": {"x": 640, "y": 360},
            "job_created": True,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": True,
        },
        "render_budget": {
            "gate_id": "S23_texture_card_render_budget_manifest",
            "measured": True,
            "frame_count": 1,
            "output_file_count": 1,
            "output_total_bytes": 123,
        },
        "outputs": {
            "output_root": str(tmp_path),
            "manifest_path": str(tmp_path / "s23_texture_card_render_manifest.json"),
            "files": [
                {
                    "path": str(tmp_path / "s23_frame.png"),
                    "size_bytes": 123,
                    "sha256": "b" * 64,
                    "pixel_analysis": {
                        "decode_status": "decoded",
                        "width": 640,
                        "height": 360,
                        "non_black_pixels": 1000,
                        "unique_color_count": 10,
                        "visible_color_regions": ["cyan_focus", "magenta_slash"],
                        "visual_evidence_level": "nonblack_render_frame",
                    },
                }
            ],
        },
        "summary": {
            "highest_evidence_level": "texture_card_nonblack_render_frame",
            "card_count": 2,
            "texture_backed_card_count": 2,
            "visible_card_count": 2,
            "frames_rendered": 1,
            "output_hash_count": 1,
            "materials_applied_to_cards": 2,
            "boundary": (
                "Texture-backed 2D card MRQ evidence only; does not prove final toon "
                "quality, flipbook playback, visible project-owned Niagara, or Data Channel receipt."
            ),
            "primary_blocker": None,
        },
    }


def _texture_card_layer_split_validator():
    check = getattr(validator, "check_ue_texture_card_layer_split_report_data", None)
    assert callable(check), "missing S24 texture card layer split validator"
    return check


def _texture_card_layer_split_report_for(tmp_path: Path) -> dict:
    s23 = _texture_card_mrq_report_for(tmp_path)
    s19 = _two_card_report_for(
        tmp_path / "s19_two_card_render_manifest.json",
        sha256="a" * 64,
    )
    return {
        "mode": "texture_card_layer_split_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "inside_unreal": False,
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s23_texture_card_mrq": {
                "exists": True,
                "path": "toon/ue_texture_card_mrq.latest.json",
                "evidence_level": s23["summary"]["highest_evidence_level"],
                "frames_rendered": s23["summary"]["frames_rendered"],
                "output_hash_count": s23["summary"]["output_hash_count"],
                "visible_card_count": s23["summary"]["visible_card_count"],
            },
            "s19_two_card_fx_library": {
                "exists": True,
                "path": "toon/ue_two_card_fx_library.latest.json",
                "evidence_level": s19["summary"]["highest_evidence_level"],
                "frames_rendered": s19["summary"]["frames_rendered"],
                "output_hash_count": s19["summary"]["output_hash_count"],
                "visible_card_count": s19["summary"]["visible_card_count"],
            },
        },
        "layers": [
            {
                "layer_id": "beauty_proxy",
                "layer_role": "beauty",
                "source_gate": "S23_texture_card_mrq",
                "source_report_key": "s23_texture_card_mrq",
                "source_evidence_level": s23["summary"]["highest_evidence_level"],
                "primitive_ids": s23["target_primitive_ids"],
                "output_files": copy.deepcopy(s23["outputs"]["files"]),
                "visible_color_regions": ["cyan_focus", "magenta_slash"],
                "render_authority": "mrq_texture_card_proxy",
            },
            {
                "layer_id": "debug_proxy",
                "layer_role": "debug",
                "source_gate": "S19_two_card_fx_library",
                "source_report_key": "s19_two_card_fx_library",
                "source_evidence_level": s19["summary"]["highest_evidence_level"],
                "primitive_ids": s19["target_primitive_ids"],
                "output_files": copy.deepcopy(s19["outputs"]["files"]),
                "visible_color_regions": ["cyan_focus", "magenta_slash"],
                "render_authority": "mrq_debug_card_proxy",
            },
        ],
        "summary": {
            "highest_evidence_level": "beauty_debug_proxy_split_manifest",
            "layer_count": 2,
            "source_frame_count": 2,
            "new_frames_rendered": 0,
            "output_hash_count": 2,
            "beauty_layer_count": 1,
            "debug_layer_count": 1,
            "boundary": (
                "Beauty/debug proxy split manifest only; does not prove true UE render "
                "layers, AOV output, production compositing quality, flipbook playback, "
                "visible project-owned Niagara, runtime Data Channel receipt, or final "
                "toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Implement true MRQ/MRG beauty/debug render-layer or AOV output.",
            "Repeat the split with flipbook playback instead of static texture cards.",
        ],
    }


def _ndc_report_for(manifest_path: Path, payload_ids: list[str]) -> dict:
    return {
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target": {
            "primitive_id": "ndc_toon_impact_v1",
            "operation_id": "op_ndc_impact",
            "shot_id": "shot_020",
            "sequence": "/Game/Test/LS_Shot_020",
        },
        "listener_asset": {
            "asset_path": "/Game/Test/NDC_ToonImpact",
            "exists": True,
        },
        "payload_contract": {
            "frame_range": {"start": 96, "end": 102},
            "payloads": [{"payload_id": payload_id} for payload_id in payload_ids],
        },
        "binding_manifest": {
            "path": str(manifest_path),
            "written": True,
            "target_sequence": "/Game/Test/LS_Shot_020",
            "target_sequence_exists": True,
            "payload_count": len(payload_ids),
            "rollback_entries": ["remove manifest"],
        },
    }


def _ndc_binding_manifest_for(payload_ids: list[str]) -> dict:
    return {
        "manifest_id": "S18_ndc_toon_impact_binding_manifest",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "primitive_id": "ndc_toon_impact_v1",
        "operation_id": "op_ndc_impact",
        "shot_id": "shot_020",
        "target_sequence": "/Game/Test/LS_Shot_020",
        "target_sequence_exists": True,
        "listener_asset_path": "/Game/Test/NDC_ToonImpact",
        "listener_asset_exists": True,
        "payload_count": len(payload_ids),
        "frame_range": {"start": 96, "end": 102},
        "payload_ids": payload_ids,
        "rollback_entries": ["remove manifest"],
    }


def test_ndc_binding_manifest_file_check_accepts_matching_manifest(tmp_path: Path) -> None:
    manifest_path = tmp_path / "S18_ndc_toon_impact_binding_manifest.json"
    payload_ids = ["hit_000", "hit_001"]
    manifest_path.write_text(
        json.dumps(_ndc_binding_manifest_for(payload_ids)),
        encoding="utf-8",
    )

    validator.check_ndc_binding_manifest_file(
        _ndc_report_for(manifest_path, payload_ids),
        expected_count=2,
    )


def test_ndc_binding_manifest_file_check_rejects_stale_payload_ids(tmp_path: Path) -> None:
    manifest_path = tmp_path / "S18_ndc_toon_impact_binding_manifest.json"
    manifest_path.write_text(
        json.dumps(_ndc_binding_manifest_for(["hit_000", "stale_hit"])),
        encoding="utf-8",
    )

    with pytest.raises(SystemExit, match="payload_ids mismatch"):
        validator.check_ndc_binding_manifest_file(
            _ndc_report_for(manifest_path, ["hit_000", "hit_001"]),
            expected_count=2,
        )


def test_ndc_binding_manifest_file_check_rejects_missing_written_manifest(tmp_path: Path) -> None:
    missing_manifest = tmp_path / "missing_ndc_binding_manifest.json"

    with pytest.raises(SystemExit, match="binding manifest missing"):
        validator.check_ndc_binding_manifest_file(
            _ndc_report_for(missing_manifest, ["hit_000", "hit_001"]),
            expected_count=2,
        )


def _two_card_report_for(manifest_path: Path, sha256: str = "a" * 64) -> dict:
    return {
        "mode": "two_card_fx_library_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "commandline_job": {
            "executor_class": "AmaraToonS19TwoCardMRQExecutor",
            "sequence": "/Game/Test/LS_S19",
            "output_resolution": {"x": 640, "y": 360},
        },
        "render_budget": {
            "gate_id": "S20_render_budget_manifest",
            "frame_count": 1,
            "output_file_count": 1,
            "output_total_bytes": 123,
        },
        "outputs": {
            "manifest_path": str(manifest_path),
            "files": [
                {
                    "path": "frame.png",
                    "size_bytes": 123,
                    "sha256": sha256,
                }
            ],
        },
        "summary": {
            "highest_evidence_level": "two_card_nonblack_render_frame",
            "frames_rendered": 1,
            "output_hash_count": 1,
            "visible_card_count": 2,
        },
    }


def test_two_card_render_manifest_file_check_accepts_matching_manifest(tmp_path: Path) -> None:
    manifest_path = tmp_path / "s19_two_card_render_manifest.json"
    report = _two_card_report_for(manifest_path)
    manifest_path.write_text(json.dumps(report), encoding="utf-8")

    validator.check_two_card_render_manifest_file(report)


def test_two_card_render_manifest_file_check_rejects_stale_output_hash(tmp_path: Path) -> None:
    manifest_path = tmp_path / "s19_two_card_render_manifest.json"
    report = _two_card_report_for(manifest_path)
    stale_manifest = _two_card_report_for(manifest_path, sha256="b" * 64)
    manifest_path.write_text(json.dumps(stale_manifest), encoding="utf-8")

    with pytest.raises(SystemExit, match="output files mismatch"):
        validator.check_two_card_render_manifest_file(report)


def test_two_card_render_manifest_file_check_rejects_missing_manifest_when_output_exists(
    tmp_path: Path,
) -> None:
    output = tmp_path / "frame.png"
    output.write_bytes(b"visible-frame")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    missing_manifest = tmp_path / "missing_s19_render_manifest.json"
    report = _two_card_report_for(missing_manifest, sha256=digest)
    report["outputs"]["files"][0]["path"] = str(output)
    report["outputs"]["files"][0]["size_bytes"] = output.stat().st_size

    with pytest.raises(SystemExit, match="render manifest missing"):
        validator.check_two_card_render_manifest_file(report)


def test_two_card_render_manifest_file_check_allows_missing_manifest_without_local_output(
    tmp_path: Path,
) -> None:
    missing_manifest = tmp_path / "missing_s19_render_manifest.json"

    validator.check_two_card_render_manifest_file(_two_card_report_for(missing_manifest))


def test_documented_output_hash_check_accepts_current_hash(tmp_path: Path) -> None:
    digest = hashlib.sha256(b"render").hexdigest()
    (tmp_path / "report.json").write_text(
        json.dumps({"outputs": {"files": [{"sha256": digest}]}}),
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(f"S19 hash {digest}\n", encoding="utf-8")

    validator.check_documented_output_hashes(
        [{"report": "report.json", "references": {"README.md": 1}}],
        root=tmp_path,
    )


def test_documented_output_hash_check_rejects_stale_hash(tmp_path: Path) -> None:
    current_digest = hashlib.sha256(b"current-render").hexdigest()
    stale_digest = hashlib.sha256(b"stale-render").hexdigest()
    (tmp_path / "report.json").write_text(
        json.dumps({"outputs": {"files": [{"sha256": current_digest}]}}),
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(f"S19 hash {stale_digest}\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="documented output hash missing"):
        validator.check_documented_output_hashes(
            [{"report": "report.json", "references": {"README.md": 1}}],
            root=tmp_path,
        )


def test_documented_sha256_registry_accepts_registered_hash(tmp_path: Path) -> None:
    digest = hashlib.sha256(b"registered").hexdigest()
    (tmp_path / "evidence.latest.json").write_text(
        json.dumps({"outputs": {"files": [{"sha256": digest}]}}),
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(f"documented {digest}\n", encoding="utf-8")

    validator.check_documented_sha256_values_are_registered(root=tmp_path)


def test_documented_sha256_registry_rejects_unregistered_hash(tmp_path: Path) -> None:
    registered = hashlib.sha256(b"registered").hexdigest()
    stale = hashlib.sha256(b"stale").hexdigest()
    (tmp_path / "evidence.latest.json").write_text(
        json.dumps({"outputs": {"files": [{"sha256": registered}]}}),
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(f"documented {stale}\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="unregistered SHA-256"):
        validator.check_documented_sha256_values_are_registered(root=tmp_path)


def test_markdown_local_link_check_accepts_existing_relative_targets(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (tmp_path / "target.md").write_text("target\n", encoding="utf-8")
    (docs / "README.md").write_text(
        "\n".join(
            [
                "[target](../target.md)",
                "[target anchor](../target.md#section)",
                "[external](https://example.com/review)",
                "[page anchor](#local-section)",
            ]
        ),
        encoding="utf-8",
    )

    validator.check_markdown_local_links(root=tmp_path)


def test_markdown_local_link_check_rejects_missing_relative_target(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("[missing](missing.md)\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="broken markdown local links"):
        validator.check_markdown_local_links(root=tmp_path)


def test_markdown_link_validation_root_includes_research_handoff() -> None:
    validation_root = validator.markdown_link_validation_root()

    assert validation_root == validator.ROOT.parent
    assert (validation_root / "OPUS_REVIEW_HANDOFF.md").is_file()


def test_closure_review_signals_do_not_pin_variable_counts() -> None:
    closure = validator.ROOT / "reviews/opus/2026-06-06-toon-review-closure.md"
    text = closure.read_text(encoding="utf-8")

    for signal in [
        "MARKDOWN LOCAL LINKS OK",
        "DOCUMENTED OUTPUT HASHES OK",
        "DOCUMENTED SHA-256 REGISTRY OK",
    ]:
        assert signal in text
    assert not re.search(r"(OK count=\d+|\b\d+\s+passed\b)", text)
