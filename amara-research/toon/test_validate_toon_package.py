from __future__ import annotations

import copy
import hashlib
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


def test_texture_material_adherence_report_rejects_ue_binding_overclaim(
    tmp_path: Path,
) -> None:
    check = _texture_material_adherence_validator()
    report = _texture_material_adherence_report_for(tmp_path)
    report["summary"]["materials_bound_in_ue"] = 2

    with pytest.raises(SystemExit, match="should not claim UE material bindings"):
        check(report)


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
