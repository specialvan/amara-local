import json

from study.parse.project_files import inspect_project_file


def test_lightweight_uproject_parser_extracts_modules_and_plugins(tmp_path):
    project_file = tmp_path / "MoonAttack.uproject"
    project_file.write_text(
        json.dumps(
            {
                "FileVersion": 3,
                "EngineAssociation": "5.3",
                "Modules": [{"Name": "MoonAttack", "Type": "Runtime"}],
                "Plugins": [{"Name": "Niagara", "Enabled": True}, {"Name": "ChaosNiagara", "Enabled": False}],
            }
        ),
        encoding="utf-8",
    )

    result = inspect_project_file(project_file)

    assert result.status == "done"
    assert result.project_type == "ue_project"
    assert result.tools == ["UE5"]
    assert result.metadata["engine_association"] == "5.3"
    assert result.metadata["modules"] == ["MoonAttack"]
    assert result.metadata["plugins_enabled"] == ["Niagara"]


def test_lightweight_usd_parser_reads_header_without_external_tools(tmp_path):
    usd_file = tmp_path / "material.usd"
    usd_file.write_text("#usda 1.0\n\ndef Material \"Water\" {}\n", encoding="utf-8")

    result = inspect_project_file(usd_file)

    assert result.status == "done"
    assert result.project_type == "usd"
    assert result.tools == ["USD"]
    assert "#usda 1.0" in result.metadata["header"]


def test_houdini_hip_parser_reports_blocker_without_hython(tmp_path):
    hip_file = tmp_path / "scene.hip"
    hip_file.write_bytes(b"hip binary payload")

    result = inspect_project_file(hip_file, hython_available=False)

    assert result.status == "blocked"
    assert result.project_type == "houdini"
    assert result.tools == ["Houdini"]
    assert "hython" in result.blocker.lower()


def test_lightweight_liquigen_parser_extracts_binary_metadata_strings(tmp_path):
    liquigen_file = tmp_path / "58_Water_Attack.liquigen"
    liquigen_file.write_bytes(
        b"\x00app_id\x00liquigen\x00app_version\x001.0.0-pre-release\x00frame_rate\x00data\xff"
    )

    result = inspect_project_file(liquigen_file)

    assert result.status == "done"
    assert result.project_type == "liquigen"
    assert result.tools == ["LiquiGen"]
    assert result.metadata["app_id"] == "liquigen"
    assert "app_version" in result.metadata["strings"]
