import json
from pathlib import Path

from study import cli
from study.assets.catalog_feed import catalog_asset_directory


def test_catalog_asset_directory_writes_shared_records_with_visual_refs(tmp_path):
    source = tmp_path / "asteroids"
    source.mkdir()
    (source / "asteroid_Lods_GRP.fbx").write_bytes(b"fbx")
    (source / "asteroid_Lods_GRP.obj").write_bytes(b"obj")
    (source / "preview.jpg").write_bytes(b"jpg")
    (source / "asteroid_GEO_GRP_1001_Diffuse.tif").write_bytes(b"tif")
    (source / "asteroid_SP_2.json").write_text('{"shader": "asteroid"}', encoding="utf-8")
    catalog_path = tmp_path / "asset_catalog.json"

    summary = catalog_asset_directory(source, catalog_path)
    records = json.loads(catalog_path.read_text(encoding="utf-8"))
    mesh_records = [record for record in records if record["type"] == "StaticMeshCandidate"]

    assert summary["assets_cataloged"] == 5
    assert len(records) == 5
    assert len(mesh_records) == 2
    assert all(record["visual_refs"] == [str(source / "preview.jpg")] for record in mesh_records)
    assert records[0]["source"]["content_hash"].startswith("sha256:")


def test_catalog_asset_directory_matches_static_mesh_to_nearest_named_preview(tmp_path):
    source = tmp_path / "assets"
    rock_dir = source / "rock"
    crater_dir = source / "crater"
    rock_dir.mkdir(parents=True)
    crater_dir.mkdir(parents=True)
    (source / "root_preview.jpg").write_bytes(b"root")
    (rock_dir / "SM_Rock.fbx").write_bytes(b"rock mesh")
    (rock_dir / "SM_Rock_preview.png").write_bytes(b"rock preview")
    (rock_dir / "SM_Rock_swatch.png").write_bytes(b"rock swatch")
    (crater_dir / "SM_Crater.fbx").write_bytes(b"crater mesh")
    (crater_dir / "SM_Crater_preview.jpg").write_bytes(b"crater preview")
    catalog_path = tmp_path / "asset_catalog.json"

    catalog_asset_directory(source, catalog_path)
    records = json.loads(catalog_path.read_text(encoding="utf-8"))
    mesh_records = {
        Path(record["source"]["path"]).name: record
        for record in records
        if record["type"] == "StaticMeshCandidate"
    }

    assert mesh_records["SM_Rock.fbx"]["visual_refs"] == [str(rock_dir / "SM_Rock_preview.png")]
    assert mesh_records["SM_Crater.fbx"]["visual_refs"] == [str(crater_dir / "SM_Crater_preview.jpg")]


def test_catalog_assets_cli_writes_summary_and_catalog(tmp_path, capsys):
    source = tmp_path / "asteroids"
    source.mkdir()
    (source / "asteroid.fbx").write_bytes(b"fbx")
    (source / "pvw.jpg").write_bytes(b"jpg")
    catalog_path = tmp_path / "catalog.json"
    summary_path = tmp_path / "summary.json"

    exit_code = cli.main(
        [
            "catalog-assets",
            "--source",
            str(source),
            "--catalog",
            str(catalog_path),
            "--summary-output",
            str(summary_path),
            "--json",
        ]
    )

    printed = json.loads(capsys.readouterr().out)
    records = json.loads(catalog_path.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert printed["assets_cataloged"] == 2
    assert json.loads(summary_path.read_text(encoding="utf-8"))["assets_cataloged"] == 2
    assert records[0]["source"]["path"].endswith("asteroid.fbx")
