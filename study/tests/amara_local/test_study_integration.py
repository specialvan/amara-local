import json

from study.store.models import TechniqueCard
from study.store.sqlite_store import StudyStore


def test_amara_local_retrieves_technique_cards_from_study_store(tmp_path):
    from amara_local.knowledge.retrieve import retrieve_techniques

    store_db = tmp_path / "study.sqlite"
    store = StudyStore(store_db)
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="project/water",
            title="58_Water_Attack",
            source={"path": "study/work/58_Water_Attack.liquigen", "kind": "project_file"},
            content_hash="sha256:" + "a" * 64,
            tools=["LiquiGen"],
            technique_tags=["project.liquigen", "fx.water_attack"],
            project_graph={"metadata": {"app_id": "liquigen"}},
            executable_confidence="high",
        )
    )

    results = retrieve_techniques("water attack", store_db=store_db, limit=3)

    assert len(results) == 1
    assert results[0]["card_id"] == "project/water"
    assert results[0]["executable_confidence"] == "high"
    assert results[0]["project_graph"] == {"metadata": {"app_id": "liquigen"}}

    light_results = retrieve_techniques("water attack", store_db=store_db, limit=3, include_payload=False)

    assert "project_graph" not in light_results[0]


def test_amara_local_reads_multiple_study_asset_catalogs_with_hash_dedupe(tmp_path):
    from amara_local.assets.catalog import find_assets, read_asset_catalogs

    asteroid = {
        "asset_path": "/Game/AI_Assets/asteroid_Lods_GRP",
        "type": "StaticMeshCandidate",
        "bounds_cm": {"x": 0.0, "y": 0.0, "z": 0.0},
        "tags": ["asset.fbx", "source.study"],
        "source": {"path": "E:/assets/asteroid.fbx", "content_hash": "sha256:" + "a" * 64},
    }
    duplicate_asteroid = {**asteroid, "source": {"path": "study/work/asteroid.fbx", "content_hash": "sha256:" + "a" * 64}}
    fountain = {
        "asset_path": "/Game/AI_Assets/fountain",
        "type": "StaticMeshCandidate",
        "bounds_cm": {"x": 0.0, "y": 0.0, "z": 0.0},
        "tags": ["asset.fbx", "source.study"],
        "source": {"path": "study/work/fountain.fbx", "content_hash": "sha256:" + "b" * 64},
    }
    catalog_a = tmp_path / "asteroids.json"
    catalog_b = tmp_path / "all_sources.json"
    catalog_a.write_text(json.dumps([asteroid]), encoding="utf-8")
    catalog_b.write_text(json.dumps([duplicate_asteroid, fountain]), encoding="utf-8")

    records = read_asset_catalogs([catalog_a, catalog_b])
    matches = find_assets("fountain fbx", catalog_paths=[catalog_a, catalog_b])

    assert [record["asset_path"] for record in records] == [
        "/Game/AI_Assets/asteroid_Lods_GRP",
        "/Game/AI_Assets/fountain",
    ]
    assert matches[0]["asset_path"] == "/Game/AI_Assets/fountain"


def test_amara_local_reads_study_asset_catalog(tmp_path):
    from amara_local.assets.catalog import find_assets, read_asset_catalog

    catalog_path = tmp_path / "assets.json"
    catalog_path.write_text(
        json.dumps(
            [
                {
                    "asset_path": "/Game/AI_Assets/asteroid_Lods_GRP",
                    "type": "StaticMeshCandidate",
                    "bounds_cm": {"x": 0.0, "y": 0.0, "z": 0.0},
                    "tags": ["asset.fbx", "source.study"],
                    "approved_use": [],
                    "quality_flag": "candidate",
                    "visual_refs": ["E:/panbaidu/小行星资产/PVW.jpg"],
                    "text_embedding_ref": "",
                    "visual_embedding_ref": "",
                    "risk": "review",
                    "source": {
                        "path": "E:/panbaidu/小行星资产/asteroid_Lods_GRP.fbx",
                        "content_hash": "sha256:" + "b" * 64,
                    },
                }
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    records = read_asset_catalog(catalog_path)
    matches = find_assets("asteroid fbx", catalog_path=catalog_path)

    assert records[0]["asset_path"] == "/Game/AI_Assets/asteroid_Lods_GRP"
    assert matches[0]["asset_path"] == "/Game/AI_Assets/asteroid_Lods_GRP"
    assert matches[0]["visual_refs"] == ["E:/panbaidu/小行星资产/PVW.jpg"]
