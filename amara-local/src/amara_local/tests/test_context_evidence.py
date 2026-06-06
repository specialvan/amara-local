import pytest

from amara_local.context.gdep import (
    build_gdep_context_evidence,
    collect_gdep_context_evidence,
)
from amara_local.context.unreal_api_mcp import (
    build_unreal_api_context_evidence,
    collect_unreal_api_context_evidence,
)


def test_unreal_api_context_evidence_is_side_channel_with_license_record():
    payload = {
        "symbol": "CreateNiagaraSystem",
        "deprecated": False,
        "signature": "CreateNiagaraSystem(assetName, assetPath, templateSystem)",
    }

    evidence = build_unreal_api_context_evidence(
        query="Niagara CreateNiagaraSystem signature",
        payload=payload,
        endpoint="http://127.0.0.1:8765/mcp",
        captured_at="2026-06-06T12:00:00Z",
    )

    assert evidence == {
        "evidence_type": "amara_local.context_evidence",
        "schema_version": "1.0",
        "source_id": "unreal_api_mcp",
        "status": "available",
        "captured_at": "2026-06-06T12:00:00Z",
        "query": "Niagara CreateNiagaraSystem signature",
        "purpose": "UE API signatures and deprecation checks",
        "endpoint": "http://127.0.0.1:8765/mcp",
        "operation_plan_dependency": False,
        "execute_path": False,
        "blockers": [],
        "payload": payload,
        "license": {
            "name": "PolyForm Noncommercial",
            "commercial_use": "not_allowed_without_license_review",
            "notes": "Context-only reference source; never enters automatic execute.",
        },
    }


def test_unreal_api_context_probe_failure_becomes_blocker_not_empty_payload():
    def failing_probe(query):
        raise RuntimeError(f"timeout while querying {query}")

    evidence = collect_unreal_api_context_evidence(
        query="deprecated Sequencer API",
        endpoint="http://127.0.0.1:8765/mcp",
        probe=failing_probe,
        captured_at="2026-06-06T12:00:00Z",
    )

    assert evidence["status"] == "blocked"
    assert evidence["payload"] == {}
    assert evidence["blockers"] == [
        "unreal_api_mcp context probe failed: timeout while querying deprecated Sequencer API"
    ]
    assert evidence["operation_plan_dependency"] is False
    assert evidence["execute_path"] is False


def test_gdep_context_evidence_records_project_impact_license_and_payload():
    evidence = build_gdep_context_evidence(
        query="Niagara asset impact",
        payload={
            "affected_modules": ["MoonAttack"],
            "asset_references": ["/Game/AI_Drafts/Niagara/NS_Test"],
        },
        endpoint="file:///D:/workspace/ue5-niagara",
        captured_at="2026-06-06T12:00:00Z",
    )

    assert evidence["source_id"] == "gdep"
    assert evidence["purpose"] == "project structure and impact analysis"
    assert evidence["license"] == {
        "name": "Apache-2.0",
        "commercial_use": "allowed_with_notice",
        "notes": "Context-only project analysis source; never enters automatic execute.",
    }
    assert evidence["status"] == "available"
    assert evidence["payload"]["affected_modules"] == ["MoonAttack"]


def test_gdep_local_project_probe_collects_read_only_impact_evidence(tmp_path):
    source_file = tmp_path / "Source" / "MoonAttack" / "InkImpact.cpp"
    source_file.parent.mkdir(parents=True)
    source_file.write_text(
        'LoadObject(nullptr, TEXT("/Game/AI_Drafts/Niagara/NS_InkImpact"));\n',
        encoding="utf-8",
    )
    config_file = tmp_path / "Config" / "DefaultGame.ini"
    config_file.parent.mkdir()
    config_file.write_text(
        "NiagaraSystem=/Game/VFX/NS_Template\n",
        encoding="utf-8",
    )

    evidence = collect_gdep_context_evidence(
        query="Niagara impact surface",
        project_root=tmp_path,
        captured_at="2026-06-06T12:00:00Z",
    )

    payload = evidence["payload"]
    assert evidence["source_id"] == "gdep"
    assert evidence["status"] == "available"
    assert evidence["operation_plan_dependency"] is False
    assert evidence["execute_path"] is False
    assert evidence["endpoint"] == tmp_path.resolve().as_uri()
    assert payload["probe_method"] == "local_read_only_project_scan"
    assert payload["project_root"] == str(tmp_path.resolve())
    assert payload["matched_files"] == [
        {
            "path": "Config/DefaultGame.ini",
            "kind": "config",
            "matched_terms": ["niagara"],
        },
        {
            "path": "Source/MoonAttack/InkImpact.cpp",
            "kind": "source",
            "matched_terms": ["niagara"],
        },
    ]
    assert payload["affected_modules"] == ["MoonAttack"]
    assert payload["asset_references"] == [
        "/Game/AI_Drafts/Niagara/NS_InkImpact",
        "/Game/VFX/NS_Template",
    ]


def test_gdep_local_project_probe_missing_root_becomes_blocker(tmp_path):
    missing_root = tmp_path / "missing"

    evidence = collect_gdep_context_evidence(
        query="Niagara impact surface",
        project_root=missing_root,
        captured_at="2026-06-06T12:00:00Z",
    )

    assert evidence["status"] == "blocked"
    assert evidence["payload"] == {}
    assert evidence["blockers"] == [
        f"gdep project root is not a directory: {missing_root.resolve()}"
    ]


def test_gdep_local_project_probe_indexes_content_asset_paths(tmp_path):
    asset_path = (
        tmp_path
        / "Content"
        / "Amara"
        / "Toon"
        / "FX"
        / "Niagara"
        / "NS_InkImpact.uasset"
    )
    asset_path.parent.mkdir(parents=True)
    asset_path.write_bytes(b"\x00\x01binary uasset placeholder")

    evidence = collect_gdep_context_evidence(
        query="Niagara impact surface",
        project_root=tmp_path,
        captured_at="2026-06-06T12:00:00Z",
    )

    payload = evidence["payload"]
    assert payload["matched_files"] == [
        {
            "path": "Content/Amara/Toon/FX/Niagara/NS_InkImpact.uasset",
            "kind": "content",
            "matched_terms": ["niagara"],
        }
    ]
    assert payload["asset_references"] == [
        "/Game/Amara/Toon/FX/Niagara/NS_InkImpact"
    ]


def test_gdep_local_project_probe_does_not_read_binary_asset_payloads(tmp_path):
    asset_path = tmp_path / "Content" / "Amara" / "Toon" / "FX" / "NS_Test.uasset"
    asset_path.parent.mkdir(parents=True)
    asset_path.write_bytes(b"\x00/Game/Hidden/BinaryOnlyReference\x00")

    evidence = collect_gdep_context_evidence(
        query="toon fx",
        project_root=tmp_path,
        captured_at="2026-06-06T12:00:00Z",
    )

    assert evidence["payload"]["asset_references"] == [
        "/Game/Amara/Toon/FX/NS_Test"
    ]


def test_context_evidence_requires_payload_for_available_status():
    with pytest.raises(ValueError, match="payload is required"):
        build_gdep_context_evidence(
            query="empty project impact",
            payload={},
            captured_at="2026-06-06T12:00:00Z",
        )
