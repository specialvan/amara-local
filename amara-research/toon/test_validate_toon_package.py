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


def _research_file(relative_path: str) -> Path:
    return validator.ROOT.parent / relative_path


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
    source = _research_file(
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
    source = _research_file(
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
    source = _research_file(
        "toon/ue_scripts/toon_probe_flipbook_atlas_sequencer_parameter_mrq.py"
    ).read_text(encoding="utf-8")

    assert "MovieSceneComponentMaterialTrack" in source
    assert "add_scalar_parameter_key" in source
    assert "FrameIndex" in source
    assert "material_time_node_runtime_playback" not in source


def test_flipbook_atlas_sequencer_parameter_mrq_executor_uses_single_job_sequence_only() -> None:
    source = _research_file(
        "UE58McpProbe/Content/Python/AmaraToonS32SequencerParameterMRQExecutor.py"
    ).read_text(encoding="utf-8")

    assert "create_dynamic_material_instance" not in source
    assert "set_scalar_parameter_value" not in source
    assert "allocate_new_job" in source
    assert "single_mrq_job" in source
    assert "custom_start_frame = 0" in source
    assert "custom_end_frame = 2" in source


def test_flipbook_atlas_sequencer_parameter_mrq_executor_is_registered_for_command_line() -> None:
    source = _research_file("UE58McpProbe/Content/Python/init_unreal.py").read_text(
        encoding="utf-8"
    )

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


def _flipbook_atlas_layer_aov_mrq_validator():
    check = getattr(
        validator,
        "check_ue_flipbook_atlas_layer_aov_mrq_report_data",
        None,
    )
    assert callable(check), "missing S34 flipbook atlas layer/AOV MRQ validator"
    return check


def _s34_output_file(
    tmp_path: Path,
    *,
    layer_role: str,
    frame_number: int,
    sha256: str,
    size_bytes: int,
) -> dict:
    return {
        "path": str(tmp_path / f"s34_{layer_role}_{frame_number:04d}.png"),
        "size_bytes": size_bytes,
        "sha256": sha256,
        "layer_role": layer_role,
        "frame_number": frame_number,
        "frame_index_estimate": frame_number,
        "pixel_analysis": {
            "decode_status": "decoded",
            "width": 640,
            "height": 360,
            "non_black_pixels": 2000 + frame_number,
            "unique_color_count": 100 + frame_number,
            "visual_evidence_level": "nonblack_render_frame",
            "visible_color_regions": ["cyan_focus", "magenta_slash"],
        },
    }


def _flipbook_atlas_layer_aov_mrq_report_for(tmp_path: Path) -> dict:
    beauty_files = [
        _s34_output_file(
            tmp_path,
            layer_role="beauty",
            frame_number=0,
            sha256="1" * 64,
            size_bytes=100000,
        ),
        _s34_output_file(
            tmp_path,
            layer_role="beauty",
            frame_number=1,
            sha256="2" * 64,
            size_bytes=100100,
        ),
    ]
    debug_files = [
        _s34_output_file(
            tmp_path,
            layer_role="debug",
            frame_number=0,
            sha256="3" * 64,
            size_bytes=75000,
        ),
        _s34_output_file(
            tmp_path,
            layer_role="debug",
            frame_number=1,
            sha256="4" * 64,
            size_bytes=75100,
        ),
    ]
    all_files = beauty_files + debug_files
    total_bytes = sum(item["size_bytes"] for item in all_files)
    return {
        "generated_at": "2026-06-08T00:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0",
        "mode": "flipbook_atlas_layer_aov_mrq_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s32_flipbook_atlas_sequencer_parameter_mrq": {
                "exists": True,
                "path": "toon/ue_flipbook_atlas_sequencer_parameter_mrq.latest.json",
                "evidence_level": "flipbook_atlas_sequencer_parameter_mrq_frames",
                "frames_rendered": 2,
                "mrq_frames_rendered": 2,
                "unique_output_hash_count": 2,
                "sequencer_animation_verified": True,
                "material_parameter_keyframes_verified": True,
                "single_mrq_job_verified": True,
                "render_layer_aov_output": False,
            },
            "s24_texture_card_layer_split": {
                "exists": True,
                "path": "toon/ue_texture_card_layer_split.latest.json",
                "evidence_level": "beauty_debug_proxy_split_manifest",
                "new_frames_rendered": 0,
            },
        },
        "render_level": {
            "asset_path": "/Game/Amara/Toon/Preview/LV_FlipbookAtlasLayerAOVMRQProbe",
            "exists": True,
        },
        "render_sequences": [
            {
                "layer_role": "beauty",
                "asset_path": "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe",
                "exists": True,
                "camera_cut_created": True,
                "card_binding_count": 2,
                "frame_index_keyframes_created": True,
            },
            {
                "layer_role": "debug",
                "asset_path": "/Game/Amara/Toon/Sequencer/LS_S34_DebugLayerMRQProbe",
                "exists": True,
                "camera_cut_created": True,
                "card_binding_count": 2,
                "frame_index_keyframes_created": False,
            },
        ],
        "layers": [
            {
                "layer_id": "beauty_mrq_layer",
                "layer_role": "beauty",
                "render_authority": "ue_mrq_layer_sequence",
                "material_source": "s32_frame_index_atlas_materials",
                "sequence": "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe",
                "frame_count": 2,
                "output_files": beauty_files,
                "visible_color_regions": ["cyan_focus", "magenta_slash"],
            },
            {
                "layer_id": "debug_mrq_layer",
                "layer_role": "debug",
                "render_authority": "ue_mrq_layer_sequence",
                "material_source": "s19_debug_flat_materials",
                "sequence": "/Game/Amara/Toon/Sequencer/LS_S34_DebugLayerMRQProbe.LS_S34_DebugLayerMRQProbe",
                "frame_count": 2,
                "output_files": debug_files,
                "visible_color_regions": ["cyan_focus", "magenta_slash"],
            },
        ],
        "commandline_job": {
            "executor_class": "AmaraToonS34LayerAOVMRQExecutor",
            "job_count": 2,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": True,
            "frame_range": {"start": 0, "end": 2},
        },
        "outputs": {
            "output_root": str(tmp_path),
            "manifest_path": str(tmp_path / "s34_layer_aov_mrq_manifest.json"),
            "files": all_files,
        },
        "render_budget": {
            "gate_id": "S34_flipbook_atlas_layer_aov_render_budget_manifest",
            "status": "within_advisory_budget",
            "measured": True,
            "layer_count": 2,
            "frame_count": 4,
            "mrq_job_count": 2,
            "output_file_count": 4,
            "output_hash_count": 4,
            "unique_output_hash_count": 4,
            "output_total_bytes": total_bytes,
            "elapsed_seconds": 1.2,
            "average_seconds_per_frame": 0.3,
            "advisory_thresholds": {
                "max_seconds_per_frame": 120.0,
                "max_bytes_per_frame": 5000000,
            },
        },
        "summary": {
            "highest_evidence_level": "flipbook_atlas_true_mrq_layer_outputs",
            "layer_count": 2,
            "beauty_layer_count": 1,
            "debug_layer_count": 1,
            "frames_rendered": 4,
            "mrq_frames_rendered": 4,
            "mrq_job_count": 2,
            "output_hash_count": 4,
            "unique_output_hash_count": 4,
            "output_total_bytes": total_bytes,
            "new_frames_rendered": 4,
            "true_mrq_layer_output": True,
            "render_layer_aov_output": True,
            "mrg_aov_output": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "boundary": (
                "UE MRQ beauty/debug layer output evidence only; it does not prove "
                "MRG AOV output, runtime Data Channel receipt, visible Niagara, "
                "production compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Promote the MRQ layer split into a Movie Render Graph callback/AOV manifest.",
            "Repeat with Data Channel impact-frame evidence.",
        ],
    }


def test_flipbook_atlas_layer_aov_mrq_accepts_true_mrq_layer_outputs(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_layer_aov_mrq_validator()
    check(_flipbook_atlas_layer_aov_mrq_report_for(tmp_path))


def test_flipbook_atlas_layer_aov_mrq_rejects_proxy_split_without_new_frames(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_layer_aov_mrq_validator()
    report = _flipbook_atlas_layer_aov_mrq_report_for(tmp_path)
    report["summary"]["new_frames_rendered"] = 0

    with pytest.raises(SystemExit, match="new frames"):
        check(report)


def test_flipbook_atlas_layer_aov_mrq_rejects_aov_overclaim(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_layer_aov_mrq_validator()
    report = _flipbook_atlas_layer_aov_mrq_report_for(tmp_path)
    report["summary"]["mrg_aov_output"] = True

    with pytest.raises(SystemExit, match="MRG AOV"):
        check(report)


def test_flipbook_atlas_layer_aov_mrq_gate_is_wired_into_package_validation() -> None:
    assert "ue_flipbook_atlas_layer_aov_mrq.schema.json" in validator.REQUIRED_FILES
    assert "ue_flipbook_atlas_layer_aov_mrq.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_flipbook_atlas_layer_aov_mrq.py" in validator.REQUIRED_FILES
    assert "UE58McpProbe/Content/Python/AmaraToonS34LayerAOVMRQExecutor.py" in validator.REQUIRED_FILES
    assert (
        "ue_flipbook_atlas_layer_aov_mrq.schema.json",
        "ue_flipbook_atlas_layer_aov_mrq.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "flipbook-atlas-layer-aov-mrq-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_flipbook_atlas_layer_aov_mrq_report", None)
    )
    assert "check_ue_flipbook_atlas_layer_aov_mrq_report()" in inspect.getsource(
        validator.main
    )


def _flipbook_atlas_mrg_callback_manifest_validator():
    check = getattr(
        validator,
        "check_ue_flipbook_atlas_mrg_callback_manifest_report_data",
        None,
    )
    assert callable(check), "missing S35 flipbook atlas MRG callback manifest validator"
    return check


def _mrg_callback_source_report() -> dict:
    return {
        "exists": True,
        "path": "toon/ue_mrg_manifest_probe.latest.json",
        "evidence_level": "mrg_callback_surface_detected",
        "mrg_callback_surface_detected": True,
        "movie_pipeline_queue_detected": True,
        "render_job_created": False,
        "frames_rendered": 0,
    }


def _flipbook_atlas_mrg_callback_manifest_report_for(tmp_path: Path) -> dict:
    s34 = _flipbook_atlas_layer_aov_mrq_report_for(tmp_path)
    s34_summary = s34["summary"]
    source_reports = {
        "s12_mrg_manifest_probe": _mrg_callback_source_report(),
        "s34_flipbook_atlas_layer_aov_mrq": {
            "exists": True,
            "path": "toon/ue_flipbook_atlas_layer_aov_mrq.latest.json",
            "evidence_level": s34_summary["highest_evidence_level"],
            "layer_count": s34_summary["layer_count"],
            "frames_rendered": s34_summary["frames_rendered"],
            "mrq_frames_rendered": s34_summary["mrq_frames_rendered"],
            "mrq_job_count": s34_summary["mrq_job_count"],
            "output_hash_count": s34_summary["output_hash_count"],
            "unique_output_hash_count": s34_summary["unique_output_hash_count"],
            "output_total_bytes": s34_summary["output_total_bytes"],
            "true_mrq_layer_output": s34_summary["true_mrq_layer_output"],
            "render_layer_aov_output": s34_summary["render_layer_aov_output"],
            "mrg_aov_output": s34_summary["mrg_aov_output"],
            "runtime_data_channel_receipt": s34_summary["runtime_data_channel_receipt"],
            "visible_niagara": s34_summary["visible_niagara"],
            "final_toon_quality_verified": s34_summary["final_toon_quality_verified"],
            "render_budget": s34["render_budget"],
        },
    }
    callback_records = []
    output_records = []
    for layer in s34["layers"]:
        files = layer["output_files"]
        callback_records.append(
            {
                "event_type": "layer_job_finished",
                "callback_source": "MoviePipelinePythonHostExecutor.on_movie_pipeline_finished",
                "layer_role": layer["layer_role"],
                "aov_role": layer["layer_role"],
                "sequence": layer["sequence"],
                "frame_count": len(files),
                "output_hashes": [item["sha256"] for item in files],
                "output_paths": [item["path"] for item in files],
                "source_report_key": "s34_flipbook_atlas_layer_aov_mrq",
            }
        )
        for item in files:
            output_records.append(
                {
                    "source_report_key": "s34_flipbook_atlas_layer_aov_mrq",
                    "layer_role": item["layer_role"],
                    "aov_role": item["layer_role"],
                    "path": item["path"],
                    "sha256": item["sha256"],
                    "size_bytes": item["size_bytes"],
                    "frame_number": item["frame_number"],
                    "visible_color_regions": item["pixel_analysis"]["visible_color_regions"],
                }
            )
    return {
        "generated_at": "2026-06-08T00:00:00+00:00",
        "inside_unreal": False,
        "mode": "flipbook_atlas_mrg_callback_manifest_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": source_reports,
        "callback_manifest": {
            "contract_version": "toon-mrg-aov-callback-manifest-v1",
            "requested_surface": "MovieGraphScriptBase",
            "implementation_surface": "MoviePipelinePythonHostExecutor_fallback",
            "mrg_callback_surface_detected": True,
            "movie_graph_callback_executed": False,
            "mrq_executor_callback_manifest": True,
            "layer_count": 2,
            "frame_count": 4,
            "aov_roles": ["beauty", "debug"],
            "manifest_path": str(tmp_path / "s35_mrg_callback_manifest.json"),
        },
        "callback_records": callback_records,
        "output_records": output_records,
        "summary": {
            "highest_evidence_level": "mrq_executor_callback_manifest_over_mrq_layers",
            "source_gate_count": 2,
            "callback_record_count": 2,
            "layer_count": 2,
            "frames_rendered": 4,
            "mrq_frames_rendered": 4,
            "mrq_job_count": 2,
            "output_hash_count": 4,
            "unique_output_hash_count": 4,
            "output_total_bytes": s34_summary["output_total_bytes"],
            "new_frames_rendered": 0,
            "mrg_callback_surface_detected": True,
            "mrq_executor_callback_manifest": True,
            "movie_graph_callback_executed": False,
            "render_layer_aov_output": True,
            "mrg_aov_output": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "boundary": (
                "MRQ executor callback manifest over S34 UE/MRQ layer outputs only; "
                "it does not prove Movie Render Graph callback execution, MRG AOV "
                "output, runtime Data Channel receipt, visible Niagara, production "
                "compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Execute a true Movie Render Graph script callback or graph preset for the same layer records.",
            "Repeat the callback manifest with runtime Data Channel impact-frame evidence.",
        ],
    }


def test_flipbook_atlas_mrg_callback_manifest_accepts_mrq_callback_records(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_mrg_callback_manifest_validator()
    check(_flipbook_atlas_mrg_callback_manifest_report_for(tmp_path))


def test_flipbook_atlas_mrg_callback_manifest_rejects_record_count_mismatch(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_mrg_callback_manifest_validator()
    report = _flipbook_atlas_mrg_callback_manifest_report_for(tmp_path)
    report["summary"]["callback_record_count"] += 1

    with pytest.raises(SystemExit, match="callback record"):
        check(report)


def test_flipbook_atlas_mrg_callback_manifest_rejects_mrg_overclaims(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_mrg_callback_manifest_validator()
    for field, message in [
        ("movie_graph_callback_executed", "Movie Render Graph callback"),
        ("mrg_aov_output", "MRG AOV"),
    ]:
        report = _flipbook_atlas_mrg_callback_manifest_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_flipbook_atlas_mrg_callback_manifest_rejects_output_hash_mismatch(
    tmp_path: Path,
) -> None:
    check = _flipbook_atlas_mrg_callback_manifest_validator()
    report = _flipbook_atlas_mrg_callback_manifest_report_for(tmp_path)
    report["callback_records"][0]["output_hashes"][0] = "f" * 64

    with pytest.raises(SystemExit, match="output hash"):
        check(report)


def test_flipbook_atlas_mrg_callback_manifest_gate_is_wired_into_package_validation() -> None:
    assert "ue_flipbook_atlas_mrg_callback_manifest.schema.json" in validator.REQUIRED_FILES
    assert "ue_flipbook_atlas_mrg_callback_manifest.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_flipbook_atlas_mrg_callback_manifest.py" in validator.REQUIRED_FILES
    assert (
        "ue_flipbook_atlas_mrg_callback_manifest.schema.json",
        "ue_flipbook_atlas_mrg_callback_manifest.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "flipbook-atlas-mrg-callback-manifest-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_flipbook_atlas_mrg_callback_manifest_report", None)
    )
    assert "check_ue_flipbook_atlas_mrg_callback_manifest_report()" in inspect.getsource(
        validator.main
    )


def _mrg_callback_execution_probe_validator():
    check = getattr(
        validator,
        "check_ue_mrg_callback_execution_probe_report_data",
        None,
    )
    assert callable(check), "missing S45 MRG callback execution probe validator"
    return check


def _s35_callback_manifest_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_flipbook_atlas_mrg_callback_manifest.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "callback_record_count": summary["callback_record_count"],
        "frames_rendered": summary["frames_rendered"],
        "mrq_frames_rendered": summary["mrq_frames_rendered"],
        "mrq_job_count": summary["mrq_job_count"],
        "output_hash_count": summary["output_hash_count"],
        "unique_output_hash_count": summary["unique_output_hash_count"],
        "output_total_bytes": summary["output_total_bytes"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "mrg_callback_surface_detected": summary["mrg_callback_surface_detected"],
        "mrq_executor_callback_manifest": summary["mrq_executor_callback_manifest"],
        "movie_graph_callback_executed": summary["movie_graph_callback_executed"],
        "render_layer_aov_output": summary["render_layer_aov_output"],
        "mrg_aov_output": summary["mrg_aov_output"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
    }


def _mrg_callback_execution_probe_report_for(tmp_path: Path) -> dict:
    s35 = _flipbook_atlas_mrg_callback_manifest_report_for(tmp_path)
    return {
        "generated_at": "2026-06-08T01:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0-test",
        "mode": "mrg_callback_execution_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s12_mrg_manifest_probe": _mrg_callback_source_report(),
            "s35_mrg_callback_manifest": _s35_callback_manifest_source_entry_from_report(s35),
        },
        "callback_contract": {
            "contract_version": "toon-mrg-callback-execution-probe-v1",
            "graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
            "python_callback_module": "AmaraToonS45MovieGraphCallback",
            "python_callback_class": "AmaraToonS45MovieGraphCallback",
            "script_base_class": "MovieGraphScriptBase",
            "execute_script_node_class": "MovieGraphExecuteScriptNode",
            "callback_methods": [
                "on_job_start",
                "on_job_finished",
                "on_shot_start",
                "on_shot_finished",
                "is_per_shot_callback_needed",
            ],
            "callback_receipt_path": str(tmp_path / "s45_movie_graph_callback_events.json"),
        },
        "graph_config_probe": {
            "graph_config_asset_created": True,
            "graph_config_asset_exists": True,
            "execute_script_node_created": True,
            "python_callback_class_registered": True,
            "execute_script_node_script_bound": True,
            "output_setting_node_created": True,
            "png_output_node_created": True,
            "deferred_render_node_created": True,
            "render_layer_node_created": True,
            "graph_edges_created": 5,
            "queue_job_created": True,
            "graph_preset_bound_to_queue_job": True,
            "render_requested": False,
            "callback_receipt_written": False,
        },
        "execution_records": [],
        "attempts": [
            {
                "operation_id": "s45_001_source_gate_link",
                "capability": "mrg_callback_source_gate_link",
                "status": "succeeded",
                "evidence_level": "source_reports_linked",
                "api_surface_used": ["S12", "S35"],
                "target_asset_path": None,
                "details": {"source_gate_count": 2},
                "blocker": None,
            },
            {
                "operation_id": "s45_002_graph_config_asset",
                "capability": "movie_graph_config_asset_setup",
                "status": "succeeded",
                "evidence_level": "movie_graph_config_asset_created",
                "api_surface_used": ["MovieGraphConfig", "AssetTools.create_asset"],
                "target_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
                "details": {"graph_config_asset_exists": True},
                "blocker": None,
            },
            {
                "operation_id": "s45_003_execute_script_node",
                "capability": "movie_graph_execute_script_node_setup",
                "status": "succeeded",
                "evidence_level": "movie_graph_execute_script_node_bound",
                "api_surface_used": ["MovieGraphExecuteScriptNode", "MovieGraphScriptBase"],
                "target_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
                "details": {
                    "execute_script_node_created": True,
                    "execute_script_node_script_bound": True,
                },
                "blocker": None,
            },
            {
                "operation_id": "s45_004_queue_job_graph_preset",
                "capability": "movie_graph_queue_job_binding",
                "status": "succeeded",
                "evidence_level": "movie_graph_preset_bound_to_queue_job",
                "api_surface_used": ["MoviePipelineQueue", "MoviePipelineExecutorJob.set_graph_preset"],
                "target_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
                "details": {"queue_job_created": True, "render_requested": False},
                "blocker": None,
            },
            {
                "operation_id": "s45_005_no_graph_render_execution",
                "capability": "movie_graph_render_execution_boundary",
                "status": "skipped_not_rendered",
                "evidence_level": "no_movie_graph_render_execution",
                "api_surface_used": [],
                "target_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
                "details": {"frames_rendered": 0},
                "blocker": "S45 stops before render execution; callback firing remains a later gate.",
            },
        ],
        "summary": {
            "highest_evidence_level": "mrg_execute_script_node_graph_bound_no_render",
            "source_gate_count": 2,
            "graph_config_asset_created": True,
            "graph_config_asset_exists": True,
            "execute_script_node_created": True,
            "python_callback_class_registered": True,
            "execute_script_node_script_bound": True,
            "graph_preset_bound_to_queue_job": True,
            "queue_job_created": True,
            "render_requested": False,
            "movie_graph_callback_executed": False,
            "callback_receipt_written": False,
            "callback_record_count": 0,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "mrg_aov_output": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": (
                "S45 created and bound a Movie Graph Execute Script node but did not render, "
                "so no callback execution receipt exists."
            ),
            "boundary": (
                "Movie Graph config, Execute Script node, Python callback class, and queue-job "
                "graph preset binding only; it does not prove Movie Render Graph callback "
                "execution, MRG AOV output, runtime Data Channel receipt, visible Niagara, "
                "production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Run the Movie Graph queue job and require callback receipt records from the Python MovieGraphScriptBase subclass.",
            "Promote callback receipt records into true MRG AOV output hashes.",
            "Repeat with runtime Data Channel impact-frame evidence.",
        ],
    }


def test_mrg_callback_execution_probe_accepts_graph_bound_no_render_gate(
    tmp_path: Path,
) -> None:
    check = _mrg_callback_execution_probe_validator()
    check(_mrg_callback_execution_probe_report_for(tmp_path))


def test_mrg_callback_execution_probe_rejects_missing_s35_source(
    tmp_path: Path,
) -> None:
    check = _mrg_callback_execution_probe_validator()
    report = _mrg_callback_execution_probe_report_for(tmp_path)
    del report["source_reports"]["s35_mrg_callback_manifest"]

    with pytest.raises(SystemExit, match="S35"):
        check(report)


def test_mrg_callback_execution_probe_rejects_graph_setup_gaps(
    tmp_path: Path,
) -> None:
    check = _mrg_callback_execution_probe_validator()
    for field, message in [
        ("graph_config_asset_created", "graph config"),
        ("execute_script_node_created", "Execute Script"),
        ("python_callback_class_registered", "Python callback"),
        ("execute_script_node_script_bound", "script binding"),
        ("graph_preset_bound_to_queue_job", "queue job"),
    ]:
        report = _mrg_callback_execution_probe_report_for(tmp_path)
        report["graph_config_probe"][field] = False
        report["summary"][field] = False
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_callback_execution_probe_rejects_execution_or_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_callback_execution_probe_validator()
    for field, message in [
        ("render_requested", "render request"),
        ("movie_graph_callback_executed", "Movie Render Graph callback"),
        ("callback_receipt_written", "callback receipt"),
        ("mrg_aov_output", "MRG AOV"),
        ("runtime_data_channel_receipt", "receipt"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_callback_execution_probe_report_for(tmp_path)
        if field in report["graph_config_probe"]:
            report["graph_config_probe"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_callback_execution_probe_rejects_rendered_frame_overclaim(
    tmp_path: Path,
) -> None:
    check = _mrg_callback_execution_probe_validator()
    report = _mrg_callback_execution_probe_report_for(tmp_path)
    report["summary"]["frames_rendered"] = 1

    with pytest.raises(SystemExit, match="frames"):
        check(report)


def test_mrg_callback_execution_probe_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_callback_execution_probe.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_callback_execution_probe.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_mrg_callback_execution.py" in validator.REQUIRED_FILES
    assert "UE58McpProbe/Content/Python/AmaraToonS45MovieGraphCallback.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_callback_execution_probe.schema.json",
        "ue_mrg_callback_execution_probe.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-callback-execution-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_callback_execution_probe_report", None)
    )
    assert "check_ue_mrg_callback_execution_probe_report()" in inspect.getsource(
        validator.main
    )


def _mrg_queue_execution_probe_validator():
    check = getattr(
        validator,
        "check_ue_mrg_queue_execution_probe_report_data",
        None,
    )
    assert callable(check), "missing S46 MRG queue execution probe validator"
    return check


def _s45_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_callback_execution_probe.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "graph_config_asset_created": summary["graph_config_asset_created"],
        "graph_config_asset_exists": summary["graph_config_asset_exists"],
        "execute_script_node_created": summary["execute_script_node_created"],
        "python_callback_class_registered": summary["python_callback_class_registered"],
        "execute_script_node_script_bound": summary["execute_script_node_script_bound"],
        "graph_preset_bound_to_queue_job": summary["graph_preset_bound_to_queue_job"],
        "queue_job_created": summary["queue_job_created"],
        "render_requested": summary["render_requested"],
        "movie_graph_callback_executed": summary["movie_graph_callback_executed"],
        "callback_receipt_written": summary["callback_receipt_written"],
        "callback_record_count": summary["callback_record_count"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "mrg_aov_output": summary["mrg_aov_output"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
    }


def _mrg_queue_execution_probe_report_for(tmp_path: Path) -> dict:
    s45 = _mrg_callback_execution_probe_report_for(tmp_path)
    return {
        "generated_at": "2026-06-08T02:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0-test",
        "mode": "mrg_queue_execution_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s45_mrg_callback_execution_probe": _s45_source_entry_from_report(s45),
        },
        "callback_contract": {
            "contract_version": "toon-mrg-queue-execution-probe-v1",
            "graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
            "python_callback_module": "AmaraToonS45MovieGraphCallback",
            "python_callback_class": "AmaraToonS45MovieGraphCallback",
            "callback_receipt_path": str(tmp_path / "s46_movie_graph_callback_events.json"),
        },
        "graph_config_probe": {
            "graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
            "graph_config_asset_exists": True,
            "execute_script_node_created": True,
            "python_callback_class_registered": True,
            "execute_script_node_script_bound": True,
            "graph_preset_bound_to_queue_job": True,
            "graph_output_directory_overridden": True,
            "graph_output_directory": str(tmp_path),
        },
        "commandline_job": {
            "executor_class": "AmaraToonS46MovieGraphQueueExecutor",
            "pipeline_class": "MovieGraphPipeline",
            "pipeline_init_route": "direct_movie_graph_pipeline_initialize",
            "map": "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe",
            "sequence": "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe",
            "graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
            "output_directory": str(tmp_path),
            "file_name_format": "s46_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "job_created": True,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": False,
            "frame_range": {"start": 0, "end": 2},
            "error": "S46 render finished without callback receipt records.",
        },
        "callback_receipt": {
            "path": str(tmp_path / "s46_movie_graph_callback_events.json"),
            "exists": False,
            "event_count": 0,
            "events": [],
        },
        "outputs": {
            "output_root": str(tmp_path),
            "manifest_path": str(tmp_path / "s46_mrg_queue_execution_manifest.json"),
            "files": [],
        },
        "render_budget": {
            "gate_id": "S46_mrg_queue_execution_render_budget_manifest",
            "status": "render_requested_no_callback_receipt",
            "measured": False,
            "frame_count": 0,
            "output_file_count": 0,
            "output_hash_count": 0,
            "output_total_bytes": 0,
        },
        "attempts": [
            {
                "operation_id": "s46_001_source_gate_link",
                "capability": "mrg_queue_execution_source_gate_link",
                "status": "succeeded",
                "evidence_level": "source_reports_linked",
                "api_surface_used": ["S45"],
                "target_asset_path": None,
                "details": {"source_gate_count": 1},
                "blocker": None,
            },
            {
                "operation_id": "s46_002_movie_graph_queue_execution",
                "capability": "movie_graph_queue_execution",
                "status": "render_requested_no_callback_receipt",
                "evidence_level": "mrg_queue_render_requested_no_callback_receipt",
                "api_surface_used": ["MoviePipelinePythonHostExecutor", "MoviePipelineExecutorJob.set_graph_preset"],
                "target_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
                "details": {"render_requested": True, "callback_receipt_written": False},
                "blocker": "S46 render finished without callback receipt records.",
            },
        ],
        "summary": {
            "highest_evidence_level": "mrg_queue_render_requested_no_callback_receipt",
            "source_gate_count": 1,
            "graph_config_asset_exists": True,
            "execute_script_node_script_bound": True,
            "graph_preset_bound_to_queue_job": True,
            "job_created": True,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": False,
            "movie_graph_callback_executed": False,
            "callback_receipt_written": False,
            "callback_record_count": 0,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "output_hash_count": 0,
            "unique_output_hash_count": 0,
            "mrg_aov_output": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": "S46 render finished without callback receipt records.",
            "boundary": (
                "Movie Graph queue execution attempt evidence only; it does not prove "
                "callback execution, callback receipt, MRG AOV output, runtime Data "
                "Channel receipt, visible Niagara, production compositing quality, or "
                "final toon quality unless receipt records and output hashes are present."
            ),
        },
        "remaining_gates": [
            "Require callback receipt records from AmaraToonS45MovieGraphCallback.",
            "Require output paths and hashes before claiming MRG AOV output.",
        ],
    }


def _promote_s46_report_to_receipt_and_outputs(report: dict, tmp_path: Path) -> dict:
    output = tmp_path / "s46_frame_0000.png"
    output.write_bytes(b"fake-png")
    sha = "a" * 64
    report["callback_receipt"] = {
        "path": str(tmp_path / "s46_movie_graph_callback_events.json"),
        "exists": True,
        "event_count": 2,
        "events": [
            {"event_type": "on_job_start", "job_name": "Amara S46 Movie Graph Queue"},
            {"event_type": "on_job_finished", "job_name": "Amara S46 Movie Graph Queue"},
        ],
    }
    report["outputs"]["files"] = [
        {
            "path": str(output),
            "size_bytes": output.stat().st_size,
            "sha256": sha,
            "frame_number": 0,
        }
    ]
    report["render_budget"].update(
        {
            "status": "within_advisory_budget",
            "measured": True,
            "frame_count": 1,
            "output_file_count": 1,
            "output_hash_count": 1,
            "output_total_bytes": output.stat().st_size,
        }
    )
    report["summary"].update(
        {
            "highest_evidence_level": "mrg_queue_callback_receipt_output_hashes",
            "executor_success": True,
            "movie_graph_callback_executed": True,
            "callback_receipt_written": True,
            "callback_record_count": 2,
            "frames_rendered": 1,
            "new_frames_rendered": 1,
            "output_hash_count": 1,
            "unique_output_hash_count": 1,
            "mrg_aov_output": True,
            "primary_blocker": None,
        }
    )
    return report


def _promote_s46_report_to_receipt_without_outputs(report: dict) -> dict:
    report["callback_receipt"] = {
        "path": report["callback_receipt"]["path"],
        "exists": True,
        "event_count": 4,
        "events": [
            {"event_type": "on_job_start", "job_name": "Amara S46 Movie Graph Queue"},
            {"event_type": "on_shot_start", "job_name": "Amara S46 Movie Graph Queue"},
            {
                "event_type": "on_shot_finished",
                "job_name": "Amara S46 Movie Graph Queue",
                "output_data": {"success": True, "graph_data_count": 1},
            },
            {
                "event_type": "on_job_finished",
                "job_name": "Amara S46 Movie Graph Queue",
                "output_data": {"success": True, "graph_data_count": 1},
            },
        ],
    }
    report["render_budget"].update(
        {
            "status": "callback_receipt_no_output_hashes",
            "measured": False,
            "frame_count": 0,
            "output_file_count": 0,
            "output_hash_count": 0,
            "output_total_bytes": 0,
        }
    )
    report["commandline_job"]["error"] = (
        "S46 callback receipt exists but no Movie Graph output hashes were found."
    )
    report["summary"].update(
        {
            "highest_evidence_level": "mrg_queue_callback_receipt_no_output_hashes",
            "executor_success": False,
            "movie_graph_callback_executed": True,
            "callback_receipt_written": True,
            "callback_record_count": 4,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "output_hash_count": 0,
            "unique_output_hash_count": 0,
            "mrg_aov_output": False,
            "primary_blocker": (
                "S46 callback receipt exists but no Movie Graph output hashes were found."
            ),
        }
    )
    return report


def test_mrg_queue_execution_probe_accepts_render_requested_no_receipt(
    tmp_path: Path,
) -> None:
    check = _mrg_queue_execution_probe_validator()
    check(_mrg_queue_execution_probe_report_for(tmp_path))


def test_mrg_queue_execution_probe_accepts_receipt_without_output_hashes(
    tmp_path: Path,
) -> None:
    check = _mrg_queue_execution_probe_validator()
    report = _promote_s46_report_to_receipt_without_outputs(
        _mrg_queue_execution_probe_report_for(tmp_path),
    )
    check(report)


def test_mrg_queue_execution_probe_accepts_receipt_with_output_hashes(
    tmp_path: Path,
) -> None:
    check = _mrg_queue_execution_probe_validator()
    report = _promote_s46_report_to_receipt_and_outputs(
        _mrg_queue_execution_probe_report_for(tmp_path),
        tmp_path,
    )
    check(report)


def test_mrg_queue_execution_probe_rejects_missing_s45_source(
    tmp_path: Path,
) -> None:
    check = _mrg_queue_execution_probe_validator()
    report = _mrg_queue_execution_probe_report_for(tmp_path)
    del report["source_reports"]["s45_mrg_callback_execution_probe"]

    with pytest.raises(SystemExit, match="S45"):
        check(report)


def test_mrg_queue_execution_probe_rejects_callback_without_receipt(
    tmp_path: Path,
) -> None:
    check = _mrg_queue_execution_probe_validator()
    report = _mrg_queue_execution_probe_report_for(tmp_path)
    report["summary"]["movie_graph_callback_executed"] = True
    report["summary"]["callback_record_count"] = 1

    with pytest.raises(SystemExit, match="callback receipt"):
        check(report)


def test_mrg_queue_execution_probe_rejects_aov_without_output_hashes(
    tmp_path: Path,
) -> None:
    check = _mrg_queue_execution_probe_validator()
    report = _mrg_queue_execution_probe_report_for(tmp_path)
    report["summary"]["mrg_aov_output"] = True

    with pytest.raises(SystemExit, match="output hash"):
        check(report)


def test_mrg_queue_execution_probe_rejects_legacy_pipeline_class(
    tmp_path: Path,
) -> None:
    check = _mrg_queue_execution_probe_validator()
    report = _mrg_queue_execution_probe_report_for(tmp_path)
    report["commandline_job"]["pipeline_class"] = "MoviePipeline"

    with pytest.raises(SystemExit, match="MovieGraphPipeline"):
        check(report)


def test_mrg_queue_execution_probe_rejects_missing_graph_output_override(
    tmp_path: Path,
) -> None:
    check = _mrg_queue_execution_probe_validator()
    report = _mrg_queue_execution_probe_report_for(tmp_path)
    report["graph_config_probe"]["graph_output_directory_overridden"] = False

    with pytest.raises(SystemExit, match="graph output directory"):
        check(report)


def test_mrg_queue_execution_probe_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_queue_execution_probe.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_queue_execution_probe.latest.json" in validator.REQUIRED_FILES
    assert "UE58McpProbe/Content/Python/AmaraToonS46MovieGraphQueueExecutor.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_queue_execution_probe.schema.json",
        "ue_mrg_queue_execution_probe.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-queue-execution-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_queue_execution_probe_report", None)
    )
    assert "check_ue_mrg_queue_execution_probe_report()" in inspect.getsource(
        validator.main
    )


def test_mrg_queue_execution_executor_avoids_editor_asset_library_in_game_mode() -> None:
    executor = (
        validator.ROOT.parent
        / "UE58McpProbe/Content/Python/AmaraToonS46MovieGraphQueueExecutor.py"
    )
    source = executor.read_text(encoding="utf-8")

    assert "EditorAssetLibrary" not in source


def _mrg_beauty_debug_output_probe_validator():
    check = getattr(
        validator,
        "check_ue_mrg_beauty_debug_output_probe_report_data",
        None,
    )
    assert callable(check), "missing S47 MRG beauty/debug output probe validator"
    return check


def _s34_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_flipbook_atlas_layer_aov_mrq.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "layer_count": summary["layer_count"],
        "frames_rendered": summary["frames_rendered"],
        "mrq_frames_rendered": summary["mrq_frames_rendered"],
        "mrq_job_count": summary["mrq_job_count"],
        "output_hash_count": summary["output_hash_count"],
        "unique_output_hash_count": summary["unique_output_hash_count"],
        "output_total_bytes": summary["output_total_bytes"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "true_mrq_layer_output": summary["true_mrq_layer_output"],
        "render_layer_aov_output": summary["render_layer_aov_output"],
        "mrg_aov_output": summary["mrg_aov_output"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
    }


def _s46_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_queue_execution_probe.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "pipeline_class": report["commandline_job"]["pipeline_class"],
        "pipeline_init_route": report["commandline_job"]["pipeline_init_route"],
        "graph_output_directory_overridden": report["graph_config_probe"]["graph_output_directory_overridden"],
        "movie_graph_callback_executed": summary["movie_graph_callback_executed"],
        "callback_receipt_written": summary["callback_receipt_written"],
        "callback_record_count": summary["callback_record_count"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "unique_output_hash_count": summary["unique_output_hash_count"],
        "mrg_aov_output": summary["mrg_aov_output"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
    }


def _s47_callback_events() -> list[dict]:
    events = []
    for job_name in ["MoviePipelineExecutorJob_0_Duplicate", "MoviePipelineExecutorJob_1_Duplicate"]:
        events.extend(
            [
                {"event_type": "on_job_start", "job_name": job_name},
                {"event_type": "on_shot_start", "job_name": job_name, "shot_name": "MoviePipelineExecutorShot_0"},
                {
                    "event_type": "on_shot_finished",
                    "job_name": job_name,
                    "shot_name": "MoviePipelineExecutorShot_0",
                    "output_data": {"success": True, "graph_data_count": 1},
                },
                {
                    "event_type": "on_job_finished",
                    "job_name": job_name,
                    "output_data": {"success": True, "graph_data_count": 1},
                },
            ]
        )
    return events


def _mrg_beauty_debug_output_probe_report_for(tmp_path: Path) -> dict:
    s34 = _flipbook_atlas_layer_aov_mrq_report_for(tmp_path)
    s45 = _mrg_callback_execution_probe_report_for(tmp_path)
    s46 = _promote_s46_report_to_receipt_and_outputs(
        _mrg_queue_execution_probe_report_for(tmp_path),
        tmp_path,
    )
    layer_jobs = []
    layers = []
    output_files = []
    callback_before = 0
    for layer in s34["layers"]:
        role = layer["layer_role"]
        files = copy.deepcopy(layer["output_files"])
        for item in files:
            item["render_authority"] = "movie_graph_pipeline_s45_graph"
        callback_after = callback_before + 4
        layer_jobs.append(
            {
                "layer_role": role,
                "map": (
                    "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe"
                    if role == "beauty"
                    else "/Game/Amara/Toon/Preview/LV_FlipbookAtlasDebugLayerMRQProbe"
                ),
                "sequence": layer["sequence"],
                "graph_output_directory": str(tmp_path / role),
                "graph_output_directory_overridden": True,
                "callback_event_count_before": callback_before,
                "callback_event_count_after": callback_after,
                "callback_event_count_delta": 4,
                "output_hash_count": len(files),
                "success": True,
            }
        )
        layers.append(
            {
                "layer_id": f"{role}_mrg_layer",
                "layer_role": role,
                "aov_role": role,
                "render_authority": "movie_graph_pipeline_s45_graph",
                "sequence": layer["sequence"],
                "callback_event_count": 4,
                "output_files": files,
            }
        )
        output_files.extend(files)
        callback_before = callback_after
    total_bytes = sum(item["size_bytes"] for item in output_files)
    return {
        "generated_at": "2026-06-08T03:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0-test",
        "mode": "mrg_beauty_debug_output_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s34_flipbook_atlas_layer_aov_mrq": _s34_source_entry_from_report(s34),
            "s45_mrg_callback_execution_probe": _s45_source_entry_from_report(s45),
            "s46_mrg_queue_execution_probe": _s46_source_entry_from_report(s46),
        },
        "callback_contract": {
            "contract_version": "toon-mrg-beauty-debug-output-probe-v1",
            "graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
            "python_callback_module": "AmaraToonS45MovieGraphCallback",
            "python_callback_class": "AmaraToonS45MovieGraphCallback",
            "callback_receipt_path": str(tmp_path / "s47_movie_graph_callback_events.json"),
        },
        "graph_config_probe": {
            "graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
            "graph_config_asset_exists": True,
            "execute_script_node_created": True,
            "python_callback_class_registered": True,
            "execute_script_node_script_bound": True,
            "graph_preset_bound_to_queue_job": True,
            "graph_output_directory_overridden": True,
        },
        "commandline_job": {
            "executor_class": "AmaraToonS47MovieGraphBeautyDebugExecutor",
            "pipeline_class": "MovieGraphPipeline",
            "pipeline_init_route": "direct_movie_graph_pipeline_initialize",
            "graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
            "output_directory": str(tmp_path),
            "file_name_format": "s47_{layer}_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "job_count": 2,
            "jobs_created": 2,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": True,
            "layer_jobs": layer_jobs,
            "frame_range": {"start": 0, "end": 2},
            "error": None,
        },
        "callback_receipt": {
            "path": str(tmp_path / "s47_movie_graph_callback_events.json"),
            "exists": True,
            "event_count": 8,
            "events": _s47_callback_events(),
        },
        "layers": layers,
        "outputs": {
            "output_root": str(tmp_path),
            "manifest_path": str(tmp_path / "s47_mrg_beauty_debug_output_manifest.json"),
            "files": output_files,
        },
        "render_budget": {
            "gate_id": "S47_mrg_beauty_debug_output_render_budget_manifest",
            "status": "within_advisory_budget",
            "measured": True,
            "layer_count": 2,
            "frame_count": len(output_files),
            "mrg_job_count": 2,
            "output_file_count": len(output_files),
            "output_hash_count": len(output_files),
            "unique_output_hash_count": len({item["sha256"] for item in output_files}),
            "output_total_bytes": total_bytes,
            "elapsed_seconds": 1.0,
            "average_seconds_per_frame": 0.25,
        },
        "attempts": [
            {
                "operation_id": "s47_001_source_gate_link",
                "capability": "mrg_beauty_debug_source_gate_link",
                "status": "succeeded",
                "evidence_level": "source_reports_linked",
                "api_surface_used": ["S34", "S45", "S46"],
                "target_asset_path": None,
                "details": {"source_gate_count": 3},
                "blocker": None,
            },
            {
                "operation_id": "s47_002_movie_graph_beauty_debug_output",
                "capability": "movie_graph_beauty_debug_output",
                "status": "succeeded",
                "evidence_level": "mrg_beauty_debug_callback_receipt_output_hashes",
                "api_surface_used": [
                    "MoviePipelinePythonHostExecutor",
                    "MovieGraphPipeline",
                    "MovieGraphInitConfig",
                    "MovieGraphScriptBase",
                ],
                "target_asset_path": "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe",
                "details": {"layer_count": 2, "callback_record_count": 8, "output_hash_count": len(output_files)},
                "blocker": None,
            },
        ],
        "summary": {
            "highest_evidence_level": "mrg_beauty_debug_callback_receipt_output_hashes",
            "source_gate_count": 3,
            "layer_count": 2,
            "beauty_layer_count": 1,
            "debug_layer_count": 1,
            "job_created": True,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": True,
            "movie_graph_callback_executed": True,
            "callback_receipt_written": True,
            "callback_record_count": 8,
            "frames_rendered": len(output_files),
            "new_frames_rendered": len(output_files),
            "output_hash_count": len(output_files),
            "unique_output_hash_count": len({item["sha256"] for item in output_files}),
            "output_total_bytes": total_bytes,
            "governed_beauty_debug_output": True,
            "mrg_aov_output": True,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": None,
            "boundary": (
                "Governed beauty/debug Movie Graph callback receipt and output-hash "
                "evidence only; it does not prove multi-layer production AOV "
                "compositing, runtime Data Channel receipt, visible Niagara, "
                "production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Replace the governed two-job beauty/debug probe with a single production multi-layer Movie Render Graph AOV graph.",
            "Repeat with runtime Data Channel impact-frame receipt.",
        ],
    }


def test_mrg_beauty_debug_output_probe_accepts_governed_layers(
    tmp_path: Path,
) -> None:
    check = _mrg_beauty_debug_output_probe_validator()
    check(_mrg_beauty_debug_output_probe_report_for(tmp_path))


def test_mrg_beauty_debug_output_probe_rejects_missing_s34_source(
    tmp_path: Path,
) -> None:
    check = _mrg_beauty_debug_output_probe_validator()
    report = _mrg_beauty_debug_output_probe_report_for(tmp_path)
    del report["source_reports"]["s34_flipbook_atlas_layer_aov_mrq"]

    with pytest.raises(SystemExit, match="S34"):
        check(report)


def test_mrg_beauty_debug_output_probe_rejects_layer_without_callback_delta(
    tmp_path: Path,
) -> None:
    check = _mrg_beauty_debug_output_probe_validator()
    report = _mrg_beauty_debug_output_probe_report_for(tmp_path)
    report["commandline_job"]["layer_jobs"][0]["callback_event_count_delta"] = 0
    report["layers"][0]["callback_event_count"] = 0

    with pytest.raises(SystemExit, match="callback"):
        check(report)


def test_mrg_beauty_debug_output_probe_rejects_missing_debug_output(
    tmp_path: Path,
) -> None:
    check = _mrg_beauty_debug_output_probe_validator()
    report = _mrg_beauty_debug_output_probe_report_for(tmp_path)
    report["layers"] = [item for item in report["layers"] if item["layer_role"] == "beauty"]

    with pytest.raises(SystemExit, match="beauty and debug"):
        check(report)


def test_mrg_beauty_debug_output_probe_rejects_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_beauty_debug_output_probe_validator()
    for field, message in [
        ("multi_layer_production_aov_compositing", "production AOV"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_beauty_debug_output_probe_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_beauty_debug_output_probe_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_beauty_debug_output_probe.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_beauty_debug_output_probe.latest.json" in validator.REQUIRED_FILES
    assert "UE58McpProbe/Content/Python/AmaraToonS47MovieGraphBeautyDebugExecutor.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_beauty_debug_output_probe.schema.json",
        "ue_mrg_beauty_debug_output_probe.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-beauty-debug-output-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_beauty_debug_output_probe_report", None)
    )
    assert "check_ue_mrg_beauty_debug_output_probe_report()" in inspect.getsource(
        validator.main
    )
    init_unreal = (
        validator.ROOT.parent / "UE58McpProbe/Content/Python/init_unreal.py"
    ).read_text(encoding="utf-8")
    assert "AmaraToonS47MovieGraphBeautyDebugExecutor" in init_unreal
    assert "s47" in init_unreal.lower()


def test_mrg_beauty_debug_executor_routes_callback_receipt_to_s47_root() -> None:
    executor = (
        validator.ROOT.parent
        / "UE58McpProbe/Content/Python/AmaraToonS47MovieGraphBeautyDebugExecutor.py"
    )
    source = executor.read_text(encoding="utf-8")

    assert "s45_callback.DEFAULT_RECEIPT" in source
    assert "receipt" in source


def test_mrg_beauty_debug_executor_parses_dotted_movie_graph_frame_numbers() -> None:
    executor = (
        validator.ROOT.parent
        / "UE58McpProbe/Content/Python/AmaraToonS47MovieGraphBeautyDebugExecutor.py"
    )
    source = executor.read_text(encoding="utf-8")

    assert r"[_.](\d{4,})$" in source
    assert "media_paths" in source


def _mrg_single_graph_multilayer_aov_probe_validator():
    check = getattr(
        validator,
        "check_ue_mrg_single_graph_multilayer_aov_probe_report_data",
        None,
    )
    assert callable(check), "missing S48 single-graph multi-layer AOV probe validator"
    return check


def _s47_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_beauty_debug_output_probe.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "pipeline_class": report["commandline_job"]["pipeline_class"],
        "pipeline_init_route": report["commandline_job"]["pipeline_init_route"],
        "layer_count": summary["layer_count"],
        "callback_record_count": summary["callback_record_count"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "unique_output_hash_count": summary["unique_output_hash_count"],
        "governed_beauty_debug_output": summary["governed_beauty_debug_output"],
        "mrg_aov_output": summary["mrg_aov_output"],
        "multi_layer_production_aov_compositing": summary["multi_layer_production_aov_compositing"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
    }


def _mrg_single_graph_multilayer_aov_probe_report_for(tmp_path: Path) -> dict:
    s34 = _flipbook_atlas_layer_aov_mrq_report_for(tmp_path)
    s45 = _mrg_callback_execution_probe_report_for(tmp_path)
    s47 = _mrg_beauty_debug_output_probe_report_for(tmp_path)
    return {
        "generated_at": "2026-06-08T04:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0-test",
        "mode": "mrg_single_graph_multilayer_aov_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s34_flipbook_atlas_layer_aov_mrq": _s34_source_entry_from_report(s34),
            "s45_mrg_callback_execution_probe": _s45_source_entry_from_report(s45),
            "s47_mrg_beauty_debug_output_probe": _s47_source_entry_from_report(s47),
        },
        "graph_contract": {
            "contract_version": "toon-mrg-single-graph-multilayer-aov-probe-v1",
            "graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
            "python_callback_module": "AmaraToonS45MovieGraphCallback",
            "python_callback_class": "AmaraToonS45MovieGraphCallback",
            "callback_receipt_path": str(tmp_path / "s48_movie_graph_callback_events.json"),
        },
        "graph_topology": {
            "graph_config_asset_created": True,
            "graph_config_asset_exists": True,
            "single_graph_config": True,
            "output_setting_node_created": True,
            "execute_script_node_created": True,
            "python_callback_class_registered": True,
            "execute_script_node_script_bound": True,
            "png_output_node_created": True,
            "deferred_render_node_count": 2,
            "render_layer_node_count": 2,
            "output_branch_count": 2,
            "input_branch_count": 2,
            "output_branch_names": ["s48_beauty_layer", "s48_debug_layer"],
            "input_branch_names": ["s48_beauty_layer", "s48_debug_layer"],
            "render_layer_names": ["s48_beauty", "s48_debug"],
            "graph_edges_created": 8,
            "graph_preset_bound_to_queue_job": True,
            "topology_error": None,
        },
        "queue_job": {
            "job_count": 1,
            "jobs_created": 1,
            "job_name": "Amara S48 Single Graph Multilayer AOV Probe",
            "map": "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe",
            "sequence": "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe",
            "graph_preset_bound_to_queue_job": True,
            "render_requested": False,
        },
        "render_probe": {
            "render_requested": False,
            "callback_receipt_written": False,
            "callback_record_count": 0,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "output_hash_count": 0,
            "outputs": [],
        },
        "attempts": [
            {
                "operation_id": "s48_001_source_gate_link",
                "capability": "mrg_single_graph_multilayer_source_gate_link",
                "status": "succeeded",
                "evidence_level": "source_reports_linked",
                "api_surface_used": ["S34", "S45", "S47"],
                "target_asset_path": None,
                "details": {"source_gate_count": 3},
                "blocker": None,
            },
            {
                "operation_id": "s48_002_single_graph_multilayer_topology",
                "capability": "movie_graph_single_graph_multilayer_topology",
                "status": "succeeded",
                "evidence_level": "mrg_single_graph_multilayer_topology_bound_no_render",
                "api_surface_used": [
                    "MovieGraphConfig",
                    "MovieGraphGlobalOutputSettingNode",
                    "MovieGraphDeferredRenderPassNode",
                    "MovieGraphRenderLayerNode",
                    "MovieGraphExecuteScriptNode",
                    "MoviePipelineExecutorJob.set_graph_preset",
                ],
                "target_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
                "details": {"output_branch_count": 2, "render_layer_node_count": 2},
                "blocker": None,
            },
        ],
        "summary": {
            "highest_evidence_level": "mrg_single_graph_multilayer_topology_bound_no_render",
            "source_gate_count": 3,
            "single_graph_config": True,
            "graph_config_asset_created": True,
            "graph_config_asset_exists": True,
            "graph_preset_bound_to_queue_job": True,
            "job_count": 1,
            "jobs_created": 1,
            "output_branch_count": 2,
            "render_layer_node_count": 2,
            "beauty_branch_count": 1,
            "debug_branch_count": 1,
            "single_graph_multilayer_aov_topology": True,
            "render_requested": False,
            "movie_graph_callback_executed": False,
            "callback_receipt_written": False,
            "callback_record_count": 0,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "output_hash_count": 0,
            "single_graph_multilayer_aov_output": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": None,
            "boundary": (
                "Single-graph multi-layer Movie Graph topology evidence only; "
                "it does not prove render execution, output hashes, production "
                "AOV compositing, runtime Data Channel receipt, visible Niagara, "
                "or final toon quality."
            ),
        },
        "remaining_gates": [
            "Execute the S48 single-graph multi-layer Movie Render Graph and require callback receipt plus layer output hashes.",
            "Replace topology-only evidence with production layer semantics and compositing validation.",
            "Repeat with runtime Data Channel impact-frame receipt.",
        ],
    }


def test_mrg_single_graph_multilayer_aov_probe_accepts_topology(
    tmp_path: Path,
) -> None:
    check = _mrg_single_graph_multilayer_aov_probe_validator()
    check(_mrg_single_graph_multilayer_aov_probe_report_for(tmp_path))


def test_mrg_single_graph_multilayer_aov_probe_rejects_two_job_topology(
    tmp_path: Path,
) -> None:
    check = _mrg_single_graph_multilayer_aov_probe_validator()
    report = _mrg_single_graph_multilayer_aov_probe_report_for(tmp_path)
    report["queue_job"]["job_count"] = 2
    report["summary"]["job_count"] = 2

    with pytest.raises(SystemExit, match="single graph"):
        check(report)


def test_mrg_single_graph_multilayer_aov_probe_rejects_missing_debug_branch(
    tmp_path: Path,
) -> None:
    check = _mrg_single_graph_multilayer_aov_probe_validator()
    report = _mrg_single_graph_multilayer_aov_probe_report_for(tmp_path)
    report["graph_topology"]["output_branch_names"] = ["s48_beauty_layer"]
    report["graph_topology"]["render_layer_names"] = ["s48_beauty"]
    report["graph_topology"]["output_branch_count"] = 1
    report["graph_topology"]["render_layer_node_count"] = 1
    report["summary"]["output_branch_count"] = 1
    report["summary"]["render_layer_node_count"] = 1
    report["summary"]["debug_branch_count"] = 0

    with pytest.raises(SystemExit, match="beauty and debug"):
        check(report)


def test_mrg_single_graph_multilayer_aov_probe_rejects_output_overclaim(
    tmp_path: Path,
) -> None:
    check = _mrg_single_graph_multilayer_aov_probe_validator()
    report = _mrg_single_graph_multilayer_aov_probe_report_for(tmp_path)
    report["summary"]["single_graph_multilayer_aov_output"] = True

    with pytest.raises(SystemExit, match="output hashes"):
        check(report)


def test_mrg_single_graph_multilayer_aov_probe_rejects_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_single_graph_multilayer_aov_probe_validator()
    for field, message in [
        ("multi_layer_production_aov_compositing", "production AOV"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_single_graph_multilayer_aov_probe_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_single_graph_multilayer_aov_probe_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_single_graph_multilayer_aov_probe.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_single_graph_multilayer_aov_probe.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_mrg_single_graph_multilayer_aov.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_single_graph_multilayer_aov_probe.schema.json",
        "ue_mrg_single_graph_multilayer_aov_probe.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-single-graph-multilayer-aov-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_single_graph_multilayer_aov_probe_report", None)
    )
    assert "check_ue_mrg_single_graph_multilayer_aov_probe_report()" in inspect.getsource(
        validator.main
    )


def test_mrg_single_graph_multilayer_aov_probe_script_creates_two_branches() -> None:
    script = (
        validator.ROOT
        / "ue_scripts/toon_probe_mrg_single_graph_multilayer_aov.py"
    )
    source = script.read_text(encoding="utf-8")

    assert "MRG_S48_SingleGraphMultilayerAOVProbe" in source
    assert "s48_beauty_layer" in source
    assert "s48_debug_layer" in source
    assert "MovieGraphRenderLayerNode" in source
    assert "render_requested" in source


def _mrg_single_graph_multilayer_execution_probe_validator():
    check = getattr(
        validator,
        "check_ue_mrg_single_graph_multilayer_execution_probe_report_data",
        None,
    )
    assert callable(check), "missing S49 single-graph multi-layer execution probe validator"
    return check


def _s48_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_single_graph_multilayer_aov_probe.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "single_graph_config": summary["single_graph_config"],
        "graph_config_asset_exists": summary["graph_config_asset_exists"],
        "graph_preset_bound_to_queue_job": summary["graph_preset_bound_to_queue_job"],
        "job_count": summary["job_count"],
        "output_branch_count": summary["output_branch_count"],
        "render_layer_node_count": summary["render_layer_node_count"],
        "beauty_branch_count": summary["beauty_branch_count"],
        "debug_branch_count": summary["debug_branch_count"],
        "single_graph_multilayer_aov_topology": summary["single_graph_multilayer_aov_topology"],
        "render_requested": summary["render_requested"],
        "movie_graph_callback_executed": summary["movie_graph_callback_executed"],
        "callback_receipt_written": summary["callback_receipt_written"],
        "callback_record_count": summary["callback_record_count"],
        "frames_rendered": summary["frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "single_graph_multilayer_aov_output": summary["single_graph_multilayer_aov_output"],
        "multi_layer_production_aov_compositing": summary["multi_layer_production_aov_compositing"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
    }


def _s49_output_file(tmp_path: Path, role: str, frame: int, sha: str) -> dict:
    return {
        "path": str(tmp_path / role / f"s49_{role}_{frame:04d}.png"),
        "size_bytes": 100000 + frame,
        "sha256": sha,
        "layer_role": role,
        "frame_number": frame,
        "render_authority": "movie_graph_pipeline_s48_single_graph",
    }


def _mrg_single_graph_multilayer_execution_probe_report_for(tmp_path: Path) -> dict:
    s48 = _mrg_single_graph_multilayer_aov_probe_report_for(tmp_path)
    beauty_hash = "a" * 64
    debug_hash = "b" * 64
    outputs = [
        _s49_output_file(tmp_path, "beauty", 0, beauty_hash),
        _s49_output_file(tmp_path, "beauty", 1, beauty_hash),
        _s49_output_file(tmp_path, "debug", 0, debug_hash),
        _s49_output_file(tmp_path, "debug", 1, debug_hash),
    ]
    return {
        "generated_at": "2026-06-08T05:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0-test",
        "mode": "mrg_single_graph_multilayer_execution_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s48_mrg_single_graph_multilayer_aov_probe": _s48_source_entry_from_report(s48),
        },
        "callback_contract": {
            "contract_version": "toon-mrg-single-graph-multilayer-execution-probe-v1",
            "graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
            "python_callback_module": "AmaraToonS45MovieGraphCallback",
            "python_callback_class": "AmaraToonS45MovieGraphCallback",
            "callback_receipt_path": str(tmp_path / "s49_movie_graph_callback_events.json"),
        },
        "graph_config_probe": {
            "graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
            "graph_config_asset_exists": True,
            "single_graph_config": True,
            "graph_preset_bound_to_queue_job": True,
            "output_branch_count": 2,
            "render_layer_node_count": 2,
            "output_branch_names": ["s48_beauty_layer", "s48_debug_layer"],
            "render_layer_names": ["s48_beauty", "s48_debug"],
            "graph_output_directory_overridden": True,
        },
        "commandline_job": {
            "executor_class": "AmaraToonS49SingleGraphMultilayerExecutor",
            "pipeline_class": "MovieGraphPipeline",
            "pipeline_init_route": "direct_movie_graph_pipeline_initialize",
            "graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
            "output_directory": str(tmp_path / "s49"),
            "file_name_format": "s49_single_graph_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "job_count": 1,
            "jobs_created": 1,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": True,
            "frame_range": {"start": 0, "end": 2},
            "error": None,
        },
        "callback_receipt": {
            "path": str(tmp_path / "s49_movie_graph_callback_events.json"),
            "exists": True,
            "event_count": 4,
            "events": [
                {"event_type": "on_job_start"},
                {"event_type": "on_shot_start"},
                {"event_type": "on_shot_finished"},
                {"event_type": "on_job_finished"},
            ],
        },
        "layers": [
            {
                "layer_id": "s49_beauty_single_graph_layer",
                "layer_role": "beauty",
                "aov_role": "beauty",
                "render_authority": "movie_graph_pipeline_s48_single_graph",
                "output_files": outputs[:2],
            },
            {
                "layer_id": "s49_debug_single_graph_layer",
                "layer_role": "debug",
                "aov_role": "debug",
                "render_authority": "movie_graph_pipeline_s48_single_graph",
                "output_files": outputs[2:],
            },
        ],
        "outputs": {
            "output_root": str(tmp_path / "s49"),
            "manifest_path": str(tmp_path / "s49" / "s49_mrg_single_graph_multilayer_execution_manifest.json"),
            "files": outputs,
        },
        "render_budget": {
            "gate_id": "S49_mrg_single_graph_multilayer_execution_render_budget_manifest",
            "status": "within_advisory_budget",
            "measured": True,
            "frame_count": 4,
            "mrg_job_count": 1,
            "output_file_count": 4,
            "output_hash_count": 4,
            "unique_output_hash_count": 2,
            "output_total_bytes": 400002,
        },
        "attempts": [
            {
                "operation_id": "s49_001_source_gate_link",
                "capability": "mrg_single_graph_multilayer_execution_source_gate_link",
                "status": "succeeded",
                "evidence_level": "source_reports_linked",
                "api_surface_used": ["S48"],
                "target_asset_path": None,
                "details": {"source_gate_count": 1},
                "blocker": None,
            },
            {
                "operation_id": "s49_002_single_graph_multilayer_execution",
                "capability": "movie_graph_single_graph_multilayer_execution",
                "status": "succeeded",
                "evidence_level": "mrg_single_graph_multilayer_callback_receipt_output_hashes",
                "api_surface_used": [
                    "MoviePipelinePythonHostExecutor",
                    "MoviePipelineExecutorJob.set_graph_preset",
                    "MovieGraphPipeline",
                    "MovieGraphInitConfig",
                    "MovieGraphScriptBase",
                ],
                "target_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
                "details": {
                    "job_count": 1,
                    "callback_record_count": 4,
                    "output_hash_count": 4,
                },
                "blocker": None,
            },
        ],
        "summary": {
            "highest_evidence_level": "mrg_single_graph_multilayer_callback_receipt_output_hashes",
            "source_gate_count": 1,
            "single_graph_config": True,
            "graph_config_asset_exists": True,
            "graph_preset_bound_to_queue_job": True,
            "output_branch_count": 2,
            "render_layer_node_count": 2,
            "job_count": 1,
            "jobs_created": 1,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": True,
            "movie_graph_callback_executed": True,
            "callback_receipt_written": True,
            "callback_record_count": 4,
            "frames_rendered": 4,
            "new_frames_rendered": 4,
            "output_hash_count": 4,
            "unique_output_hash_count": 2,
            "output_total_bytes": 400002,
            "beauty_layer_output_hash_count": 2,
            "debug_layer_output_hash_count": 2,
            "single_graph_multilayer_aov_output": True,
            "mrg_aov_output": True,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": None,
            "boundary": (
                "Single-graph multi-layer Movie Graph callback receipt and "
                "beauty/debug output-hash evidence only; it does not prove "
                "production AOV compositing, runtime Data Channel receipt, "
                "visible Niagara, production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Validate production AOV compositing semantics instead of branch/hash evidence only.",
            "Repeat with runtime Data Channel impact-frame receipt.",
        ],
    }


def test_mrg_single_graph_multilayer_execution_probe_accepts_layer_hashes(
    tmp_path: Path,
) -> None:
    check = _mrg_single_graph_multilayer_execution_probe_validator()
    check(_mrg_single_graph_multilayer_execution_probe_report_for(tmp_path))


def test_mrg_single_graph_multilayer_execution_probe_rejects_two_jobs(
    tmp_path: Path,
) -> None:
    check = _mrg_single_graph_multilayer_execution_probe_validator()
    report = _mrg_single_graph_multilayer_execution_probe_report_for(tmp_path)
    report["commandline_job"]["job_count"] = 2
    report["summary"]["job_count"] = 2

    with pytest.raises(SystemExit, match="single graph"):
        check(report)


def test_mrg_single_graph_multilayer_execution_probe_requires_both_layer_hashes(
    tmp_path: Path,
) -> None:
    check = _mrg_single_graph_multilayer_execution_probe_validator()
    report = _mrg_single_graph_multilayer_execution_probe_report_for(tmp_path)
    report["outputs"]["files"] = report["outputs"]["files"][:2]
    report["layers"] = report["layers"][:1]
    report["summary"]["frames_rendered"] = 2
    report["summary"]["new_frames_rendered"] = 2
    report["summary"]["output_hash_count"] = 2
    report["summary"]["unique_output_hash_count"] = 1
    report["summary"]["output_total_bytes"] = 200001
    report["summary"]["debug_layer_output_hash_count"] = 0
    report["render_budget"]["frame_count"] = 2
    report["render_budget"]["output_file_count"] = 2
    report["render_budget"]["output_hash_count"] = 2
    report["render_budget"]["unique_output_hash_count"] = 1
    report["render_budget"]["output_total_bytes"] = 200001

    with pytest.raises(SystemExit, match="beauty and debug"):
        check(report)


def test_mrg_single_graph_multilayer_execution_probe_rejects_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_single_graph_multilayer_execution_probe_validator()
    for field, message in [
        ("multi_layer_production_aov_compositing", "production AOV"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_single_graph_multilayer_execution_probe_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_single_graph_multilayer_execution_probe_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_single_graph_multilayer_execution_probe.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_single_graph_multilayer_execution_probe.latest.json" in validator.REQUIRED_FILES
    assert "UE58McpProbe/Content/Python/AmaraToonS49SingleGraphMultilayerExecutor.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_single_graph_multilayer_execution_probe.schema.json",
        "ue_mrg_single_graph_multilayer_execution_probe.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-single-graph-multilayer-execution-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_single_graph_multilayer_execution_probe_report", None)
    )
    assert "check_ue_mrg_single_graph_multilayer_execution_probe_report()" in inspect.getsource(
        validator.main
    )


def test_mrg_single_graph_multilayer_executor_uses_s48_graph_and_one_job() -> None:
    executor = (
        validator.ROOT.parent
        / "UE58McpProbe/Content/Python/AmaraToonS49SingleGraphMultilayerExecutor.py"
    )
    source = executor.read_text(encoding="utf-8")
    init_unreal = (validator.ROOT.parent / "UE58McpProbe/Content/Python/init_unreal.py").read_text(
        encoding="utf-8"
    )

    assert "MRG_S48_SingleGraphMultilayerAOVProbe" in source
    assert "job_count" in source
    assert "MovieGraphPipeline" in source
    assert "s49" in init_unreal.lower()
    assert "AmaraToonS49SingleGraphMultilayerExecutor" in init_unreal


def test_mrg_single_graph_multilayer_executor_prioritizes_explicit_debug_token() -> None:
    executor = (
        validator.ROOT.parent
        / "UE58McpProbe/Content/Python/AmaraToonS49SingleGraphMultilayerExecutor.py"
    )
    source = executor.read_text(encoding="utf-8")

    assert source.index('"s48_debug"') < source.index('"beauty" in text')


def _mrg_production_compositing_semantics_validator():
    check = getattr(
        validator,
        "check_ue_mrg_production_compositing_semantics_report_data",
        None,
    )
    assert callable(check), "missing S50 production compositing semantics validator"
    return check


def _s49_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_single_graph_multilayer_execution_probe.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "single_graph_config": summary["single_graph_config"],
        "job_count": summary["job_count"],
        "callback_record_count": summary["callback_record_count"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "unique_output_hash_count": summary["unique_output_hash_count"],
        "beauty_layer_output_hash_count": summary["beauty_layer_output_hash_count"],
        "debug_layer_output_hash_count": summary["debug_layer_output_hash_count"],
        "single_graph_multilayer_aov_output": summary["single_graph_multilayer_aov_output"],
        "mrg_aov_output": summary["mrg_aov_output"],
        "multi_layer_production_aov_compositing": summary["multi_layer_production_aov_compositing"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
    }


def _s50_layer_semantics_from_s49(s49: dict, role: str, blend: str) -> dict:
    files = [
        item
        for item in s49["outputs"]["files"]
        if item["layer_role"] == role
    ]
    return {
        "layer_role": role,
        "aov_role": role,
        "render_layer_name": f"s48_{role}",
        "output_branch_name": f"s48_{role}_layer",
        "compositing_role": "primary_color" if role == "beauty" else "diagnostic_matte",
        "intended_blend_mode": blend,
        "source_output_count": len(files),
        "source_frame_numbers": [item["frame_number"] for item in files],
        "source_hashes": [item["sha256"] for item in files],
        "source_paths": [item["path"] for item in files],
        "isolation_criteria": [
            {
                "criterion": "render_layer_name_matches_branch",
                "status": "passed",
                "evidence": f"s48_{role}",
            },
            {
                "criterion": "output_path_contains_layer_token",
                "status": "passed",
                "evidence": f"s48_{role}",
            },
            {
                "criterion": "single_graph_callback_receipt_present",
                "status": "passed",
                "evidence": "s49_movie_graph_callback_events.json",
            },
        ],
    }


def _mrg_production_compositing_semantics_report_for(tmp_path: Path) -> dict:
    s49 = _mrg_single_graph_multilayer_execution_probe_report_for(tmp_path)
    return {
        "generated_at": "2026-06-08T06:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_production_compositing_semantics_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s49_mrg_single_graph_multilayer_execution_probe": _s49_source_entry_from_report(s49),
        },
        "compositing_contract": {
            "contract_version": "toon-mrg-production-compositing-semantics-v1",
            "source_gate_id": "S49_mrg_single_graph_multilayer_execution_probe",
            "source_graph_config_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
            "strategy_id": "s50_beauty_debug_reference_composite_v1",
            "layer_order": ["beauty", "debug"],
            "frame_range": {"start": 0, "end": 2},
            "composite_output_rendered": False,
            "composite_image_written": False,
            "quality_reviewed": False,
        },
        "layer_semantics": [
            _s50_layer_semantics_from_s49(s49, "beauty", "normal"),
            _s50_layer_semantics_from_s49(s49, "debug", "debug_overlay_reference_only"),
        ],
        "acceptance_checks": {
            "source_s49_current": True,
            "single_graph_callback_receipt_present": True,
            "both_layer_roles_present": True,
            "layer_role_contract_declared": True,
            "frame_coverage_declared": True,
            "no_new_render": True,
            "no_data_channel_overclaim": True,
            "no_visible_niagara_overclaim": True,
            "no_final_quality_overclaim": True,
        },
        "summary": {
            "highest_evidence_level": "mrg_production_compositing_semantics_manifest",
            "source_gate_count": 1,
            "layer_semantics_count": 2,
            "layer_isolation_contract": True,
            "composite_strategy_declared": True,
            "production_aov_compositing_semantics": True,
            "multi_layer_production_aov_compositing": False,
            "composite_output_rendered": False,
            "composite_image_written": False,
            "quality_reviewed": False,
            "frames_rendered": 4,
            "new_frames_rendered": 0,
            "output_hash_count": 4,
            "beauty_layer_output_hash_count": 2,
            "debug_layer_output_hash_count": 2,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": None,
            "boundary": (
                "Production compositing semantics manifest over S49 branch, "
                "callback receipt, and output-hash evidence only; it does not "
                "prove rendered composite output, production compositing quality, "
                "runtime Data Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Render and validate a real composite output image.",
            "Repeat with runtime Data Channel receipt.",
            "Repeat with visible project-owned Niagara.",
        ],
    }


def test_mrg_production_compositing_semantics_accepts_s49_contract(
    tmp_path: Path,
) -> None:
    check = _mrg_production_compositing_semantics_validator()
    check(_mrg_production_compositing_semantics_report_for(tmp_path))


def test_mrg_production_compositing_semantics_requires_both_layer_roles(
    tmp_path: Path,
) -> None:
    check = _mrg_production_compositing_semantics_validator()
    report = _mrg_production_compositing_semantics_report_for(tmp_path)
    report["layer_semantics"] = report["layer_semantics"][:1]
    report["summary"]["layer_semantics_count"] = 1
    report["summary"]["debug_layer_output_hash_count"] = 0

    with pytest.raises(SystemExit, match="beauty and debug"):
        check(report)


def test_mrg_production_compositing_semantics_rejects_output_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_production_compositing_semantics_validator()
    for field, message in [
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("composite_output_rendered", "composite output"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_production_compositing_semantics_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_production_compositing_semantics_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_production_compositing_semantics.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_production_compositing_semantics.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_production_compositing_semantics.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_production_compositing_semantics.schema.json",
        "ue_mrg_production_compositing_semantics.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-production-compositing-semantics-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_production_compositing_semantics_report", None)
    )
    assert "check_ue_mrg_production_compositing_semantics_report()" in inspect.getsource(
        validator.main
    )


def _mrg_reference_composite_output_validator():
    check = getattr(
        validator,
        "check_ue_mrg_reference_composite_output_report_data",
        None,
    )
    assert callable(check), "missing S51 reference composite output validator"
    return check


def _write_s51_png(path: Path, rgba: tuple[int, int, int, int]) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _png_bytes(4, 4, rgba)
    path.write_bytes(data)
    return {
        "path": str(path),
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "image_metadata": {
            "format": "png",
            "width": 4,
            "height": 4,
            "pixel_count": 16,
            "non_black_pixels": 16,
            "unique_color_count": 1,
        },
    }


def _mrg_reference_composite_output_report_for(tmp_path: Path) -> dict:
    s50 = _mrg_production_compositing_semantics_report_for(tmp_path)
    outputs = [
        {
            **_write_s51_png(tmp_path / "s51" / "s51_reference_composite_0000.png", (40, 80, 120, 255)),
            "frame_number": 0,
            "source_beauty_path": s50["layer_semantics"][0]["source_paths"][0],
            "source_debug_path": s50["layer_semantics"][1]["source_paths"][0],
            "source_beauty_sha256": s50["layer_semantics"][0]["source_hashes"][0],
            "source_debug_sha256": s50["layer_semantics"][1]["source_hashes"][0],
            "composite_method": "normal_beauty_debug_reference_overlay",
            "source_layers": ["beauty", "debug"],
        },
        {
            **_write_s51_png(tmp_path / "s51" / "s51_reference_composite_0001.png", (60, 90, 130, 255)),
            "frame_number": 1,
            "source_beauty_path": s50["layer_semantics"][0]["source_paths"][1],
            "source_debug_path": s50["layer_semantics"][1]["source_paths"][1],
            "source_beauty_sha256": s50["layer_semantics"][0]["source_hashes"][1],
            "source_debug_sha256": s50["layer_semantics"][1]["source_hashes"][1],
            "composite_method": "normal_beauty_debug_reference_overlay",
            "source_layers": ["beauty", "debug"],
        },
    ]
    return {
        "generated_at": "2026-06-08T07:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_reference_composite_output_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s50_mrg_production_compositing_semantics": {
                "exists": True,
                "path": "toon/ue_mrg_production_compositing_semantics.latest.json",
                "evidence_level": s50["summary"]["highest_evidence_level"],
                "source_gate_count": s50["summary"]["source_gate_count"],
                "layer_semantics_count": s50["summary"]["layer_semantics_count"],
                "production_aov_compositing_semantics": s50["summary"]["production_aov_compositing_semantics"],
                "composite_output_rendered": s50["summary"]["composite_output_rendered"],
                "composite_image_written": s50["summary"]["composite_image_written"],
                "quality_reviewed": s50["summary"]["quality_reviewed"],
                "frames_rendered": s50["summary"]["frames_rendered"],
                "output_hash_count": s50["summary"]["output_hash_count"],
                "runtime_data_channel_receipt": s50["summary"]["runtime_data_channel_receipt"],
                "visible_niagara": s50["summary"]["visible_niagara"],
                "final_toon_quality_verified": s50["summary"]["final_toon_quality_verified"],
            },
        },
        "composite_contract": {
            "contract_version": "toon-mrg-reference-composite-output-v1",
            "source_gate_id": "S50_mrg_production_compositing_semantics",
            "composite_method": "normal_beauty_debug_reference_overlay",
            "layer_order": ["beauty", "debug"],
            "frame_range": {"start": 0, "end": 2},
            "output_root": str(tmp_path / "s51"),
            "quality_reviewed": False,
        },
        "composite_outputs": outputs,
        "validation": {
            "source_s50_current": True,
            "composite_image_written": True,
            "composite_output_rendered": True,
            "output_hashes_verified": True,
            "source_layers_bound": True,
            "quality_reviewed": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_reference_composite_output_png_hashes",
            "source_gate_count": 1,
            "composite_output_count": 2,
            "composite_output_rendered": True,
            "composite_image_written": True,
            "output_hash_count": 2,
            "unique_output_hash_count": 2,
            "source_layer_count": 2,
            "source_frames_consumed": 4,
            "frames_rendered": 2,
            "new_frames_rendered": 2,
            "quality_reviewed": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": None,
            "boundary": (
                "Reference composite output PNG/hash validation over S50 semantics "
                "and S49 layer images only; it does not prove production "
                "compositing quality, runtime Data Channel receipt, visible Niagara, "
                "or final toon quality."
            ),
        },
        "remaining_gates": [
            "Review production compositing quality with art-direction criteria.",
            "Repeat with runtime Data Channel receipt.",
            "Repeat with visible project-owned Niagara.",
        ],
    }


def test_mrg_reference_composite_output_accepts_written_composite_pngs(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_output_validator()
    check(_mrg_reference_composite_output_report_for(tmp_path))


def test_mrg_reference_composite_output_requires_hash_verified_files(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_output_validator()
    report = _mrg_reference_composite_output_report_for(tmp_path)
    report["composite_outputs"][0]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="hash mismatch"):
        check(report)


def test_mrg_reference_composite_output_rejects_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_output_validator()
    for field, message in [
        ("quality_reviewed", "quality review"),
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_reference_composite_output_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_reference_composite_output_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_reference_composite_output.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_reference_composite_output.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_reference_composite_output.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_reference_composite_output.schema.json",
        "ue_mrg_reference_composite_output.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-reference-composite-output-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_reference_composite_output_report", None)
    )
    assert "check_ue_mrg_reference_composite_output_report()" in inspect.getsource(
        validator.main
    )


def _mrg_reference_composite_review_packet_validator():
    check = getattr(
        validator,
        "check_ue_mrg_reference_composite_review_packet_report_data",
        None,
    )
    assert callable(check), "missing S52 reference composite review packet validator"
    return check


def _mrg_reference_composite_review_packet_report_for(tmp_path: Path) -> dict:
    s51 = _mrg_reference_composite_output_report_for(tmp_path)
    contact_sheet = _write_s51_png(
        tmp_path / "s52" / "s52_reference_composite_review_sheet.png",
        (96, 128, 160, 255),
    )
    composite_outputs = s51["composite_outputs"]
    return {
        "generated_at": "2026-06-08T08:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_reference_composite_review_packet_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s51_mrg_reference_composite_output": {
                "exists": True,
                "path": "toon/ue_mrg_reference_composite_output.latest.json",
                "evidence_level": s51["summary"]["highest_evidence_level"],
                "source_gate_count": s51["summary"]["source_gate_count"],
                "composite_output_count": s51["summary"]["composite_output_count"],
                "composite_output_rendered": s51["summary"]["composite_output_rendered"],
                "composite_image_written": s51["summary"]["composite_image_written"],
                "output_hash_count": s51["summary"]["output_hash_count"],
                "unique_output_hash_count": s51["summary"]["unique_output_hash_count"],
                "source_layer_count": s51["summary"]["source_layer_count"],
                "source_frames_consumed": s51["summary"]["source_frames_consumed"],
                "frames_rendered": s51["summary"]["frames_rendered"],
                "new_frames_rendered": s51["summary"]["new_frames_rendered"],
                "quality_reviewed": s51["summary"]["quality_reviewed"],
                "multi_layer_production_aov_compositing": s51["summary"]["multi_layer_production_aov_compositing"],
                "runtime_data_channel_receipt": s51["summary"]["runtime_data_channel_receipt"],
                "visible_niagara": s51["summary"]["visible_niagara"],
                "final_toon_quality_verified": s51["summary"]["final_toon_quality_verified"],
            },
        },
        "review_contract": {
            "contract_version": "toon-mrg-reference-composite-review-packet-v1",
            "source_gate_id": "S51_mrg_reference_composite_output",
            "packet_type": "side_by_side_source_composite_contact_sheet",
            "review_status": "awaiting_human_art_direction_review",
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "review_packet_outputs": [
            {
                **contact_sheet,
                "packet_role": "source_composite_contact_sheet",
                "frame_numbers": [0, 1],
                "panel_count": 6,
                "source_composite_paths": [item["path"] for item in composite_outputs],
                "source_composite_sha256_values": [item["sha256"] for item in composite_outputs],
                "source_layers": ["beauty", "debug", "composite"],
                "review_status": "awaiting_human_art_direction_review",
            }
        ],
        "validation": {
            "source_s51_current": True,
            "source_composite_hashes_verified": True,
            "review_packet_written": True,
            "review_packet_hashes_verified": True,
            "frame_panels_bound": True,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_reference_composite_review_packet_png_hashes",
            "source_gate_count": 1,
            "source_composite_count": 2,
            "review_packet_count": 1,
            "review_packet_written": True,
            "review_packet_hash_count": 1,
            "review_panel_count": 6,
            "frames_review_ready": 2,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": "awaiting_human_art_direction_review",
            "boundary": (
                "Review packet PNG/hash validation over S51 reference composite "
                "outputs only; it does not prove production compositing quality, "
                "runtime Data Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Perform human art-direction production compositing quality review.",
            "Repeat with runtime Data Channel receipt.",
            "Repeat with visible project-owned Niagara.",
        ],
    }


def test_mrg_reference_composite_review_packet_accepts_contact_sheet_png(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_review_packet_validator()
    check(_mrg_reference_composite_review_packet_report_for(tmp_path))


def test_mrg_reference_composite_review_packet_requires_hash_verified_file(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_review_packet_validator()
    report = _mrg_reference_composite_review_packet_report_for(tmp_path)
    report["review_packet_outputs"][0]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="hash mismatch"):
        check(report)


def test_mrg_reference_composite_review_packet_rejects_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_review_packet_validator()
    for field, message in [
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_reference_composite_review_packet_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_reference_composite_review_packet_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_reference_composite_review_packet.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_reference_composite_review_packet.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_reference_composite_review_packet.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_reference_composite_review_packet.schema.json",
        "ue_mrg_reference_composite_review_packet.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-reference-composite-review-packet-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_reference_composite_review_packet_report", None)
    )
    assert "check_ue_mrg_reference_composite_review_packet_report()" in inspect.getsource(
        validator.main
    )


def _mrg_reference_composite_quality_criteria_validator():
    check = getattr(
        validator,
        "check_ue_mrg_reference_composite_quality_criteria_report_data",
        None,
    )
    assert callable(check), "missing S53 reference composite quality criteria validator"
    return check


def _mrg_reference_composite_quality_criteria_report_for(tmp_path: Path) -> dict:
    s52 = _mrg_reference_composite_review_packet_report_for(tmp_path)
    return {
        "generated_at": "2026-06-08T09:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_reference_composite_quality_criteria_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s52_mrg_reference_composite_review_packet": {
                "exists": True,
                "path": "toon/ue_mrg_reference_composite_review_packet.latest.json",
                "evidence_level": s52["summary"]["highest_evidence_level"],
                "source_gate_count": s52["summary"]["source_gate_count"],
                "source_composite_count": s52["summary"]["source_composite_count"],
                "review_packet_count": s52["summary"]["review_packet_count"],
                "review_packet_written": s52["summary"]["review_packet_written"],
                "review_packet_hash_count": s52["summary"]["review_packet_hash_count"],
                "review_panel_count": s52["summary"]["review_panel_count"],
                "frames_review_ready": s52["summary"]["frames_review_ready"],
                "quality_reviewed": s52["summary"]["quality_reviewed"],
                "production_quality_approved": s52["summary"]["production_quality_approved"],
                "multi_layer_production_aov_compositing": s52["summary"]["multi_layer_production_aov_compositing"],
                "runtime_data_channel_receipt": s52["summary"]["runtime_data_channel_receipt"],
                "visible_niagara": s52["summary"]["visible_niagara"],
                "final_toon_quality_verified": s52["summary"]["final_toon_quality_verified"],
            },
        },
        "quality_criteria_contract": {
            "contract_version": "toon-mrg-reference-composite-quality-criteria-v1",
            "source_gate_id": "S52_mrg_reference_composite_review_packet",
            "review_status": "criteria_ready_awaiting_human_review",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "review_criteria": [
            {
                "criterion_id": "layer_alignment",
                "label": "Layer alignment",
                "blocking": True,
                "pass_condition": "Beauty, debug, and composite panels are spatially aligned per frame.",
            },
            {
                "criterion_id": "toon_style_adherence",
                "label": "Toon style adherence",
                "blocking": True,
                "pass_condition": "Composite supports the toon xuanhuan styleboard intent without photoreal drift.",
            },
            {
                "criterion_id": "readability",
                "label": "Action readability",
                "blocking": True,
                "pass_condition": "Focus burst and sword slash remain readable in the review packet.",
            },
            {
                "criterion_id": "artifact_control",
                "label": "Artifact control",
                "blocking": True,
                "pass_condition": "No unexpected matte edges, flicker, crop, or panel mismatch is visible.",
            },
            {
                "criterion_id": "shot_continuity",
                "label": "Shot continuity",
                "blocking": True,
                "pass_condition": "Frame-to-frame changes are intentional and do not break continuity.",
            },
        ],
        "validation": {
            "source_s52_current": True,
            "review_packet_bound": True,
            "criteria_declared": True,
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_reference_composite_quality_criteria_manifest",
            "source_gate_count": 1,
            "review_packet_count": 1,
            "frames_review_ready": 2,
            "review_criterion_count": 5,
            "blocking_criterion_count": 5,
            "criteria_declared": True,
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": "awaiting_human_art_direction_review",
            "boundary": (
                "Quality criteria manifest over S52 review packet only; it does "
                "not prove production compositing quality, runtime Data Channel "
                "receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Perform human art-direction review against these criteria.",
            "Repeat with runtime Data Channel receipt.",
            "Repeat with visible project-owned Niagara.",
        ],
    }


def test_mrg_reference_composite_quality_criteria_accepts_review_contract(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_quality_criteria_validator()
    check(_mrg_reference_composite_quality_criteria_report_for(tmp_path))


def test_mrg_reference_composite_quality_criteria_requires_blocking_criteria(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_quality_criteria_validator()
    report = _mrg_reference_composite_quality_criteria_report_for(tmp_path)
    report["review_criteria"] = report["review_criteria"][:2]
    report["summary"]["review_criterion_count"] = 2
    report["summary"]["blocking_criterion_count"] = 2

    with pytest.raises(SystemExit, match="criterion count"):
        check(report)


def test_mrg_reference_composite_quality_criteria_rejects_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_quality_criteria_validator()
    for field, message in [
        ("automated_quality_decision", "automated quality decision"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_reference_composite_quality_criteria_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_reference_composite_quality_criteria_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_reference_composite_quality_criteria.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_reference_composite_quality_criteria.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_reference_composite_quality_criteria.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_reference_composite_quality_criteria.schema.json",
        "ue_mrg_reference_composite_quality_criteria.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-reference-composite-quality-criteria-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_reference_composite_quality_criteria_report", None)
    )
    assert "check_ue_mrg_reference_composite_quality_criteria_report()" in inspect.getsource(
        validator.main
    )


def _mrg_reference_composite_human_review_manifest_validator():
    check = getattr(
        validator,
        "check_ue_mrg_reference_composite_human_review_manifest_report_data",
        None,
    )
    assert callable(check), "missing S54 reference composite human review manifest validator"
    return check


def _mrg_reference_composite_human_review_manifest_report_for(tmp_path: Path) -> dict:
    s52 = _mrg_reference_composite_review_packet_report_for(tmp_path)
    s53 = _mrg_reference_composite_quality_criteria_report_for(tmp_path)
    criterion_slots = [
        {
            "criterion_id": criterion["criterion_id"],
            "blocking": criterion["blocking"],
            "review_status": "pending_human_review",
            "human_result": None,
            "reviewer_notes": None,
        }
        for criterion in s53["review_criteria"]
    ]
    return {
        "generated_at": "2026-06-08T10:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_reference_composite_human_review_manifest_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s52_mrg_reference_composite_review_packet": {
                "exists": True,
                "path": "toon/ue_mrg_reference_composite_review_packet.latest.json",
                "evidence_level": s52["summary"]["highest_evidence_level"],
                "review_packet_count": s52["summary"]["review_packet_count"],
                "review_packet_written": s52["summary"]["review_packet_written"],
                "review_packet_hash_count": s52["summary"]["review_packet_hash_count"],
                "review_panel_count": s52["summary"]["review_panel_count"],
                "frames_review_ready": s52["summary"]["frames_review_ready"],
                "quality_reviewed": s52["summary"]["quality_reviewed"],
                "production_quality_approved": s52["summary"]["production_quality_approved"],
                "multi_layer_production_aov_compositing": s52["summary"]["multi_layer_production_aov_compositing"],
                "runtime_data_channel_receipt": s52["summary"]["runtime_data_channel_receipt"],
                "visible_niagara": s52["summary"]["visible_niagara"],
                "final_toon_quality_verified": s52["summary"]["final_toon_quality_verified"],
            },
            "s53_mrg_reference_composite_quality_criteria": {
                "exists": True,
                "path": "toon/ue_mrg_reference_composite_quality_criteria.latest.json",
                "evidence_level": s53["summary"]["highest_evidence_level"],
                "review_packet_count": s53["summary"]["review_packet_count"],
                "frames_review_ready": s53["summary"]["frames_review_ready"],
                "review_criterion_count": s53["summary"]["review_criterion_count"],
                "blocking_criterion_count": s53["summary"]["blocking_criterion_count"],
                "criteria_declared": s53["summary"]["criteria_declared"],
                "automated_quality_decision": s53["summary"]["automated_quality_decision"],
                "quality_reviewed": s53["summary"]["quality_reviewed"],
                "production_quality_approved": s53["summary"]["production_quality_approved"],
                "multi_layer_production_aov_compositing": s53["summary"]["multi_layer_production_aov_compositing"],
                "runtime_data_channel_receipt": s53["summary"]["runtime_data_channel_receipt"],
                "visible_niagara": s53["summary"]["visible_niagara"],
                "final_toon_quality_verified": s53["summary"]["final_toon_quality_verified"],
            },
        },
        "human_review_contract": {
            "contract_version": "toon-mrg-reference-composite-human-review-v1",
            "source_gate_id": "S53_mrg_reference_composite_quality_criteria",
            "review_actor_type": "human_art_direction_reviewer",
            "review_status": "awaiting_human_art_direction_review_result",
            "review_result_recorded": False,
            "review_decision": "pending",
            "human_review_performed": False,
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "review_packet_references": copy.deepcopy(s52["review_packet_outputs"]),
        "criterion_review_slots": criterion_slots,
        "validation": {
            "source_s52_current": True,
            "source_s53_current": True,
            "review_packet_bound": True,
            "criteria_bound": True,
            "criterion_slots_created": True,
            "review_result_recorded": False,
            "human_review_performed": False,
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_reference_composite_human_review_pending_manifest",
            "source_gate_count": 2,
            "review_packet_count": 1,
            "frames_review_ready": 2,
            "review_criterion_count": 5,
            "blocking_criterion_count": 5,
            "criterion_review_slot_count": 5,
            "pending_criterion_count": 5,
            "review_result_recorded": False,
            "human_review_performed": False,
            "review_decision": "pending",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": "awaiting_human_art_direction_review_result",
            "boundary": (
                "Human review pending manifest over S52 packet and S53 criteria only; "
                "it does not prove human art-direction approval, production "
                "compositing quality, runtime Data Channel receipt, visible Niagara, "
                "or final toon quality."
            ),
        },
        "remaining_gates": [
            "Record a real human art-direction review result for every blocking criterion.",
            "Repeat with UE-internal production compositing validation.",
            "Repeat with runtime Data Channel receipt and visible project-owned Niagara.",
        ],
    }


def test_mrg_reference_composite_human_review_manifest_accepts_pending_review_slots(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_human_review_manifest_validator()
    check(_mrg_reference_composite_human_review_manifest_report_for(tmp_path))


def test_mrg_reference_composite_human_review_manifest_requires_all_criterion_slots(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_human_review_manifest_validator()
    report = _mrg_reference_composite_human_review_manifest_report_for(tmp_path)
    report["criterion_review_slots"] = report["criterion_review_slots"][:4]
    report["summary"]["criterion_review_slot_count"] = 4
    report["summary"]["pending_criterion_count"] = 4

    with pytest.raises(SystemExit, match="criterion slot"):
        check(report)


def test_mrg_reference_composite_human_review_manifest_rejects_review_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_human_review_manifest_validator()
    for field, message in [
        ("review_result_recorded", "review result"),
        ("human_review_performed", "human review"),
        ("automated_quality_decision", "automated quality decision"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_reference_composite_human_review_manifest_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_reference_composite_human_review_manifest_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_reference_composite_human_review_manifest.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_reference_composite_human_review_manifest.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_reference_composite_human_review_manifest.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_reference_composite_human_review_manifest.schema.json",
        "ue_mrg_reference_composite_human_review_manifest.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-reference-composite-human-review-manifest-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_reference_composite_human_review_manifest_report", None)
    )
    assert "check_ue_mrg_reference_composite_human_review_manifest_report()" in inspect.getsource(
        validator.main
    )


def _mrg_reference_composite_human_review_request_package_validator():
    check = getattr(
        validator,
        "check_ue_mrg_reference_composite_human_review_request_package_report_data",
        None,
    )
    assert callable(check), "missing S55 reference composite human review request package validator"
    return check


def _mrg_reference_composite_human_review_request_package_report_for(tmp_path: Path) -> dict:
    s52 = _mrg_reference_composite_review_packet_report_for(tmp_path)
    s53 = _mrg_reference_composite_quality_criteria_report_for(tmp_path)
    s54 = _mrg_reference_composite_human_review_manifest_report_for(tmp_path)
    package_path = tmp_path / "s55_reference_composite_human_review_request.md"
    package_text = "\n".join(
        [
            "# S55 Human Review Request",
            "",
            "S52: review packet",
            "S53: quality criteria",
            "S54: pending review slots",
            "",
            "- layer_alignment: pending",
            "- toon_style_adherence: pending",
            "- readability: pending",
            "- artifact_control: pending",
            "- shot_continuity: pending",
            "",
            "No human review result is recorded in this request package.",
        ]
    )
    package_path.write_text(package_text + "\n", encoding="utf-8")
    package_hash = hashlib.sha256(package_path.read_bytes()).hexdigest()
    requested_slots = copy.deepcopy(s54["criterion_review_slots"])
    return {
        "generated_at": "2026-06-08T11:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_reference_composite_human_review_request_package_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s52_mrg_reference_composite_review_packet": {
                "exists": True,
                "path": "toon/ue_mrg_reference_composite_review_packet.latest.json",
                "evidence_level": s52["summary"]["highest_evidence_level"],
                "review_packet_count": s52["summary"]["review_packet_count"],
                "review_packet_written": s52["summary"]["review_packet_written"],
                "review_packet_hash_count": s52["summary"]["review_packet_hash_count"],
                "review_panel_count": s52["summary"]["review_panel_count"],
                "frames_review_ready": s52["summary"]["frames_review_ready"],
                "quality_reviewed": s52["summary"]["quality_reviewed"],
                "production_quality_approved": s52["summary"]["production_quality_approved"],
                "multi_layer_production_aov_compositing": s52["summary"]["multi_layer_production_aov_compositing"],
                "runtime_data_channel_receipt": s52["summary"]["runtime_data_channel_receipt"],
                "visible_niagara": s52["summary"]["visible_niagara"],
                "final_toon_quality_verified": s52["summary"]["final_toon_quality_verified"],
            },
            "s53_mrg_reference_composite_quality_criteria": {
                "exists": True,
                "path": "toon/ue_mrg_reference_composite_quality_criteria.latest.json",
                "evidence_level": s53["summary"]["highest_evidence_level"],
                "review_packet_count": s53["summary"]["review_packet_count"],
                "frames_review_ready": s53["summary"]["frames_review_ready"],
                "review_criterion_count": s53["summary"]["review_criterion_count"],
                "blocking_criterion_count": s53["summary"]["blocking_criterion_count"],
                "criteria_declared": s53["summary"]["criteria_declared"],
                "automated_quality_decision": s53["summary"]["automated_quality_decision"],
                "quality_reviewed": s53["summary"]["quality_reviewed"],
                "production_quality_approved": s53["summary"]["production_quality_approved"],
                "multi_layer_production_aov_compositing": s53["summary"]["multi_layer_production_aov_compositing"],
                "runtime_data_channel_receipt": s53["summary"]["runtime_data_channel_receipt"],
                "visible_niagara": s53["summary"]["visible_niagara"],
                "final_toon_quality_verified": s53["summary"]["final_toon_quality_verified"],
            },
            "s54_mrg_reference_composite_human_review_manifest": {
                "exists": True,
                "path": "toon/ue_mrg_reference_composite_human_review_manifest.latest.json",
                "evidence_level": s54["summary"]["highest_evidence_level"],
                "review_packet_count": s54["summary"]["review_packet_count"],
                "frames_review_ready": s54["summary"]["frames_review_ready"],
                "review_criterion_count": s54["summary"]["review_criterion_count"],
                "blocking_criterion_count": s54["summary"]["blocking_criterion_count"],
                "criterion_review_slot_count": s54["summary"]["criterion_review_slot_count"],
                "pending_criterion_count": s54["summary"]["pending_criterion_count"],
                "review_result_recorded": s54["summary"]["review_result_recorded"],
                "human_review_performed": s54["summary"]["human_review_performed"],
                "review_decision": s54["summary"]["review_decision"],
                "automated_quality_decision": s54["summary"]["automated_quality_decision"],
                "quality_reviewed": s54["summary"]["quality_reviewed"],
                "production_quality_approved": s54["summary"]["production_quality_approved"],
                "multi_layer_production_aov_compositing": s54["summary"]["multi_layer_production_aov_compositing"],
                "runtime_data_channel_receipt": s54["summary"]["runtime_data_channel_receipt"],
                "visible_niagara": s54["summary"]["visible_niagara"],
                "final_toon_quality_verified": s54["summary"]["final_toon_quality_verified"],
            },
        },
        "human_review_request_contract": {
            "contract_version": "toon-mrg-reference-composite-human-review-request-v1",
            "source_gate_id": "S54_mrg_reference_composite_human_review_manifest",
            "request_status": "ready_for_human_art_direction_review",
            "review_actor_type": "human_art_direction_reviewer",
            "review_result_recorded": False,
            "human_review_performed": False,
            "review_decision": "pending",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "request_package_outputs": [
            {
                "path": str(package_path),
                "size_bytes": package_path.stat().st_size,
                "sha256": package_hash,
                "package_role": "human_review_request_markdown",
                "source_review_packet_path": s52["review_packet_outputs"][0]["path"],
                "source_review_packet_sha256": s52["review_packet_outputs"][0]["sha256"],
                "criterion_ids": [slot["criterion_id"] for slot in requested_slots],
                "review_status": "ready_for_human_art_direction_review",
            }
        ],
        "requested_criterion_slots": requested_slots,
        "validation": {
            "source_s52_current": True,
            "source_s53_current": True,
            "source_s54_current": True,
            "request_package_written": True,
            "request_package_hash_verified": True,
            "criterion_slots_exported": True,
            "review_result_recorded": False,
            "human_review_performed": False,
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_reference_composite_human_review_request_package",
            "source_gate_count": 3,
            "review_packet_count": 1,
            "frames_review_ready": 2,
            "review_criterion_count": 5,
            "blocking_criterion_count": 5,
            "requested_criterion_slot_count": 5,
            "review_request_package_count": 1,
            "review_request_package_written": True,
            "review_result_recorded": False,
            "human_review_performed": False,
            "review_decision": "pending",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": "awaiting_human_art_direction_review_result",
            "boundary": (
                "Human review request package over S52 packet, S53 criteria, "
                "and S54 pending slots only; it does not prove human "
                "art-direction approval, production compositing quality, runtime "
                "Data Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Record a real human art-direction review result for every requested criterion.",
            "Repeat with UE-internal production compositing validation.",
            "Repeat with runtime Data Channel receipt and visible project-owned Niagara.",
        ],
    }


def test_mrg_reference_composite_human_review_request_package_accepts_ready_request(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_human_review_request_package_validator()
    check(_mrg_reference_composite_human_review_request_package_report_for(tmp_path))


def test_mrg_reference_composite_human_review_request_package_requires_all_requested_slots(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_human_review_request_package_validator()
    report = _mrg_reference_composite_human_review_request_package_report_for(tmp_path)
    report["requested_criterion_slots"] = report["requested_criterion_slots"][:4]
    report["summary"]["requested_criterion_slot_count"] = 4

    with pytest.raises(SystemExit, match="requested criterion slot"):
        check(report)


def test_mrg_reference_composite_human_review_request_package_rejects_review_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_human_review_request_package_validator()
    for field, message in [
        ("review_result_recorded", "review result"),
        ("human_review_performed", "human review"),
        ("automated_quality_decision", "automated quality decision"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_reference_composite_human_review_request_package_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_reference_composite_human_review_request_package_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_reference_composite_human_review_request_package.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_reference_composite_human_review_request_package.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_reference_composite_human_review_request_package.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_reference_composite_human_review_request_package.schema.json",
        "ue_mrg_reference_composite_human_review_request_package.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-reference-composite-human-review-request-package-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_reference_composite_human_review_request_package_report", None)
    )
    assert "check_ue_mrg_reference_composite_human_review_request_package_report()" in inspect.getsource(
        validator.main
    )


def _mrg_reference_composite_human_review_result_intake_package_validator():
    check = getattr(
        validator,
        "check_ue_mrg_reference_composite_human_review_result_intake_package_report_data",
        None,
    )
    assert callable(check), "missing S56 reference composite human review result intake package validator"
    return check


def _mrg_reference_composite_human_review_result_intake_package_report_for(tmp_path: Path) -> dict:
    s55 = _mrg_reference_composite_human_review_request_package_report_for(tmp_path)
    intake_path = tmp_path / "s56_reference_composite_human_review_result_intake.md"
    criterion_ids = [slot["criterion_id"] for slot in s55["requested_criterion_slots"]]
    intake_text = "\n".join(
        [
            "# S56 Human Review Result Intake",
            "",
            "Source: S55 human review request package",
            "Status: pending; blank intake template only.",
            "No human review result is recorded in this intake package.",
            "",
            "Reviewer",
            "- Name:",
            "- Date:",
            "- Decision: pending",
            "",
            "Criterion result rows",
            *[
                f"- {criterion_id}: pending | result: [blank] | notes: [blank]"
                for criterion_id in criterion_ids
            ],
        ]
    )
    intake_path.write_text(intake_text + "\n", encoding="utf-8")
    intake_hash = hashlib.sha256(intake_path.read_bytes()).hexdigest()
    rows = [
        {
            "criterion_id": slot["criterion_id"],
            "blocking": slot["blocking"],
            "review_status": "pending_human_review",
            "allowed_results": ["pass", "revise", "fail"],
            "selected_result": None,
            "reviewer_notes": None,
            "reviewer_initials": None,
        }
        for slot in s55["requested_criterion_slots"]
    ]
    request_package = s55["request_package_outputs"][0]
    return {
        "generated_at": "2026-06-08T12:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_reference_composite_human_review_result_intake_package_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s55_mrg_reference_composite_human_review_request_package": {
                "exists": True,
                "path": "toon/ue_mrg_reference_composite_human_review_request_package.latest.json",
                "evidence_level": s55["summary"]["highest_evidence_level"],
                "source_gate_count": s55["summary"]["source_gate_count"],
                "review_packet_count": s55["summary"]["review_packet_count"],
                "frames_review_ready": s55["summary"]["frames_review_ready"],
                "review_criterion_count": s55["summary"]["review_criterion_count"],
                "blocking_criterion_count": s55["summary"]["blocking_criterion_count"],
                "requested_criterion_slot_count": s55["summary"]["requested_criterion_slot_count"],
                "review_request_package_count": s55["summary"]["review_request_package_count"],
                "review_request_package_written": s55["summary"]["review_request_package_written"],
                "review_result_recorded": s55["summary"]["review_result_recorded"],
                "human_review_performed": s55["summary"]["human_review_performed"],
                "review_decision": s55["summary"]["review_decision"],
                "automated_quality_decision": s55["summary"]["automated_quality_decision"],
                "quality_reviewed": s55["summary"]["quality_reviewed"],
                "production_quality_approved": s55["summary"]["production_quality_approved"],
                "multi_layer_production_aov_compositing": s55["summary"]["multi_layer_production_aov_compositing"],
                "runtime_data_channel_receipt": s55["summary"]["runtime_data_channel_receipt"],
                "visible_niagara": s55["summary"]["visible_niagara"],
                "final_toon_quality_verified": s55["summary"]["final_toon_quality_verified"],
            },
        },
        "human_review_result_intake_contract": {
            "contract_version": "toon-mrg-reference-composite-human-review-result-intake-v1",
            "source_gate_id": "S55_mrg_reference_composite_human_review_request_package",
            "intake_status": "ready_to_record_human_review_result",
            "review_actor_type": "human_art_direction_reviewer",
            "result_artifact_status": "blank_template_only",
            "review_result_recorded": False,
            "human_review_performed": False,
            "review_decision": "pending",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "result_intake_outputs": [
            {
                "path": str(intake_path),
                "size_bytes": intake_path.stat().st_size,
                "sha256": intake_hash,
                "package_role": "human_review_result_intake_markdown",
                "source_request_package_path": request_package["path"],
                "source_request_package_sha256": request_package["sha256"],
                "criterion_ids": criterion_ids,
                "intake_status": "ready_to_record_human_review_result",
                "completed_result_artifact": False,
            }
        ],
        "result_intake_criterion_rows": rows,
        "validation": {
            "source_s55_current": True,
            "source_request_package_hash_verified": True,
            "result_intake_template_written": True,
            "result_intake_template_hash_verified": True,
            "criterion_rows_exported": True,
            "review_result_recorded": False,
            "human_review_performed": False,
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_reference_composite_human_review_result_intake_package",
            "source_gate_count": 1,
            "upstream_source_gate_count": 3,
            "review_packet_count": 1,
            "frames_review_ready": 2,
            "review_criterion_count": 5,
            "blocking_criterion_count": 5,
            "requested_criterion_slot_count": 5,
            "review_request_package_count": 1,
            "review_request_package_written": True,
            "result_intake_row_count": 5,
            "result_intake_package_count": 1,
            "result_intake_package_written": True,
            "review_result_recorded": False,
            "human_review_performed": False,
            "review_decision": "pending",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": "awaiting_human_art_direction_review_result",
            "boundary": (
                "Human review result intake package over S55 request package only; "
                "it is a blank template and does not prove human review result, "
                "human art-direction approval, production compositing quality, "
                "runtime Data Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a human art-direction reviewer complete and sign the S56 intake template.",
            "Validate the completed human review result in a later evidence gate.",
            "Repeat with UE-internal production compositing, Data Channel receipt, and visible Niagara.",
        ],
    }


def test_mrg_reference_composite_human_review_result_intake_package_accepts_pending_intake(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_human_review_result_intake_package_validator()
    check(_mrg_reference_composite_human_review_result_intake_package_report_for(tmp_path))


def test_mrg_reference_composite_human_review_result_intake_package_requires_all_rows(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_human_review_result_intake_package_validator()
    report = _mrg_reference_composite_human_review_result_intake_package_report_for(tmp_path)
    report["result_intake_criterion_rows"] = report["result_intake_criterion_rows"][:4]
    report["summary"]["result_intake_row_count"] = 4

    with pytest.raises(SystemExit, match="intake row"):
        check(report)


def test_mrg_reference_composite_human_review_result_intake_package_rejects_result_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_human_review_result_intake_package_validator()
    for field, message in [
        ("review_result_recorded", "review result"),
        ("human_review_performed", "human review"),
        ("automated_quality_decision", "automated quality decision"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_reference_composite_human_review_result_intake_package_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_reference_composite_human_review_result_intake_package_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_reference_composite_human_review_result_intake_package.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_reference_composite_human_review_result_intake_package.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_reference_composite_human_review_result_intake_package.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_reference_composite_human_review_result_intake_package.schema.json",
        "ue_mrg_reference_composite_human_review_result_intake_package.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-reference-composite-human-review-result-intake-package-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_reference_composite_human_review_result_intake_package_report", None)
    )
    assert "check_ue_mrg_reference_composite_human_review_result_intake_package_report()" in inspect.getsource(
        validator.main
    )


def _mrg_reference_composite_human_review_result_validation_blocker_validator():
    check = getattr(
        validator,
        "check_ue_mrg_reference_composite_human_review_result_validation_blocker_report_data",
        None,
    )
    assert callable(check), "missing S57 reference composite human review result validation blocker validator"
    return check


def _mrg_reference_composite_human_review_result_validation_blocker_report_for(tmp_path: Path) -> dict:
    s56 = _mrg_reference_composite_human_review_result_intake_package_report_for(tmp_path)
    rows = [
        {
            "criterion_id": row["criterion_id"],
            "blocking": row["blocking"],
            "source_review_status": row["review_status"],
            "selected_result_present": row["selected_result"] is not None,
            "reviewer_notes_present": row["reviewer_notes"] is not None,
            "reviewer_initials_present": row["reviewer_initials"] is not None,
            "row_validation_status": "blocked_blank_result",
        }
        for row in s56["result_intake_criterion_rows"]
    ]
    return {
        "generated_at": "2026-06-08T13:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_reference_composite_human_review_result_validation_blocker_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s56_mrg_reference_composite_human_review_result_intake_package": {
                "exists": True,
                "path": "toon/ue_mrg_reference_composite_human_review_result_intake_package.latest.json",
                "evidence_level": s56["summary"]["highest_evidence_level"],
                "source_gate_count": s56["summary"]["source_gate_count"],
                "upstream_source_gate_count": s56["summary"]["upstream_source_gate_count"],
                "review_packet_count": s56["summary"]["review_packet_count"],
                "frames_review_ready": s56["summary"]["frames_review_ready"],
                "review_criterion_count": s56["summary"]["review_criterion_count"],
                "blocking_criterion_count": s56["summary"]["blocking_criterion_count"],
                "requested_criterion_slot_count": s56["summary"]["requested_criterion_slot_count"],
                "result_intake_row_count": s56["summary"]["result_intake_row_count"],
                "result_intake_package_count": s56["summary"]["result_intake_package_count"],
                "result_intake_package_written": s56["summary"]["result_intake_package_written"],
                "review_result_recorded": s56["summary"]["review_result_recorded"],
                "human_review_performed": s56["summary"]["human_review_performed"],
                "review_decision": s56["summary"]["review_decision"],
                "automated_quality_decision": s56["summary"]["automated_quality_decision"],
                "quality_reviewed": s56["summary"]["quality_reviewed"],
                "production_quality_approved": s56["summary"]["production_quality_approved"],
                "multi_layer_production_aov_compositing": s56["summary"]["multi_layer_production_aov_compositing"],
                "runtime_data_channel_receipt": s56["summary"]["runtime_data_channel_receipt"],
                "visible_niagara": s56["summary"]["visible_niagara"],
                "final_toon_quality_verified": s56["summary"]["final_toon_quality_verified"],
            },
        },
        "human_review_result_validation_contract": {
            "contract_version": "toon-mrg-reference-composite-human-review-result-validation-blocker-v1",
            "source_gate_id": "S56_mrg_reference_composite_human_review_result_intake_package",
            "validation_status": "blocked_blank_or_incomplete_human_review_result",
            "review_actor_type": "human_art_direction_reviewer",
            "requires_completed_result_artifact": True,
            "blank_template_detected": True,
            "review_result_recorded": False,
            "human_review_performed": False,
            "review_decision": "pending",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "result_validation_rows": rows,
        "validation": {
            "source_s56_current": True,
            "source_result_intake_template_hash_verified": True,
            "all_required_rows_present": True,
            "completed_result_row_count": 0,
            "blocking_incomplete_row_count": 5,
            "review_result_recorded": False,
            "human_review_performed": False,
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_reference_composite_human_review_result_validation_blocker",
            "source_gate_count": 1,
            "upstream_source_gate_count": 1,
            "inherited_source_gate_count": 3,
            "review_packet_count": 1,
            "frames_review_ready": 2,
            "review_criterion_count": 5,
            "blocking_criterion_count": 5,
            "result_intake_row_count": 5,
            "completed_result_row_count": 0,
            "blocking_incomplete_row_count": 5,
            "result_validation_blocker_recorded": True,
            "review_result_recorded": False,
            "human_review_performed": False,
            "review_decision": "pending",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": "blank_human_review_result_intake",
            "boundary": (
                "Human review result validation blocker over S56 blank intake only; "
                "it proves the result artifact is still blank or incomplete and does "
                "not prove human review result, human art-direction approval, "
                "production compositing quality, runtime Data Channel receipt, "
                "visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a human art-direction reviewer complete every S56 criterion row.",
            "Validate the completed human review result in a later evidence gate.",
            "Repeat with UE-internal production compositing validation, Data Channel receipt, and visible Niagara.",
        ],
    }


def test_mrg_reference_composite_human_review_result_validation_blocker_accepts_blank_s56_blocker(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_human_review_result_validation_blocker_validator()
    check(_mrg_reference_composite_human_review_result_validation_blocker_report_for(tmp_path))


def test_mrg_reference_composite_human_review_result_validation_blocker_rejects_completed_row_claim(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_human_review_result_validation_blocker_validator()
    report = _mrg_reference_composite_human_review_result_validation_blocker_report_for(tmp_path)
    report["result_validation_rows"][0]["selected_result_present"] = True
    report["result_validation_rows"][0]["row_validation_status"] = "completed_human_review_result"
    report["validation"]["completed_result_row_count"] = 1
    report["summary"]["completed_result_row_count"] = 1
    report["summary"]["review_result_recorded"] = True

    with pytest.raises(SystemExit, match="completed human review result"):
        check(report)


def test_mrg_reference_composite_human_review_result_validation_blocker_rejects_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_reference_composite_human_review_result_validation_blocker_validator()
    for field, message in [
        ("review_result_recorded", "review result"),
        ("human_review_performed", "human review"),
        ("automated_quality_decision", "automated quality decision"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_reference_composite_human_review_result_validation_blocker_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_reference_composite_human_review_result_validation_blocker_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_reference_composite_human_review_result_validation_blocker.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_reference_composite_human_review_result_validation_blocker.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_reference_composite_human_review_result_validation_blocker.schema.json",
        "ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-reference-composite-human-review-result-validation-blocker-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_reference_composite_human_review_result_validation_blocker_report", None)
    )
    assert "check_ue_mrg_reference_composite_human_review_result_validation_blocker_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_compositing_validation_blocker_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_compositing_validation_blocker_report_data",
        None,
    )
    assert callable(check), "missing S59 UE-internal compositing validation blocker validator"
    return check


def _s50_ue_internal_compositing_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_production_compositing_semantics.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "layer_semantics_count": summary["layer_semantics_count"],
        "production_aov_compositing_semantics": summary["production_aov_compositing_semantics"],
        "multi_layer_production_aov_compositing": summary["multi_layer_production_aov_compositing"],
        "composite_output_rendered": summary["composite_output_rendered"],
        "composite_image_written": summary["composite_image_written"],
        "quality_reviewed": summary["quality_reviewed"],
        "frames_rendered": summary["frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
    }


def _s51_ue_internal_compositing_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_reference_composite_output.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "composite_output_count": summary["composite_output_count"],
        "composite_output_rendered": summary["composite_output_rendered"],
        "composite_image_written": summary["composite_image_written"],
        "output_hash_count": summary["output_hash_count"],
        "unique_output_hash_count": summary["unique_output_hash_count"],
        "source_layer_count": summary["source_layer_count"],
        "source_frames_consumed": summary["source_frames_consumed"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "quality_reviewed": summary["quality_reviewed"],
        "multi_layer_production_aov_compositing": summary["multi_layer_production_aov_compositing"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
    }


def _s57_ue_internal_compositing_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "review_packet_count": summary["review_packet_count"],
        "frames_review_ready": summary["frames_review_ready"],
        "review_criterion_count": summary["review_criterion_count"],
        "blocking_criterion_count": summary["blocking_criterion_count"],
        "result_intake_row_count": summary["result_intake_row_count"],
        "completed_result_row_count": summary["completed_result_row_count"],
        "blocking_incomplete_row_count": summary["blocking_incomplete_row_count"],
        "result_validation_blocker_recorded": summary["result_validation_blocker_recorded"],
        "review_result_recorded": summary["review_result_recorded"],
        "human_review_performed": summary["human_review_performed"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "multi_layer_production_aov_compositing": summary["multi_layer_production_aov_compositing"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
    }


def _mrg_ue_internal_compositing_validation_blocker_report_for(tmp_path: Path) -> dict:
    s50 = _mrg_production_compositing_semantics_report_for(tmp_path)
    s51 = _mrg_reference_composite_output_report_for(tmp_path)
    s57 = _mrg_reference_composite_human_review_result_validation_blocker_report_for(tmp_path)
    blocker_rows = [
        {
            "blocker_id": "missing_ue_internal_composite_output",
            "source_gate_id": "S51_mrg_reference_composite_output",
            "status": "blocked_missing_ue_internal_output",
            "blocked": True,
            "evidence": "S51 composite outputs were generated outside Unreal only.",
        },
        {
            "blocker_id": "outside_unreal_reference_only",
            "source_gate_id": "S51_mrg_reference_composite_output",
            "status": "blocked_reference_composite_only",
            "blocked": True,
            "evidence": "S51 is a deterministic reference composite and is not UE-internal production compositing.",
        },
        {
            "blocker_id": "blank_human_review_result",
            "source_gate_id": "S57_mrg_reference_composite_human_review_result_validation_blocker",
            "status": "blocked_blank_human_review_result",
            "blocked": True,
            "evidence": "S57 records zero completed human-review result rows.",
        },
    ]
    return {
        "generated_at": "2026-06-08T15:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_compositing_validation_blocker_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s50_mrg_production_compositing_semantics": _s50_ue_internal_compositing_source_entry_from_report(s50),
            "s51_mrg_reference_composite_output": _s51_ue_internal_compositing_source_entry_from_report(s51),
            "s57_mrg_reference_composite_human_review_result_validation_blocker": _s57_ue_internal_compositing_source_entry_from_report(s57),
        },
        "ue_internal_compositing_validation_contract": {
            "contract_version": "toon-mrg-ue-internal-compositing-validation-blocker-v1",
            "source_gate_ids": [
                "S50_mrg_production_compositing_semantics",
                "S51_mrg_reference_composite_output",
                "S57_mrg_reference_composite_human_review_result_validation_blocker",
            ],
            "required_validation_surface": "ue_internal_movie_render_graph_composite_output",
            "observed_composite_surface": "outside_unreal_reference_composite",
            "validation_status": "blocked_missing_ue_internal_composite_and_human_review_result",
            "requires_ue_internal_render": True,
            "requires_completed_human_review_result": True,
            "ue_internal_composite_output_available": False,
            "outside_unreal_reference_only": True,
            "production_compositing_quality_validated": False,
        },
        "blocker_rows": blocker_rows,
        "validation": {
            "source_s50_current": True,
            "source_s51_current": True,
            "source_s57_current": True,
            "s51_composite_hashes_verified": True,
            "s51_outside_unreal_reference_only": True,
            "s57_blank_human_review_result_blocker_present": True,
            "ue_internal_composite_output_available": False,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_compositing_validation_blocker",
            "source_gate_count": 3,
            "source_composite_count": 2,
            "review_blocker_count": 5,
            "blocker_count": len(blocker_rows),
            "ue_internal_composite_output_available": False,
            "outside_unreal_reference_composite_only": True,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "primary_blocker": "missing_ue_internal_composite_output",
            "boundary": (
                "UE-internal production compositing validation blocker over S50/S51/S57; "
                "S51 remains an outside-Unreal reference composite and S57 remains a blank "
                "human review result blocker, so this does not prove human review result, "
                "production compositing quality, runtime Data Channel receipt, visible Niagara, "
                "or final toon quality."
            ),
        },
        "remaining_gates": [
            "Render a UE-internal Movie Render Graph composite output that consumes the beauty/debug layers in Unreal.",
            "Validate UE-internal composite output hashes against the S50/S51 strategy.",
            "Record a completed human art-direction review result before production quality approval.",
            "Repeat with runtime Data Channel receipt and visible Niagara.",
        ],
    }


def test_mrg_ue_internal_compositing_validation_blocker_accepts_current_blockers(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_compositing_validation_blocker_validator()
    check(_mrg_ue_internal_compositing_validation_blocker_report_for(tmp_path))


def test_mrg_ue_internal_compositing_validation_blocker_rejects_missing_s51_source(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_compositing_validation_blocker_validator()
    report = _mrg_ue_internal_compositing_validation_blocker_report_for(tmp_path)
    del report["source_reports"]["s51_mrg_reference_composite_output"]

    with pytest.raises(SystemExit, match="S51"):
        check(report)


def test_mrg_ue_internal_compositing_validation_blocker_rejects_ue_internal_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_compositing_validation_blocker_validator()
    for field, message in [
        ("ue_internal_composite_output_available", "UE-internal composite output"),
        ("ue_internal_compositing_validation_passed", "UE-internal compositing validation"),
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("production_compositing_quality_validated", "production compositing quality"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_compositing_validation_blocker_report_for(tmp_path)
        report["validation"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_compositing_validation_blocker_requires_outside_unreal_observed_surface(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_compositing_validation_blocker_validator()
    report = _mrg_ue_internal_compositing_validation_blocker_report_for(tmp_path)
    report["ue_internal_compositing_validation_contract"]["observed_composite_surface"] = "ue_internal_movie_render_graph_composite_output"

    with pytest.raises(SystemExit, match="outside-Unreal"):
        check(report)


def test_mrg_ue_internal_compositing_validation_blocker_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_compositing_validation_blocker.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_compositing_validation_blocker.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_compositing_validation_blocker.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_compositing_validation_blocker.schema.json",
        "ue_mrg_ue_internal_compositing_validation_blocker.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-compositing-validation-blocker-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_ue_internal_compositing_validation_blocker_report", None)
    )
    assert "check_ue_mrg_ue_internal_compositing_validation_blocker_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_executor_source_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_executor_source_report_data",
        None,
    )
    assert callable(check), "missing S60 UE-internal composite executor source validator"
    return check


def _s59_executor_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_ue_internal_compositing_validation_blocker.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "blocker_count": summary["blocker_count"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "ue_internal_compositing_validation_passed": summary["ue_internal_compositing_validation_passed"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
    }


def _source_file_for_s60(path: str, token_count: int = 2) -> dict:
    return {
        "path": path,
        "exists": True,
        "sha256": "a" * 64,
        "required_token_count": token_count,
        "token_checks": [
            {"token": f"token_{index}", "present": True}
            for index in range(token_count)
        ],
    }


def _mrg_ue_internal_composite_executor_source_report_for(tmp_path: Path) -> dict:
    s59 = _mrg_ue_internal_compositing_validation_blocker_report_for(tmp_path)
    return {
        "generated_at": "2026-06-08T16:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_executor_source_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s59_mrg_ue_internal_compositing_validation_blocker": _s59_executor_source_entry_from_report(s59),
        },
        "executor_source_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-executor-source-v1",
            "source_gate_ids": ["S59_mrg_ue_internal_compositing_validation_blocker"],
            "executor_class": "AmaraToonS60UEInternalCompositeExecutor",
            "executor_module": "AmaraToonS60UEInternalCompositeExecutor",
            "init_module": "init_unreal",
            "registered_executor_aliases": ["s60", "s60_ue_internal_composite"],
            "source_graph_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
            "target_composite_graph_asset_path": "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe",
            "pipeline_class": "MovieGraphPipeline",
            "pipeline_init_route": "direct_movie_graph_pipeline_initialize",
            "candidate_command": "UnrealEditor-Cmd.exe UE58McpProbe/UE58McpProbe.uproject -MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor -AmaraToonExecutor=s60",
        },
        "source_files": {
            "ue_project": {
                "path": "UE58McpProbe/UE58McpProbe.uproject",
                "exists": True,
                "engine_association": "5.8",
                "sha256": "b" * 64,
            },
            "executor_source": _source_file_for_s60("UE58McpProbe/Content/Python/AmaraToonS60UEInternalCompositeExecutor.py", 3),
            "init_source": _source_file_for_s60("UE58McpProbe/Content/Python/init_unreal.py", 2),
        },
        "environment": {
            "unreal_editor_cmd_on_path": False,
            "unreal_editor_cmd_path": None,
            "unreal_editor_on_path": False,
            "unreal_editor_path": None,
        },
        "validation": {
            "source_s59_current": True,
            "executor_source_exists": True,
            "init_registration_exists": True,
            "required_executor_tokens_detected": True,
            "required_init_tokens_detected": True,
            "ue_project_exists": True,
            "engine_association_is_5_8": True,
            "source_route_ready": True,
            "execution_attempted": False,
            "render_requested": False,
            "ue_internal_composite_output_available": False,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "blocker_rows": [
            {
                "blocker_id": "unreal_editor_cmd_not_on_path",
                "status": "blocked_unreal_editor_cmd_not_on_path",
                "blocked": True,
                "evidence": "UnrealEditor-Cmd was not discoverable via PATH in this shell.",
            },
            {
                "blocker_id": "s60_execution_not_attempted",
                "status": "blocked_not_executed",
                "blocked": True,
                "evidence": "S60 source gate does not execute Unreal or request a render.",
            },
            {
                "blocker_id": "upstream_s59_blockers_present",
                "status": "blocked_upstream_s59_blockers_present",
                "blocked": True,
                "evidence": "S59 still records missing UE-internal composite output and blank human review result blockers.",
            },
        ],
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_executor_source_ready_unexecuted",
            "source_gate_count": 1,
            "executor_source_available": True,
            "executor_registered": True,
            "required_executor_token_count": 3,
            "required_executor_tokens_detected": True,
            "ue_project_available": True,
            "engine_association": "5.8",
            "unreal_editor_cmd_available": False,
            "source_route_ready": True,
            "execution_attempted": False,
            "render_requested": False,
            "ue_internal_composite_output_available": False,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "primary_blocker": "unreal_editor_cmd_not_on_path",
            "boundary": (
                "S60 proves only source readiness for a future UE-internal Movie Graph "
                "composite executor; it does not execute Unreal, request render, write "
                "UE-internal composite output, record a human review result, validate "
                "production compositing quality, prove runtime Data Channel receipt, "
                "prove visible Niagara, or verify final toon quality."
            ),
        },
        "remaining_gates": [
            "Make UnrealEditor-Cmd available or provide its absolute path for a live S60 execution attempt.",
            "Create or save the MRG_S60_UEInternalCompositeProbe Movie Graph asset if it is still missing.",
            "Run the registered -AmaraToonExecutor=s60 command-line route and require output hashes.",
            "Bind UE-internal composite output to completed human review results before production approval.",
            "Repeat with runtime Data Channel receipt and visible Niagara.",
        ],
    }


def test_mrg_ue_internal_composite_executor_source_accepts_source_ready_unexecuted(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_executor_source_validator()
    check(_mrg_ue_internal_composite_executor_source_report_for(tmp_path))


def test_mrg_ue_internal_composite_executor_source_rejects_execution_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_executor_source_validator()
    for field, message in [
        ("execution_attempted", "execution attempted"),
        ("render_requested", "render requested"),
        ("ue_internal_composite_output_available", "UE-internal composite output"),
        ("ue_internal_compositing_validation_passed", "UE-internal compositing validation"),
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("production_compositing_quality_validated", "production compositing quality"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_executor_source_report_for(tmp_path)
        report["validation"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_executor_source_requires_s60_alias(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_executor_source_validator()
    report = _mrg_ue_internal_composite_executor_source_report_for(tmp_path)
    report["executor_source_contract"]["registered_executor_aliases"] = ["s59"]

    with pytest.raises(SystemExit, match="s60 alias"):
        check(report)


def test_mrg_ue_internal_composite_executor_source_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_executor_source.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_executor_source.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_executor_source.py" in validator.REQUIRED_FILES
    assert "UE58McpProbe/Content/Python/AmaraToonS60UEInternalCompositeExecutor.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_executor_source.schema.json",
        "ue_mrg_ue_internal_composite_executor_source.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-executor-source-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_ue_internal_composite_executor_source_report", None)
    )
    assert "check_ue_mrg_ue_internal_composite_executor_source_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_live_preflight_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_live_preflight_report_data",
        None,
    )
    assert callable(check), "missing S61 UE-internal composite live preflight validator"
    return check


def _s60_live_preflight_entry_from_report(report: dict, source_path: Path) -> dict:
    summary = report["summary"]
    source_path.write_text(json.dumps(report), encoding="utf-8")
    return {
        "exists": True,
        "path": str(source_path),
        "sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "source_route_ready": summary["source_route_ready"],
        "executor_source_available": summary["executor_source_available"],
        "executor_registered": summary["executor_registered"],
        "unreal_editor_cmd_available": summary["unreal_editor_cmd_available"],
        "execution_attempted": summary["execution_attempted"],
        "render_requested": summary["render_requested"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "ue_internal_compositing_validation_passed": summary["ue_internal_compositing_validation_passed"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
    }


def _s61_file_entry(path: Path, content: bytes) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return {
        "path": str(path),
        "exists": True,
        "is_file": True,
        "size_bytes": path.stat().st_size,
        "last_modified_utc": "2026-06-09T00:00:00+00:00",
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def _s61_missing_file_entry(path: Path) -> dict:
    return {
        "path": str(path),
        "exists": False,
        "is_file": False,
        "size_bytes": 0,
        "last_modified_utc": None,
        "sha256": None,
    }


def _mrg_ue_internal_composite_live_preflight_report_for(
    tmp_path: Path,
    *,
    target_graph_exists: bool = False,
) -> dict:
    s60_report = _mrg_ue_internal_composite_executor_source_report_for(tmp_path)
    s60_entry = _s60_live_preflight_entry_from_report(
        s60_report,
        tmp_path / "ue_mrg_ue_internal_composite_executor_source.latest.json",
    )
    editor = _s61_file_entry(tmp_path / "UnrealEditor-Cmd.exe", b"fake editor")
    project_path = tmp_path / "UE58McpProbe.uproject"
    project_path.write_text('{"EngineAssociation":"5.8"}', encoding="utf-8")
    project_hash = hashlib.sha256(project_path.read_bytes()).hexdigest()
    render_dir = tmp_path / "Render"
    source_graph_path = render_dir / "MRG_S48_SingleGraphMultilayerAOVProbe.uasset"
    source_graph = _s61_file_entry(source_graph_path, b"fake s48 graph")
    target_graph_path = render_dir / "MRG_S60_UEInternalCompositeProbe.uasset"
    target_graph = (
        _s61_file_entry(target_graph_path, b"fake s60 graph")
        if target_graph_exists
        else _s61_missing_file_entry(target_graph_path)
    )
    evidence_level = (
        "mrg_ue_internal_composite_live_preflight_ready_unexecuted"
        if target_graph_exists
        else "mrg_ue_internal_composite_live_preflight_blocked_missing_graph"
    )
    primary_blocker = (
        "s61_execution_not_attempted"
        if target_graph_exists
        else "missing_s60_ue_internal_composite_graph_asset"
    )
    render_inventory = [
        {
            "name": "MRG_S48_SingleGraphMultilayerAOVProbe.uasset",
            "path": str(source_graph_path),
            "size_bytes": source_graph_path.stat().st_size,
            "sha256": source_graph["sha256"],
        }
    ]
    if target_graph_exists:
        render_inventory.append(
            {
                "name": "MRG_S60_UEInternalCompositeProbe.uasset",
                "path": str(target_graph_path),
                "size_bytes": target_graph_path.stat().st_size,
                "sha256": target_graph["sha256"],
            }
        )
    graph_state_clause = (
        "and the target MRG_S60_UEInternalCompositeProbe uasset exists"
        if target_graph_exists
        else "but the target MRG_S60_UEInternalCompositeProbe uasset is missing"
    )
    boundary = (
        "S61 proves only outside-Unreal live-execution preflight for the S60 UE-internal "
        "Movie Graph composite route: an absolute UnrealEditor-Cmd candidate exists "
        f"{graph_state_clause}. It does not start Unreal, request render, write "
        "UE-internal composite output, record a human review result, validate production "
        "compositing quality, prove runtime Data Channel receipt, prove visible Niagara, "
        "or verify final toon quality."
    )
    return {
        "generated_at": "2026-06-09T01:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_live_preflight_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s60_mrg_ue_internal_composite_executor_source": s60_entry,
        },
        "live_preflight_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-live-preflight-v1",
            "source_gate_ids": ["S60_mrg_ue_internal_composite_executor_source"],
            "preflight_surface": "outside_unreal_filesystem_editor_binary_and_content_asset_presence",
            "execution_policy": "no_unreal_process_started",
            "executor_alias": "s60",
            "executor_class": "AmaraToonS60UEInternalCompositeExecutor",
            "map": "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe",
            "sequence": "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe",
            "source_graph_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
            "target_composite_graph_asset_path": "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe",
            "required_target_graph_filename": "MRG_S60_UEInternalCompositeProbe.uasset",
            "candidate_command": "UnrealEditor-Cmd.exe UE58McpProbe.uproject /Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe -MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor -AmaraToonExecutor=s60",
        },
        "editor_discovery": {
            "unreal_editor_cmd_on_path": False,
            "unreal_editor_cmd_path": None,
            "unreal_editor_on_path": False,
            "unreal_editor_path": None,
            "absolute_editor_cmd_candidate": editor,
            "selected_unreal_editor_cmd": editor,
            "absolute_editor_cmd_available": True,
        },
        "project_files": {
            "ue_project": {
                "path": str(project_path),
                "exists": True,
                "engine_association": "5.8",
                "sha256": project_hash,
            },
            "render_directory": {
                "path": str(render_dir),
                "exists": True,
            },
            "render_asset_inventory": render_inventory,
            "graph_assets": {
                "source_graph": {
                    **source_graph,
                    "asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
                    "role": "source_multilayer_graph",
                    "filesystem_surface": "content_uasset_file",
                },
                "target_composite_graph": {
                    **target_graph,
                    "asset_path": "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe",
                    "role": "target_ue_internal_composite_graph",
                    "filesystem_surface": "content_uasset_file",
                },
            },
        },
        "validation": {
            "source_s60_current": True,
            "absolute_unreal_editor_cmd_available": True,
            "unreal_editor_cmd_on_path": False,
            "ue_project_exists": True,
            "engine_association_is_5_8": True,
            "render_directory_exists": True,
            "source_graph_asset_file_exists": True,
            "target_composite_graph_asset_file_exists": target_graph_exists,
            "live_execution_preflight_passed": target_graph_exists,
            "execution_attempted": False,
            "render_requested": False,
            "ue_internal_composite_output_available": False,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "blocker_rows": [
            {
                "blocker_id": "missing_s60_ue_internal_composite_graph_asset",
                "status": "not_blocking" if target_graph_exists else "blocked_missing_graph_asset",
                "blocked": not target_graph_exists,
                "evidence": (
                    "Expected target graph file exists."
                    if target_graph_exists
                    else "Expected target graph file is absent."
                ),
            },
            {
                "blocker_id": "s61_execution_not_attempted",
                "status": "blocked_not_executed",
                "blocked": True,
                "evidence": "S61 did not start UnrealEditor-Cmd.",
            },
            {
                "blocker_id": "upstream_s60_unexecuted",
                "status": "blocked_upstream_s60_unexecuted",
                "blocked": True,
                "evidence": "S60 records execution_attempted=false and render_requested=false.",
            },
        ],
        "summary": {
            "highest_evidence_level": evidence_level,
            "source_gate_count": 1,
            "absolute_unreal_editor_cmd_available": True,
            "unreal_editor_cmd_on_path": False,
            "ue_project_available": True,
            "engine_association": "5.8",
            "render_directory_available": True,
            "existing_render_graph_asset_count": len(render_inventory),
            "source_graph_asset_file_exists": True,
            "target_composite_graph_asset_file_exists": target_graph_exists,
            "live_execution_preflight_passed": target_graph_exists,
            "execution_attempted": False,
            "render_requested": False,
            "ue_internal_composite_output_available": False,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "primary_blocker": primary_blocker,
            "boundary": boundary,
        },
        "remaining_gates": [
            "Run after MRG_S60_UEInternalCompositeProbe.uasset exists with output hashes."
            if target_graph_exists
            else "Create or save UE58McpProbe/Content/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe.uasset.",
            "Run the selected absolute UnrealEditor-Cmd command with -AmaraToonExecutor=s60 only after the graph asset exists.",
            "Require UE-internal composite output hashes before any compositing validation claim.",
            "Bind UE-internal composite output to completed human review results before production approval.",
            "Repeat with runtime Data Channel receipt and visible Niagara before final toon quality claims.",
        ],
    }


def test_mrg_ue_internal_composite_live_preflight_accepts_missing_graph_blocker(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_live_preflight_validator()
    check(_mrg_ue_internal_composite_live_preflight_report_for(tmp_path))


def test_mrg_ue_internal_composite_live_preflight_accepts_ready_unexecuted(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_live_preflight_validator()
    check(
        _mrg_ue_internal_composite_live_preflight_report_for(
            tmp_path,
            target_graph_exists=True,
        )
    )


def test_mrg_ue_internal_composite_live_preflight_rejects_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_live_preflight_validator()
    for field, message in [
        ("execution_attempted", "execution attempted"),
        ("render_requested", "render requested"),
        ("ue_internal_composite_output_available", "UE-internal composite output"),
        ("ue_internal_compositing_validation_passed", "UE-internal compositing validation"),
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("production_compositing_quality_validated", "production compositing quality"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_live_preflight_report_for(tmp_path)
        report["validation"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_live_preflight_rejects_ready_without_target(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_live_preflight_validator()
    report = _mrg_ue_internal_composite_live_preflight_report_for(tmp_path)
    report["summary"]["highest_evidence_level"] = (
        "mrg_ue_internal_composite_live_preflight_ready_unexecuted"
    )
    report["summary"]["live_execution_preflight_passed"] = True
    report["validation"]["live_execution_preflight_passed"] = True

    with pytest.raises(SystemExit, match="target graph inventory missing|target graph state mismatch"):
        check(report)


def test_mrg_ue_internal_composite_live_preflight_rejects_stale_missing_graph(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_live_preflight_validator()
    report = _mrg_ue_internal_composite_live_preflight_report_for(tmp_path)
    Path(report["project_files"]["graph_assets"]["target_composite_graph"]["path"]).write_bytes(
        b"now exists"
    )

    with pytest.raises(SystemExit, match="blocker is stale"):
        check(report)


def test_mrg_ue_internal_composite_live_preflight_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_live_preflight.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_live_preflight.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_live_preflight.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_live_preflight.schema.json",
        "ue_mrg_ue_internal_composite_live_preflight.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-live-preflight-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_ue_internal_composite_live_preflight_report", None)
    )
    assert "check_ue_mrg_ue_internal_composite_live_preflight_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_graph_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_graph_report_data",
        None,
    )
    assert callable(check), "missing S62 UE-internal composite graph validator"
    return check


def _s61_graph_source_entry_from_report(report: dict, source_path: Path) -> dict:
    summary = report["summary"]
    source_path.write_text(json.dumps(report), encoding="utf-8")
    return {
        "exists": True,
        "path": str(source_path),
        "sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "absolute_unreal_editor_cmd_available": summary["absolute_unreal_editor_cmd_available"],
        "source_graph_asset_file_exists": summary["source_graph_asset_file_exists"],
        "target_composite_graph_asset_file_exists": summary["target_composite_graph_asset_file_exists"],
        "live_execution_preflight_passed": summary["live_execution_preflight_passed"],
        "execution_attempted": summary["execution_attempted"],
        "render_requested": summary["render_requested"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "primary_blocker": summary["primary_blocker"],
    }


def _s62_asset_file(path: Path, content: bytes, asset_path: str) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return {
        "asset_path": asset_path,
        "disk_path": str(path),
        "exists": True,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size_bytes": path.stat().st_size,
    }


def _mrg_ue_internal_composite_graph_report_for(
    tmp_path: Path,
    *,
    loaded: bool = False,
    topology_ready: bool | None = None,
) -> dict:
    s61_report = _mrg_ue_internal_composite_live_preflight_report_for(
        tmp_path,
        target_graph_exists=True,
    )
    s61_entry = _s61_graph_source_entry_from_report(
        s61_report,
        tmp_path / "ue_mrg_ue_internal_composite_live_preflight.latest.json",
    )
    source_graph = _s62_asset_file(
        tmp_path / "Render" / "MRG_S48_SingleGraphMultilayerAOVProbe.uasset",
        b"fake s48 graph",
        "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
    )
    target_graph = _s62_asset_file(
        tmp_path / "Render" / "MRG_S60_UEInternalCompositeProbe.uasset",
        b"fake s60 target graph",
        "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe",
    )
    created = not loaded
    if topology_ready is None:
        topology_ready = True
    evidence = (
        "mrg_ue_internal_composite_graph_asset_loaded_queue_bound_no_render"
        if loaded
        else "mrg_ue_internal_composite_graph_asset_created_no_render"
    )
    topology = {
        "graph_config_asset_preexisting": loaded,
        "graph_config_asset_created": created,
        "graph_config_asset_loaded": loaded,
        "graph_config_asset_exists": True,
        "output_setting_node_created": topology_ready,
        "execute_script_node_created": topology_ready,
        "python_callback_class_registered": topology_ready,
        "execute_script_node_script_bound": topology_ready,
        "png_output_node_created": topology_ready,
        "deferred_render_node_created": topology_ready,
        "render_layer_node_created": topology_ready,
        "output_branch_count": 1 if topology_ready else 0,
        "input_branch_count": 1 if topology_ready else 0,
        "output_branch_names": ["s62_ue_internal_composite_layer"] if topology_ready else [],
        "input_branch_names": ["s62_ue_internal_composite_layer"] if topology_ready else [],
        "render_layer_names": ["s62_ue_internal_composite"] if topology_ready else [],
        "graph_edges_created": 7 if topology_ready else 0,
        "graph_preset_bound_to_queue_job": True,
        "topology_error": None,
        "script_binding_error": None,
        "queue_binding_error": None,
        "callback_class_path": "/Game/Python/AmaraToonS45MovieGraphCallback_PY.AmaraToonS45MovieGraphCallback" if topology_ready else None,
    }
    queue_job = {
        "job_count": 1,
        "jobs_created": 1,
        "job_name": "Amara S62 UE-Internal Composite Graph Readiness",
        "map": "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe",
        "sequence": "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe",
        "graph_preset_bound_to_queue_job": True,
        "render_requested": False,
    }
    graph_attempt_id = (
        "s62_002_load_target_composite_graph"
        if loaded
        else "s62_002_create_target_composite_graph"
    )
    return {
        "generated_at": "2026-06-09T02:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0",
        "project": {
            "project_dir": str(tmp_path),
            "project_content_dir": str(tmp_path / "Content"),
            "project_saved_dir": str(tmp_path / "Saved"),
        },
        "mode": "mrg_ue_internal_composite_graph_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s61_mrg_ue_internal_composite_live_preflight": s61_entry,
        },
        "graph_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-graph-v1",
            "source_gate_ids": ["S61_mrg_ue_internal_composite_live_preflight"],
            "source_graph_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
            "target_composite_graph_asset_path": "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe",
            "target_composite_graph_disk_path": target_graph["disk_path"],
            "callback_module": "AmaraToonS45MovieGraphCallback",
            "callback_class": "AmaraToonS45MovieGraphCallback",
            "composite_branch_name": "s62_ue_internal_composite_layer",
            "composite_render_layer_name": "s62_ue_internal_composite",
            "map": "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe",
            "sequence": "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe",
        },
        "graph_topology": topology,
        "queue_job": queue_job,
        "asset_files": {
            "source_graph": source_graph,
            "target_composite_graph": target_graph,
        },
        "attempts": [
            {
                "operation_id": "s62_001_source_gate_link",
                "capability": "s60_target_graph_source_gate_link",
                "status": "succeeded",
                "evidence_level": "source_reports_linked",
                "api_surface_used": ["S61"],
                "target_asset_path": None,
                "target_asset_exists": None,
                "details": {"source_gate_count": 1},
                "blocker": None,
            },
            {
                "operation_id": graph_attempt_id,
                "capability": "movie_graph_s60_target_graph_asset",
                "status": "succeeded",
                "evidence_level": "mrg_ue_internal_composite_graph_asset_loaded_no_render" if loaded else "mrg_ue_internal_composite_graph_asset_created_no_render",
                "api_surface_used": ["MovieGraphConfig"],
                "target_asset_path": "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe",
                "target_asset_exists": True,
                "details": {},
                "blocker": None,
            },
            {
                "operation_id": "s62_003_queue_job_binding_no_render",
                "capability": "movie_graph_s60_target_queue_job_binding",
                "status": "succeeded",
                "evidence_level": "mrg_ue_internal_composite_graph_queue_bound_no_render",
                "api_surface_used": ["MoviePipelineQueue", "MoviePipelineExecutorJob.set_graph_preset"],
                "target_asset_path": "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe",
                "target_asset_exists": True,
                "details": queue_job,
                "blocker": None,
            },
            {
                "operation_id": "s62_004_no_render_execution",
                "capability": "movie_graph_render_execution_boundary",
                "status": "skipped_not_rendered",
                "evidence_level": "no_movie_graph_render_execution",
                "api_surface_used": [],
                "target_asset_path": "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe",
                "target_asset_exists": True,
                "details": {"render_requested": False, "frames_rendered": 0, "output_hash_count": 0},
                "blocker": "S62 stops before MovieGraphPipeline initialization.",
            },
        ],
        "validation": {
            "source_s61_current": True,
            "source_graph_asset_file_exists": True,
            "target_composite_graph_asset_exists": True,
            "target_composite_graph_asset_created_or_loaded": True,
            "graph_topology_ready": topology_ready,
            "graph_preset_bound_to_queue_job": True,
            "execution_attempted": False,
            "render_requested": False,
            "ue_internal_composite_output_available": False,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 1,
            "source_graph_asset_file_exists": True,
            "target_composite_graph_asset_exists": True,
            "target_composite_graph_asset_created": created,
            "target_composite_graph_asset_loaded": loaded,
            "target_composite_graph_asset_created_or_loaded": True,
            "graph_topology_ready": topology_ready,
            "graph_preset_bound_to_queue_job": True,
            "job_count": 1,
            "jobs_created": 1,
            "output_branch_count": 1 if topology_ready else 0,
            "render_layer_node_count": 1 if topology_ready else 0,
            "execution_attempted": False,
            "render_requested": False,
            "ue_internal_composite_output_available": False,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "output_hash_count": 0,
            "primary_blocker": None,
            "boundary": (
                "S62 proves only that the S60 UE-internal composite Movie Graph target "
                "asset exists and can be bound to a queue job without render execution. "
                "It does not initialize MovieGraphPipeline, request render, write "
                "UE-internal composite output, record a human review result, validate "
                "production compositing quality, prove runtime Data Channel receipt, "
                "prove visible Niagara, or verify final toon quality."
            ),
        },
        "remaining_gates": [
            "Run the selected absolute UnrealEditor-Cmd command with -AmaraToonExecutor=s60 and require UE-internal output hashes.",
            "Bind UE-internal composite output to completed human review results before production approval.",
            "Repeat with runtime Data Channel receipt and visible Niagara before final toon quality claims.",
        ],
    }


def test_mrg_ue_internal_composite_graph_accepts_created_no_render(tmp_path: Path) -> None:
    check = _mrg_ue_internal_composite_graph_validator()
    check(_mrg_ue_internal_composite_graph_report_for(tmp_path))


def test_mrg_ue_internal_composite_graph_accepts_loaded_queue_bound_no_render(tmp_path: Path) -> None:
    check = _mrg_ue_internal_composite_graph_validator()
    check(_mrg_ue_internal_composite_graph_report_for(tmp_path, loaded=True))


def test_mrg_ue_internal_composite_graph_rejects_loaded_empty_topology(tmp_path: Path) -> None:
    check = _mrg_ue_internal_composite_graph_validator()
    report = _mrg_ue_internal_composite_graph_report_for(
        tmp_path,
        loaded=True,
        topology_ready=False,
    )

    with pytest.raises(SystemExit, match="loaded evidence should be topology-ready"):
        check(report)


def test_mrg_ue_internal_composite_graph_rejects_overclaims(tmp_path: Path) -> None:
    check = _mrg_ue_internal_composite_graph_validator()
    for field, message in [
        ("execution_attempted", "execution attempted"),
        ("render_requested", "render requested"),
        ("ue_internal_composite_output_available", "UE-internal composite output"),
        ("ue_internal_compositing_validation_passed", "UE-internal compositing validation"),
        ("production_compositing_quality_validated", "production compositing quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_graph_report_for(tmp_path)
        report["validation"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_graph_rejects_stale_target_hash(tmp_path: Path) -> None:
    check = _mrg_ue_internal_composite_graph_validator()
    report = _mrg_ue_internal_composite_graph_report_for(tmp_path)
    report["asset_files"]["target_composite_graph"]["sha256"] = "f" * 64

    with pytest.raises(SystemExit, match="target composite graph asset hash is stale"):
        check(report)


def test_mrg_ue_internal_composite_graph_rejects_missing_s61_ready_gate(tmp_path: Path) -> None:
    check = _mrg_ue_internal_composite_graph_validator()
    report = _mrg_ue_internal_composite_graph_report_for(tmp_path)
    report["source_reports"]["s61_mrg_ue_internal_composite_live_preflight"]["evidence_level"] = (
        "mrg_ue_internal_composite_live_preflight_blocked_missing_graph"
    )

    with pytest.raises(SystemExit, match="S61 ready-unexecuted"):
        check(report)


def test_mrg_ue_internal_composite_graph_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_graph.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_graph.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_mrg_ue_internal_composite_graph.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_graph.schema.json",
        "ue_mrg_ue_internal_composite_graph.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-graph-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_ue_internal_composite_graph_report", None)
    )
    assert "check_ue_mrg_ue_internal_composite_graph_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_execution_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_execution_report_data",
        None,
    )
    assert callable(check), "missing S63 UE-internal composite execution validator"
    return check


def _mrg_ue_internal_composite_execution_report_for(tmp_path: Path) -> dict:
    s59 = _mrg_ue_internal_compositing_validation_blocker_report_for(tmp_path)
    output_root = tmp_path / "s60"
    output_root.mkdir(parents=True, exist_ok=True)
    return {
        "generated_at": "2026-06-09T03:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0",
        "mode": "mrg_ue_internal_composite_execution_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s59_mrg_ue_internal_compositing_validation_blocker": _s59_executor_source_entry_from_report(s59),
        },
        "commandline_job": {
            "executor_class": "AmaraToonS60UEInternalCompositeExecutor",
            "map": "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe",
            "sequence": "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe",
            "source_graph_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
            "target_composite_graph_asset_path": "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe",
            "output_directory": str(output_root),
            "graph_output_directory_overridden": True,
            "graph_output_directory": str(output_root),
            "file_name_format": "s60_ue_internal_composite_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "settings": [
                "MoviePipelineOutputSetting",
                "MoviePipelineImageSequenceOutput_PNG",
                "MovieGraphPipeline",
                "MovieGraphInitConfig",
            ],
            "job_created": True,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": True,
            "error": "S60 Movie Graph finished but no output files were found.",
        },
        "graph_assets": {
            "source_graph_asset_exists": True,
            "target_composite_graph_asset_exists": True,
            "source_graph_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
            "target_composite_graph_asset_path": "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe",
        },
        "render_budget": {
            "gate_id": "S60_ue_internal_composite_execution_render_budget_manifest",
            "status": "render_requested",
            "measured": False,
            "started_at": "2026-06-09T03:00:00+00:00",
            "finished_at": "2026-06-09T03:00:01+00:00",
            "elapsed_seconds": 0.269,
            "frame_count": 0,
            "seconds_per_frame": None,
            "output_file_count": 0,
            "output_total_bytes": 0,
            "advisory_thresholds": {
                "max_seconds_per_frame": 120.0,
                "max_bytes_per_frame": 5000000,
            },
            "budget_verdict": "S60 render was requested; the budget closes when MovieGraphPipeline finish callback writes output hashes.",
        },
        "outputs": {
            "output_root": str(output_root),
            "manifest_path": str(output_root / "s60_ue_internal_composite_execution_manifest.json"),
            "files": [],
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_render_requested_no_output_hashes",
            "source_gate_count": 1,
            "source_graph_asset_exists": True,
            "target_composite_graph_asset_exists": True,
            "job_count": 1,
            "render_requested": True,
            "executor_finished": True,
            "executor_success": True,
            "ue_internal_composite_output_available": False,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "output_hash_count": 0,
            "primary_blocker": "S60 Movie Graph finished but no output files were found.",
            "boundary": (
                "S60 UE-internal Movie Graph composite execution probe only; output hashes, if any, "
                "are not production-quality approval and must still pass human review, production "
                "compositing validation, runtime Data Channel receipt, visible Niagara, and final "
                "toon quality gates."
            ),
        },
        "remaining_gates": [
            "Validate S60 output hashes and then bind them to completed human review results.",
            "Repeat with runtime Data Channel receipt and visible Niagara.",
        ],
    }


def test_mrg_ue_internal_composite_execution_accepts_render_requested_no_output_hashes(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_execution_validator()
    check(_mrg_ue_internal_composite_execution_report_for(tmp_path))


def _mark_s63_execution_report_with_output_hashes(report: dict, tmp_path: Path) -> dict:
    output_root = tmp_path / "s60"
    output_root.mkdir(parents=True, exist_ok=True)
    output_files = []
    for frame_number, payload in enumerate([b"s63-frame-0000", b"s63-frame-0001"]):
        output_path = output_root / f"LS_S34_BeautyLayerMRQProbe.s62_ue_internal_composite.{frame_number:04d}.png"
        output_path.write_bytes(payload)
        output_files.append(
            {
                "path": str(output_path),
                "size_bytes": output_path.stat().st_size,
                "sha256": hashlib.sha256(payload).hexdigest(),
                "frame_number": frame_number,
                "render_authority": "movie_graph_pipeline_s60_ue_internal_composite",
            }
        )

    total_bytes = sum(item["size_bytes"] for item in output_files)
    report["commandline_job"]["error"] = None
    report["outputs"]["files"] = output_files
    report["render_budget"].update(
        {
            "status": "within_advisory_budget",
            "measured": True,
            "frame_count": len(output_files),
            "seconds_per_frame": 0.139,
            "output_file_count": len(output_files),
            "output_total_bytes": total_bytes,
            "budget_verdict": (
                f"{len(output_files)} frame(s) rendered in 0.278s "
                f"(0.139s/frame), {total_bytes} output bytes."
            ),
        }
    )
    report["summary"].update(
        {
            "highest_evidence_level": "mrg_ue_internal_composite_execution_output_hashes",
            "ue_internal_composite_output_available": True,
            "frames_rendered": len(output_files),
            "new_frames_rendered": len(output_files),
            "output_hash_count": len(output_files),
            "primary_blocker": None,
        }
    )
    return report


def test_mrg_ue_internal_composite_execution_rejects_no_output_overclaim(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_execution_validator()
    report = _mrg_ue_internal_composite_execution_report_for(tmp_path)
    report["summary"]["ue_internal_composite_output_available"] = True

    with pytest.raises(SystemExit, match="overclaims output"):
        check(report)


@pytest.mark.parametrize(
    ("section", "field", "message"),
    [
        ("commandline_job", "executor_success", "executor success"),
        ("summary", "executor_success", "executor success"),
        ("summary", "render_requested", "render and finish"),
        ("summary", "executor_finished", "render and finish"),
    ],
)
def test_mrg_ue_internal_composite_execution_rejects_output_hashes_without_success(
    tmp_path: Path, section: str, field: str, message: str
) -> None:
    check = _mrg_ue_internal_composite_execution_validator()
    report = _mark_s63_execution_report_with_output_hashes(
        _mrg_ue_internal_composite_execution_report_for(tmp_path),
        tmp_path,
    )
    report[section][field] = False

    with pytest.raises(SystemExit, match=message):
        check(report)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("status", "render_requested", "render budget status"),
        ("measured", False, "render budget measurement"),
        ("output_total_bytes", 1, "render budget output_total_bytes"),
        ("seconds_per_frame", None, "seconds_per_frame"),
    ],
)
def test_mrg_ue_internal_composite_execution_rejects_output_hashes_without_measured_budget(
    tmp_path: Path, field: str, value: object, message: str
) -> None:
    check = _mrg_ue_internal_composite_execution_validator()
    report = _mark_s63_execution_report_with_output_hashes(
        _mrg_ue_internal_composite_execution_report_for(tmp_path),
        tmp_path,
    )
    report["render_budget"][field] = value

    with pytest.raises(SystemExit, match=message):
        check(report)


@pytest.mark.parametrize(
    "stale_gate",
    [
        "Create or save MRG_S60_UEInternalCompositeProbe as a UE-internal composite graph asset.",
        "Run S60 through UnrealEditor-Cmd or UnrealEditor with -AmaraToonExecutor=s60.",
    ],
)
def test_mrg_ue_internal_composite_execution_rejects_stale_output_remaining_gates(
    tmp_path: Path, stale_gate: str
) -> None:
    check = _mrg_ue_internal_composite_execution_validator()
    report = _mark_s63_execution_report_with_output_hashes(
        _mrg_ue_internal_composite_execution_report_for(tmp_path),
        tmp_path,
    )
    report["remaining_gates"] = [
        stale_gate,
        "Validate S60 output hashes and then bind them to completed human review results.",
        "Repeat with runtime Data Channel receipt and visible Niagara.",
    ]

    with pytest.raises(SystemExit, match="stale remaining gate"):
        check(report)


def test_mrg_ue_internal_composite_execution_rejects_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_execution_validator()
    for field, message in [
        ("ue_internal_compositing_validation_passed", "compositing validation"),
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("production_compositing_quality_validated", "production compositing quality"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_execution_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_execution_requires_no_output_blocker(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_execution_validator()
    report = _mrg_ue_internal_composite_execution_report_for(tmp_path)
    report["summary"]["primary_blocker"] = None

    with pytest.raises(SystemExit, match="needs output blocker"):
        check(report)


def test_mrg_ue_internal_composite_execution_requires_graph_output_override(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_execution_validator()
    report = _mrg_ue_internal_composite_execution_report_for(tmp_path)
    report["commandline_job"]["graph_output_directory_overridden"] = False

    with pytest.raises(SystemExit, match="graph output directory override"):
        check(report)


def test_mrg_ue_internal_composite_execution_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_execution.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_execution.latest.json" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_execution.schema.json",
        "ue_mrg_ue_internal_composite_execution.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-execution-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_mrg_ue_internal_composite_execution_report", None)
    )
    assert "check_ue_mrg_ue_internal_composite_execution_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_production_validation_blocker_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_production_validation_blocker_report_data",
        None,
    )
    assert callable(check), "missing S64 UE-internal composite production validation blocker validator"
    return check


def _s63_execution_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_ue_internal_composite_execution.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "target_composite_graph_asset_exists": summary["target_composite_graph_asset_exists"],
        "render_requested": summary["render_requested"],
        "executor_finished": summary["executor_finished"],
        "executor_success": summary["executor_success"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "ue_internal_compositing_validation_passed": summary["ue_internal_compositing_validation_passed"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
    }


def _s57_review_blocker_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "review_packet_count": summary["review_packet_count"],
        "frames_review_ready": summary["frames_review_ready"],
        "review_criterion_count": summary["review_criterion_count"],
        "blocking_criterion_count": summary["blocking_criterion_count"],
        "result_intake_row_count": summary["result_intake_row_count"],
        "completed_result_row_count": summary["completed_result_row_count"],
        "blocking_incomplete_row_count": summary["blocking_incomplete_row_count"],
        "result_validation_blocker_recorded": summary["result_validation_blocker_recorded"],
        "review_result_recorded": summary["review_result_recorded"],
        "human_review_performed": summary["human_review_performed"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
    }


def _mrg_ue_internal_composite_production_validation_blocker_report_for(tmp_path: Path) -> dict:
    s63 = _mark_s63_execution_report_with_output_hashes(
        _mrg_ue_internal_composite_execution_report_for(tmp_path),
        tmp_path,
    )
    s57 = _mrg_reference_composite_human_review_result_validation_blocker_report_for(tmp_path)
    source_outputs = []
    for item in s63["outputs"]["files"]:
        source_outputs.append(
            {
                "path": item["path"],
                "size_bytes": item["size_bytes"],
                "sha256": item["sha256"],
                "frame_number": item["frame_number"],
                "render_authority": item["render_authority"],
            }
        )
    return {
        "generated_at": "2026-06-09T08:30:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_production_validation_blocker_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s63_mrg_ue_internal_composite_execution": _s63_execution_source_entry_from_report(s63),
            "s57_mrg_reference_composite_human_review_result_validation_blocker": _s57_review_blocker_source_entry_from_report(s57),
        },
        "ue_internal_composite_production_validation_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-production-validation-blocker-v1",
            "source_gate_ids": [
                "S63_mrg_ue_internal_composite_execution",
                "S57_mrg_reference_composite_human_review_result_validation_blocker",
            ],
            "observed_composite_surface": "ue_internal_movie_graph_composite_output_hashes",
            "validation_status": "blocked_pending_human_review_and_production_compositing_validation",
            "requires_completed_human_review_result": True,
            "requires_production_compositing_validation": True,
            "ue_internal_composite_output_available": True,
            "production_compositing_quality_validated": False,
        },
        "source_output_files": source_outputs,
        "blocker_rows": [
            {
                "blocker_id": "blank_human_review_result",
                "source_gate_id": "S57_mrg_reference_composite_human_review_result_validation_blocker",
                "status": "blocked_blank_human_review_result",
                "blocked": True,
                "evidence": "S57 records zero completed human-review result rows.",
            },
            {
                "blocker_id": "production_compositing_validation_not_performed",
                "source_gate_id": "S63_mrg_ue_internal_composite_execution",
                "status": "blocked_production_compositing_validation_not_performed",
                "blocked": True,
                "evidence": "S63 output hashes are available but no production compositing validation result is recorded.",
            },
        ],
        "validation": {
            "source_s63_current": True,
            "source_s57_current": True,
            "s63_output_hashes_verified": True,
            "s57_blank_human_review_result_blocker_present": True,
            "ue_internal_composite_output_available": True,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_production_validation_blocker",
            "source_gate_count": 2,
            "source_output_hash_count": len(source_outputs),
            "review_blocker_count": s57["summary"]["blocking_incomplete_row_count"],
            "blocker_count": 2,
            "ue_internal_composite_output_available": True,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": len(source_outputs),
            "new_frames_rendered": 0,
            "output_hash_count": len(source_outputs),
            "primary_blocker": "blank_human_review_result",
            "boundary": (
                "Post-S63 UE-internal composite production validation blocker over S63 output hashes "
                "and S57 blank human review result evidence; it proves UE-internal composite output "
                "is available but does not prove completed human review result, production compositing "
                "validation, production quality approval, runtime Data Channel receipt, visible Niagara, "
                "or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a human art-direction reviewer complete every S56/S57 criterion row against the S63 output hashes.",
            "Run production compositing validation over the S63 UE-internal composite output hashes.",
            "Repeat with runtime Data Channel receipt and visible Niagara before final toon quality claims.",
        ],
    }


def test_mrg_ue_internal_composite_production_validation_blocker_accepts_post_s63_blocker(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_blocker_validator()
    check(_mrg_ue_internal_composite_production_validation_blocker_report_for(tmp_path))


def test_mrg_ue_internal_composite_production_validation_blocker_rejects_stale_output_hash(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_blocker_validator()
    report = _mrg_ue_internal_composite_production_validation_blocker_report_for(tmp_path)
    report["source_output_files"][0]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="output hash is stale"):
        check(report)


def test_mrg_ue_internal_composite_production_validation_blocker_rejects_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_blocker_validator()
    for field, message in [
        ("ue_internal_compositing_validation_passed", "compositing validation"),
        ("multi_layer_production_aov_compositing", "production compositing"),
        ("production_compositing_quality_validated", "production compositing quality"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_production_validation_blocker_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_production_validation_blocker_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_production_validation_blocker.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_production_validation_blocker.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_production_validation_blocker.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_production_validation_blocker.schema.json",
        "ue_mrg_ue_internal_composite_production_validation_blocker.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-production-validation-blocker-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(
            validator,
            "check_ue_mrg_ue_internal_composite_production_validation_blocker_report",
            None,
        )
    )
    assert "check_ue_mrg_ue_internal_composite_production_validation_blocker_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_production_validation_request_package_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_production_validation_request_package_report_data",
        None,
    )
    assert callable(check), "missing S65 UE-internal composite production validation request package validator"
    return check


def _s64_production_validation_blocker_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_ue_internal_composite_production_validation_blocker.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "source_output_hash_count": summary["source_output_hash_count"],
        "review_blocker_count": summary["review_blocker_count"],
        "blocker_count": summary["blocker_count"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "ue_internal_compositing_validation_passed": summary["ue_internal_compositing_validation_passed"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "primary_blocker": summary["primary_blocker"],
    }


def _mrg_ue_internal_composite_production_validation_request_package_report_for(tmp_path: Path) -> dict:
    s64 = _mrg_ue_internal_composite_production_validation_blocker_report_for(tmp_path)
    package_path = tmp_path / "s65_ue_internal_composite_production_validation_request.md"
    output_lines = []
    for item in s64["source_output_files"]:
        output_lines.append(
            f"- frame {item['frame_number']}: {item['path']} sha256={item['sha256']}"
        )
    package_text = "\n".join(
        [
            "# S65 UE-Internal Composite Production Validation Request",
            "",
            "Plan trace: trace-001",
            "Styleboard: style-001",
            "Source gates: S63_mrg_ue_internal_composite_execution and "
            "S64_mrg_ue_internal_composite_production_validation_blocker",
            "",
            "Source output hashes:",
            *output_lines,
            "",
            "Requested production compositing validation criteria:",
            "- output hash inspection: pending",
            "- layer and composite integrity: pending",
            "- artifact and readability review: pending",
            "- frame continuity review: pending",
            "- final decision fields: pending",
            "",
            "No production compositing validation result is recorded.",
            "No production quality approval, runtime Data Channel receipt, visible Niagara, "
            "or final toon quality is claimed.",
        ]
    )
    package_path.write_text(package_text + "\n", encoding="utf-8")
    package_hash = hashlib.sha256(package_path.read_bytes()).hexdigest()
    source_outputs = copy.deepcopy(s64["source_output_files"])
    return {
        "generated_at": "2026-06-09T09:20:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_production_validation_request_package_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s63_mrg_ue_internal_composite_execution": copy.deepcopy(
                s64["source_reports"]["s63_mrg_ue_internal_composite_execution"]
            ),
            "s64_mrg_ue_internal_composite_production_validation_blocker": _s64_production_validation_blocker_source_entry_from_report(s64),
        },
        "production_validation_request_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-production-validation-request-v1",
            "source_gate_ids": [
                "S64_mrg_ue_internal_composite_production_validation_blocker",
                "S63_mrg_ue_internal_composite_execution",
            ],
            "request_status": "ready_for_production_compositing_validation",
            "validation_actor_type": "production_compositing_validator",
            "observed_composite_surface": "ue_internal_movie_graph_composite_output_hashes",
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "source_output_files": source_outputs,
        "validation_request_package_outputs": [
            {
                "path": str(package_path),
                "size_bytes": package_path.stat().st_size,
                "sha256": package_hash,
                "package_role": "production_compositing_validation_request_markdown",
                "source_output_hash_count": len(source_outputs),
                "review_status": "ready_for_production_compositing_validation",
                "decision_status": "pending",
            }
        ],
        "requested_validation_slots": [
            {
                "slot_id": "output_hash_inspection",
                "blocking": True,
                "validation_status": "pending_production_compositing_validation",
                "validator_result": None,
                "validator_notes": None,
            },
            {
                "slot_id": "layer_composite_integrity",
                "blocking": True,
                "validation_status": "pending_production_compositing_validation",
                "validator_result": None,
                "validator_notes": None,
            },
            {
                "slot_id": "artifact_readability_review",
                "blocking": True,
                "validation_status": "pending_production_compositing_validation",
                "validator_result": None,
                "validator_notes": None,
            },
            {
                "slot_id": "frame_continuity_review",
                "blocking": True,
                "validation_status": "pending_production_compositing_validation",
                "validator_result": None,
                "validator_notes": None,
            },
        ],
        "validation": {
            "source_s64_current": True,
            "source_s63_current": True,
            "s63_output_hashes_verified": True,
            "request_package_written": True,
            "request_package_hash_verified": True,
            "validation_slots_exported": True,
            "ue_internal_composite_output_available": True,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_production_validation_request_package",
            "source_gate_count": 2,
            "source_output_hash_count": len(source_outputs),
            "validation_request_package_count": 1,
            "validation_request_package_written": True,
            "requested_validation_slot_count": 4,
            "ue_internal_composite_output_available": True,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": len(source_outputs),
            "new_frames_rendered": 0,
            "output_hash_count": len(source_outputs),
            "primary_blocker": "awaiting_production_compositing_validation_result",
            "boundary": (
                "S65 UE-internal composite production validation request package over S63 output "
                "hashes and the S64 blocker only; it asks a production compositing validator "
                "to inspect the UE-internal composite output and does not prove production "
                "compositing validation, production quality approval, runtime Data Channel "
                "receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a production compositing validator complete the S65 requested validation slots.",
            "Record a real human art-direction review result for the S56/S57 criterion rows.",
            "Repeat with runtime Data Channel receipt and visible Niagara before final toon quality claims.",
        ],
    }


def test_mrg_ue_internal_composite_production_validation_request_package_accepts_ready_request(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_request_package_validator()
    check(_mrg_ue_internal_composite_production_validation_request_package_report_for(tmp_path))


def test_mrg_ue_internal_composite_production_validation_request_package_rejects_stale_package_hash(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_request_package_validator()
    report = _mrg_ue_internal_composite_production_validation_request_package_report_for(tmp_path)
    report["validation_request_package_outputs"][0]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="request package hash is stale"):
        check(report)


def test_mrg_ue_internal_composite_production_validation_request_package_rejects_stale_output_hash(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_request_package_validator()
    report = _mrg_ue_internal_composite_production_validation_request_package_report_for(tmp_path)
    report["source_output_files"][0]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="output hash is stale"):
        check(report)


def test_mrg_ue_internal_composite_production_validation_request_package_rejects_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_request_package_validator()
    for field, message in [
        ("production_compositing_validation_recorded", "production compositing validation"),
        ("production_compositing_quality_validated", "production compositing quality"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_production_validation_request_package_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_production_validation_request_package_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_production_validation_request_package.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_production_validation_request_package.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_production_validation_request_package.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_production_validation_request_package.schema.json",
        "ue_mrg_ue_internal_composite_production_validation_request_package.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-production-validation-request-package-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(
            validator,
            "check_ue_mrg_ue_internal_composite_production_validation_request_package_report",
            None,
        )
    )
    assert "check_ue_mrg_ue_internal_composite_production_validation_request_package_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_production_validation_result_intake_package_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_production_validation_result_intake_package_report_data",
        None,
    )
    assert callable(check), "missing S66 UE-internal composite production validation result intake package validator"
    return check


def _s65_production_validation_request_package_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_ue_internal_composite_production_validation_request_package.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "source_output_hash_count": summary["source_output_hash_count"],
        "validation_request_package_count": summary["validation_request_package_count"],
        "validation_request_package_written": summary["validation_request_package_written"],
        "requested_validation_slot_count": summary["requested_validation_slot_count"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "production_compositing_validation_recorded": summary["production_compositing_validation_recorded"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "primary_blocker": summary["primary_blocker"],
    }


def _mrg_ue_internal_composite_production_validation_result_intake_package_report_for(tmp_path: Path) -> dict:
    s65 = _mrg_ue_internal_composite_production_validation_request_package_report_for(tmp_path)
    intake_path = tmp_path / "s66_ue_internal_composite_production_validation_result_intake.md"
    slot_ids = [slot["slot_id"] for slot in s65["requested_validation_slots"]]
    intake_text = "\n".join(
        [
            "# S66 UE-Internal Composite Production Validation Result Intake",
            "",
            "Source: S65 production validation request package",
            "Status: pending; blank intake template only.",
            "No production compositing validation result is recorded in this intake package.",
            "No production quality approval is recorded in this intake package.",
            "No runtime Data Channel receipt, visible Niagara, or final toon quality is claimed.",
            "",
            "Validator",
            "- Name:",
            "- Date:",
            "- Decision: pending",
            "",
            "Validation result rows",
            *[
                f"- {slot_id}: pending | result: [blank] | notes: [blank]"
                for slot_id in slot_ids
            ],
        ]
    )
    intake_path.write_text(intake_text + "\n", encoding="utf-8")
    intake_hash = hashlib.sha256(intake_path.read_bytes()).hexdigest()
    rows = [
        {
            "slot_id": slot["slot_id"],
            "blocking": slot["blocking"],
            "validation_status": "pending_production_compositing_validation",
            "allowed_results": ["pass", "revise", "fail"],
            "validator_result": None,
            "validator_notes": None,
            "validator_initials": None,
        }
        for slot in s65["requested_validation_slots"]
    ]
    request_package = s65["validation_request_package_outputs"][0]
    return {
        "generated_at": "2026-06-09T10:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_production_validation_result_intake_package_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s65_mrg_ue_internal_composite_production_validation_request_package": (
                _s65_production_validation_request_package_source_entry_from_report(s65)
            ),
        },
        "production_validation_result_intake_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-production-validation-result-intake-v1",
            "source_gate_id": "S65_mrg_ue_internal_composite_production_validation_request_package",
            "intake_status": "ready_to_record_production_compositing_validation_result",
            "validation_actor_type": "production_compositing_validator",
            "result_artifact_status": "blank_template_only",
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "validation_decision": "pending",
        },
        "result_intake_outputs": [
            {
                "path": str(intake_path),
                "size_bytes": intake_path.stat().st_size,
                "sha256": intake_hash,
                "package_role": "production_compositing_validation_result_intake_markdown",
                "source_request_package_path": request_package["path"],
                "source_request_package_sha256": request_package["sha256"],
                "validation_slot_ids": slot_ids,
                "intake_status": "ready_to_record_production_compositing_validation_result",
                "completed_result_artifact": False,
            }
        ],
        "result_intake_validation_rows": rows,
        "validation": {
            "source_s65_current": True,
            "source_request_package_hash_verified": True,
            "result_intake_template_written": True,
            "result_intake_template_hash_verified": True,
            "validation_rows_exported": True,
            "ue_internal_composite_output_available": True,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_production_validation_result_intake_package",
            "source_gate_count": 1,
            "upstream_source_gate_count": 2,
            "source_output_hash_count": s65["summary"]["source_output_hash_count"],
            "validation_request_package_count": s65["summary"]["validation_request_package_count"],
            "validation_request_package_written": True,
            "requested_validation_slot_count": len(rows),
            "result_intake_row_count": len(rows),
            "result_intake_package_count": 1,
            "result_intake_package_written": True,
            "ue_internal_composite_output_available": True,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": s65["summary"]["frames_rendered"],
            "new_frames_rendered": 0,
            "output_hash_count": s65["summary"]["output_hash_count"],
            "primary_blocker": "awaiting_completed_production_compositing_validation_result",
            "boundary": (
                "S66 UE-internal composite production validation result intake package "
                "over S65 request package only; it is a blank template and does not "
                "prove production compositing validation, production quality approval, "
                "runtime Data Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a production compositing validator complete and sign the S66 intake template.",
            "Validate the completed production compositing validation result in a later evidence gate.",
            "Repeat with completed human art-direction review result, runtime Data Channel receipt, and visible Niagara.",
        ],
    }


def test_mrg_ue_internal_composite_production_validation_result_intake_package_accepts_pending_intake(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_result_intake_package_validator()
    check(_mrg_ue_internal_composite_production_validation_result_intake_package_report_for(tmp_path))


def test_mrg_ue_internal_composite_production_validation_result_intake_package_requires_all_rows(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_result_intake_package_validator()
    report = _mrg_ue_internal_composite_production_validation_result_intake_package_report_for(tmp_path)
    report["result_intake_validation_rows"] = report["result_intake_validation_rows"][:3]
    report["summary"]["result_intake_row_count"] = 3

    with pytest.raises(SystemExit, match="intake row"):
        check(report)


def test_mrg_ue_internal_composite_production_validation_result_intake_package_rejects_stale_intake_hash(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_result_intake_package_validator()
    report = _mrg_ue_internal_composite_production_validation_result_intake_package_report_for(tmp_path)
    report["result_intake_outputs"][0]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="intake package hash is stale"):
        check(report)


def test_mrg_ue_internal_composite_production_validation_result_intake_package_rejects_result_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_result_intake_package_validator()
    for field, message in [
        ("production_compositing_validation_recorded", "production compositing validation"),
        ("production_compositing_quality_validated", "production compositing quality"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_production_validation_result_intake_package_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_production_validation_result_intake_package_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_production_validation_result_intake_package.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_production_validation_result_intake_package.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_production_validation_result_intake_package.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_production_validation_result_intake_package.schema.json",
        "ue_mrg_ue_internal_composite_production_validation_result_intake_package.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-production-validation-result-intake-package-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(
            validator,
            "check_ue_mrg_ue_internal_composite_production_validation_result_intake_package_report",
            None,
        )
    )
    assert "check_ue_mrg_ue_internal_composite_production_validation_result_intake_package_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_production_validation_result_validation_blocker_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_production_validation_result_validation_blocker_report_data",
        None,
    )
    assert callable(check), "missing S67 UE-internal composite production validation result validation blocker validator"
    return check


def _s66_production_validation_result_intake_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_ue_internal_composite_production_validation_result_intake_package.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "upstream_source_gate_count": summary["upstream_source_gate_count"],
        "source_output_hash_count": summary["source_output_hash_count"],
        "validation_request_package_count": summary["validation_request_package_count"],
        "validation_request_package_written": summary["validation_request_package_written"],
        "requested_validation_slot_count": summary["requested_validation_slot_count"],
        "result_intake_row_count": summary["result_intake_row_count"],
        "result_intake_package_count": summary["result_intake_package_count"],
        "result_intake_package_written": summary["result_intake_package_written"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "production_compositing_validation_recorded": summary["production_compositing_validation_recorded"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "primary_blocker": summary["primary_blocker"],
    }


def _mrg_ue_internal_composite_production_validation_result_validation_blocker_report_for(tmp_path: Path) -> dict:
    s66 = _mrg_ue_internal_composite_production_validation_result_intake_package_report_for(tmp_path)
    rows = [
        {
            "slot_id": row["slot_id"],
            "blocking": row["blocking"],
            "source_validation_status": row["validation_status"],
            "validator_result_present": row["validator_result"] is not None,
            "validator_notes_present": row["validator_notes"] is not None,
            "validator_initials_present": row["validator_initials"] is not None,
            "row_validation_status": "blocked_blank_result",
        }
        for row in s66["result_intake_validation_rows"]
    ]
    return {
        "generated_at": "2026-06-09T10:30:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_production_validation_result_validation_blocker_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s66_mrg_ue_internal_composite_production_validation_result_intake_package": (
                _s66_production_validation_result_intake_source_entry_from_report(s66)
            ),
        },
        "source_result_intake_outputs": copy.deepcopy(s66["result_intake_outputs"]),
        "production_validation_result_validation_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-production-validation-result-validation-blocker-v1",
            "source_gate_id": "S66_mrg_ue_internal_composite_production_validation_result_intake_package",
            "validation_status": "blocked_blank_or_incomplete_production_compositing_validation_result",
            "validation_actor_type": "production_compositing_validator",
            "requires_completed_result_artifact": True,
            "blank_template_detected": True,
            "validation_decision": "pending",
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "result_validation_rows": rows,
        "validation": {
            "source_s66_current": True,
            "source_result_intake_template_hash_verified": True,
            "all_required_rows_present": True,
            "completed_result_row_count": 0,
            "blocking_incomplete_row_count": len(rows),
            "ue_internal_composite_output_available": True,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_production_validation_result_validation_blocker",
            "source_gate_count": 1,
            "upstream_source_gate_count": 1,
            "inherited_source_gate_count": 2,
            "source_output_hash_count": s66["summary"]["source_output_hash_count"],
            "validation_request_package_count": s66["summary"]["validation_request_package_count"],
            "requested_validation_slot_count": s66["summary"]["requested_validation_slot_count"],
            "result_intake_row_count": len(rows),
            "completed_result_row_count": 0,
            "blocking_incomplete_row_count": len(rows),
            "result_validation_blocker_recorded": True,
            "validation_decision": "pending",
            "ue_internal_composite_output_available": True,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": s66["summary"]["frames_rendered"],
            "new_frames_rendered": 0,
            "output_hash_count": s66["summary"]["output_hash_count"],
            "primary_blocker": "blank_production_compositing_validation_result_intake",
            "boundary": (
                "S67 UE-internal composite production validation result validation blocker "
                "over S66 blank intake only; it proves the validator result artifact is "
                "still blank or incomplete and does not prove production compositing "
                "validation, production quality approval, runtime Data Channel receipt, "
                "visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a production compositing validator complete every S66 validation row.",
            "Validate the completed production compositing validation result in a later evidence gate.",
            "Repeat with completed human art-direction review result, runtime Data Channel receipt, and visible Niagara.",
        ],
    }


def test_mrg_ue_internal_composite_production_validation_result_validation_blocker_accepts_blank_intake(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_result_validation_blocker_validator()
    check(_mrg_ue_internal_composite_production_validation_result_validation_blocker_report_for(tmp_path))


def test_mrg_ue_internal_composite_production_validation_result_validation_blocker_requires_all_rows(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_result_validation_blocker_validator()
    report = _mrg_ue_internal_composite_production_validation_result_validation_blocker_report_for(tmp_path)
    report["result_validation_rows"] = report["result_validation_rows"][:3]
    report["summary"]["result_intake_row_count"] = 3
    report["summary"]["blocking_incomplete_row_count"] = 3

    with pytest.raises(SystemExit, match="row count"):
        check(report)


def test_mrg_ue_internal_composite_production_validation_result_validation_blocker_rejects_completed_row_claim(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_result_validation_blocker_validator()
    report = _mrg_ue_internal_composite_production_validation_result_validation_blocker_report_for(tmp_path)
    report["result_validation_rows"][0]["validator_result_present"] = True

    with pytest.raises(SystemExit, match="completed production compositing validation result"):
        check(report)


def test_mrg_ue_internal_composite_production_validation_result_validation_blocker_rejects_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_production_validation_result_validation_blocker_validator()
    for field, message in [
        ("production_compositing_validation_recorded", "production compositing validation"),
        ("production_compositing_quality_validated", "production compositing quality"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_production_validation_result_validation_blocker_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_production_validation_result_validation_blocker_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_production_validation_result_validation_blocker.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_production_validation_result_validation_blocker.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_production_validation_result_validation_blocker.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_production_validation_result_validation_blocker.schema.json",
        "ue_mrg_ue_internal_composite_production_validation_result_validation_blocker.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-production-validation-result-validation-blocker-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(
            validator,
            "check_ue_mrg_ue_internal_composite_production_validation_result_validation_blocker_report",
            None,
        )
    )
    assert "check_ue_mrg_ue_internal_composite_production_validation_result_validation_blocker_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_quality_release_blocker_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_quality_release_blocker_report_data",
        None,
    )
    assert callable(check), "missing S68 UE-internal composite quality release blocker validator"
    return check


def _s57_quality_release_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "upstream_source_gate_count": summary["upstream_source_gate_count"],
        "inherited_source_gate_count": summary["inherited_source_gate_count"],
        "review_packet_count": summary["review_packet_count"],
        "frames_review_ready": summary["frames_review_ready"],
        "review_criterion_count": summary["review_criterion_count"],
        "blocking_criterion_count": summary["blocking_criterion_count"],
        "result_intake_row_count": summary["result_intake_row_count"],
        "completed_result_row_count": summary["completed_result_row_count"],
        "blocking_incomplete_row_count": summary["blocking_incomplete_row_count"],
        "result_validation_blocker_recorded": summary["result_validation_blocker_recorded"],
        "review_result_recorded": summary["review_result_recorded"],
        "human_review_performed": summary["human_review_performed"],
        "review_decision": summary["review_decision"],
        "automated_quality_decision": summary["automated_quality_decision"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "multi_layer_production_aov_compositing": summary["multi_layer_production_aov_compositing"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "primary_blocker": summary["primary_blocker"],
    }


def _s67_quality_release_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_ue_internal_composite_production_validation_result_validation_blocker.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "upstream_source_gate_count": summary["upstream_source_gate_count"],
        "inherited_source_gate_count": summary["inherited_source_gate_count"],
        "source_output_hash_count": summary["source_output_hash_count"],
        "validation_request_package_count": summary["validation_request_package_count"],
        "requested_validation_slot_count": summary["requested_validation_slot_count"],
        "result_intake_row_count": summary["result_intake_row_count"],
        "completed_result_row_count": summary["completed_result_row_count"],
        "blocking_incomplete_row_count": summary["blocking_incomplete_row_count"],
        "result_validation_blocker_recorded": summary["result_validation_blocker_recorded"],
        "validation_decision": summary["validation_decision"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "production_compositing_validation_recorded": summary["production_compositing_validation_recorded"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "primary_blocker": summary["primary_blocker"],
    }


def _mrg_ue_internal_composite_quality_release_blocker_report_for(tmp_path: Path) -> dict:
    s57 = _mrg_reference_composite_human_review_result_validation_blocker_report_for(tmp_path)
    s67 = _mrg_ue_internal_composite_production_validation_result_validation_blocker_report_for(tmp_path)
    human_blocker_count = s57["summary"]["blocking_incomplete_row_count"]
    production_blocker_count = s67["summary"]["blocking_incomplete_row_count"]
    return {
        "generated_at": "2026-06-09T11:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_quality_release_blocker_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s57_mrg_reference_composite_human_review_result_validation_blocker": (
                _s57_quality_release_source_entry_from_report(s57)
            ),
            "s67_mrg_ue_internal_composite_production_validation_result_validation_blocker": (
                _s67_quality_release_source_entry_from_report(s67)
            ),
        },
        "quality_release_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-quality-release-blocker-v1",
            "source_gate_ids": [
                "S57_mrg_reference_composite_human_review_result_validation_blocker",
                "S67_mrg_ue_internal_composite_production_validation_result_validation_blocker",
            ],
            "release_status": "blocked_missing_completed_human_review_and_production_validation_results",
            "requires_completed_human_review_result": True,
            "requires_completed_production_compositing_validation_result": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "validation_decision": "pending",
        },
        "quality_release_blocker_rows": [
            {
                "blocker_id": "blank_human_review_result",
                "source_gate_id": "S57_mrg_reference_composite_human_review_result_validation_blocker",
                "blocked": True,
                "status": "blocked_blank_human_review_result",
                "incomplete_row_count": human_blocker_count,
                "evidence": "S57 records zero completed human-review result rows.",
            },
            {
                "blocker_id": "blank_production_compositing_validation_result",
                "source_gate_id": "S67_mrg_ue_internal_composite_production_validation_result_validation_blocker",
                "blocked": True,
                "status": "blocked_blank_production_compositing_validation_result",
                "incomplete_row_count": production_blocker_count,
                "evidence": "S67 records zero completed production compositing validation rows.",
            },
        ],
        "validation": {
            "source_s57_current": True,
            "source_s67_current": True,
            "s57_blank_human_review_result_blocker_present": True,
            "s67_blank_production_validation_result_blocker_present": True,
            "required_blockers_present": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "ue_internal_composite_output_available": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_quality_release_blocker",
            "source_gate_count": 2,
            "human_review_blocking_incomplete_row_count": human_blocker_count,
            "production_validation_blocking_incomplete_row_count": production_blocker_count,
            "quality_release_blocker_count": 2,
            "quality_release_blocker_recorded": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "validation_decision": "pending",
            "ue_internal_composite_output_available": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": s67["summary"]["frames_rendered"],
            "new_frames_rendered": 0,
            "output_hash_count": s67["summary"]["output_hash_count"],
            "primary_blocker": "missing_completed_human_review_and_production_compositing_validation_results",
            "boundary": (
                "S68 UE-internal composite quality release blocker over S57 and S67 only; "
                "it proves completed human review and production compositing validation "
                "results are both still missing and does not prove production quality "
                "approval, runtime Data Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Complete and validate the S56/S57 human art-direction review result.",
            "Complete and validate the S66/S67 production compositing validation result.",
            "Repeat with runtime Data Channel receipt and visible Niagara before final toon quality claims.",
        ],
    }


def test_mrg_ue_internal_composite_quality_release_blocker_accepts_dual_blank_result_blockers(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_quality_release_blocker_validator()
    check(_mrg_ue_internal_composite_quality_release_blocker_report_for(tmp_path))


def test_mrg_ue_internal_composite_quality_release_blocker_requires_both_blockers(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_quality_release_blocker_validator()
    report = _mrg_ue_internal_composite_quality_release_blocker_report_for(tmp_path)
    del report["source_reports"]["s67_mrg_ue_internal_composite_production_validation_result_validation_blocker"]

    with pytest.raises(SystemExit, match="missing S67"):
        check(report)


def test_mrg_ue_internal_composite_quality_release_blocker_rejects_completed_result_overclaim(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_quality_release_blocker_validator()
    report = _mrg_ue_internal_composite_quality_release_blocker_report_for(tmp_path)
    report["summary"]["completed_production_compositing_validation_result"] = True

    with pytest.raises(SystemExit, match="completed production compositing validation"):
        check(report)


def test_mrg_ue_internal_composite_quality_release_blocker_rejects_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_quality_release_blocker_validator()
    for field, message in [
        ("human_review_result_recorded", "human review result"),
        ("production_compositing_validation_recorded", "production compositing validation"),
        ("production_compositing_quality_validated", "production compositing quality"),
        ("quality_reviewed", "quality review"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_quality_release_blocker_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_quality_release_blocker_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_quality_release_blocker.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_quality_release_blocker.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_quality_release_blocker.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_quality_release_blocker.schema.json",
        "ue_mrg_ue_internal_composite_quality_release_blocker.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-quality-release-blocker-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(
            validator,
            "check_ue_mrg_ue_internal_composite_quality_release_blocker_report",
            None,
        )
    )
    assert "check_ue_mrg_ue_internal_composite_quality_release_blocker_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_dual_result_completion_handoff_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_dual_result_completion_handoff_report_data",
        None,
    )
    assert callable(check), "missing S69 dual-result completion handoff validator"
    return check


def _s56_dual_result_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_reference_composite_human_review_result_intake_package.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "upstream_source_gate_count": summary["upstream_source_gate_count"],
        "review_packet_count": summary["review_packet_count"],
        "frames_review_ready": summary["frames_review_ready"],
        "review_criterion_count": summary["review_criterion_count"],
        "blocking_criterion_count": summary["blocking_criterion_count"],
        "requested_criterion_slot_count": summary["requested_criterion_slot_count"],
        "result_intake_row_count": summary["result_intake_row_count"],
        "result_intake_package_count": summary["result_intake_package_count"],
        "result_intake_package_written": summary["result_intake_package_written"],
        "review_result_recorded": summary["review_result_recorded"],
        "human_review_performed": summary["human_review_performed"],
        "review_decision": summary["review_decision"],
        "automated_quality_decision": summary["automated_quality_decision"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "primary_blocker": summary["primary_blocker"],
    }


def _s66_dual_result_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_ue_internal_composite_production_validation_result_intake_package.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "upstream_source_gate_count": summary["upstream_source_gate_count"],
        "source_output_hash_count": summary["source_output_hash_count"],
        "validation_request_package_count": summary["validation_request_package_count"],
        "validation_request_package_written": summary["validation_request_package_written"],
        "requested_validation_slot_count": summary["requested_validation_slot_count"],
        "result_intake_row_count": summary["result_intake_row_count"],
        "result_intake_package_count": summary["result_intake_package_count"],
        "result_intake_package_written": summary["result_intake_package_written"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "production_compositing_validation_recorded": summary["production_compositing_validation_recorded"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "primary_blocker": summary["primary_blocker"],
    }


def _s68_dual_result_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_ue_internal_composite_quality_release_blocker.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "human_review_blocking_incomplete_row_count": summary["human_review_blocking_incomplete_row_count"],
        "production_validation_blocking_incomplete_row_count": summary[
            "production_validation_blocking_incomplete_row_count"
        ],
        "quality_release_blocker_count": summary["quality_release_blocker_count"],
        "quality_release_blocker_recorded": summary["quality_release_blocker_recorded"],
        "completed_human_review_result": summary["completed_human_review_result"],
        "completed_production_compositing_validation_result": summary[
            "completed_production_compositing_validation_result"
        ],
        "validation_decision": summary["validation_decision"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "human_review_result_recorded": summary["human_review_result_recorded"],
        "production_compositing_validation_recorded": summary["production_compositing_validation_recorded"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "primary_blocker": summary["primary_blocker"],
    }


def _mrg_ue_internal_composite_dual_result_completion_handoff_report_for(tmp_path: Path) -> dict:
    s56 = _mrg_reference_composite_human_review_result_intake_package_report_for(tmp_path)
    s66 = _mrg_ue_internal_composite_production_validation_result_intake_package_report_for(tmp_path)
    s68 = _mrg_ue_internal_composite_quality_release_blocker_report_for(tmp_path)
    human_artifact = dict(s56["result_intake_outputs"][0])
    production_artifact = dict(s66["result_intake_outputs"][0])
    intake_artifacts = [
        {
            "artifact_id": "s56_human_review_result_intake",
            "source_gate_id": "S56_mrg_reference_composite_human_review_result_intake_package",
            "actor_type": "human_art_direction_reviewer",
            "required_row_count": s56["summary"]["result_intake_row_count"],
            **human_artifact,
        },
        {
            "artifact_id": "s66_production_compositing_validation_result_intake",
            "source_gate_id": "S66_mrg_ue_internal_composite_production_validation_result_intake_package",
            "actor_type": "production_compositing_validator",
            "required_row_count": s66["summary"]["result_intake_row_count"],
            **production_artifact,
        },
    ]
    completion_rows = [
        {
            "requirement_id": f"human_review:{row['criterion_id']}",
            "requirement_type": "human_review_result_row",
            "source_gate_id": "S56_mrg_reference_composite_human_review_result_intake_package",
            "source_row_id": row["criterion_id"],
            "actor_type": "human_art_direction_reviewer",
            "required_fields": ["selected_result", "reviewer_notes", "reviewer_initials"],
            "allowed_results": row["allowed_results"],
            "current_status": "pending_human_review",
            "completed": False,
        }
        for row in s56["result_intake_criterion_rows"]
    ]
    completion_rows.extend(
        {
            "requirement_id": f"production_validation:{row['slot_id']}",
            "requirement_type": "production_compositing_validation_result_row",
            "source_gate_id": "S66_mrg_ue_internal_composite_production_validation_result_intake_package",
            "source_row_id": row["slot_id"],
            "actor_type": "production_compositing_validator",
            "required_fields": ["validator_result", "validator_notes", "validator_initials"],
            "allowed_results": row["allowed_results"],
            "current_status": "pending_production_compositing_validation",
            "completed": False,
        }
        for row in s66["result_intake_validation_rows"]
    )
    return {
        "generated_at": "2026-06-09T12:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_dual_result_completion_handoff_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s56_mrg_reference_composite_human_review_result_intake_package": (
                _s56_dual_result_source_entry_from_report(s56)
            ),
            "s66_mrg_ue_internal_composite_production_validation_result_intake_package": (
                _s66_dual_result_source_entry_from_report(s66)
            ),
            "s68_mrg_ue_internal_composite_quality_release_blocker": (
                _s68_dual_result_source_entry_from_report(s68)
            ),
        },
        "dual_result_completion_handoff_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-dual-result-completion-handoff-v1",
            "source_gate_ids": [
                "S56_mrg_reference_composite_human_review_result_intake_package",
                "S66_mrg_ue_internal_composite_production_validation_result_intake_package",
                "S68_mrg_ue_internal_composite_quality_release_blocker",
            ],
            "handoff_status": "ready_for_manual_result_completion",
            "requires_completed_human_review_result": True,
            "requires_completed_production_compositing_validation_result": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "intake_artifacts": intake_artifacts,
        "completion_requirement_rows": completion_rows,
        "validation": {
            "source_s56_current": True,
            "source_s66_current": True,
            "source_s68_current": True,
            "human_intake_hash_verified": True,
            "production_intake_hash_verified": True,
            "all_completion_requirement_rows_present": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "ue_internal_composite_output_available": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_dual_result_completion_handoff",
            "source_gate_count": 3,
            "intake_artifact_count": 2,
            "human_review_required_row_count": 5,
            "production_validation_required_row_count": 4,
            "completion_requirement_count": 9,
            "manual_completion_handoff_recorded": True,
            "quality_release_blocked": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "validation_decision": "pending",
            "ue_internal_composite_output_available": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": s66["summary"]["frames_rendered"],
            "new_frames_rendered": 0,
            "output_hash_count": s66["summary"]["output_hash_count"],
            "primary_blocker": "awaiting_manual_completion_of_human_review_and_production_validation_results",
            "boundary": (
                "S69 dual-result completion handoff over S56, S66, and S68 only; "
                "it identifies the blank intake artifacts and required rows but "
                "does not prove completed human review, production compositing "
                "validation, production quality approval, runtime Data Channel "
                "receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Have a human art-direction reviewer complete and sign every S56 row.",
            "Have a production compositing validator complete and sign every S66 row.",
            "Validate both completed result artifacts before retrying quality release.",
        ],
    }


def test_mrg_ue_internal_composite_dual_result_completion_handoff_accepts_blank_intake_handoff(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_dual_result_completion_handoff_validator()
    check(_mrg_ue_internal_composite_dual_result_completion_handoff_report_for(tmp_path))


def test_mrg_ue_internal_composite_dual_result_completion_handoff_requires_both_intake_artifacts(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_dual_result_completion_handoff_validator()
    report = _mrg_ue_internal_composite_dual_result_completion_handoff_report_for(tmp_path)
    report["intake_artifacts"] = report["intake_artifacts"][:1]

    with pytest.raises(SystemExit, match="intake artifact"):
        check(report)


def test_mrg_ue_internal_composite_dual_result_completion_handoff_rejects_stale_intake_hash(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_dual_result_completion_handoff_validator()
    report = _mrg_ue_internal_composite_dual_result_completion_handoff_report_for(tmp_path)
    report["intake_artifacts"][0]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="intake artifact hash is stale"):
        check(report)


def test_mrg_ue_internal_composite_dual_result_completion_handoff_rejects_result_and_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_dual_result_completion_handoff_validator()
    for field, message in [
        ("completed_human_review_result", "completed human review"),
        ("completed_production_compositing_validation_result", "completed production compositing validation"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_dual_result_completion_handoff_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_dual_result_completion_handoff_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_dual_result_completion_handoff.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_dual_result_completion_handoff.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_dual_result_completion_handoff.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_dual_result_completion_handoff.schema.json",
        "ue_mrg_ue_internal_composite_dual_result_completion_handoff.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-dual-result-completion-handoff-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(
            validator,
            "check_ue_mrg_ue_internal_composite_dual_result_completion_handoff_report",
            None,
        )
    )
    assert "check_ue_mrg_ue_internal_composite_dual_result_completion_handoff_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_completed_result_artifact_contract_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_completed_result_artifact_contract_report_data",
        None,
    )
    assert callable(check), "missing S70 completed-result artifact contract validator"
    return check


def _s69_completed_result_artifact_contract_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_mrg_ue_internal_composite_dual_result_completion_handoff.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "intake_artifact_count": summary["intake_artifact_count"],
        "human_review_required_row_count": summary["human_review_required_row_count"],
        "production_validation_required_row_count": summary["production_validation_required_row_count"],
        "completion_requirement_count": summary["completion_requirement_count"],
        "manual_completion_handoff_recorded": summary["manual_completion_handoff_recorded"],
        "quality_release_blocked": summary["quality_release_blocked"],
        "completed_human_review_result": summary["completed_human_review_result"],
        "completed_production_compositing_validation_result": summary[
            "completed_production_compositing_validation_result"
        ],
        "validation_decision": summary["validation_decision"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "human_review_result_recorded": summary["human_review_result_recorded"],
        "production_compositing_validation_recorded": summary["production_compositing_validation_recorded"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "primary_blocker": summary["primary_blocker"],
    }


def _mrg_ue_internal_composite_completed_result_artifact_contract_report_for(tmp_path: Path) -> dict:
    s69 = _mrg_ue_internal_composite_dual_result_completion_handoff_report_for(tmp_path)
    artifacts = {artifact["artifact_id"]: artifact for artifact in s69["intake_artifacts"]}
    human_rows = [
        row
        for row in s69["completion_requirement_rows"]
        if row["requirement_type"] == "human_review_result_row"
    ]
    production_rows = [
        row
        for row in s69["completion_requirement_rows"]
        if row["requirement_type"] == "production_compositing_validation_result_row"
    ]
    human_artifact = artifacts["s56_human_review_result_intake"]
    production_artifact = artifacts["s66_production_compositing_validation_result_intake"]
    artifact_contracts = [
        {
            "artifact_contract_id": "s56_completed_human_review_result_artifact",
            "source_gate_id": "S69_mrg_ue_internal_composite_dual_result_completion_handoff",
            "source_intake_artifact_id": "s56_human_review_result_intake",
            "actor_type": "human_art_direction_reviewer",
            "artifact_role": "completed_human_review_result_artifact",
            "source_intake_path": human_artifact["path"],
            "source_intake_sha256": human_artifact["sha256"],
            "source_intake_size_bytes": human_artifact["size_bytes"],
            "expected_row_count": len(human_rows),
            "expected_row_ids": [row["source_row_id"] for row in human_rows],
            "required_top_level_fields": [
                "reviewer_name",
                "reviewer_role",
                "review_date",
                "reviewer_signature",
                "overall_decision",
            ],
            "required_row_fields": [
                "source_row_id",
                "selected_result",
                "reviewer_notes",
                "reviewer_initials",
            ],
            "allowed_results": ["pass", "revise", "fail"],
            "completed_artifact_present": False,
            "validation_status": "awaiting_completed_human_review_result_artifact",
        },
        {
            "artifact_contract_id": "s66_completed_production_validation_result_artifact",
            "source_gate_id": "S69_mrg_ue_internal_composite_dual_result_completion_handoff",
            "source_intake_artifact_id": "s66_production_compositing_validation_result_intake",
            "actor_type": "production_compositing_validator",
            "artifact_role": "completed_production_compositing_validation_result_artifact",
            "source_intake_path": production_artifact["path"],
            "source_intake_sha256": production_artifact["sha256"],
            "source_intake_size_bytes": production_artifact["size_bytes"],
            "expected_row_count": len(production_rows),
            "expected_row_ids": [row["source_row_id"] for row in production_rows],
            "required_top_level_fields": [
                "validator_name",
                "validator_role",
                "validation_date",
                "validator_signature",
                "overall_decision",
            ],
            "required_row_fields": [
                "source_row_id",
                "validator_result",
                "validator_notes",
                "validator_initials",
            ],
            "allowed_results": ["pass", "revise", "fail"],
            "completed_artifact_present": False,
            "validation_status": "awaiting_completed_production_validation_result_artifact",
        },
    ]
    return {
        "generated_at": "2026-06-09T13:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_completed_result_artifact_contract_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s69_mrg_ue_internal_composite_dual_result_completion_handoff": (
                _s69_completed_result_artifact_contract_source_entry_from_report(s69)
            ),
        },
        "completed_result_artifact_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-completed-result-artifact-contract-v1",
            "source_gate_id": "S69_mrg_ue_internal_composite_dual_result_completion_handoff",
            "contract_status": "ready_to_validate_future_completed_result_artifacts",
            "requires_completed_human_review_result": True,
            "requires_completed_production_compositing_validation_result": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "artifact_contracts": artifact_contracts,
        "validation": {
            "source_s69_current": True,
            "source_intake_artifact_hashes_verified": True,
            "artifact_contracts_present": True,
            "ready_to_validate_completed_artifacts": True,
            "completed_result_artifact_count": 0,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "ue_internal_composite_output_available": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_completed_result_artifact_contract",
            "source_gate_count": 1,
            "upstream_source_gate_count": 3,
            "intake_artifact_count": 2,
            "artifact_contract_count": 2,
            "human_review_required_row_count": 5,
            "production_validation_required_row_count": 4,
            "completion_requirement_count": 9,
            "completed_result_artifact_count": 0,
            "ready_to_validate_completed_artifacts": True,
            "quality_release_blocked": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "validation_decision": "pending",
            "ue_internal_composite_output_available": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": s69["summary"]["frames_rendered"],
            "new_frames_rendered": 0,
            "output_hash_count": s69["summary"]["output_hash_count"],
            "primary_blocker": "awaiting_completed_result_artifact_submission",
            "boundary": (
                "S70 completed-result artifact contract over S69 only; it defines "
                "the expected completed human review and production validation "
                "artifact shapes but does not prove completed human review, "
                "production compositing validation, production quality approval, "
                "runtime Data Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Submit a completed S56 human review result artifact matching the S70 contract.",
            "Submit a completed S66 production validation result artifact matching the S70 contract.",
            "Validate both completed artifacts before retrying quality release.",
        ],
    }


def test_mrg_ue_internal_composite_completed_result_artifact_contract_accepts_contract_only_report(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_contract_validator()
    check(_mrg_ue_internal_composite_completed_result_artifact_contract_report_for(tmp_path))


def test_mrg_ue_internal_composite_completed_result_artifact_contract_requires_both_artifact_contracts(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_contract_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_contract_report_for(tmp_path)
    report["artifact_contracts"] = report["artifact_contracts"][:1]

    with pytest.raises(SystemExit, match="artifact contract"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_contract_rejects_stale_source_intake_hash(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_contract_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_contract_report_for(tmp_path)
    report["artifact_contracts"][0]["source_intake_sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="source intake hash is stale"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_contract_rejects_result_and_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_contract_validator()
    for field, message in [
        ("completed_human_review_result", "completed human review"),
        ("completed_production_compositing_validation_result", "completed production compositing validation"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_completed_result_artifact_contract_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_contract_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_completed_result_artifact_contract.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_completed_result_artifact_contract.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_completed_result_artifact_contract.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_completed_result_artifact_contract.schema.json",
        "ue_mrg_ue_internal_composite_completed_result_artifact_contract.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-completed-result-artifact-contract-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(
            validator,
            "check_ue_mrg_ue_internal_composite_completed_result_artifact_contract_report",
            None,
        )
    )
    assert "check_ue_mrg_ue_internal_composite_completed_result_artifact_contract_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_completed_result_artifact_validation_blocker_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_completed_result_artifact_validation_blocker_report_data",
        None,
    )
    assert callable(check), "missing S71 completed-result artifact validation blocker validator"
    return check


def _write_s70_completed_result_artifact_validation_source(tmp_path: Path, report: dict) -> Path:
    path = tmp_path / "ue_mrg_ue_internal_composite_completed_result_artifact_contract.latest.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _s70_completed_result_artifact_validation_source_entry_from_report(path: Path, report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size_bytes": path.stat().st_size,
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "upstream_source_gate_count": summary["upstream_source_gate_count"],
        "intake_artifact_count": summary["intake_artifact_count"],
        "artifact_contract_count": summary["artifact_contract_count"],
        "human_review_required_row_count": summary["human_review_required_row_count"],
        "production_validation_required_row_count": summary["production_validation_required_row_count"],
        "completion_requirement_count": summary["completion_requirement_count"],
        "completed_result_artifact_count": summary["completed_result_artifact_count"],
        "ready_to_validate_completed_artifacts": summary["ready_to_validate_completed_artifacts"],
        "quality_release_blocked": summary["quality_release_blocked"],
        "completed_human_review_result": summary["completed_human_review_result"],
        "completed_production_compositing_validation_result": summary[
            "completed_production_compositing_validation_result"
        ],
        "validation_decision": summary["validation_decision"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "human_review_result_recorded": summary["human_review_result_recorded"],
        "production_compositing_validation_recorded": summary["production_compositing_validation_recorded"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "primary_blocker": summary["primary_blocker"],
    }


def _mrg_ue_internal_composite_completed_result_artifact_validation_blocker_report_for(
    tmp_path: Path,
) -> dict:
    s70 = _mrg_ue_internal_composite_completed_result_artifact_contract_report_for(tmp_path)
    s70_path = _write_s70_completed_result_artifact_validation_source(tmp_path, s70)
    blocker_rows = [
        {
            "artifact_contract_id": contract["artifact_contract_id"],
            "source_gate_id": "S70_mrg_ue_internal_composite_completed_result_artifact_contract",
            "source_intake_artifact_id": contract["source_intake_artifact_id"],
            "actor_type": contract["actor_type"],
            "artifact_role": contract["artifact_role"],
            "expected_row_count": contract["expected_row_count"],
            "expected_row_ids": contract["expected_row_ids"],
            "required_top_level_fields": contract["required_top_level_fields"],
            "required_row_fields": contract["required_row_fields"],
            "allowed_results": contract["allowed_results"],
            "completed_artifact_present": False,
            "submitted_artifact_path": None,
            "submitted_artifact_sha256": None,
            "blocking": True,
            "validation_status": (
                "blocked_missing_completed_human_review_result_artifact"
                if contract["artifact_contract_id"] == "s56_completed_human_review_result_artifact"
                else "blocked_missing_completed_production_validation_result_artifact"
            ),
        }
        for contract in s70["artifact_contracts"]
    ]
    return {
        "generated_at": "2026-06-09T14:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_completed_result_artifact_validation_blocker_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s70_mrg_ue_internal_composite_completed_result_artifact_contract": (
                _s70_completed_result_artifact_validation_source_entry_from_report(s70_path, s70)
            ),
        },
        "completed_result_artifact_validation_blocker": {
            "contract_version": "toon-mrg-ue-internal-composite-completed-result-artifact-validation-blocker-v1",
            "source_gate_id": "S70_mrg_ue_internal_composite_completed_result_artifact_contract",
            "validation_status": "blocked_no_completed_result_artifact_submission",
            "requires_completed_human_review_result": True,
            "requires_completed_production_compositing_validation_result": True,
            "completed_artifact_submission_count": 0,
            "completed_artifacts_available_for_validation": False,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "artifact_validation_blocker_rows": blocker_rows,
        "validation": {
            "source_s70_current": True,
            "source_s70_hash_verified": True,
            "source_artifact_contracts_rechecked": True,
            "artifact_validation_blocker_rows_present": True,
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": 2,
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "quality_release_blocked": True,
            "ue_internal_composite_output_available": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_completed_result_artifact_validation_blocker",
            "source_gate_count": 1,
            "upstream_source_gate_count": 4,
            "intake_artifact_count": 2,
            "artifact_contract_count": 2,
            "artifact_validation_blocker_row_count": 2,
            "human_review_required_row_count": 5,
            "production_validation_required_row_count": 4,
            "completion_requirement_count": 9,
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": 2,
            "contract_ready_to_validate_completed_artifacts": True,
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "quality_release_blocked": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "validation_decision": "pending",
            "ue_internal_composite_output_available": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": 2,
            "new_frames_rendered": 0,
            "output_hash_count": 2,
            "primary_blocker": "missing_completed_result_artifacts",
            "boundary": (
                "S71 completed-result artifact validation blocker over S70 only; "
                "it verifies that no completed S56 human review or S66 production "
                "validation artifacts have been submitted, and does not prove "
                "completed human review, production compositing validation, "
                "production quality approval, runtime Data Channel receipt, "
                "visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Submit a completed S56 human review result artifact matching the S70 contract.",
            "Submit a completed S66 production validation result artifact matching the S70 contract.",
            "Re-run completed-result artifact validation before retrying quality release.",
        ],
    }


def test_mrg_ue_internal_composite_completed_result_artifact_validation_blocker_accepts_no_submission_blocker_report(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_validation_blocker_validator()
    check(_mrg_ue_internal_composite_completed_result_artifact_validation_blocker_report_for(tmp_path))


def test_mrg_ue_internal_composite_completed_result_artifact_validation_blocker_requires_both_missing_artifact_rows(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_validation_blocker_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_validation_blocker_report_for(tmp_path)
    report["artifact_validation_blocker_rows"] = report["artifact_validation_blocker_rows"][:1]

    with pytest.raises(SystemExit, match="artifact validation blocker row"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_validation_blocker_rejects_stale_s70_source_hash(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_validation_blocker_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_validation_blocker_report_for(tmp_path)
    report["source_reports"]["s70_mrg_ue_internal_composite_completed_result_artifact_contract"]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="S70 source hash is stale"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_validation_blocker_rejects_completed_artifact_overclaim(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_validation_blocker_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_validation_blocker_report_for(tmp_path)
    report["artifact_validation_blocker_rows"][0]["completed_artifact_present"] = True

    with pytest.raises(SystemExit, match="completed result artifact"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_validation_blocker_rejects_result_and_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_validation_blocker_validator()
    for field, message in [
        ("completed_human_review_result", "completed human review"),
        ("completed_production_compositing_validation_result", "completed production compositing validation"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_completed_result_artifact_validation_blocker_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_validation_blocker_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_completed_result_artifact_validation_blocker.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_completed_result_artifact_validation_blocker.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_completed_result_artifact_validation_blocker.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_completed_result_artifact_validation_blocker.schema.json",
        "ue_mrg_ue_internal_composite_completed_result_artifact_validation_blocker.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-completed-result-artifact-validation-blocker-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(
            validator,
            "check_ue_mrg_ue_internal_composite_completed_result_artifact_validation_blocker_report",
            None,
        )
    )
    assert "check_ue_mrg_ue_internal_composite_completed_result_artifact_validation_blocker_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_completed_result_artifact_submission_preflight_report_data",
        None,
    )
    assert callable(check), "missing S72 completed-result artifact submission preflight validator"
    return check


def _write_s71_completed_result_artifact_submission_preflight_source(tmp_path: Path, report: dict) -> Path:
    path = tmp_path / "ue_mrg_ue_internal_composite_completed_result_artifact_validation_blocker.latest.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _s71_completed_result_artifact_submission_preflight_source_entry_from_report(path: Path, report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size_bytes": path.stat().st_size,
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "upstream_source_gate_count": summary["upstream_source_gate_count"],
        "artifact_contract_count": summary["artifact_contract_count"],
        "artifact_validation_blocker_row_count": summary["artifact_validation_blocker_row_count"],
        "human_review_required_row_count": summary["human_review_required_row_count"],
        "production_validation_required_row_count": summary["production_validation_required_row_count"],
        "completion_requirement_count": summary["completion_requirement_count"],
        "completed_artifact_submission_count": summary["completed_artifact_submission_count"],
        "completed_result_artifact_count": summary["completed_result_artifact_count"],
        "missing_completed_artifact_count": summary["missing_completed_artifact_count"],
        "completed_artifacts_available_for_validation": summary["completed_artifacts_available_for_validation"],
        "completed_result_artifact_validation_blocked": summary["completed_result_artifact_validation_blocked"],
        "quality_release_blocked": summary["quality_release_blocked"],
        "completed_human_review_result": summary["completed_human_review_result"],
        "completed_production_compositing_validation_result": summary[
            "completed_production_compositing_validation_result"
        ],
        "validation_decision": summary["validation_decision"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "human_review_result_recorded": summary["human_review_result_recorded"],
        "production_compositing_validation_recorded": summary["production_compositing_validation_recorded"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "primary_blocker": summary["primary_blocker"],
    }


def _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_report_for(
    tmp_path: Path,
) -> dict:
    s71 = _mrg_ue_internal_composite_completed_result_artifact_validation_blocker_report_for(tmp_path)
    s71_path = _write_s71_completed_result_artifact_submission_preflight_source(tmp_path, s71)
    expected_paths = {
        "s56_completed_human_review_result_artifact": (
            tmp_path / "outputs" / "toon" / "mrq" / "s72" / "s72_completed_human_review_result.md"
        ),
        "s66_completed_production_validation_result_artifact": (
            tmp_path / "outputs" / "toon" / "mrq" / "s72" / "s72_completed_production_validation_result.md"
        ),
    }
    expected_submission_artifacts = [
        {
            "artifact_submission_id": (
                "s56_completed_human_review_result_submission"
                if row["artifact_contract_id"] == "s56_completed_human_review_result_artifact"
                else "s66_completed_production_validation_result_submission"
            ),
            "source_gate_id": "S71_mrg_ue_internal_composite_completed_result_artifact_validation_blocker",
            "artifact_contract_id": row["artifact_contract_id"],
            "source_intake_artifact_id": row["source_intake_artifact_id"],
            "actor_type": row["actor_type"],
            "artifact_role": row["artifact_role"],
            "expected_submission_path": str(expected_paths[row["artifact_contract_id"]]),
            "expected_row_count": row["expected_row_count"],
            "expected_row_ids": row["expected_row_ids"],
            "required_top_level_fields": row["required_top_level_fields"],
            "required_row_fields": row["required_row_fields"],
            "allowed_results": row["allowed_results"],
            "expected_file_exists": False,
            "submitted_artifact_present": False,
            "submitted_artifact_sha256": None,
            "submitted_artifact_size_bytes": None,
            "validation_status": "awaiting_completed_result_artifact_file",
        }
        for row in s71["artifact_validation_blocker_rows"]
    ]
    return {
        "generated_at": "2026-06-09T15:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_completed_result_artifact_submission_preflight_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s71_mrg_ue_internal_composite_completed_result_artifact_validation_blocker": (
                _s71_completed_result_artifact_submission_preflight_source_entry_from_report(s71_path, s71)
            ),
        },
        "completed_result_artifact_submission_preflight": {
            "contract_version": "toon-mrg-ue-internal-composite-completed-result-artifact-submission-preflight-v1",
            "source_gate_id": "S71_mrg_ue_internal_composite_completed_result_artifact_validation_blocker",
            "submission_status": "awaiting_completed_result_artifact_files",
            "expected_submission_count": 2,
            "existing_submission_file_count": 0,
            "completed_artifact_submission_count": 0,
            "completed_artifacts_available_for_validation": False,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "expected_submission_artifacts": expected_submission_artifacts,
        "validation": {
            "source_s71_current": True,
            "source_s71_hash_verified": True,
            "source_blocker_rows_rechecked": True,
            "expected_submission_paths_registered": True,
            "expected_submission_file_count": 2,
            "existing_submission_file_count": 0,
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": 2,
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "quality_release_blocked": True,
            "ue_internal_composite_output_available": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_completed_result_artifact_submission_preflight",
            "source_gate_count": 1,
            "upstream_source_gate_count": 5,
            "artifact_contract_count": 2,
            "artifact_validation_blocker_row_count": 2,
            "expected_submission_file_count": 2,
            "existing_submission_file_count": 0,
            "human_review_required_row_count": 5,
            "production_validation_required_row_count": 4,
            "completion_requirement_count": 9,
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": 2,
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "quality_release_blocked": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "validation_decision": "pending",
            "ue_internal_composite_output_available": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": 2,
            "new_frames_rendered": 0,
            "output_hash_count": 2,
            "primary_blocker": "awaiting_completed_result_artifact_files",
            "boundary": (
                "S72 completed-result artifact submission preflight over S71 only; "
                "it registers canonical missing paths for future S56 human review "
                "and S66 production validation submissions, and does not prove "
                "completed human review, production compositing validation, "
                "production quality approval, runtime Data Channel receipt, "
                "visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Create the completed S56 human review result artifact at the S72 expected path.",
            "Create the completed S66 production validation result artifact at the S72 expected path.",
            "Run completed-result artifact content validation before retrying quality release.",
        ],
    }


def test_mrg_ue_internal_composite_completed_result_artifact_submission_preflight_accepts_missing_expected_paths(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_validator()
    check(_mrg_ue_internal_composite_completed_result_artifact_submission_preflight_report_for(tmp_path))


def test_mrg_ue_internal_composite_completed_result_artifact_submission_preflight_requires_both_expected_paths(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_report_for(tmp_path)
    report["expected_submission_artifacts"] = report["expected_submission_artifacts"][:1]

    with pytest.raises(SystemExit, match="expected submission"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_submission_preflight_rejects_stale_s71_source_hash(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_report_for(tmp_path)
    report["source_reports"]["s71_mrg_ue_internal_composite_completed_result_artifact_validation_blocker"]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="S71 source hash is stale"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_submission_preflight_rejects_stale_missing_path(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_report_for(tmp_path)
    path = Path(report["expected_submission_artifacts"][0]["expected_submission_path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("not a validated completed artifact\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="submission path is no longer missing"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_submission_preflight_rejects_completed_artifact_overclaim(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_report_for(tmp_path)
    report["expected_submission_artifacts"][0]["submitted_artifact_present"] = True

    with pytest.raises(SystemExit, match="completed result artifact"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_submission_preflight_rejects_result_and_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_validator()
    for field, message in [
        ("completed_human_review_result", "completed human review"),
        ("completed_production_compositing_validation_result", "completed production compositing validation"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_submission_preflight_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_completed_result_artifact_submission_preflight.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_completed_result_artifact_submission_preflight.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_completed_result_artifact_submission_preflight.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_completed_result_artifact_submission_preflight.schema.json",
        "ue_mrg_ue_internal_composite_completed_result_artifact_submission_preflight.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-completed-result-artifact-submission-preflight-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(
            validator,
            "check_ue_mrg_ue_internal_composite_completed_result_artifact_submission_preflight_report",
            None,
        )
    )
    assert "check_ue_mrg_ue_internal_composite_completed_result_artifact_submission_preflight_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_completed_result_artifact_content_contract_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_completed_result_artifact_content_contract_report_data",
        None,
    )
    assert callable(check), "missing S73 completed-result artifact content contract validator"
    return check


def _write_s72_completed_result_artifact_content_contract_source(tmp_path: Path, report: dict) -> Path:
    path = tmp_path / "ue_mrg_ue_internal_composite_completed_result_artifact_submission_preflight.latest.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _s72_completed_result_artifact_content_contract_source_entry_from_report(path: Path, report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size_bytes": path.stat().st_size,
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "upstream_source_gate_count": summary["upstream_source_gate_count"],
        "artifact_contract_count": summary["artifact_contract_count"],
        "artifact_validation_blocker_row_count": summary["artifact_validation_blocker_row_count"],
        "expected_submission_file_count": summary["expected_submission_file_count"],
        "existing_submission_file_count": summary["existing_submission_file_count"],
        "human_review_required_row_count": summary["human_review_required_row_count"],
        "production_validation_required_row_count": summary["production_validation_required_row_count"],
        "completion_requirement_count": summary["completion_requirement_count"],
        "completed_artifact_submission_count": summary["completed_artifact_submission_count"],
        "completed_result_artifact_count": summary["completed_result_artifact_count"],
        "missing_completed_artifact_count": summary["missing_completed_artifact_count"],
        "completed_artifacts_available_for_validation": summary["completed_artifacts_available_for_validation"],
        "completed_result_artifact_validation_blocked": summary["completed_result_artifact_validation_blocked"],
        "quality_release_blocked": summary["quality_release_blocked"],
        "completed_human_review_result": summary["completed_human_review_result"],
        "completed_production_compositing_validation_result": summary[
            "completed_production_compositing_validation_result"
        ],
        "validation_decision": summary["validation_decision"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "human_review_result_recorded": summary["human_review_result_recorded"],
        "production_compositing_validation_recorded": summary["production_compositing_validation_recorded"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "primary_blocker": summary["primary_blocker"],
    }


_S73_REQUIRED_CONTENT_FIELDS = {
    "s56_completed_human_review_result_artifact": [
        "reviewer_identity",
        "reviewed_packet_source",
        "reviewed_output_hashes",
        "criterion_results",
        "decision",
        "decision_timestamp",
        "limitations",
    ],
    "s66_completed_production_validation_result_artifact": [
        "validator_identity",
        "validated_output_source",
        "validated_output_hashes",
        "validation_rows",
        "decision",
        "decision_timestamp",
        "limitations",
    ],
}


_S73_REQUIRED_HEADINGS = {
    "s56_completed_human_review_result_artifact": [
        "# Completed Human Review Result",
        "## Reviewer Identity",
        "## Reviewed Packet Source",
        "## Reviewed Output Hashes",
        "## Criterion Results",
        "## Decision",
        "## Limitations",
    ],
    "s66_completed_production_validation_result_artifact": [
        "# Completed Production Validation Result",
        "## Validator Identity",
        "## Validated Output Source",
        "## Validated Output Hashes",
        "## Validation Rows",
        "## Decision",
        "## Limitations",
    ],
}


def _mrg_ue_internal_composite_completed_result_artifact_content_contract_report_for(
    tmp_path: Path,
) -> dict:
    s72 = _mrg_ue_internal_composite_completed_result_artifact_submission_preflight_report_for(tmp_path)
    s72_path = _write_s72_completed_result_artifact_content_contract_source(tmp_path, s72)
    content_contracts = []
    for artifact in s72["expected_submission_artifacts"]:
        contract_id = artifact["artifact_contract_id"]
        content_contracts.append(
            {
                "content_contract_id": (
                    "s56_completed_human_review_result_content_contract"
                    if contract_id == "s56_completed_human_review_result_artifact"
                    else "s66_completed_production_validation_result_content_contract"
                ),
                "source_gate_id": "S72_mrg_ue_internal_composite_completed_result_artifact_submission_preflight",
                "artifact_submission_id": artifact["artifact_submission_id"],
                "artifact_contract_id": contract_id,
                "source_intake_artifact_id": artifact["source_intake_artifact_id"],
                "actor_type": artifact["actor_type"],
                "artifact_role": artifact["artifact_role"],
                "expected_submission_path": artifact["expected_submission_path"],
                "required_format": "markdown",
                "required_heading_count": len(_S73_REQUIRED_HEADINGS[contract_id]),
                "required_headings": _S73_REQUIRED_HEADINGS[contract_id],
                "required_content_fields": _S73_REQUIRED_CONTENT_FIELDS[contract_id],
                "expected_row_count": artifact["expected_row_count"],
                "expected_row_ids": artifact["expected_row_ids"],
                "required_top_level_fields": artifact["required_top_level_fields"],
                "required_row_fields": artifact["required_row_fields"],
                "allowed_results": artifact["allowed_results"],
                "expected_file_exists": False,
                "content_artifact_present": False,
                "content_artifact_sha256": None,
                "content_artifact_size_bytes": None,
                "content_validation_status": "awaiting_completed_result_artifact_file",
            }
        )
    return {
        "generated_at": "2026-06-09T16:00:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_completed_result_artifact_content_contract_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s72_mrg_ue_internal_composite_completed_result_artifact_submission_preflight": (
                _s72_completed_result_artifact_content_contract_source_entry_from_report(s72_path, s72)
            ),
        },
        "completed_result_artifact_content_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-completed-result-artifact-content-contract-v1",
            "source_gate_id": "S72_mrg_ue_internal_composite_completed_result_artifact_submission_preflight",
            "content_contract_status": "awaiting_completed_result_artifact_files",
            "content_contract_count": 2,
            "required_markdown_artifact_count": 2,
            "total_required_field_count": 14,
            "existing_submission_file_count": 0,
            "content_validated_artifact_count": 0,
            "completed_artifacts_available_for_validation": False,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "content_contracts": content_contracts,
        "validation": {
            "source_s72_current": True,
            "source_s72_hash_verified": True,
            "source_expected_submission_paths_rechecked": True,
            "content_contracts_registered": True,
            "content_contract_count": 2,
            "required_markdown_artifact_count": 2,
            "total_required_field_count": 14,
            "expected_submission_file_count": 2,
            "existing_submission_file_count": 0,
            "content_validated_artifact_count": 0,
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": 2,
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "completed_artifact_content_validation_blocked": True,
            "quality_release_blocked": True,
            "ue_internal_composite_output_available": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_completed_result_artifact_content_contract",
            "source_gate_count": 1,
            "upstream_source_gate_count": 6,
            "artifact_contract_count": 2,
            "artifact_validation_blocker_row_count": 2,
            "expected_submission_file_count": 2,
            "existing_submission_file_count": 0,
            "content_contract_count": 2,
            "required_markdown_artifact_count": 2,
            "total_required_field_count": 14,
            "human_review_required_row_count": 5,
            "production_validation_required_row_count": 4,
            "completion_requirement_count": 9,
            "completed_artifact_submission_count": 0,
            "content_validated_artifact_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": 2,
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "completed_artifact_content_validation_blocked": True,
            "quality_release_blocked": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "validation_decision": "pending",
            "ue_internal_composite_output_available": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": 2,
            "new_frames_rendered": 0,
            "output_hash_count": 2,
            "primary_blocker": "awaiting_completed_result_artifact_files",
            "boundary": (
                "S73 completed-result artifact content contract over S72 only; "
                "it defines required Markdown fields for future S56 human review "
                "and S66 production validation submissions, and does not prove "
                "completed human review, production compositing validation, "
                "production quality approval, runtime Data Channel receipt, "
                "visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Create the completed S56 human review result artifact at the S72 expected path.",
            "Create the completed S66 production validation result artifact at the S72 expected path.",
            "Run completed-result artifact content validation after both S73 contract files exist.",
        ],
    }


def test_mrg_ue_internal_composite_completed_result_artifact_content_contract_accepts_missing_contract_files(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_contract_validator()
    check(_mrg_ue_internal_composite_completed_result_artifact_content_contract_report_for(tmp_path))


def test_mrg_ue_internal_composite_completed_result_artifact_content_contract_requires_both_content_contracts(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_contract_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_contract_report_for(tmp_path)
    report["content_contracts"] = report["content_contracts"][:1]

    with pytest.raises(SystemExit, match="content contract"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_contract_rejects_stale_s72_source_hash(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_contract_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_contract_report_for(tmp_path)
    report["source_reports"]["s72_mrg_ue_internal_composite_completed_result_artifact_submission_preflight"]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="S72 source hash is stale"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_contract_rejects_stale_missing_path(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_contract_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_contract_report_for(tmp_path)
    path = Path(report["content_contracts"][0]["expected_submission_path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("not a validated completed artifact\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="submission path is no longer missing"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_contract_requires_content_fields(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_contract_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_contract_report_for(tmp_path)
    report["content_contracts"][0]["required_content_fields"] = report["content_contracts"][0]["required_content_fields"][:-1]

    with pytest.raises(SystemExit, match="required field"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_contract_rejects_content_artifact_overclaim(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_contract_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_contract_report_for(tmp_path)
    report["content_contracts"][0]["content_artifact_present"] = True

    with pytest.raises(SystemExit, match="completed result artifact"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_contract_rejects_result_and_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_contract_validator()
    for field, message in [
        ("completed_human_review_result", "completed human review"),
        ("completed_production_compositing_validation_result", "completed production compositing validation"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_completed_result_artifact_content_contract_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_contract_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_completed_result_artifact_content_contract.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_completed_result_artifact_content_contract.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_completed_result_artifact_content_contract.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_completed_result_artifact_content_contract.schema.json",
        "ue_mrg_ue_internal_composite_completed_result_artifact_content_contract.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-completed-result-artifact-content-contract-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(
            validator,
            "check_ue_mrg_ue_internal_composite_completed_result_artifact_content_contract_report",
            None,
        )
    )
    assert "check_ue_mrg_ue_internal_composite_completed_result_artifact_content_contract_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_report_data",
        None,
    )
    assert callable(check), "missing S74 completed-result artifact content validation blocker validator"
    return check


def _write_s73_completed_result_artifact_content_validation_blocker_source(tmp_path: Path, report: dict) -> Path:
    path = tmp_path / "ue_mrg_ue_internal_composite_completed_result_artifact_content_contract.latest.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _s73_completed_result_artifact_content_validation_blocker_source_entry_from_report(path: Path, report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size_bytes": path.stat().st_size,
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "upstream_source_gate_count": summary["upstream_source_gate_count"],
        "artifact_contract_count": summary["artifact_contract_count"],
        "artifact_validation_blocker_row_count": summary["artifact_validation_blocker_row_count"],
        "expected_submission_file_count": summary["expected_submission_file_count"],
        "existing_submission_file_count": summary["existing_submission_file_count"],
        "content_contract_count": summary["content_contract_count"],
        "required_markdown_artifact_count": summary["required_markdown_artifact_count"],
        "total_required_field_count": summary["total_required_field_count"],
        "human_review_required_row_count": summary["human_review_required_row_count"],
        "production_validation_required_row_count": summary["production_validation_required_row_count"],
        "completion_requirement_count": summary["completion_requirement_count"],
        "completed_artifact_submission_count": summary["completed_artifact_submission_count"],
        "content_validated_artifact_count": summary["content_validated_artifact_count"],
        "completed_result_artifact_count": summary["completed_result_artifact_count"],
        "missing_completed_artifact_count": summary["missing_completed_artifact_count"],
        "completed_artifacts_available_for_validation": summary["completed_artifacts_available_for_validation"],
        "completed_result_artifact_validation_blocked": summary["completed_result_artifact_validation_blocked"],
        "completed_artifact_content_validation_blocked": summary["completed_artifact_content_validation_blocked"],
        "quality_release_blocked": summary["quality_release_blocked"],
        "completed_human_review_result": summary["completed_human_review_result"],
        "completed_production_compositing_validation_result": summary[
            "completed_production_compositing_validation_result"
        ],
        "validation_decision": summary["validation_decision"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "human_review_result_recorded": summary["human_review_result_recorded"],
        "production_compositing_validation_recorded": summary["production_compositing_validation_recorded"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "primary_blocker": summary["primary_blocker"],
    }


def _content_validation_blocker_id(content_contract_id: str) -> str:
    return content_contract_id.replace("_content_contract", "_content_validation_blocker")


def _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_report_for(
    tmp_path: Path,
) -> dict:
    s73 = _mrg_ue_internal_composite_completed_result_artifact_content_contract_report_for(tmp_path)
    s73_path = _write_s73_completed_result_artifact_content_validation_blocker_source(tmp_path, s73)
    rows = []
    for contract in s73["content_contracts"]:
        rows.append(
            {
                "content_validation_blocker_id": _content_validation_blocker_id(contract["content_contract_id"]),
                "source_gate_id": "S73_mrg_ue_internal_composite_completed_result_artifact_content_contract",
                "content_contract_id": contract["content_contract_id"],
                "artifact_submission_id": contract["artifact_submission_id"],
                "artifact_contract_id": contract["artifact_contract_id"],
                "source_intake_artifact_id": contract["source_intake_artifact_id"],
                "actor_type": contract["actor_type"],
                "artifact_role": contract["artifact_role"],
                "expected_submission_path": contract["expected_submission_path"],
                "required_format": contract["required_format"],
                "required_heading_count": contract["required_heading_count"],
                "required_headings": contract["required_headings"],
                "required_content_fields": contract["required_content_fields"],
                "expected_row_count": contract["expected_row_count"],
                "expected_row_ids": contract["expected_row_ids"],
                "required_top_level_fields": contract["required_top_level_fields"],
                "required_row_fields": contract["required_row_fields"],
                "allowed_results": contract["allowed_results"],
                "expected_file_exists": False,
                "content_artifact_present": False,
                "content_artifact_sha256": None,
                "content_artifact_size_bytes": None,
                "content_validation_attempted": False,
                "content_validation_blocked": True,
                "blocking": True,
                "validation_status": "blocked_missing_completed_result_artifact_file",
            }
        )
    return {
        "generated_at": "2026-06-10T08:20:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s73_mrg_ue_internal_composite_completed_result_artifact_content_contract": (
                _s73_completed_result_artifact_content_validation_blocker_source_entry_from_report(s73_path, s73)
            ),
        },
        "completed_result_artifact_content_validation_blocker": {
            "contract_version": "toon-mrg-ue-internal-composite-completed-result-artifact-content-validation-blocker-v1",
            "source_gate_id": "S73_mrg_ue_internal_composite_completed_result_artifact_content_contract",
            "validation_status": "blocked_missing_completed_result_artifact_files",
            "content_contract_count": 2,
            "required_markdown_artifact_count": 2,
            "total_required_field_count": 14,
            "expected_submission_file_count": 2,
            "existing_submission_file_count": 0,
            "content_validation_blocker_row_count": 2,
            "content_validation_attempted_count": 0,
            "content_validated_artifact_count": 0,
            "completed_artifact_submission_count": 0,
            "completed_artifacts_available_for_validation": False,
            "completed_artifact_content_validation_blocked": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "content_validation_blocker_rows": rows,
        "validation": {
            "source_s73_current": True,
            "source_s73_hash_verified": True,
            "source_content_contracts_rechecked": True,
            "expected_submission_paths_rechecked": True,
            "content_validation_blocker_rows_present": True,
            "content_contract_count": 2,
            "required_markdown_artifact_count": 2,
            "total_required_field_count": 14,
            "expected_submission_file_count": 2,
            "existing_submission_file_count": 0,
            "content_validation_blocker_row_count": 2,
            "content_validation_attempted_count": 0,
            "content_validated_artifact_count": 0,
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": 2,
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "completed_artifact_content_validation_blocked": True,
            "quality_release_blocked": True,
            "ue_internal_composite_output_available": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker",
            "source_gate_count": 1,
            "upstream_source_gate_count": 7,
            "artifact_contract_count": 2,
            "artifact_validation_blocker_row_count": 2,
            "expected_submission_file_count": 2,
            "existing_submission_file_count": 0,
            "content_contract_count": 2,
            "required_markdown_artifact_count": 2,
            "total_required_field_count": 14,
            "content_validation_blocker_row_count": 2,
            "content_validation_attempted_count": 0,
            "human_review_required_row_count": 5,
            "production_validation_required_row_count": 4,
            "completion_requirement_count": 9,
            "completed_artifact_submission_count": 0,
            "content_validated_artifact_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": 2,
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "completed_artifact_content_validation_blocked": True,
            "quality_release_blocked": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "validation_decision": "pending",
            "ue_internal_composite_output_available": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": 2,
            "new_frames_rendered": 0,
            "output_hash_count": 2,
            "primary_blocker": "missing_completed_result_artifact_files_for_content_validation",
            "boundary": (
                "S74 completed-result artifact content validation blocker over S73 only; "
                "it verifies that required Markdown content validation cannot run because "
                "the S56 human review and S66 production validation result artifacts are "
                "still missing, and does not prove completed human review, production "
                "compositing validation, production quality approval, runtime Data Channel "
                "receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Create the completed S56 human review result artifact at the S72 expected path.",
            "Create the completed S66 production validation result artifact at the S72 expected path.",
            "Re-run content validation after both S74 blocker paths are replaced by completed artifacts.",
        ],
    }


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_accepts_missing_contract_files(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_validator()
    check(_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_report_for(tmp_path))


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_rejects_stale_s73_source_hash(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_report_for(tmp_path)
    report["source_reports"]["s73_mrg_ue_internal_composite_completed_result_artifact_content_contract"]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="S73 source hash is stale"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_rejects_stale_missing_path(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_report_for(tmp_path)
    path = Path(report["content_validation_blocker_rows"][0]["expected_submission_path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("not a validated completed artifact\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="submission path is no longer missing"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_rejects_content_validation_overclaim(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_report_for(tmp_path)
    report["content_validation_blocker_rows"][0]["content_validation_attempted"] = True

    with pytest.raises(SystemExit, match="content validation"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_rejects_content_artifact_overclaim(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_report_for(tmp_path)
    report["content_validation_blocker_rows"][0]["content_artifact_present"] = True

    with pytest.raises(SystemExit, match="completed result artifact"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_rejects_result_and_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_validator()
    for field, message in [
        ("completed_human_review_result", "completed human review"),
        ("completed_production_compositing_validation_result", "completed production compositing validation"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker.schema.json",
        "ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-completed-result-artifact-content-validation-blocker-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(
            validator,
            "check_ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_report",
            None,
        )
    )
    assert "check_ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_report()" in inspect.getsource(
        validator.main
    )


def _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_validator():
    check = getattr(
        validator,
        "check_ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_report_data",
        None,
    )
    assert callable(check), "missing S75 completed-result artifact content validation retry precondition validator"
    return check


def _write_s74_completed_result_artifact_content_validation_retry_precondition_source(tmp_path: Path, report: dict) -> Path:
    path = tmp_path / "ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker.latest.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _s74_completed_result_artifact_content_validation_retry_precondition_source_entry_from_report(path: Path, report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size_bytes": path.stat().st_size,
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "upstream_source_gate_count": summary["upstream_source_gate_count"],
        "artifact_contract_count": summary["artifact_contract_count"],
        "artifact_validation_blocker_row_count": summary["artifact_validation_blocker_row_count"],
        "expected_submission_file_count": summary["expected_submission_file_count"],
        "existing_submission_file_count": summary["existing_submission_file_count"],
        "content_contract_count": summary["content_contract_count"],
        "required_markdown_artifact_count": summary["required_markdown_artifact_count"],
        "total_required_field_count": summary["total_required_field_count"],
        "content_validation_blocker_row_count": summary["content_validation_blocker_row_count"],
        "content_validation_attempted_count": summary["content_validation_attempted_count"],
        "human_review_required_row_count": summary["human_review_required_row_count"],
        "production_validation_required_row_count": summary["production_validation_required_row_count"],
        "completion_requirement_count": summary["completion_requirement_count"],
        "completed_artifact_submission_count": summary["completed_artifact_submission_count"],
        "content_validated_artifact_count": summary["content_validated_artifact_count"],
        "completed_result_artifact_count": summary["completed_result_artifact_count"],
        "missing_completed_artifact_count": summary["missing_completed_artifact_count"],
        "completed_artifacts_available_for_validation": summary["completed_artifacts_available_for_validation"],
        "completed_result_artifact_validation_blocked": summary["completed_result_artifact_validation_blocked"],
        "completed_artifact_content_validation_blocked": summary["completed_artifact_content_validation_blocked"],
        "quality_release_blocked": summary["quality_release_blocked"],
        "completed_human_review_result": summary["completed_human_review_result"],
        "completed_production_compositing_validation_result": summary[
            "completed_production_compositing_validation_result"
        ],
        "validation_decision": summary["validation_decision"],
        "ue_internal_composite_output_available": summary["ue_internal_composite_output_available"],
        "human_review_result_recorded": summary["human_review_result_recorded"],
        "production_compositing_validation_recorded": summary["production_compositing_validation_recorded"],
        "production_compositing_quality_validated": summary["production_compositing_quality_validated"],
        "quality_reviewed": summary["quality_reviewed"],
        "production_quality_approved": summary["production_quality_approved"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "output_hash_count": summary["output_hash_count"],
        "primary_blocker": summary["primary_blocker"],
    }


def _content_validation_retry_precondition_id(content_validation_blocker_id: str) -> str:
    return content_validation_blocker_id.replace("_content_validation_blocker", "_content_validation_retry_precondition")


def _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_report_for(
    tmp_path: Path,
) -> dict:
    s74 = _mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker_report_for(tmp_path)
    s74_path = _write_s74_completed_result_artifact_content_validation_retry_precondition_source(tmp_path, s74)
    rows = []
    for blocker in s74["content_validation_blocker_rows"]:
        rows.append(
            {
                "content_validation_retry_precondition_id": _content_validation_retry_precondition_id(
                    blocker["content_validation_blocker_id"]
                ),
                "source_gate_id": "S74_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker",
                "content_validation_blocker_id": blocker["content_validation_blocker_id"],
                "content_contract_id": blocker["content_contract_id"],
                "artifact_submission_id": blocker["artifact_submission_id"],
                "artifact_contract_id": blocker["artifact_contract_id"],
                "source_intake_artifact_id": blocker["source_intake_artifact_id"],
                "actor_type": blocker["actor_type"],
                "artifact_role": blocker["artifact_role"],
                "expected_submission_path": blocker["expected_submission_path"],
                "required_format": blocker["required_format"],
                "required_heading_count": blocker["required_heading_count"],
                "required_headings": blocker["required_headings"],
                "required_content_fields": blocker["required_content_fields"],
                "expected_row_count": blocker["expected_row_count"],
                "expected_row_ids": blocker["expected_row_ids"],
                "required_top_level_fields": blocker["required_top_level_fields"],
                "required_row_fields": blocker["required_row_fields"],
                "allowed_results": blocker["allowed_results"],
                "required_precondition": "completed_result_artifact_file_exists",
                "expected_file_exists": False,
                "actual_file_exists": False,
                "content_artifact_present": False,
                "content_artifact_sha256": None,
                "content_artifact_size_bytes": None,
                "content_validation_retry_allowed": False,
                "content_validation_retry_blocked": True,
                "content_validation_retry_attempted": False,
                "content_validation_attempted": False,
                "blocking": True,
                "precondition_status": "blocked_missing_completed_result_artifact_file",
            }
        )
    return {
        "generated_at": "2026-06-10T09:20:00+00:00",
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {
            "s74_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker": (
                _s74_completed_result_artifact_content_validation_retry_precondition_source_entry_from_report(s74_path, s74)
            ),
        },
        "completed_result_artifact_content_validation_retry_precondition": {
            "contract_version": "toon-mrg-ue-internal-composite-completed-result-artifact-content-validation-retry-precondition-v1",
            "source_gate_id": "S74_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker",
            "precondition_status": "retry_blocked_missing_completed_result_artifact_files",
            "content_contract_count": 2,
            "required_markdown_artifact_count": 2,
            "total_required_field_count": 14,
            "expected_submission_file_count": 2,
            "existing_submission_file_count": 0,
            "content_validation_blocker_row_count": 2,
            "content_validation_retry_precondition_row_count": 2,
            "content_validation_retry_allowed_count": 0,
            "content_validation_retry_blocked_count": 2,
            "content_validation_retry_attempted_count": 0,
            "content_validation_attempted_count": 0,
            "content_validated_artifact_count": 0,
            "completed_artifact_submission_count": 0,
            "completed_artifacts_available_for_validation": False,
            "completed_artifact_content_validation_blocked": True,
            "content_validation_retry_blocked": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "quality_release_blocked": True,
            "validation_decision": "pending",
            "production_quality_approved": False,
        },
        "content_validation_retry_precondition_rows": rows,
        "validation": {
            "source_s74_current": True,
            "source_s74_hash_verified": True,
            "source_content_validation_blockers_rechecked": True,
            "expected_submission_paths_rechecked": True,
            "retry_preconditions_rechecked": True,
            "content_validation_retry_precondition_rows_present": True,
            "content_contract_count": 2,
            "required_markdown_artifact_count": 2,
            "total_required_field_count": 14,
            "expected_submission_file_count": 2,
            "existing_submission_file_count": 0,
            "content_validation_blocker_row_count": 2,
            "content_validation_retry_precondition_row_count": 2,
            "content_validation_retry_allowed_count": 0,
            "content_validation_retry_blocked_count": 2,
            "content_validation_retry_attempted_count": 0,
            "content_validation_attempted_count": 0,
            "content_validated_artifact_count": 0,
            "completed_artifact_submission_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": 2,
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "completed_artifact_content_validation_blocked": True,
            "content_validation_retry_blocked": True,
            "quality_release_blocked": True,
            "ue_internal_composite_output_available": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition",
            "source_gate_count": 1,
            "upstream_source_gate_count": 8,
            "artifact_contract_count": 2,
            "artifact_validation_blocker_row_count": 2,
            "expected_submission_file_count": 2,
            "existing_submission_file_count": 0,
            "content_contract_count": 2,
            "required_markdown_artifact_count": 2,
            "total_required_field_count": 14,
            "content_validation_blocker_row_count": 2,
            "content_validation_retry_precondition_row_count": 2,
            "content_validation_retry_allowed_count": 0,
            "content_validation_retry_blocked_count": 2,
            "content_validation_retry_attempted_count": 0,
            "content_validation_attempted_count": 0,
            "human_review_required_row_count": 5,
            "production_validation_required_row_count": 4,
            "completion_requirement_count": 9,
            "completed_artifact_submission_count": 0,
            "content_validated_artifact_count": 0,
            "completed_result_artifact_count": 0,
            "missing_completed_artifact_count": 2,
            "completed_artifacts_available_for_validation": False,
            "completed_result_artifact_validation_blocked": True,
            "completed_artifact_content_validation_blocked": True,
            "content_validation_retry_blocked": True,
            "quality_release_blocked": True,
            "completed_human_review_result": False,
            "completed_production_compositing_validation_result": False,
            "validation_decision": "pending",
            "ue_internal_composite_output_available": True,
            "human_review_result_recorded": False,
            "production_compositing_validation_recorded": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": 2,
            "new_frames_rendered": 0,
            "output_hash_count": 2,
            "primary_blocker": "content_validation_retry_preconditions_failed_missing_completed_result_artifacts",
            "boundary": (
                "S75 completed-result artifact content validation retry precondition over S74 only; "
                "it verifies that content validation retry remains blocked until both expected "
                "S56 human review and S66 production validation Markdown result artifacts exist, "
                "and does not prove completed human review, production compositing validation, "
                "production quality approval, runtime Data Channel receipt, visible Niagara, "
                "or final toon quality."
            ),
        },
        "remaining_gates": [
            "Create the completed S56 human review result artifact at the S72 expected path.",
            "Create the completed S66 production validation result artifact at the S72 expected path.",
            "Retry completed-result artifact content validation only after both S75 preconditions pass.",
        ],
    }


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_accepts_blocked_retry(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_validator()
    check(_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_report_for(tmp_path))


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_rejects_stale_s74_source_hash(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_report_for(tmp_path)
    report["source_reports"]["s74_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker"]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="S74 source hash is stale"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_rejects_stale_missing_path(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_report_for(tmp_path)
    path = Path(report["content_validation_retry_precondition_rows"][0]["expected_submission_path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("not a validated completed artifact\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="submission path is no longer missing"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_rejects_retry_overclaim(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_report_for(tmp_path)
    report["content_validation_retry_precondition_rows"][0]["content_validation_retry_allowed"] = True

    with pytest.raises(SystemExit, match="content validation retry"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_rejects_content_validation_attempt_overclaim(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_validator()
    report = _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_report_for(tmp_path)
    report["content_validation_retry_precondition_rows"][0]["content_validation_attempted"] = True

    with pytest.raises(SystemExit, match="content validation"):
        check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_rejects_result_and_quality_overclaims(
    tmp_path: Path,
) -> None:
    check = _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_validator()
    for field, message in [
        ("completed_human_review_result", "completed human review"),
        ("completed_production_compositing_validation_result", "completed production compositing validation"),
        ("production_quality_approved", "production quality"),
        ("runtime_data_channel_receipt", "Data Channel"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_gate_is_wired_into_package_validation() -> None:
    assert "ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition.schema.json" in validator.REQUIRED_FILES
    assert "ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition.py" in validator.REQUIRED_FILES
    assert (
        "ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition.schema.json",
        "ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "mrg-ue-internal-composite-completed-result-artifact-content-validation-retry-precondition-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(
            validator,
            "check_ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_report",
            None,
        )
    )
    assert "check_ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition_report()" in inspect.getsource(
        validator.main
    )


def _ndc_impact_frame_reuse_manifest_validator():
    check = getattr(
        validator,
        "check_ue_ndc_impact_frame_reuse_manifest_report_data",
        None,
    )
    assert callable(check), "missing S36 NDC impact-frame reuse manifest validator"
    return check


def _ndc_impact_bridge_source_report(payload_count: int = 20) -> dict:
    payloads = []
    start_frame = 96
    for index in range(payload_count):
        payloads.append(
            {
                "payload_id": f"ndc_toon_impact_v1_hit_{index:03d}",
                "event_index": index,
                "frame": start_frame + (index // 4),
                "position": {"x": float(index), "y": 0.0, "z": 120.0},
                "normal": {"x": 0.0, "y": 0.0, "z": 1.0},
                "hit_class": "heavy",
                "palette": "cyan_gold",
                "intensity": 1.0,
                "source_operation_id": "op_ndc_impact",
            }
        )
    return {
        "exists": True,
        "path": "toon/ue_ndc_toon_impact_bridge.latest.json",
        "evidence_level": "ndc_listener_asset_written",
        "primitive_id": "ndc_toon_impact_v1",
        "operation_id": "op_ndc_impact",
        "shot_id": "shot_020",
        "target_sequence": "/Game/Amara/Toon/Sequencer/LS_Shot_020_Impact",
        "payload_count": payload_count,
        "expected_event_count": payload_count,
        "frame_range": {"start": start_frame, "end": 102},
        "channel_name": "NDC_ToonImpact",
        "payloads": payloads,
        "listener_asset_exists": True,
        "binding_manifest_written": True,
        "frames_rendered": 0,
        "runtime_data_channel_receipt": False,
        "visible_niagara": False,
        "final_toon_quality_verified": False,
    }


def _ndc_impact_frame_reuse_manifest_report_for(tmp_path: Path) -> dict:
    s35 = _flipbook_atlas_mrg_callback_manifest_report_for(tmp_path)
    s35_summary = s35["summary"]
    s18 = _ndc_impact_bridge_source_report()
    outputs_by_role_and_frame = {
        (item["layer_role"], item["frame_number"]): item
        for item in s35["output_records"]
    }
    assignments = []
    start_frame = s18["frame_range"]["start"]
    for payload in s18["payloads"]:
        frame_number = (payload["frame"] - start_frame) % 2
        beauty = outputs_by_role_and_frame[("beauty", frame_number)]
        debug = outputs_by_role_and_frame[("debug", frame_number)]
        assignments.append(
            {
                "payload_id": payload["payload_id"],
                "event_index": payload["event_index"],
                "payload_frame": payload["frame"],
                "source_operation_id": payload["source_operation_id"],
                "assigned_output_frame_number": frame_number,
                "assigned_output_hashes": {
                    "beauty": beauty["sha256"],
                    "debug": debug["sha256"],
                },
                "assigned_output_paths": {
                    "beauty": beauty["path"],
                    "debug": debug["path"],
                },
                "assignment_source": "s35_mrg_callback_manifest",
            }
        )

    return {
        "generated_at": "2026-06-08T00:00:00+00:00",
        "inside_unreal": False,
        "mode": "ndc_impact_frame_reuse_manifest_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "target_primitive_ids": [
            "ndc_toon_impact_v1",
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18,
            "s35_mrg_callback_manifest": {
                "exists": True,
                "path": "toon/ue_flipbook_atlas_mrg_callback_manifest.latest.json",
                "evidence_level": s35_summary["highest_evidence_level"],
                "callback_record_count": s35_summary["callback_record_count"],
                "frames_rendered": s35_summary["frames_rendered"],
                "mrq_frames_rendered": s35_summary["mrq_frames_rendered"],
                "mrq_job_count": s35_summary["mrq_job_count"],
                "output_hash_count": s35_summary["output_hash_count"],
                "unique_output_hash_count": s35_summary["unique_output_hash_count"],
                "output_total_bytes": s35_summary["output_total_bytes"],
                "new_frames_rendered": s35_summary["new_frames_rendered"],
                "mrq_executor_callback_manifest": s35_summary["mrq_executor_callback_manifest"],
                "movie_graph_callback_executed": s35_summary["movie_graph_callback_executed"],
                "render_layer_aov_output": s35_summary["render_layer_aov_output"],
                "mrg_aov_output": s35_summary["mrg_aov_output"],
                "runtime_data_channel_receipt": s35_summary["runtime_data_channel_receipt"],
                "visible_niagara": s35_summary["visible_niagara"],
                "final_toon_quality_verified": s35_summary["final_toon_quality_verified"],
            },
        },
        "impact_frame_manifest": {
            "contract_version": "toon-ndc-impact-frame-reuse-manifest-v1",
            "implementation_surface": "outside_unreal_manifest_over_existing_mrq_layers",
            "target_sequence": s18["target_sequence"],
            "channel_name": "NDC_ToonImpact",
            "payload_count": 20,
            "assigned_payload_count": 20,
            "source_callback_manifest": "s35_mrg_callback_manifest",
            "runtime_payload_write": False,
            "runtime_data_channel_receipt": False,
            "impact_frame_rendered": False,
            "reused_layer_output": True,
            "manifest_path": str(tmp_path / "s36_ndc_impact_frame_reuse_manifest.json"),
        },
        "payload_frame_assignments": assignments,
        "output_records": copy.deepcopy(s35["output_records"]),
        "summary": {
            "highest_evidence_level": "ndc_impact_frame_reuse_manifest_over_mrq_layers",
            "source_gate_count": 2,
            "payload_count": 20,
            "expected_event_count": 20,
            "assigned_payload_count": 20,
            "callback_record_count": 2,
            "layer_count": 2,
            "frames_rendered": 4,
            "mrq_frames_rendered": 4,
            "mrq_job_count": 2,
            "output_hash_count": 4,
            "unique_output_hash_count": 4,
            "output_total_bytes": s35_summary["output_total_bytes"],
            "new_frames_rendered": 0,
            "ndc_listener_asset_exists": True,
            "binding_manifest_written": True,
            "impact_frame_reuse_manifest": True,
            "runtime_payload_write": False,
            "runtime_data_channel_receipt": False,
            "mrq_executor_callback_manifest": True,
            "movie_graph_callback_executed": False,
            "render_layer_aov_output": True,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "boundary": (
                "NDC impact-frame reuse manifest over S18 payloads and S35/S34 "
                "MRQ layer outputs only; it does not prove runtime Data Channel "
                "writes, runtime Data Channel receipt, visible Niagara, true "
                "Movie Render Graph callback execution, MRG AOV output, production "
                "compositing quality, or final toon quality."
            ),
            "primary_blocker": None,
        },
        "remaining_gates": [
            "Execute runtime Data Channel writes and listener receipt counters.",
            "Render a true Data Channel impact frame through MRQ/MRG.",
        ],
    }


def test_ndc_impact_frame_reuse_manifest_accepts_payload_assignments(
    tmp_path: Path,
) -> None:
    check = _ndc_impact_frame_reuse_manifest_validator()
    check(_ndc_impact_frame_reuse_manifest_report_for(tmp_path))


def test_ndc_impact_frame_reuse_manifest_rejects_assignment_count_mismatch(
    tmp_path: Path,
) -> None:
    check = _ndc_impact_frame_reuse_manifest_validator()
    report = _ndc_impact_frame_reuse_manifest_report_for(tmp_path)
    report["summary"]["assigned_payload_count"] += 1

    with pytest.raises(SystemExit, match="assigned payload"):
        check(report)


def test_ndc_impact_frame_reuse_manifest_rejects_runtime_overclaims(
    tmp_path: Path,
) -> None:
    check = _ndc_impact_frame_reuse_manifest_validator()
    for field, message in [
        ("runtime_payload_write", "runtime Data Channel write"),
        ("runtime_data_channel_receipt", "Data Channel receipt"),
        ("impact_frame_rendered", "impact frame"),
    ]:
        report = _ndc_impact_frame_reuse_manifest_report_for(tmp_path)
        report["impact_frame_manifest"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_ndc_impact_frame_reuse_manifest_rejects_assignment_hash_mismatch(
    tmp_path: Path,
) -> None:
    check = _ndc_impact_frame_reuse_manifest_validator()
    report = _ndc_impact_frame_reuse_manifest_report_for(tmp_path)
    report["payload_frame_assignments"][0]["assigned_output_hashes"]["beauty"] = "f" * 64

    with pytest.raises(SystemExit, match="assignment hash"):
        check(report)


def test_ndc_impact_frame_reuse_manifest_gate_is_wired_into_package_validation() -> None:
    assert "ue_ndc_impact_frame_reuse_manifest.schema.json" in validator.REQUIRED_FILES
    assert "ue_ndc_impact_frame_reuse_manifest.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_ndc_impact_frame_reuse_manifest.py" in validator.REQUIRED_FILES
    assert (
        "ue_ndc_impact_frame_reuse_manifest.schema.json",
        "ue_ndc_impact_frame_reuse_manifest.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "ndc-impact-frame-reuse-manifest-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_ndc_impact_frame_reuse_manifest_report", None)
    )
    assert "check_ue_ndc_impact_frame_reuse_manifest_report()" in inspect.getsource(
        validator.main
    )


def _ndc_runtime_write_receipt_probe_validator():
    check = getattr(
        validator,
        "check_ue_ndc_runtime_write_receipt_probe_report_data",
        None,
    )
    assert callable(check), "missing S37 NDC runtime write/read receipt probe validator"
    return check


def _ndc_runtime_write_receipt_probe_report_for(tmp_path: Path) -> dict:
    s18 = _ndc_impact_bridge_source_report()
    s36 = _ndc_impact_frame_reuse_manifest_report_for(tmp_path)
    s36_summary = s36["summary"]
    blocker = (
        "Unreal Python did not expose a callable NiagaraDataChannelSearchParameters "
        "constructor compatible with WriteToNiagaraDataChannel."
    )
    return {
        "generated_at": "2026-06-08T00:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0-test",
        "project": {
            "project_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/",
            "project_content_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/Content/",
            "project_saved_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/Saved/",
        },
        "mode": "ndc_runtime_write_receipt_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18,
            "s36_ndc_impact_frame_reuse_manifest": {
                "exists": True,
                "path": "toon/ue_ndc_impact_frame_reuse_manifest.latest.json",
                "evidence_level": s36_summary["highest_evidence_level"],
                "payload_count": s36_summary["payload_count"],
                "assigned_payload_count": s36_summary["assigned_payload_count"],
                "frames_rendered": s36_summary["frames_rendered"],
                "new_frames_rendered": s36_summary["new_frames_rendered"],
                "impact_frame_reuse_manifest": s36_summary["impact_frame_reuse_manifest"],
                "runtime_payload_write": s36_summary["runtime_payload_write"],
                "runtime_data_channel_receipt": s36_summary["runtime_data_channel_receipt"],
                "impact_frame_rendered": s36_summary.get("impact_frame_rendered", False),
                "render_layer_aov_output": s36_summary["render_layer_aov_output"],
                "mrg_aov_output": s36_summary["mrg_aov_output"],
                "visible_niagara": s36_summary["visible_niagara"],
                "final_toon_quality_verified": s36_summary["final_toon_quality_verified"],
            },
        },
        "target": {
            "primitive_id": "ndc_toon_impact_v1",
            "operation_id": "op_ndc_impact",
            "shot_id": "shot_020",
            "target_sequence": "/Game/Amara/Toon/Sequencer/LS_Shot_020_Impact",
            "channel_name": "NDC_ToonImpact",
            "channel_asset_path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact",
            "payload_count": 20,
            "expected_event_count": 20,
        },
        "api_surface": {
            "classes": {
                "NiagaraDataChannelAsset": True,
                "NiagaraDataChannel": True,
                "NiagaraDataChannelHandler": True,
                "NiagaraDataChannelReader": True,
                "NiagaraDataChannelWriter": True,
            },
            "structs": {
                "NiagaraDataChannelSearchParameters": False,
                "NDCAccessContextInst": False,
            },
            "libraries": {
                "NiagaraDataChannelLibrary": True,
            },
            "methods": {
                "NiagaraDataChannelLibrary.write_to_niagara_data_channel": True,
                "NiagaraDataChannelLibrary.read_from_niagara_data_channel": True,
                "NiagaraDataChannelLibrary.get_data_channel_element_count": True,
                "NiagaraDataChannelWriter.write_position": True,
                "NiagaraDataChannelWriter.write_float": True,
                "NiagaraDataChannelWriter.write_int": True,
                "NiagaraDataChannelWriter.num": True,
            },
            "callable_method_count": 7,
        },
        "runtime_probe": {
            "contract_version": "toon-ndc-runtime-write-receipt-probe-v1",
            "implementation_surface": "unreal_python_runtime_ndc_library_call_surface",
            "channel_name": "NDC_ToonImpact",
            "channel_asset_path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact",
            "channel_asset_exists": True,
            "channel_asset_class": "NiagaraDataChannelAsset",
            "payloads_selected": 20,
            "search_parameters_created": False,
            "runtime_payload_write_attempted": True,
            "runtime_writer_created": False,
            "runtime_payload_write_succeeded": False,
            "runtime_read_attempted": True,
            "runtime_data_channel_read_count": None,
            "runtime_data_channel_receipt": False,
            "impact_frame_rendered": False,
            "call_attempts": [
                {
                    "call": "unreal.NiagaraDataChannelSearchParameters()",
                    "status": "blocked",
                    "result": None,
                    "error": blocker,
                },
                {
                    "call": "unreal.NiagaraDataChannelLibrary.write_to_niagara_data_channel",
                    "status": "blocked",
                    "result": None,
                    "error": blocker,
                },
            ],
            "blockers": [blocker],
        },
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": "ndc_runtime_write_read_surface_blocked",
            "source_gate_count": 2,
            "payload_count": 20,
            "expected_event_count": 20,
            "channel_asset_exists": True,
            "runtime_payload_write_attempted": True,
            "runtime_writer_created": False,
            "runtime_payload_write_succeeded": False,
            "runtime_read_attempted": True,
            "runtime_data_channel_read_count": None,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "render_layer_aov_output": True,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": blocker,
            "boundary": (
                "NDC runtime write/read surface probe only; it records Unreal "
                "Python Data Channel method discovery and attempted writer/read "
                "calls. It does not prove runtime Data Channel receipt, impact "
                "frame render, visible Niagara, MRG AOV output, production "
                "compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Expose or construct a valid Niagara Data Channel access context in Python.",
            "Prove runtime Data Channel receipt with a positive read count or payload validation.",
            "Render a true Data Channel impact frame through MRQ/MRG.",
        ],
    }


def test_ndc_runtime_write_receipt_probe_accepts_blocked_runtime_surface(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_write_receipt_probe_validator()
    check(_ndc_runtime_write_receipt_probe_report_for(tmp_path))


def test_ndc_runtime_write_receipt_probe_rejects_receipt_without_read_proof(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_write_receipt_probe_validator()
    report = _ndc_runtime_write_receipt_probe_report_for(tmp_path)
    report["runtime_probe"]["runtime_data_channel_receipt"] = True
    report["summary"]["runtime_data_channel_receipt"] = True

    with pytest.raises(SystemExit, match="receipt"):
        check(report)


def test_ndc_runtime_write_receipt_probe_rejects_missing_blocker_when_no_receipt(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_write_receipt_probe_validator()
    report = _ndc_runtime_write_receipt_probe_report_for(tmp_path)
    report["runtime_probe"]["blockers"] = []
    report["summary"]["primary_blocker"] = None

    with pytest.raises(SystemExit, match="blocker"):
        check(report)


def test_ndc_runtime_write_receipt_probe_rejects_visual_overclaims(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_write_receipt_probe_validator()
    for field, message in [
        ("impact_frame_rendered", "impact frame"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _ndc_runtime_write_receipt_probe_report_for(tmp_path)
        if field in report["runtime_probe"]:
            report["runtime_probe"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_ndc_runtime_write_receipt_probe_gate_is_wired_into_package_validation() -> None:
    assert "ue_ndc_runtime_write_receipt_probe.schema.json" in validator.REQUIRED_FILES
    assert "ue_ndc_runtime_write_receipt_probe.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_ndc_runtime_write_receipt.py" in validator.REQUIRED_FILES
    assert (
        "ue_ndc_runtime_write_receipt_probe.schema.json",
        "ue_ndc_runtime_write_receipt_probe.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "ndc-runtime-write-receipt-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_ndc_runtime_write_receipt_probe_report", None)
    )
    assert "check_ue_ndc_runtime_write_receipt_probe_report()" in inspect.getsource(
        validator.main
    )


def _ndc_runtime_context_diagnostics_validator():
    check = getattr(
        validator,
        "check_ue_ndc_runtime_context_diagnostics_report_data",
        None,
    )
    assert callable(check), "missing S38 NDC runtime context diagnostics validator"
    return check


def _ndc_runtime_context_diagnostics_report_for(tmp_path: Path) -> dict:
    s18 = _ndc_impact_bridge_source_report()
    s37 = _ndc_runtime_write_receipt_probe_report_for(tmp_path)
    s37_summary = s37["summary"]
    return {
        "generated_at": "2026-06-08T00:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0-test",
        "project": {
            "project_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/",
            "project_content_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/Content/",
            "project_saved_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/Saved/",
        },
        "mode": "ndc_runtime_context_diagnostics_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18,
            "s37_ndc_runtime_write_receipt_probe": {
                "exists": True,
                "path": "toon/ue_ndc_runtime_write_receipt_probe.latest.json",
                "evidence_level": s37_summary["highest_evidence_level"],
                "payload_count": s37_summary["payload_count"],
                "expected_event_count": s37_summary["expected_event_count"],
                "channel_asset_exists": s37_summary["channel_asset_exists"],
                "runtime_payload_write_attempted": s37_summary[
                    "runtime_payload_write_attempted"
                ],
                "runtime_writer_created": s37_summary["runtime_writer_created"],
                "runtime_payload_write_succeeded": s37_summary[
                    "runtime_payload_write_succeeded"
                ],
                "runtime_read_attempted": s37_summary["runtime_read_attempted"],
                "runtime_data_channel_read_count": s37_summary[
                    "runtime_data_channel_read_count"
                ],
                "runtime_data_channel_receipt": s37_summary[
                    "runtime_data_channel_receipt"
                ],
                "frames_rendered": s37_summary["frames_rendered"],
                "impact_frame_rendered": s37_summary["impact_frame_rendered"],
                "primary_blocker": s37_summary["primary_blocker"],
            },
        },
        "target": {
            "primitive_id": "ndc_toon_impact_v1",
            "operation_id": "op_ndc_impact",
            "shot_id": "shot_020",
            "target_sequence": "/Game/Amara/Toon/Sequencer/LS_Shot_020_Impact",
            "channel_name": "NDC_ToonImpact",
            "channel_asset_path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact",
            "payload_count": 20,
            "expected_event_count": 20,
        },
        "method_diagnostics": [
            {
                "owner": "NiagaraDataChannelLibrary",
                "method": "write_to_niagara_data_channel",
                "exists": True,
                "callable": True,
                "doc": "write_to_niagara_data_channel(world_context_object, channel, search_parameters, count, visible_to_game, visible_to_cpu, visible_to_gpu, debug_source) -> NiagaraDataChannelWriter",
                "signature_status": "unavailable",
                "signature": None,
                "signature_error": "ValueError: no signature found",
            },
            {
                "owner": "NiagaraDataChannelLibrary",
                "method": "get_data_channel_element_count",
                "exists": True,
                "callable": True,
                "doc": "get_data_channel_element_count(world_context_object, channel, search_parameters, visible_to_game) -> int",
                "signature_status": "unavailable",
                "signature": None,
                "signature_error": "ValueError: no signature found",
            },
        ],
        "struct_diagnostics": [
            {
                "struct_name": "NiagaraDataChannelSearchParameters",
                "exists": True,
                "constructed": True,
                "class_name": "NiagaraDataChannelSearchParameters",
                "doc": "Search parameters for Niagara Data Channel access.",
                "property_probes": [
                    {
                        "property": "search_location",
                        "status": "missing",
                        "value": None,
                        "error": "property not exposed",
                    }
                ],
                "public_member_count": 4,
            },
            {
                "struct_name": "NDCAccessContextInst",
                "exists": True,
                "constructed": True,
                "class_name": "NDCAccessContextInst",
                "doc": "Runtime access context instance.",
                "property_probes": [
                    {
                        "property": "data_channel",
                        "status": "missing",
                        "value": None,
                        "error": "property not exposed",
                    }
                ],
                "public_member_count": 2,
            },
        ],
        "asset_diagnostics": {
            "asset_path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact",
            "asset_exists": True,
            "asset_class": "NiagaraDataChannelAsset",
            "path_name": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact.NDC_ToonImpact",
            "public_member_count": 8,
            "property_probes": [
                {
                    "property": "data_channel",
                    "status": "missing",
                    "value": None,
                    "error": "property not exposed",
                },
                {
                    "property": "data_layout",
                    "status": "missing",
                    "value": None,
                    "error": "property not exposed",
                },
            ],
            "layout_signal_count": 0,
        },
        "summary": {
            "highest_evidence_level": "ndc_runtime_context_diagnostics_no_receipt",
            "source_gate_count": 2,
            "payload_count": 20,
            "expected_event_count": 20,
            "method_diagnostic_count": 2,
            "struct_diagnostic_count": 2,
            "asset_property_probe_count": 2,
            "layout_signal_count": 0,
            "runtime_payload_write_attempted": False,
            "runtime_writer_created": False,
            "runtime_payload_write_succeeded": False,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": (
                "S38 found callable NDC methods and context structs, but no "
                "positive asset layout signal or receipt proof."
            ),
            "boundary": (
                "NDC runtime context diagnostics only; it records method "
                "docstrings, context struct probes, and asset layout probes. "
                "It does not prove runtime Data Channel receipt, payload write "
                "success, impact frame render, visible Niagara, MRG AOV output, "
                "production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Identify the exact NDC asset layout or context property required by the writer.",
            "Create a writer and prove receipt with positive read-count evidence.",
        ],
    }


def test_ndc_runtime_context_diagnostics_accepts_no_receipt_diagnostics(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_context_diagnostics_validator()
    check(_ndc_runtime_context_diagnostics_report_for(tmp_path))


def test_ndc_runtime_context_diagnostics_rejects_s37_receipt_overclaim(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_context_diagnostics_validator()
    report = _ndc_runtime_context_diagnostics_report_for(tmp_path)
    report["source_reports"]["s37_ndc_runtime_write_receipt_probe"][
        "runtime_data_channel_receipt"
    ] = True

    with pytest.raises(SystemExit, match="S37.*receipt"):
        check(report)


def test_ndc_runtime_context_diagnostics_rejects_missing_write_method_doc(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_context_diagnostics_validator()
    report = _ndc_runtime_context_diagnostics_report_for(tmp_path)
    report["method_diagnostics"] = [
        item
        for item in report["method_diagnostics"]
        if item["method"] != "write_to_niagara_data_channel"
    ]
    report["summary"]["method_diagnostic_count"] = len(report["method_diagnostics"])

    with pytest.raises(SystemExit, match="write_to_niagara_data_channel"):
        check(report)


def test_ndc_runtime_context_diagnostics_rejects_missing_asset_layout_probe(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_context_diagnostics_validator()
    report = _ndc_runtime_context_diagnostics_report_for(tmp_path)
    report["asset_diagnostics"]["property_probes"] = []
    report["summary"]["asset_property_probe_count"] = 0

    with pytest.raises(SystemExit, match="asset.*probe"):
        check(report)


def test_ndc_runtime_context_diagnostics_rejects_visual_overclaims(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_context_diagnostics_validator()
    for field, message in [
        ("runtime_data_channel_receipt", "receipt"),
        ("impact_frame_rendered", "impact frame"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _ndc_runtime_context_diagnostics_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_ndc_runtime_context_diagnostics_gate_is_wired_into_package_validation() -> None:
    assert "ue_ndc_runtime_context_diagnostics.schema.json" in validator.REQUIRED_FILES
    assert "ue_ndc_runtime_context_diagnostics.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_ndc_runtime_context_diagnostics.py" in validator.REQUIRED_FILES
    assert (
        "ue_ndc_runtime_context_diagnostics.schema.json",
        "ue_ndc_runtime_context_diagnostics.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "ndc-runtime-context-diagnostics-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_ndc_runtime_context_diagnostics_report", None)
    )
    assert "check_ue_ndc_runtime_context_diagnostics_report()" in inspect.getsource(
        validator.main
    )


def _ndc_runtime_layout_reference_probe_validator():
    check = getattr(
        validator,
        "check_ue_ndc_runtime_layout_reference_probe_report_data",
        None,
    )
    assert callable(check), "missing S39 NDC runtime layout/reference validator"
    return check


def _s37_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_ndc_runtime_write_receipt_probe.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": summary["payload_count"],
        "expected_event_count": summary["expected_event_count"],
        "channel_asset_exists": summary["channel_asset_exists"],
        "runtime_payload_write_attempted": summary["runtime_payload_write_attempted"],
        "runtime_writer_created": summary["runtime_writer_created"],
        "runtime_payload_write_succeeded": summary["runtime_payload_write_succeeded"],
        "runtime_read_attempted": summary["runtime_read_attempted"],
        "runtime_data_channel_read_count": summary["runtime_data_channel_read_count"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "frames_rendered": summary["frames_rendered"],
        "impact_frame_rendered": summary["impact_frame_rendered"],
        "primary_blocker": summary["primary_blocker"],
    }


def _s38_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_ndc_runtime_context_diagnostics.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": summary["payload_count"],
        "expected_event_count": summary["expected_event_count"],
        "method_diagnostic_count": summary["method_diagnostic_count"],
        "struct_diagnostic_count": summary["struct_diagnostic_count"],
        "asset_property_probe_count": summary["asset_property_probe_count"],
        "layout_signal_count": summary["layout_signal_count"],
        "runtime_payload_write_attempted": summary["runtime_payload_write_attempted"],
        "runtime_writer_created": summary["runtime_writer_created"],
        "runtime_payload_write_succeeded": summary["runtime_payload_write_succeeded"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "frames_rendered": summary["frames_rendered"],
        "impact_frame_rendered": summary["impact_frame_rendered"],
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def _ndc_runtime_layout_reference_probe_report_for(tmp_path: Path) -> dict:
    s18 = _ndc_impact_bridge_source_report()
    s37 = _ndc_runtime_write_receipt_probe_report_for(tmp_path)
    s38 = _ndc_runtime_context_diagnostics_report_for(tmp_path)
    return {
        "generated_at": "2026-06-08T00:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0-test",
        "project": {
            "project_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/",
            "project_content_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/Content/",
            "project_saved_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/Saved/",
        },
        "mode": "ndc_runtime_layout_reference_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18,
            "s37_ndc_runtime_write_receipt_probe": _s37_source_entry_from_report(s37),
            "s38_ndc_runtime_context_diagnostics": _s38_source_entry_from_report(s38),
        },
        "target": {
            "primitive_id": "ndc_toon_impact_v1",
            "operation_id": "op_ndc_impact",
            "shot_id": "shot_020",
            "target_sequence": "/Game/Amara/Toon/Sequencer/LS_Shot_020_Impact",
            "channel_name": "NDC_ToonImpact",
            "channel_asset_path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact",
            "payload_count": 20,
            "expected_event_count": 20,
        },
        "reference_probe": {
            "contract_version": "toon-ndc-runtime-layout-reference-probe-v1",
            "implementation_surface": "unreal_python_ndc_reference_context_assignment",
            "channel_name": "NDC_ToonImpact",
            "channel_asset_path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact",
            "channel_asset_exists": True,
            "channel_asset_class": "NiagaraDataChannelAsset",
            "search_parameters_created": True,
            "access_context_created": True,
            "data_channel_reference_created": True,
            "reference_attempts": [
                {
                    "attempt_id": "reference_data_channel",
                    "target_object": "NiagaraDataChannelReference",
                    "property": "data_channel",
                    "operation": "set_editor_property",
                    "status": "succeeded",
                    "value": {
                        "type": "NiagaraDataChannelAsset",
                        "path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact.NDC_ToonImpact",
                    },
                    "error": None,
                },
                {
                    "attempt_id": "reference_custom_access_context",
                    "target_object": "NiagaraDataChannelReference",
                    "property": "custom_access_context",
                    "operation": "set_editor_property",
                    "status": "succeeded",
                    "value": True,
                    "error": None,
                },
                {
                    "attempt_id": "reference_access_context",
                    "target_object": "NiagaraDataChannelReference",
                    "property": "access_context",
                    "operation": "set_editor_property",
                    "status": "succeeded",
                    "value": {"type": "NDCAccessContextInst", "path": None},
                    "error": None,
                },
            ],
            "search_parameter_attempts": [
                {
                    "attempt_id": "search_location",
                    "target_object": "NiagaraDataChannelSearchParameters",
                    "property": "location",
                    "operation": "set_editor_property",
                    "status": "succeeded",
                    "value": {"x": 0.0, "y": 0.0, "z": 120.0},
                    "error": None,
                },
                {
                    "attempt_id": "search_override_location",
                    "target_object": "NiagaraDataChannelSearchParameters",
                    "property": "override_location",
                    "operation": "set_editor_property",
                    "status": "succeeded",
                    "value": True,
                    "error": None,
                },
            ],
            "asset_property_reads": [
                {
                    "property": "data_channel",
                    "status": "found",
                    "value": None,
                    "error": None,
                }
            ],
            "layout_reference_configured": True,
            "writer_creation_attempted": True,
            "writer_count_requested": 0,
            "runtime_writer_created": False,
            "runtime_writer_num": None,
            "runtime_payload_write_attempted": False,
            "runtime_payload_write_succeeded": False,
            "runtime_read_attempted": False,
            "runtime_data_channel_read_count": None,
            "runtime_data_channel_receipt": False,
            "impact_frame_rendered": False,
            "call_attempts": [
                {
                    "call": "unreal.NiagaraDataChannelLibrary.write_to_niagara_data_channel",
                    "status": "failed",
                    "result": None,
                    "error": "returned None",
                }
            ],
            "blockers": [
                "unreal.NiagaraDataChannelLibrary.write_to_niagara_data_channel: returned None"
            ],
        },
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": "ndc_runtime_layout_reference_configured_no_writer",
            "source_gate_count": 3,
            "payload_count": 20,
            "expected_event_count": 20,
            "reference_attempt_count": 3,
            "search_parameter_attempt_count": 2,
            "asset_property_read_count": 1,
            "layout_reference_configured": True,
            "writer_creation_attempted": True,
            "writer_count_requested": 0,
            "runtime_writer_created": False,
            "runtime_payload_write_attempted": False,
            "runtime_payload_write_succeeded": False,
            "runtime_read_attempted": False,
            "runtime_data_channel_read_count": None,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": (
                "S39 configured NDC reference/search inputs but zero-count "
                "writer allocation still returned None."
            ),
            "boundary": (
                "NDC runtime layout/reference probe only; it records reference "
                "and search context assignment attempts plus optional zero-count "
                "writer allocation. It does not prove runtime Data Channel "
                "receipt, payload write success, impact frame render, visible "
                "Niagara, MRG AOV output, production compositing quality, or "
                "final toon quality."
            ),
        },
        "remaining_gates": [
            "Find why the configured reference/search context still does not allocate a writer.",
            "Attempt payload writes only after a non-null writer allocation is proven.",
        ],
    }


def test_ndc_runtime_layout_reference_probe_accepts_configured_no_writer(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_layout_reference_probe_validator()
    check(_ndc_runtime_layout_reference_probe_report_for(tmp_path))


def test_ndc_runtime_layout_reference_probe_rejects_missing_s38_source(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_layout_reference_probe_validator()
    report = _ndc_runtime_layout_reference_probe_report_for(tmp_path)
    del report["source_reports"]["s38_ndc_runtime_context_diagnostics"]

    with pytest.raises(SystemExit, match="S38"):
        check(report)


def test_ndc_runtime_layout_reference_probe_rejects_missing_reference_attempts(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_layout_reference_probe_validator()
    report = _ndc_runtime_layout_reference_probe_report_for(tmp_path)
    report["reference_probe"]["reference_attempts"] = []
    report["summary"]["reference_attempt_count"] = 0

    with pytest.raises(SystemExit, match="reference.*attempt"):
        check(report)


def test_ndc_runtime_layout_reference_probe_rejects_payload_or_visual_overclaims(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_layout_reference_probe_validator()
    for field, message in [
        ("runtime_payload_write_attempted", "payload write"),
        ("runtime_data_channel_receipt", "receipt"),
        ("impact_frame_rendered", "impact frame"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _ndc_runtime_layout_reference_probe_report_for(tmp_path)
        if field in report["reference_probe"]:
            report["reference_probe"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_ndc_runtime_layout_reference_probe_gate_is_wired_into_validation() -> None:
    assert "ue_ndc_runtime_layout_reference_probe.schema.json" in validator.REQUIRED_FILES
    assert "ue_ndc_runtime_layout_reference_probe.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_ndc_runtime_layout_reference.py" in validator.REQUIRED_FILES
    assert (
        "ue_ndc_runtime_layout_reference_probe.schema.json",
        "ue_ndc_runtime_layout_reference_probe.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "ndc-runtime-layout-reference-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_ndc_runtime_layout_reference_probe_report", None)
    )
    assert "check_ue_ndc_runtime_layout_reference_probe_report()" in inspect.getsource(
        validator.main
    )


def _ndc_runtime_asset_internals_probe_validator():
    check = getattr(
        validator,
        "check_ue_ndc_runtime_asset_internals_probe_report_data",
        None,
    )
    assert callable(check), "missing S40 NDC runtime asset-internals validator"
    return check


def _s39_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_ndc_runtime_layout_reference_probe.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": summary["payload_count"],
        "expected_event_count": summary["expected_event_count"],
        "reference_attempt_count": summary["reference_attempt_count"],
        "search_parameter_attempt_count": summary["search_parameter_attempt_count"],
        "asset_property_read_count": summary["asset_property_read_count"],
        "layout_reference_configured": summary["layout_reference_configured"],
        "writer_creation_attempted": summary["writer_creation_attempted"],
        "writer_count_requested": summary["writer_count_requested"],
        "runtime_writer_created": summary["runtime_writer_created"],
        "runtime_payload_write_attempted": summary["runtime_payload_write_attempted"],
        "runtime_payload_write_succeeded": summary["runtime_payload_write_succeeded"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "frames_rendered": summary["frames_rendered"],
        "impact_frame_rendered": summary["impact_frame_rendered"],
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def _ndc_runtime_asset_internals_probe_report_for(tmp_path: Path) -> dict:
    s18 = _ndc_impact_bridge_source_report()
    s37 = _ndc_runtime_write_receipt_probe_report_for(tmp_path)
    s38 = _ndc_runtime_context_diagnostics_report_for(tmp_path)
    s39 = _ndc_runtime_layout_reference_probe_report_for(tmp_path)
    return {
        "generated_at": "2026-06-08T00:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0-test",
        "project": {
            "project_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/",
            "project_content_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/Content/",
            "project_saved_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/Saved/",
        },
        "mode": "ndc_runtime_asset_internals_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18,
            "s37_ndc_runtime_write_receipt_probe": _s37_source_entry_from_report(s37),
            "s38_ndc_runtime_context_diagnostics": _s38_source_entry_from_report(s38),
            "s39_ndc_runtime_layout_reference_probe": _s39_source_entry_from_report(s39),
        },
        "target": {
            "primitive_id": "ndc_toon_impact_v1",
            "operation_id": "op_ndc_impact",
            "shot_id": "shot_020",
            "target_sequence": "/Game/Amara/Toon/Sequencer/LS_Shot_020_Impact",
            "channel_name": "NDC_ToonImpact",
            "channel_asset_path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact",
            "payload_count": 20,
            "expected_event_count": 20,
        },
        "asset_internal_probe": {
            "contract_version": "toon-ndc-runtime-asset-internals-probe-v1",
            "implementation_surface": "unreal_python_ndc_asset_internal_introspection",
            "channel_name": "NDC_ToonImpact",
            "channel_asset_path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact",
            "channel_asset_exists": True,
            "channel_asset_class": "NiagaraDataChannelAsset",
            "unreal_symbol_scan": [
                {
                    "name": "NiagaraDataChannelAsset",
                    "status": "found",
                    "kind": "class",
                    "class_name": "type",
                    "public_member_count": 12,
                },
                {
                    "name": "NiagaraDataChannelHandler",
                    "status": "missing",
                    "kind": "missing",
                    "class_name": None,
                    "public_member_count": 0,
                },
            ],
            "class_probes": [
                {
                    "class_name": "NiagaraDataChannelAsset",
                    "status": "found",
                    "construct_attempted": False,
                    "instance_created": False,
                    "public_member_count": 12,
                    "interesting_member_count": 1,
                    "interesting_members": [
                        {"name": "get_class", "kind": "callable", "value": None}
                    ],
                    "error": None,
                },
                {
                    "class_name": "NiagaraDataChannelHandler",
                    "status": "missing",
                    "construct_attempted": False,
                    "instance_created": False,
                    "public_member_count": 0,
                    "interesting_member_count": 0,
                    "interesting_members": [],
                    "error": "symbol not exposed",
                },
            ],
            "asset_property_probes": [
                {
                    "property": "data_channel",
                    "status": "found",
                    "value": None,
                    "positive_signal": False,
                    "error": None,
                },
                {
                    "property": "handler",
                    "status": "missing",
                    "value": None,
                    "positive_signal": False,
                    "error": "property missing",
                },
            ],
            "asset_member_probes": [
                {
                    "name": "get_class",
                    "kind": "callable",
                    "value": None,
                    "positive_signal": False,
                },
                {
                    "name": "data_channel",
                    "kind": "value",
                    "value": None,
                    "positive_signal": False,
                },
            ],
            "asset_registry_tags": [
                {
                    "tag": "NativeClass",
                    "status": "found",
                    "value": "/Script/Niagara.NiagaraDataChannelAsset",
                    "positive_signal": True,
                }
            ],
            "handler_surface_detected": False,
            "data_channel_internal_object_detected": False,
            "runtime_payload_write_attempted": False,
            "runtime_payload_write_succeeded": False,
            "runtime_read_attempted": False,
            "runtime_data_channel_read_count": None,
            "runtime_data_channel_receipt": False,
            "impact_frame_rendered": False,
            "blockers": [
                "No Python-visible NDC handler/internal data-channel object was detected."
            ],
        },
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": "ndc_runtime_asset_internals_no_handler_surface",
            "source_gate_count": 4,
            "payload_count": 20,
            "expected_event_count": 20,
            "unreal_symbol_count": 2,
            "class_probe_count": 2,
            "asset_property_probe_count": 2,
            "asset_member_probe_count": 2,
            "asset_registry_tag_count": 1,
            "handler_surface_detected": False,
            "data_channel_internal_object_detected": False,
            "runtime_payload_write_attempted": False,
            "runtime_payload_write_succeeded": False,
            "runtime_read_attempted": False,
            "runtime_data_channel_read_count": None,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": (
                "S40 inspected NDC asset internals and found no Python-visible "
                "handler/internal data-channel object."
            ),
            "boundary": (
                "NDC runtime asset-internals probe only; it records Python-visible "
                "symbol, class, asset property, asset member, and asset registry "
                "signals. It does not prove runtime Data Channel receipt, payload "
                "write success, impact frame render, visible Niagara, MRG AOV "
                "output, production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Find a Python-visible handler/internal data-channel object or switch to a non-legacy runtime path.",
            "Attempt payload writes only after writer allocation is proven with a valid runtime path.",
        ],
    }


def test_ndc_runtime_asset_internals_probe_accepts_no_handler_surface(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_asset_internals_probe_validator()
    check(_ndc_runtime_asset_internals_probe_report_for(tmp_path))


def test_ndc_runtime_asset_internals_probe_rejects_missing_s39_source(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_asset_internals_probe_validator()
    report = _ndc_runtime_asset_internals_probe_report_for(tmp_path)
    del report["source_reports"]["s39_ndc_runtime_layout_reference_probe"]

    with pytest.raises(SystemExit, match="S39"):
        check(report)


def test_ndc_runtime_asset_internals_probe_rejects_missing_handler_property_probe(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_asset_internals_probe_validator()
    report = _ndc_runtime_asset_internals_probe_report_for(tmp_path)
    report["asset_internal_probe"]["asset_property_probes"] = [
        item
        for item in report["asset_internal_probe"]["asset_property_probes"]
        if item["property"] != "handler"
    ]
    report["summary"]["asset_property_probe_count"] = 1

    with pytest.raises(SystemExit, match="handler"):
        check(report)


def test_ndc_runtime_asset_internals_probe_rejects_payload_or_visual_overclaims(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_asset_internals_probe_validator()
    for field, message in [
        ("runtime_payload_write_attempted", "payload write"),
        ("runtime_data_channel_receipt", "receipt"),
        ("impact_frame_rendered", "impact frame"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _ndc_runtime_asset_internals_probe_report_for(tmp_path)
        if field in report["asset_internal_probe"]:
            report["asset_internal_probe"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_ndc_runtime_asset_internals_probe_gate_is_wired_into_validation() -> None:
    assert "ue_ndc_runtime_asset_internals_probe.schema.json" in validator.REQUIRED_FILES
    assert "ue_ndc_runtime_asset_internals_probe.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_ndc_runtime_asset_internals.py" in validator.REQUIRED_FILES
    assert (
        "ue_ndc_runtime_asset_internals_probe.schema.json",
        "ue_ndc_runtime_asset_internals_probe.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "ndc-runtime-asset-internals-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_ndc_runtime_asset_internals_probe_report", None)
    )
    assert "check_ue_ndc_runtime_asset_internals_probe_report()" in inspect.getsource(
        validator.main
    )


def _ndc_runtime_handler_context_probe_validator():
    check = getattr(
        validator,
        "check_ue_ndc_runtime_handler_context_probe_report_data",
        None,
    )
    assert callable(check), "missing S41 NDC runtime handler/context validator"
    return check


def _s40_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_ndc_runtime_asset_internals_probe.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": summary["payload_count"],
        "expected_event_count": summary["expected_event_count"],
        "unreal_symbol_count": summary["unreal_symbol_count"],
        "class_probe_count": summary["class_probe_count"],
        "asset_property_probe_count": summary["asset_property_probe_count"],
        "asset_member_probe_count": summary["asset_member_probe_count"],
        "asset_registry_tag_count": summary["asset_registry_tag_count"],
        "handler_surface_detected": summary["handler_surface_detected"],
        "data_channel_internal_object_detected": summary["data_channel_internal_object_detected"],
        "runtime_payload_write_attempted": summary["runtime_payload_write_attempted"],
        "runtime_payload_write_succeeded": summary["runtime_payload_write_succeeded"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "frames_rendered": summary["frames_rendered"],
        "impact_frame_rendered": summary["impact_frame_rendered"],
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def _ndc_runtime_handler_context_probe_report_for(tmp_path: Path) -> dict:
    s18 = _ndc_impact_bridge_source_report()
    s37 = _ndc_runtime_write_receipt_probe_report_for(tmp_path)
    s38 = _ndc_runtime_context_diagnostics_report_for(tmp_path)
    s39 = _ndc_runtime_layout_reference_probe_report_for(tmp_path)
    s40 = _ndc_runtime_asset_internals_probe_report_for(tmp_path)
    s40["summary"]["highest_evidence_level"] = "ndc_runtime_asset_internals_handler_surface_detected"
    s40["summary"]["handler_surface_detected"] = True
    s40["summary"]["primary_diagnostic"] = (
        "S40 found a Python-visible handler surface; the next gate must verify "
        "whether that handler can produce writer allocation."
    )
    return {
        "generated_at": "2026-06-08T00:00:00+00:00",
        "inside_unreal": True,
        "engine_version": "5.8.0-test",
        "project": {
            "project_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/",
            "project_content_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/Content/",
            "project_saved_dir": "D:/workspace/ue5-niagara/amara-research/UE58McpProbe/Saved/",
        },
        "mode": "ndc_runtime_handler_context_probe",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18,
            "s37_ndc_runtime_write_receipt_probe": _s37_source_entry_from_report(s37),
            "s38_ndc_runtime_context_diagnostics": _s38_source_entry_from_report(s38),
            "s39_ndc_runtime_layout_reference_probe": _s39_source_entry_from_report(s39),
            "s40_ndc_runtime_asset_internals_probe": _s40_source_entry_from_report(s40),
        },
        "target": {
            "primitive_id": "ndc_toon_impact_v1",
            "operation_id": "op_ndc_impact",
            "shot_id": "shot_020",
            "target_sequence": "/Game/Amara/Toon/Sequencer/LS_Shot_020_Impact",
            "channel_name": "NDC_ToonImpact",
            "channel_asset_path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact",
            "payload_count": 20,
            "expected_event_count": 20,
        },
        "handler_context_probe": {
            "contract_version": "toon-ndc-runtime-handler-context-probe-v1",
            "implementation_surface": "unreal_python_ndc_handler_context_acquisition",
            "channel_name": "NDC_ToonImpact",
            "channel_asset_path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact",
            "channel_asset_exists": True,
            "channel_asset_class": "NiagaraDataChannelAsset",
            "handler_surface_detected": True,
            "world_context_attempts": [
                {
                    "call": "UnrealEditorSubsystem.get_editor_world",
                    "status": "succeeded",
                    "result": "World",
                    "error": None,
                }
            ],
            "handler_acquisition_attempts": [
                {
                    "attempt_id": "library_write_zero_count_as_handler_source",
                    "call": "unreal.NiagaraDataChannelLibrary.write_to_niagara_data_channel",
                    "status": "failed",
                    "result": None,
                    "error": "returned None",
                },
                {
                    "attempt_id": "editor_subsystem_data_channel_handler",
                    "call": "unreal.get_editor_subsystem(NiagaraDataChannelHandler)",
                    "status": "blocked",
                    "result": None,
                    "error": "NiagaraDataChannelHandler is not a subsystem class",
                },
            ],
            "handler_acquired": False,
            "handler_object_class": None,
            "handler_public_member_count": 0,
            "handler_method_attempts": [],
            "zero_count_writer_attempted": False,
            "writer_count_requested": None,
            "runtime_writer_created": False,
            "runtime_writer_num": None,
            "runtime_payload_write_attempted": False,
            "runtime_payload_write_succeeded": False,
            "runtime_read_attempted": False,
            "runtime_data_channel_read_count": None,
            "runtime_data_channel_receipt": False,
            "impact_frame_rendered": False,
            "blockers": [
                "S41 did not acquire a non-null NiagaraDataChannelHandler from any tested context."
            ],
        },
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": "ndc_runtime_handler_context_no_handler_acquired",
            "source_gate_count": 5,
            "payload_count": 20,
            "expected_event_count": 20,
            "world_context_attempt_count": 1,
            "handler_acquisition_attempt_count": 2,
            "handler_method_attempt_count": 0,
            "handler_surface_detected": True,
            "handler_acquired": False,
            "zero_count_writer_attempted": False,
            "writer_count_requested": None,
            "runtime_writer_created": False,
            "runtime_payload_write_attempted": False,
            "runtime_payload_write_succeeded": False,
            "runtime_read_attempted": False,
            "runtime_data_channel_read_count": None,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": (
                "S41 tested world/library/subsystem handler acquisition surfaces "
                "but did not acquire a non-null NiagaraDataChannelHandler."
            ),
            "boundary": (
                "NDC runtime handler/context probe only; it records attempts to "
                "obtain a handler from world, library, or subsystem surfaces. It "
                "does not prove runtime Data Channel receipt, payload write "
                "success, impact frame render, visible Niagara, MRG AOV output, "
                "production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Find a non-legacy runtime API or valid world context that returns a handler.",
            "Attempt payload writes only after a non-null writer allocation is proven.",
        ],
    }


def test_ndc_runtime_handler_context_probe_accepts_no_handler_acquired(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_handler_context_probe_validator()
    check(_ndc_runtime_handler_context_probe_report_for(tmp_path))


def test_ndc_runtime_handler_context_probe_rejects_missing_s40_source(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_handler_context_probe_validator()
    report = _ndc_runtime_handler_context_probe_report_for(tmp_path)
    del report["source_reports"]["s40_ndc_runtime_asset_internals_probe"]

    with pytest.raises(SystemExit, match="S40"):
        check(report)


def test_ndc_runtime_handler_context_probe_rejects_missing_handler_attempts(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_handler_context_probe_validator()
    report = _ndc_runtime_handler_context_probe_report_for(tmp_path)
    report["handler_context_probe"]["handler_acquisition_attempts"] = []
    report["summary"]["handler_acquisition_attempt_count"] = 0

    with pytest.raises(SystemExit, match="handler acquisition"):
        check(report)


def test_ndc_runtime_handler_context_probe_rejects_writer_attempt_without_handler(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_handler_context_probe_validator()
    report = _ndc_runtime_handler_context_probe_report_for(tmp_path)
    report["handler_context_probe"]["zero_count_writer_attempted"] = True
    report["handler_context_probe"]["writer_count_requested"] = 0
    report["summary"]["zero_count_writer_attempted"] = True
    report["summary"]["writer_count_requested"] = 0

    with pytest.raises(SystemExit, match="writer.*handler"):
        check(report)


def test_ndc_runtime_handler_context_probe_rejects_payload_or_visual_overclaims(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_handler_context_probe_validator()
    for field, message in [
        ("runtime_payload_write_attempted", "payload write"),
        ("runtime_data_channel_receipt", "receipt"),
        ("impact_frame_rendered", "impact frame"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _ndc_runtime_handler_context_probe_report_for(tmp_path)
        if field in report["handler_context_probe"]:
            report["handler_context_probe"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_ndc_runtime_handler_context_probe_gate_is_wired_into_validation() -> None:
    assert "ue_ndc_runtime_handler_context_probe.schema.json" in validator.REQUIRED_FILES
    assert "ue_ndc_runtime_handler_context_probe.latest.json" in validator.REQUIRED_FILES
    assert "ue_scripts/toon_probe_ndc_runtime_handler_context.py" in validator.REQUIRED_FILES
    assert (
        "ue_ndc_runtime_handler_context_probe.schema.json",
        "ue_ndc_runtime_handler_context_probe.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "ndc-runtime-handler-context-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_ndc_runtime_handler_context_probe_report", None)
    )
    assert "check_ue_ndc_runtime_handler_context_probe_report()" in inspect.getsource(
        validator.main
    )


def _ndc_runtime_source_route_map_validator():
    check = getattr(
        validator,
        "check_ue_ndc_runtime_source_route_map_report_data",
        None,
    )
    assert callable(check), "missing S42 NDC runtime source-route map validator"
    return check


def _s41_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_ndc_runtime_handler_context_probe.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": summary["payload_count"],
        "expected_event_count": summary["expected_event_count"],
        "world_context_attempt_count": summary["world_context_attempt_count"],
        "handler_acquisition_attempt_count": summary["handler_acquisition_attempt_count"],
        "handler_method_attempt_count": summary["handler_method_attempt_count"],
        "handler_surface_detected": summary["handler_surface_detected"],
        "handler_acquired": summary["handler_acquired"],
        "zero_count_writer_attempted": summary["zero_count_writer_attempted"],
        "runtime_writer_created": summary["runtime_writer_created"],
        "runtime_payload_write_attempted": summary["runtime_payload_write_attempted"],
        "runtime_payload_write_succeeded": summary["runtime_payload_write_succeeded"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "frames_rendered": summary["frames_rendered"],
        "impact_frame_rendered": summary["impact_frame_rendered"],
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def _source_file_entry(route_id: str, path: str, symbols: list[str]) -> dict:
    return {
        "route_id": route_id,
        "path": path,
        "exists": True,
        "sha256": "a" * 64,
        "line_numbers": [10 + index for index, _symbol in enumerate(symbols)],
        "symbols": symbols,
        "match_count": len(symbols),
        "evidence_kind": "source_signature",
    }


def _ndc_runtime_source_route_map_report_for(tmp_path: Path) -> dict:
    s18 = _ndc_impact_bridge_source_report()
    s37 = _ndc_runtime_write_receipt_probe_report_for(tmp_path)
    s38 = _ndc_runtime_context_diagnostics_report_for(tmp_path)
    s39 = _ndc_runtime_layout_reference_probe_report_for(tmp_path)
    s40 = _ndc_runtime_asset_internals_probe_report_for(tmp_path)
    s41 = _ndc_runtime_handler_context_probe_report_for(tmp_path)
    required_files = [
        _source_file_entry(
            "niagara_function_library_header",
            "G:/SteamLibrary/UE_5.8/Engine/Plugins/FX/Niagara/Source/Niagara/Public/NiagaraDataChannelFunctionLibrary.h",
            [
                "WriteToNiagaraDataChannel",
                "WriteToNiagaraDataChannel_WithContext",
                "CreateDataChannelWriter",
                "CreateDataChannelWriter_WithContext",
            ],
        ),
        _source_file_entry(
            "niagara_function_library_cpp",
            "G:/SteamLibrary/UE_5.8/Engine/Plugins/FX/Niagara/Source/Niagara/Private/NiagaraDataChannelFunctionLibrary.cpp",
            [
                "FindDataChannelHandler",
                "CreateDataChannelWriter",
                "CreateDataChannelWriter_WithContext",
            ],
        ),
        _source_file_entry(
            "pcg_niagara_interop_writer_sample",
            "G:/SteamLibrary/UE_5.8/Engine/Plugins/Experimental/PCGInterops/PCGNiagaraInterop/Source/PCGNiagaraInterop/Private/Elements/PCGWriteToNiagaraDataChannel.cpp",
            ["DataChannelAsset->Get", "CreateDataChannelWriter"],
        ),
        _source_file_entry(
            "water_advanced_writer_sample",
            "G:/SteamLibrary/UE_5.8/Engine/Plugins/Experimental/WaterAdvanced/Source/WaterAdvanced/Private/ShallowWaterSubsystem.cpp",
            ["FNiagaraDataChannelSearchParameters", "WriteToNiagaraDataChannel"],
        ),
    ]
    route_candidates = [
        {
            "route_id": "bp_asset_write_function",
            "route_type": "blueprint_function_library_asset",
            "status": "already_tested_python_returned_no_writer",
            "callable_name": "UNiagaraDataChannelLibrary::WriteToNiagaraDataChannel",
            "source_file_key": "niagara_function_library_header",
            "uses_asset_channel": True,
            "uses_raw_data_channel": False,
            "requires_world_context": True,
            "requires_compiled_cpp": False,
            "recommended_next": False,
            "rationale": "S37 already exercised the Python-exposed asset writer path and got no writer.",
        },
        {
            "route_id": "cpp_raw_channel_create_writer",
            "route_type": "cpp_helper_raw_data_channel",
            "status": "candidate",
            "callable_name": "UNiagaraDataChannelLibrary::CreateDataChannelWriter",
            "source_file_key": "niagara_function_library_cpp",
            "sample_source_key": "pcg_niagara_interop_writer_sample",
            "uses_asset_channel": False,
            "uses_raw_data_channel": True,
            "asset_get_required": True,
            "requires_world_context": True,
            "requires_compiled_cpp": True,
            "recommended_next": True,
            "rationale": "PCG Niagara interop shows DataChannelAsset->Get followed by CreateDataChannelWriter.",
        },
        {
            "route_id": "cpp_raw_channel_context_writer",
            "route_type": "cpp_helper_raw_data_channel_context",
            "status": "candidate",
            "callable_name": "UNiagaraDataChannelLibrary::CreateDataChannelWriter_WithContext",
            "source_file_key": "niagara_function_library_cpp",
            "uses_asset_channel": False,
            "uses_raw_data_channel": True,
            "asset_get_required": True,
            "requires_world_context": True,
            "requires_compiled_cpp": True,
            "recommended_next": False,
            "rationale": "Useful after a raw channel and usable access context are available.",
        },
        {
            "route_id": "cpp_find_handler_route",
            "route_type": "cpp_helper_handler_lookup",
            "status": "candidate",
            "callable_name": "UNiagaraDataChannelLibrary::FindDataChannelHandler",
            "source_file_key": "niagara_function_library_cpp",
            "uses_asset_channel": False,
            "uses_raw_data_channel": True,
            "asset_get_required": True,
            "requires_world_context": True,
            "requires_compiled_cpp": True,
            "recommended_next": False,
            "rationale": "Potential diagnostic route if raw writer creation still returns no writer.",
        },
    ]
    return {
        "generated_at": "2026-06-08T00:00:00+00:00",
        "inside_unreal": False,
        "engine_version": "5.8.0-test",
        "mode": "ndc_runtime_source_route_map",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18,
            "s37_ndc_runtime_write_receipt_probe": _s37_source_entry_from_report(s37),
            "s38_ndc_runtime_context_diagnostics": _s38_source_entry_from_report(s38),
            "s39_ndc_runtime_layout_reference_probe": _s39_source_entry_from_report(s39),
            "s40_ndc_runtime_asset_internals_probe": _s40_source_entry_from_report(s40),
            "s41_ndc_runtime_handler_context_probe": _s41_source_entry_from_report(s41),
        },
        "target": {
            "primitive_id": "ndc_toon_impact_v1",
            "operation_id": "op_ndc_impact",
            "shot_id": "shot_020",
            "target_sequence": "/Game/Amara/Toon/Sequencer/LS_Shot_020_Impact",
            "channel_name": "NDC_ToonImpact",
            "channel_asset_path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact",
            "payload_count": 20,
            "expected_event_count": 20,
        },
        "source_route_map": {
            "contract_version": "toon-ndc-runtime-source-route-map-v1",
            "implementation_surface": "ue58_niagara_source_route_scan",
            "engine_root": "G:/SteamLibrary/UE_5.8/Engine",
            "engine_source_available": True,
            "required_source_files": required_files,
            "route_candidates": route_candidates,
            "recommended_route_id": "cpp_raw_channel_create_writer",
            "raw_channel_create_writer_detected": True,
            "raw_channel_context_writer_detected": True,
            "asset_get_route_detected": True,
            "pcg_sample_detected": True,
            "water_sample_detected": True,
            "bp_asset_route_delegates_to_raw_writer": True,
            "python_lower_level_route_exposed": False,
        },
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": "ndc_runtime_source_route_map_cpp_helper_candidate",
            "source_gate_count": 6,
            "payload_count": 20,
            "expected_event_count": 20,
            "required_source_file_count": len(required_files),
            "route_candidate_count": len(route_candidates),
            "recommended_route_id": "cpp_raw_channel_create_writer",
            "raw_channel_create_writer_detected": True,
            "asset_get_route_detected": True,
            "pcg_sample_detected": True,
            "runtime_payload_write_attempted": False,
            "runtime_writer_created": False,
            "runtime_payload_write_succeeded": False,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": (
                "S42 found a UE 5.8 source-backed C++ raw-channel writer route "
                "through DataChannelAsset->Get and CreateDataChannelWriter."
            ),
            "boundary": (
                "NDC runtime source-route map only; source/header evidence does "
                "not prove compiled helper availability, writer allocation, "
                "payload write success, runtime Data Channel receipt, impact "
                "frame render, visible Niagara, MRG AOV output, production "
                "compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Implement a controlled C++ or Blueprint helper that loads NDC_ToonImpact and calls DataChannelAsset->Get.",
            "Call CreateDataChannelWriter with a valid world context before attempting payload writes.",
            "Only claim receipt after positive reader count or payload validation.",
        ],
    }


def test_ndc_runtime_source_route_map_accepts_cpp_helper_candidate(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_source_route_map_validator()
    check(_ndc_runtime_source_route_map_report_for(tmp_path))


def test_ndc_runtime_source_route_map_rejects_missing_s41_source(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_source_route_map_validator()
    report = _ndc_runtime_source_route_map_report_for(tmp_path)
    del report["source_reports"]["s41_ndc_runtime_handler_context_probe"]

    with pytest.raises(SystemExit, match="S41"):
        check(report)


def test_ndc_runtime_source_route_map_rejects_missing_raw_writer_route(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_source_route_map_validator()
    report = _ndc_runtime_source_route_map_report_for(tmp_path)
    report["source_route_map"]["raw_channel_create_writer_detected"] = False
    report["summary"]["raw_channel_create_writer_detected"] = False

    with pytest.raises(SystemExit, match="raw-channel"):
        check(report)


def test_ndc_runtime_source_route_map_rejects_missing_pcg_sample(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_source_route_map_validator()
    report = _ndc_runtime_source_route_map_report_for(tmp_path)
    report["source_route_map"]["pcg_sample_detected"] = False
    report["summary"]["pcg_sample_detected"] = False

    with pytest.raises(SystemExit, match="PCG"):
        check(report)


def test_ndc_runtime_source_route_map_rejects_payload_or_visual_overclaims(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_source_route_map_validator()
    for field, message in [
        ("runtime_payload_write_attempted", "payload write"),
        ("runtime_data_channel_receipt", "receipt"),
        ("impact_frame_rendered", "impact frame"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _ndc_runtime_source_route_map_report_for(tmp_path)
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_ndc_runtime_source_route_map_gate_is_wired_into_validation() -> None:
    assert "ue_ndc_runtime_source_route_map.schema.json" in validator.REQUIRED_FILES
    assert "ue_ndc_runtime_source_route_map.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_ndc_runtime_source_route_map.py" in validator.REQUIRED_FILES
    assert (
        "ue_ndc_runtime_source_route_map.schema.json",
        "ue_ndc_runtime_source_route_map.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "ndc-runtime-source-route-map-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_ndc_runtime_source_route_map_report", None)
    )
    assert "check_ue_ndc_runtime_source_route_map_report()" in inspect.getsource(
        validator.main
    )


def _ndc_runtime_cpp_helper_source_validator():
    check = getattr(
        validator,
        "check_ue_ndc_runtime_cpp_helper_source_report_data",
        None,
    )
    assert callable(check), "missing S43 NDC runtime C++ helper source validator"
    return check


def _s42_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    return {
        "exists": True,
        "path": "toon/ue_ndc_runtime_source_route_map.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": summary["payload_count"],
        "expected_event_count": summary["expected_event_count"],
        "recommended_route_id": summary["recommended_route_id"],
        "required_source_file_count": summary["required_source_file_count"],
        "route_candidate_count": summary["route_candidate_count"],
        "raw_channel_create_writer_detected": summary["raw_channel_create_writer_detected"],
        "asset_get_route_detected": summary["asset_get_route_detected"],
        "pcg_sample_detected": summary["pcg_sample_detected"],
        "runtime_payload_write_attempted": summary["runtime_payload_write_attempted"],
        "runtime_writer_created": summary["runtime_writer_created"],
        "runtime_payload_write_succeeded": summary["runtime_payload_write_succeeded"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "frames_rendered": summary["frames_rendered"],
        "impact_frame_rendered": summary["impact_frame_rendered"],
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def _s11_wrapper_source_entry() -> dict:
    return {
        "exists": True,
        "path": "toon/ue_niagara_project_system_wrapper.latest.json",
        "evidence_level": "wrapper_build_blocked",
        "plugin_name": "AmaraToonNiagaraAuthoring",
        "module_name": "AmaraToonNiagaraAuthoring",
        "python_class_available": False,
        "python_function_available": False,
        "primary_blocker": (
            "UnrealBuildTool rejected the installed MSVC 14.43.34808 toolchain; "
            "UE 5.8 requires a non-banned C++ toolchain."
        ),
    }


def _helper_source_entry(
    source_id: str,
    path: str,
    symbols: list[str],
    role: str = "helper_source",
) -> dict:
    return {
        "source_id": source_id,
        "path": path,
        "exists": True,
        "sha256": "b" * 64,
        "role": role,
        "symbols": symbols,
        "line_numbers": [20 + index for index, _symbol in enumerate(symbols)],
        "match_count": len(symbols),
    }


def _ndc_runtime_cpp_helper_source_report_for(tmp_path: Path) -> dict:
    s42 = _ndc_runtime_source_route_map_report_for(tmp_path)
    helper_sources = [
        _helper_source_entry(
            "plugin_header",
            (
                "UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/Source/"
                "AmaraToonNiagaraAuthoring/Public/AmaraToonNiagaraAuthoringBPLibrary.h"
            ),
            [
                "UNiagaraDataChannelAsset",
                "ProbeNdcRawChannelWriterRouteJson",
                "WorldContext",
            ],
            role="public_header",
        ),
        _helper_source_entry(
            "plugin_cpp",
            (
                "UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/Source/"
                "AmaraToonNiagaraAuthoring/Private/AmaraToonNiagaraAuthoringBPLibrary.cpp"
            ),
            [
                "NiagaraDataChannelAsset.h",
                "NiagaraDataChannelFunctionLibrary.h",
                "NiagaraDataChannelAccessor.h",
                "Channel->Get()",
                "UNiagaraDataChannelLibrary::CreateDataChannelWriter",
                "Count > 0",
                "runtime_payload_write_attempted",
                "runtime_data_channel_receipt",
            ],
            role="private_cpp",
        ),
        _helper_source_entry(
            "plugin_build_cs",
            (
                "UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/Source/"
                "AmaraToonNiagaraAuthoring/AmaraToonNiagaraAuthoring.Build.cs"
            ),
            ["Niagara", "Json", "JsonUtilities"],
            role="module_build_rules",
        ),
    ]
    return {
        "generated_at": "2026-06-08T00:00:00+00:00",
        "inside_unreal": False,
        "engine_version": "5.8.0-test",
        "mode": "ndc_runtime_cpp_helper_source",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "source_reports": {
            "s42_ndc_runtime_source_route_map": _s42_source_entry_from_report(s42),
            "s11_niagara_project_system_wrapper": _s11_wrapper_source_entry(),
        },
        "target": {
            "primitive_id": "ndc_toon_impact_v1",
            "operation_id": "op_ndc_impact",
            "shot_id": "shot_020",
            "target_sequence": "/Game/Amara/Toon/Sequencer/LS_Shot_020_Impact",
            "channel_name": "NDC_ToonImpact",
            "channel_asset_path": "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact",
            "payload_count": 20,
            "expected_event_count": 20,
        },
        "helper_source": {
            "contract_version": "toon-ndc-runtime-cpp-helper-source-v1",
            "implementation_surface": "project_plugin_static_cpp_helper_source",
            "plugin_name": "AmaraToonNiagaraAuthoring",
            "module_name": "AmaraToonNiagaraAuthoring",
            "plugin_enabled_in_project": False,
            "helper_function_name": "ProbeNdcRawChannelWriterRouteJson",
            "recommended_route_id": "cpp_raw_channel_create_writer",
            "helper_source_files": helper_sources,
            "required_symbol_count": sum(len(item["symbols"]) for item in helper_sources),
            "required_symbols_detected": True,
            "raw_asset_get_call_detected": True,
            "create_writer_call_detected": True,
            "positive_count_guard_detected": True,
            "json_result_contract_detected": True,
            "compiled_helper_available": False,
            "python_function_available": False,
            "toolchain_blocker_inherited": True,
            "toolchain_blocker": _s11_wrapper_source_entry()["primary_blocker"],
        },
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": "ndc_runtime_cpp_helper_source_authored_toolchain_blocked",
            "source_gate_count": 2,
            "payload_count": 20,
            "expected_event_count": 20,
            "helper_source_file_count": len(helper_sources),
            "required_symbol_count": sum(len(item["symbols"]) for item in helper_sources),
            "required_symbols_detected": True,
            "recommended_route_id": "cpp_raw_channel_create_writer",
            "helper_function_name": "ProbeNdcRawChannelWriterRouteJson",
            "raw_asset_get_call_detected": True,
            "create_writer_call_detected": True,
            "positive_count_guard_detected": True,
            "compiled_helper_available": False,
            "python_function_available": False,
            "runtime_payload_write_attempted": False,
            "runtime_writer_created": False,
            "runtime_payload_write_succeeded": False,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": (
                "S43 authored a project plugin C++ helper source contract for "
                "the S42 raw-channel route, but the local toolchain blocker still "
                "prevents compile/runtime verification."
            ),
            "boundary": (
                "NDC runtime C++ helper source only; authored source evidence does "
                "not prove compiled helper availability, Python exposure, writer "
                "allocation, payload write success, runtime Data Channel receipt, "
                "impact frame render, visible Niagara, MRG AOV output, production "
                "compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Install a UE 5.8-supported C++ toolchain and enable/build AmaraToonNiagaraAuthoring.",
            "Expose ProbeNdcRawChannelWriterRouteJson to Unreal Python or Blueprint.",
            "Use a positive Count runtime gate before claiming writer allocation or receipt.",
        ],
    }


def test_ndc_runtime_cpp_helper_source_accepts_authored_source_contract(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_helper_source_validator()
    check(_ndc_runtime_cpp_helper_source_report_for(tmp_path))


def test_ndc_runtime_cpp_helper_source_rejects_missing_s42_source(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_helper_source_validator()
    report = _ndc_runtime_cpp_helper_source_report_for(tmp_path)
    del report["source_reports"]["s42_ndc_runtime_source_route_map"]

    with pytest.raises(SystemExit, match="S42"):
        check(report)


def test_ndc_runtime_cpp_helper_source_rejects_missing_raw_asset_get(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_helper_source_validator()
    report = _ndc_runtime_cpp_helper_source_report_for(tmp_path)
    report["helper_source"]["raw_asset_get_call_detected"] = False
    report["summary"]["raw_asset_get_call_detected"] = False

    with pytest.raises(SystemExit, match="DataChannelAsset->Get"):
        check(report)


def test_ndc_runtime_cpp_helper_source_rejects_compile_or_runtime_overclaims(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_helper_source_validator()
    for field, message in [
        ("compiled_helper_available", "compiled helper"),
        ("python_function_available", "Python exposure"),
        ("runtime_writer_created", "writer allocation"),
        ("runtime_data_channel_receipt", "receipt"),
        ("impact_frame_rendered", "impact frame"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _ndc_runtime_cpp_helper_source_report_for(tmp_path)
        if field in report["helper_source"]:
            report["helper_source"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_ndc_runtime_cpp_helper_source_gate_is_wired_into_validation() -> None:
    assert "ue_ndc_runtime_cpp_helper_source.schema.json" in validator.REQUIRED_FILES
    assert "ue_ndc_runtime_cpp_helper_source.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_ndc_runtime_cpp_helper_source.py" in validator.REQUIRED_FILES
    assert (
        "ue_ndc_runtime_cpp_helper_source.schema.json",
        "ue_ndc_runtime_cpp_helper_source.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "ndc-runtime-cpp-helper-source-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_ndc_runtime_cpp_helper_source_report", None)
    )
    assert "check_ue_ndc_runtime_cpp_helper_source_report()" in inspect.getsource(
        validator.main
    )


def _ndc_runtime_cpp_helper_build_validator():
    check = getattr(
        validator,
        "check_ue_ndc_runtime_cpp_helper_build_report_data",
        None,
    )
    assert callable(check), "missing S44 NDC runtime C++ helper build validator"
    return check


def _s43_helper_source_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    helper = report["helper_source"]
    return {
        "exists": True,
        "path": "toon/ue_ndc_runtime_cpp_helper_source.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "plugin_name": helper["plugin_name"],
        "module_name": helper["module_name"],
        "helper_function_name": summary["helper_function_name"],
        "recommended_route_id": summary["recommended_route_id"],
        "payload_count": summary["payload_count"],
        "expected_event_count": summary["expected_event_count"],
        "required_symbols_detected": summary["required_symbols_detected"],
        "raw_asset_get_call_detected": summary["raw_asset_get_call_detected"],
        "create_writer_call_detected": summary["create_writer_call_detected"],
        "positive_count_guard_detected": summary["positive_count_guard_detected"],
        "compiled_helper_available": summary["compiled_helper_available"],
        "python_function_available": summary["python_function_available"],
        "runtime_writer_created": summary["runtime_writer_created"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "frames_rendered": summary["frames_rendered"],
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def _ndc_runtime_cpp_helper_build_report_for(tmp_path: Path) -> dict:
    s43 = _ndc_runtime_cpp_helper_source_report_for(tmp_path)
    return {
        "generated_at": "2026-06-08T00:30:00+00:00",
        "inside_unreal": False,
        "engine_version": "5.8.0-test",
        "mode": "ndc_runtime_cpp_helper_build",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "source_reports": {
            "s43_ndc_runtime_cpp_helper_source": _s43_helper_source_entry_from_report(s43),
        },
        "target": copy.deepcopy(s43["target"]),
        "build_gate": {
            "contract_version": "toon-ndc-runtime-cpp-helper-build-v1",
            "implementation_surface": "runuat_buildplugin_compile_gate",
            "plugin_name": "AmaraToonNiagaraAuthoring",
            "module_name": "AmaraToonNiagaraAuthoring",
            "helper_function_name": "ProbeNdcRawChannelWriterRouteJson",
            "recommended_route_id": "cpp_raw_channel_create_writer",
            "plugin_enabled_in_project": False,
            "build_tool": "RunUAT BuildPlugin",
            "runuat_path": "G:/SteamLibrary/UE_5.8/Engine/Build/BatchFiles/RunUAT.bat",
            "plugin_uplugin_path": (
                "UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/"
                "AmaraToonNiagaraAuthoring.uplugin"
            ),
            "package_output_dir": (
                "outputs/toon/ndc/s44/AmaraToonNiagaraAuthoring_BuildPluginProbe"
            ),
            "target_platforms": ["Win64"],
            "build_command": (
                "RunUAT.bat BuildPlugin -Plugin=UE58McpProbe/Plugins/"
                "AmaraToonNiagaraAuthoring/AmaraToonNiagaraAuthoring.uplugin "
                "-Package=outputs/toon/ndc/s44/AmaraToonNiagaraAuthoring_BuildPluginProbe "
                "-TargetPlatforms=Win64 -Rocket"
            ),
            "build_attempted": True,
            "build_succeeded": False,
            "exit_code": 6,
            "ubt_invoked": True,
            "helper_compile_reached": False,
            "compiled_helper_available": False,
            "python_function_available": False,
            "toolchain_scan": {
                "vswhere_paths": ["D:/vs2022"],
                "installed_msvc_versions": ["D:/vs2022/VC/Tools/MSVC/14.43.34808"],
                "clang_cl_found": False,
            },
            "toolchain_blocker_detected": True,
            "banned_msvc_range_detected": True,
            "required_toolchain_hint": "14.50.35717",
            "log_excerpt": [
                "Visual Studio is installed, but is out of date or missing a valid C++ toolchain.",
                "UnrealBuildTool has banned the MSVC 14.40.0-14.43.99999 toolchains due to compiler issues.",
                "Please install a different toolchain such as 14.50.35717.",
                "BUILD FAILED",
            ],
            "primary_blocker": (
                "RunUAT BuildPlugin invoked UnrealBuildTool for AmaraToonNiagaraAuthoring, "
                "but UE 5.8 rejected the installed MSVC 14.43.34808 toolchain before "
                "helper compilation."
            ),
        },
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": "ndc_runtime_cpp_helper_buildplugin_toolchain_blocked",
            "source_gate_count": 1,
            "payload_count": 20,
            "expected_event_count": 20,
            "helper_function_name": "ProbeNdcRawChannelWriterRouteJson",
            "recommended_route_id": "cpp_raw_channel_create_writer",
            "build_attempted": True,
            "build_succeeded": False,
            "build_exit_code": 6,
            "ubt_invoked": True,
            "toolchain_blocker_detected": True,
            "banned_msvc_range_detected": True,
            "helper_compile_reached": False,
            "compiled_helper_available": False,
            "python_function_available": False,
            "runtime_payload_write_attempted": False,
            "runtime_writer_created": False,
            "runtime_payload_write_succeeded": False,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": (
                "S44 ran RunUAT BuildPlugin for AmaraToonNiagaraAuthoring after "
                "S43 helper source, but UBT rejected MSVC 14.43.34808 before helper compilation."
            ),
            "boundary": (
                "NDC runtime C++ helper build gate only; the build failed before "
                "helper compilation and does not prove compiled helper availability, "
                "Python exposure, writer allocation, payload write success, runtime "
                "Data Channel receipt, impact frame render, visible Niagara, MRG AOV "
                "output, production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Install or point UE 5.8 at MSVC 14.50.35717 or another non-banned C++ toolchain.",
            "Re-run RunUAT BuildPlugin for AmaraToonNiagaraAuthoring until helper compilation succeeds.",
            "Expose ProbeNdcRawChannelWriterRouteJson to Unreal Python or Blueprint, then use positive Count writer/receipt gates.",
        ],
    }


def test_ndc_runtime_cpp_helper_build_accepts_toolchain_blocked_buildplugin_gate(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_helper_build_validator()
    check(_ndc_runtime_cpp_helper_build_report_for(tmp_path))


def test_ndc_runtime_cpp_helper_build_rejects_missing_s43_source(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_helper_build_validator()
    report = _ndc_runtime_cpp_helper_build_report_for(tmp_path)
    del report["source_reports"]["s43_ndc_runtime_cpp_helper_source"]

    with pytest.raises(SystemExit, match="S43"):
        check(report)


def test_ndc_runtime_cpp_helper_build_rejects_compile_or_runtime_overclaims(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_helper_build_validator()
    for field, message in [
        ("build_succeeded", "build success"),
        ("helper_compile_reached", "helper compilation"),
        ("compiled_helper_available", "compiled helper"),
        ("python_function_available", "Python exposure"),
        ("runtime_writer_created", "writer allocation"),
        ("runtime_data_channel_receipt", "receipt"),
        ("impact_frame_rendered", "impact frame"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _ndc_runtime_cpp_helper_build_report_for(tmp_path)
        if field in report["build_gate"]:
            report["build_gate"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_ndc_runtime_cpp_helper_build_gate_is_wired_into_validation() -> None:
    assert "ue_ndc_runtime_cpp_helper_build.schema.json" in validator.REQUIRED_FILES
    assert "ue_ndc_runtime_cpp_helper_build.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_ndc_runtime_cpp_helper_build.py" in validator.REQUIRED_FILES
    assert (
        "ue_ndc_runtime_cpp_helper_build.schema.json",
        "ue_ndc_runtime_cpp_helper_build.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "ndc-runtime-cpp-helper-build-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_ndc_runtime_cpp_helper_build_report", None)
    )
    assert "check_ue_ndc_runtime_cpp_helper_build_report()" in inspect.getsource(
        validator.main
    )


def _ndc_runtime_cpp_toolchain_inventory_validator():
    check = getattr(
        validator,
        "check_ue_ndc_runtime_cpp_toolchain_inventory_report_data",
        None,
    )
    assert callable(check), "missing S58 NDC runtime C++ toolchain inventory validator"
    return check


def _s44_helper_build_entry_from_report(report: dict) -> dict:
    summary = report["summary"]
    build_gate = report["build_gate"]
    scan = build_gate["toolchain_scan"]
    return {
        "exists": True,
        "path": "toon/ue_ndc_runtime_cpp_helper_build.latest.json",
        "evidence_level": summary["highest_evidence_level"],
        "build_attempted": summary["build_attempted"],
        "build_succeeded": summary["build_succeeded"],
        "build_exit_code": summary["build_exit_code"],
        "ubt_invoked": summary["ubt_invoked"],
        "toolchain_blocker_detected": summary["toolchain_blocker_detected"],
        "banned_msvc_range_detected": summary["banned_msvc_range_detected"],
        "required_toolchain_hint": build_gate["required_toolchain_hint"],
        "installed_msvc_versions": copy.deepcopy(scan["installed_msvc_versions"]),
        "clang_cl_found": scan["clang_cl_found"],
        "helper_compile_reached": summary["helper_compile_reached"],
        "compiled_helper_available": summary["compiled_helper_available"],
        "python_function_available": summary["python_function_available"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def _ndc_runtime_cpp_toolchain_inventory_report_for(tmp_path: Path) -> dict:
    s44 = _ndc_runtime_cpp_helper_build_report_for(tmp_path)
    installed_versions = [
        "D:/vs2022/VC/Tools/MSVC/14.43.34808",
        (
            "C:/Program Files (x86)/Microsoft Visual Studio/2019/BuildTools/"
            "VC/Tools/MSVC/14.29.30133"
        ),
    ]
    banned_versions = ["D:/vs2022/VC/Tools/MSVC/14.43.34808"]
    return {
        "generated_at": "2026-06-08T01:00:00+00:00",
        "inside_unreal": False,
        "engine_version": "5.8.0-test",
        "mode": "ndc_runtime_cpp_toolchain_inventory",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "source_reports": {
            "s44_ndc_runtime_cpp_helper_build": _s44_helper_build_entry_from_report(s44),
        },
        "target": copy.deepcopy(s44["target"]),
        "toolchain_inventory": {
            "contract_version": "toon-ndc-runtime-cpp-toolchain-inventory-v1",
            "implementation_surface": "local_toolchain_inventory_no_build",
            "source_build_gate": "ue_ndc_runtime_cpp_helper_build.latest.json",
            "vswhere_paths": [
                "C:/Program Files (x86)/Microsoft Visual Studio/2019/BuildTools",
                "D:/vs2022",
            ],
            "installed_msvc_versions": installed_versions,
            "installed_msvc_version_count": len(installed_versions),
            "banned_msvc_versions": banned_versions,
            "banned_msvc_version_count": len(banned_versions),
            "banned_msvc_range": "14.40.0-14.43.99999",
            "banned_msvc_range_detected": True,
            "supported_msvc_versions": [],
            "supported_msvc_version_found": False,
            "required_toolchain_hint": "14.50.35717",
            "clang_cl_found": False,
            "build_attempted": False,
            "build_succeeded": False,
            "helper_compile_reached": False,
            "compiled_helper_available": False,
            "python_function_available": False,
            "primary_blocker": (
                "Local inventory still finds only the banned MSVC 14.43.34808 "
                "UE 5.8 toolchain path and no clang-cl fallback, so S44 should "
                "not be retried yet."
            ),
        },
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": "ndc_runtime_cpp_toolchain_inventory_toolchain_blocked",
            "source_gate_count": 1,
            "payload_count": 20,
            "expected_event_count": 20,
            "installed_msvc_version_count": len(installed_versions),
            "banned_msvc_version_count": len(banned_versions),
            "supported_msvc_version_found": False,
            "required_toolchain_hint": "14.50.35717",
            "clang_cl_found": False,
            "toolchain_blocker_detected": True,
            "banned_msvc_range_detected": True,
            "build_attempted": False,
            "build_succeeded": False,
            "helper_compile_reached": False,
            "compiled_helper_available": False,
            "python_function_available": False,
            "runtime_payload_write_attempted": False,
            "runtime_writer_created": False,
            "runtime_payload_write_succeeded": False,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": (
                "S58 inventories the local C++ toolchain after S44 and still "
                "finds the UE 5.8-banned MSVC 14.43.34808 path without a "
                "supported 14.50.35717 toolchain or clang-cl fallback."
            ),
            "boundary": (
                "NDC runtime C++ toolchain inventory only; no BuildPlugin retry "
                "was attempted and this does not prove helper compilation, "
                "compiled helper availability, Python exposure, writer allocation, "
                "payload write success, runtime Data Channel receipt, impact frame "
                "render, visible Niagara, MRG AOV output, production compositing "
                "quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Install or point UE 5.8 at MSVC 14.50.35717 or another non-banned C++ toolchain.",
            "Re-run the S44 RunUAT BuildPlugin gate only after a supported toolchain is inventoried.",
            "After helper compilation, expose ProbeNdcRawChannelWriterRouteJson and run positive Count writer/receipt gates.",
        ],
    }


def test_ndc_runtime_cpp_toolchain_inventory_accepts_s44_toolchain_blocker(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_toolchain_inventory_validator()
    check(_ndc_runtime_cpp_toolchain_inventory_report_for(tmp_path))


def test_ndc_runtime_cpp_toolchain_inventory_rejects_missing_s44_source(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_toolchain_inventory_validator()
    report = _ndc_runtime_cpp_toolchain_inventory_report_for(tmp_path)
    del report["source_reports"]["s44_ndc_runtime_cpp_helper_build"]

    with pytest.raises(SystemExit, match="S44"):
        check(report)


def test_ndc_runtime_cpp_toolchain_inventory_rejects_missing_banned_msvc(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_toolchain_inventory_validator()
    report = _ndc_runtime_cpp_toolchain_inventory_report_for(tmp_path)
    report["toolchain_inventory"]["banned_msvc_versions"] = []
    report["toolchain_inventory"]["banned_msvc_version_count"] = 0
    report["summary"]["banned_msvc_version_count"] = 0

    with pytest.raises(SystemExit, match="banned MSVC"):
        check(report)


def test_ndc_runtime_cpp_toolchain_inventory_rejects_build_or_runtime_overclaims(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_toolchain_inventory_validator()
    for field, message in [
        ("build_attempted", "build attempt"),
        ("build_succeeded", "build success"),
        ("helper_compile_reached", "helper compilation"),
        ("compiled_helper_available", "compiled helper"),
        ("python_function_available", "Python exposure"),
        ("runtime_writer_created", "writer allocation"),
        ("runtime_data_channel_receipt", "receipt"),
        ("impact_frame_rendered", "impact frame"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _ndc_runtime_cpp_toolchain_inventory_report_for(tmp_path)
        if field in report["toolchain_inventory"]:
            report["toolchain_inventory"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_ndc_runtime_cpp_toolchain_inventory_gate_is_wired_into_validation() -> None:
    assert "ue_ndc_runtime_cpp_toolchain_inventory.schema.json" in validator.REQUIRED_FILES
    assert "ue_ndc_runtime_cpp_toolchain_inventory.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_ndc_runtime_cpp_toolchain_inventory.py" in validator.REQUIRED_FILES
    assert (
        "ue_ndc_runtime_cpp_toolchain_inventory.schema.json",
        "ue_ndc_runtime_cpp_toolchain_inventory.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "ndc-runtime-cpp-toolchain-inventory-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_ndc_runtime_cpp_toolchain_inventory_report", None)
    )
    assert "check_ue_ndc_runtime_cpp_toolchain_inventory_report()" in inspect.getsource(
        validator.main
    )


def _ndc_runtime_cpp_helper_build_retry_precondition_validator():
    check = getattr(
        validator,
        "check_ue_ndc_runtime_cpp_helper_build_retry_precondition_report_data",
        None,
    )
    assert callable(check), "missing S76 NDC runtime C++ helper build retry precondition validator"
    return check


def _s58_toolchain_inventory_entry_from_report(report: dict, path: Path) -> dict:
    summary = report["summary"]
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    path.write_text(text, encoding="utf-8")
    return {
        "exists": True,
        "path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size_bytes": path.stat().st_size,
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": summary["source_gate_count"],
        "payload_count": summary["payload_count"],
        "expected_event_count": summary["expected_event_count"],
        "installed_msvc_version_count": summary["installed_msvc_version_count"],
        "banned_msvc_version_count": summary["banned_msvc_version_count"],
        "supported_msvc_version_found": summary["supported_msvc_version_found"],
        "required_toolchain_hint": summary["required_toolchain_hint"],
        "clang_cl_found": summary["clang_cl_found"],
        "toolchain_blocker_detected": summary["toolchain_blocker_detected"],
        "banned_msvc_range_detected": summary["banned_msvc_range_detected"],
        "build_attempted": summary["build_attempted"],
        "build_succeeded": summary["build_succeeded"],
        "helper_compile_reached": summary["helper_compile_reached"],
        "compiled_helper_available": summary["compiled_helper_available"],
        "python_function_available": summary["python_function_available"],
        "runtime_payload_write_attempted": summary["runtime_payload_write_attempted"],
        "runtime_writer_created": summary["runtime_writer_created"],
        "runtime_payload_write_succeeded": summary["runtime_payload_write_succeeded"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "frames_rendered": summary["frames_rendered"],
        "new_frames_rendered": summary["new_frames_rendered"],
        "impact_frame_rendered": summary["impact_frame_rendered"],
        "mrg_aov_output": summary["mrg_aov_output"],
        "visible_niagara": summary["visible_niagara"],
        "final_toon_quality_verified": summary["final_toon_quality_verified"],
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def _ndc_runtime_cpp_helper_build_retry_precondition_report_for(tmp_path: Path) -> dict:
    s58 = _ndc_runtime_cpp_toolchain_inventory_report_for(tmp_path)
    installed_versions = copy.deepcopy(s58["toolchain_inventory"]["installed_msvc_versions"])
    banned_versions = copy.deepcopy(s58["toolchain_inventory"]["banned_msvc_versions"])
    rows = [
        {
            "build_retry_precondition_id": "s76_supported_msvc_toolchain_precondition",
            "source_gate_id": "S58_ndc_runtime_cpp_toolchain_inventory",
            "toolchain_route": "supported_msvc",
            "required_precondition": "non_banned_supported_msvc_toolchain_available",
            "required_toolchain_hint": "14.50.35717",
            "candidate_found": False,
            "candidate_paths": [],
            "build_retry_allowed": False,
            "build_retry_blocked": True,
            "build_retry_attempted": False,
            "blocking": True,
            "precondition_status": "blocked_missing_supported_msvc_toolchain",
        },
        {
            "build_retry_precondition_id": "s76_clang_cl_toolchain_precondition",
            "source_gate_id": "S58_ndc_runtime_cpp_toolchain_inventory",
            "toolchain_route": "clang_cl",
            "required_precondition": "clang_cl_available",
            "required_toolchain_hint": "clang-cl",
            "candidate_found": False,
            "candidate_paths": [],
            "build_retry_allowed": False,
            "build_retry_blocked": True,
            "build_retry_attempted": False,
            "blocking": True,
            "precondition_status": "blocked_missing_clang_cl_toolchain",
        },
    ]
    return {
        "generated_at": "2026-06-10T01:00:00+00:00",
        "inside_unreal": False,
        "engine_version": "5.8.0-test",
        "mode": "ndc_runtime_cpp_helper_build_retry_precondition",
        "plan_trace_id": "trace-001",
        "styleboard_id": "style-001",
        "source_reports": {
            "s58_ndc_runtime_cpp_toolchain_inventory": _s58_toolchain_inventory_entry_from_report(
                s58,
                tmp_path / "ue_ndc_runtime_cpp_toolchain_inventory.latest.json",
            ),
        },
        "target": copy.deepcopy(s58["target"]),
        "build_retry_precondition": {
            "contract_version": "toon-ndc-runtime-cpp-helper-build-retry-precondition-v1",
            "implementation_surface": "local_toolchain_retry_precondition_no_build",
            "source_inventory_gate": "ue_ndc_runtime_cpp_toolchain_inventory.latest.json",
            "required_precondition": "supported_cpp_toolchain_available",
            "precondition_status": "build_retry_blocked_no_supported_cpp_toolchain",
            "installed_msvc_versions": installed_versions,
            "installed_msvc_version_count": len(installed_versions),
            "banned_msvc_versions": banned_versions,
            "banned_msvc_version_count": len(banned_versions),
            "banned_msvc_range": "14.40.0-14.43.99999",
            "banned_msvc_range_detected": True,
            "supported_msvc_versions": [],
            "supported_msvc_version_found": False,
            "required_toolchain_hint": "14.50.35717",
            "clang_cl_found": False,
            "toolchain_blocker_detected": True,
            "build_retry_precondition_row_count": len(rows),
            "build_retry_allowed_count": 0,
            "build_retry_blocked_count": len(rows),
            "build_retry_attempted_count": 0,
            "build_retry_allowed": False,
            "build_retry_blocked": True,
            "build_retry_attempted": False,
            "build_attempted": False,
            "build_succeeded": False,
            "helper_compile_reached": False,
            "compiled_helper_available": False,
            "python_function_available": False,
            "runtime_writer_created": False,
            "runtime_data_channel_receipt": False,
            "primary_blocker": "build_retry_preconditions_failed_no_supported_cpp_toolchain",
        },
        "build_retry_precondition_rows": rows,
        "validation": {
            "source_s58_current": True,
            "source_s58_hash_verified": True,
            "toolchain_inventory_rechecked": True,
            "build_retry_preconditions_rechecked": True,
            "build_retry_precondition_rows_present": True,
            "build_retry_precondition_row_count": len(rows),
            "build_retry_allowed_count": 0,
            "build_retry_blocked_count": len(rows),
            "build_retry_attempted_count": 0,
            "toolchain_blocker_detected": True,
            "supported_msvc_version_found": False,
            "clang_cl_found": False,
            "build_retry_allowed": False,
            "build_retry_blocked": True,
            "build_retry_attempted": False,
            "build_attempted": False,
            "build_succeeded": False,
            "helper_compile_reached": False,
            "compiled_helper_available": False,
            "python_function_available": False,
            "runtime_writer_created": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "ndc_runtime_cpp_helper_build_retry_precondition_toolchain_blocked",
            "source_gate_count": 1,
            "upstream_source_gate_count": s58["summary"]["source_gate_count"],
            "payload_count": 20,
            "expected_event_count": 20,
            "installed_msvc_version_count": len(installed_versions),
            "banned_msvc_version_count": len(banned_versions),
            "supported_msvc_version_found": False,
            "required_toolchain_hint": "14.50.35717",
            "clang_cl_found": False,
            "toolchain_blocker_detected": True,
            "banned_msvc_range_detected": True,
            "build_retry_precondition_row_count": len(rows),
            "build_retry_allowed_count": 0,
            "build_retry_blocked_count": len(rows),
            "build_retry_attempted_count": 0,
            "build_retry_allowed": False,
            "build_retry_blocked": True,
            "build_retry_attempted": False,
            "build_attempted": False,
            "build_succeeded": False,
            "helper_compile_reached": False,
            "compiled_helper_available": False,
            "python_function_available": False,
            "runtime_payload_write_attempted": False,
            "runtime_writer_created": False,
            "runtime_payload_write_succeeded": False,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": "build_retry_preconditions_failed_no_supported_cpp_toolchain",
            "boundary": (
                "S76 NDC runtime C++ helper build retry precondition over S58 only; "
                "it verifies that BuildPlugin retry remains blocked until a supported "
                "MSVC 14.50.35717 or clang-cl toolchain is available, and does not prove "
                "BuildPlugin retry, helper compilation, compiled helper availability, "
                "Python exposure, writer allocation, payload write success, runtime Data "
                "Channel receipt, impact frame render, visible Niagara, MRG AOV output, "
                "production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Install or point UE 5.8 at MSVC 14.50.35717 or another non-banned C++ toolchain.",
            "Retry S44 RunUAT BuildPlugin only after S76 preconditions pass.",
            "After helper compilation, expose ProbeNdcRawChannelWriterRouteJson and run positive Count writer/receipt gates.",
        ],
    }


def test_ndc_runtime_cpp_helper_build_retry_precondition_accepts_s58_toolchain_blocker(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_helper_build_retry_precondition_validator()
    check(_ndc_runtime_cpp_helper_build_retry_precondition_report_for(tmp_path))


def test_ndc_runtime_cpp_helper_build_retry_precondition_rejects_missing_s58_source(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_helper_build_retry_precondition_validator()
    report = _ndc_runtime_cpp_helper_build_retry_precondition_report_for(tmp_path)
    del report["source_reports"]["s58_ndc_runtime_cpp_toolchain_inventory"]

    with pytest.raises(SystemExit, match="S58"):
        check(report)


def test_ndc_runtime_cpp_helper_build_retry_precondition_rejects_retry_overclaims(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_helper_build_retry_precondition_validator()
    for field, message in [
        ("build_retry_allowed", "retry allowed"),
        ("build_retry_attempted", "retry attempt"),
        ("build_attempted", "build attempt"),
        ("build_succeeded", "build success"),
        ("helper_compile_reached", "helper compilation"),
        ("compiled_helper_available", "compiled helper"),
        ("python_function_available", "Python exposure"),
        ("runtime_writer_created", "writer allocation"),
        ("runtime_data_channel_receipt", "receipt"),
        ("visible_niagara", "visible Niagara"),
        ("final_toon_quality_verified", "final toon quality"),
    ]:
        report = _ndc_runtime_cpp_helper_build_retry_precondition_report_for(tmp_path)
        if field in report["build_retry_precondition"]:
            report["build_retry_precondition"][field] = True
        if field in report["validation"]:
            report["validation"][field] = True
        report["summary"][field] = True
        with pytest.raises(SystemExit, match=message):
            check(report)


def test_ndc_runtime_cpp_helper_build_retry_precondition_rejects_allowed_row(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_helper_build_retry_precondition_validator()
    report = _ndc_runtime_cpp_helper_build_retry_precondition_report_for(tmp_path)
    report["build_retry_precondition_rows"][0]["candidate_found"] = True
    report["build_retry_precondition_rows"][0]["candidate_paths"] = [
        "D:/vs2022/VC/Tools/MSVC/14.50.35717"
    ]
    report["build_retry_precondition_rows"][0]["build_retry_allowed"] = True

    with pytest.raises(SystemExit, match="retry allowed"):
        check(report)


def test_ndc_runtime_cpp_helper_build_retry_precondition_rejects_stale_s58_hash(
    tmp_path: Path,
) -> None:
    check = _ndc_runtime_cpp_helper_build_retry_precondition_validator()
    report = _ndc_runtime_cpp_helper_build_retry_precondition_report_for(tmp_path)
    report["source_reports"]["s58_ndc_runtime_cpp_toolchain_inventory"]["sha256"] = "0" * 64

    with pytest.raises(SystemExit, match="hash is stale"):
        check(report)


def test_ndc_runtime_cpp_helper_build_retry_precondition_gate_is_wired_into_validation() -> None:
    assert "ue_ndc_runtime_cpp_helper_build_retry_precondition.schema.json" in validator.REQUIRED_FILES
    assert "ue_ndc_runtime_cpp_helper_build_retry_precondition.latest.json" in validator.REQUIRED_FILES
    assert "scripts/toon_probe_ndc_runtime_cpp_helper_build_retry_precondition.py" in validator.REQUIRED_FILES
    assert (
        "ue_ndc_runtime_cpp_helper_build_retry_precondition.schema.json",
        "ue_ndc_runtime_cpp_helper_build_retry_precondition.latest.json",
    ) in validator.SCHEMA_PAIRS
    assert "ndc-runtime-cpp-helper-build-retry-precondition-probe" in validator.COVERAGE_PATTERNS
    assert callable(
        getattr(validator, "check_ue_ndc_runtime_cpp_helper_build_retry_precondition_report", None)
    )
    assert "check_ue_ndc_runtime_cpp_helper_build_retry_precondition_report()" in inspect.getsource(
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


def test_markdown_local_link_check_ignores_runtime_output_targets(tmp_path: Path) -> None:
    docs = tmp_path / "toon"
    docs.mkdir()
    (docs / "README.md").write_text(
        "[ignored runtime output](../outputs/toon/mrq/frame.png)\n",
        encoding="utf-8",
    )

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
