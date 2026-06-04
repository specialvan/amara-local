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


def test_lightweight_uproject_parser_scans_adjacent_project_manifest(tmp_path):
    project_file = tmp_path / "AzielArts_Material.uproject"
    project_file.write_text(
        json.dumps(
            {
                "FileVersion": 3,
                "EngineAssociation": "5.6",
                "Modules": [{"Name": "AzielArts_Material", "Type": "Runtime"}],
                "Plugins": [{"Name": "Niagara", "Enabled": True}, {"Name": "GeometryScript", "Enabled": True}],
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "Config").mkdir()
    (tmp_path / "Config" / "DefaultEngine.ini").write_text(
        "\n".join(
            [
                "[/Script/EngineSettings.GameMapsSettings]",
                "GameDefaultMap=/Game/Maps/Demo.Demo",
                "EditorStartupMap=/Game/Maps/Startup.Startup",
                "",
                "[/Script/Engine.RendererSettings]",
                "r.RayTracing=True",
                "",
                "[/Script/AndroidFileServerEditor.AndroidFileServerRuntimeSettings]",
                "SecurityToken=secret-value",
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "Plugins" / "LocalTools").mkdir(parents=True)
    (tmp_path / "Plugins" / "LocalTools" / "LocalTools.uplugin").write_text(
        json.dumps({"FriendlyName": "Local Tools"}),
        encoding="utf-8",
    )
    (tmp_path / "Content" / "Maps").mkdir(parents=True)
    (tmp_path / "Content" / "Materials").mkdir(parents=True)
    (tmp_path / "Content" / "Maps" / "Demo.umap").write_bytes(b"umap")
    (tmp_path / "Content" / "Materials" / "M_Water.uasset").write_bytes(b"uasset")

    result = inspect_project_file(project_file)

    assert result.status == "done"
    assert result.metadata["config_files"] == ["Config/DefaultEngine.ini"]
    assert result.metadata["plugin_descriptors"] == ["Plugins/LocalTools/LocalTools.uplugin"]
    assert result.metadata["ue_assets"] == [
        {"relative_path": "Content/Maps/Demo.umap", "type": "map"},
        {"relative_path": "Content/Materials/M_Water.uasset", "type": "asset"},
    ]
    assert result.metadata["asset_summary"] == {"asset": 1, "map": 1}
    assert result.metadata["config_summary"]["files_count"] == 1
    assert result.metadata["config_summary"]["entries_count"] == 4
    assert {
        "file": "Config/DefaultEngine.ini",
        "section": "/Script/EngineSettings.GameMapsSettings",
        "key": "GameDefaultMap",
        "value": "/Game/Maps/Demo.Demo",
    } in result.metadata["config_summary"]["entries"]
    assert result.metadata["map_references"] == [
        {
            "file": "Config/DefaultEngine.ini",
            "section": "/Script/EngineSettings.GameMapsSettings",
            "key": "GameDefaultMap",
            "value": "/Game/Maps/Demo.Demo",
        },
        {
            "file": "Config/DefaultEngine.ini",
            "section": "/Script/EngineSettings.GameMapsSettings",
            "key": "EditorStartupMap",
            "value": "/Game/Maps/Startup.Startup",
        },
    ]
    assert {
        "file": "Config/DefaultEngine.ini",
        "section": "/Script/AndroidFileServerEditor.AndroidFileServerRuntimeSettings",
        "key": "SecurityToken",
        "value": "<redacted>",
    } in result.metadata["config_summary"]["entries"]


def test_lightweight_uproject_manifest_reports_truncated_asset_sample_with_total_counts(tmp_path):
    project_file = tmp_path / "LargeProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    content_dir = tmp_path / "Content"
    content_dir.mkdir()
    for index in range(201):
        (content_dir / f"Asset_{index:03d}.uasset").write_bytes(b"uasset")
    (content_dir / "Example.umap").write_bytes(b"umap")

    result = inspect_project_file(project_file)

    assert len(result.metadata["ue_assets"]) == 200
    assert result.metadata["ue_assets_count"] == 202
    assert result.metadata["ue_assets_truncated"] is True
    assert result.metadata["asset_summary"] == {"asset": 201, "map": 1}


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
