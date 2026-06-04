import json

from study.assets.catalog_schema import AssetCatalogItem
from study.store.models import IngestItem, TechniqueCard
from study.store.sqlite_store import StudyStore


def test_s03_technique_card_schema_round_trips_dummy_card(tmp_path):
    card = TechniqueCard(
        card_id="dummy/water_attack",
        title="Water attack dummy",
        source={
            "course": "fixture",
            "path": "study/fixtures/water_attack.zip",
            "kind": "project_zip",
        },
        content_hash="sha256:" + "a" * 64,
        tools=["Houdini", "UE5"],
        technique_tags=["fx.water_attack"],
        narration=[{"t": "00:01", "text": "shape the water column"}],
        screen_ocr=[{"t": "00:02", "nodes": ["curlnoise1"], "params": {"Strength": "200"}}],
        project_graph={"nodes": [{"name": "curlnoise1", "type": "noise"}], "params": {"Strength": 200}},
        maps_to_templates=["niagara.water_attack"],
        executable_confidence="high",
        review_status="auto",
        embedding_ref="vec://kb/dummy_water_attack",
    )
    store = StudyStore(tmp_path / "study.sqlite")

    store.initialize()
    store.upsert_card(card, embedding=[0.1, 0.2, 0.3])
    loaded = store.get_card("dummy/water_attack")

    assert loaded == card
    assert store.get_embedding("dummy/water_attack") == [0.1, 0.2, 0.3]


def test_s03_ingest_item_schema_supports_blockers_and_done_tiers():
    item = IngestItem(
        item_id="item-001",
        path="E:/panbaidu/RedefineFX LiquiGen工程/58_Water_Attack.zip",
        kind="project_zip",
        content_hash="sha256:" + "b" * 64,
        tier_done=["S06"],
        status="blocked",
        blocker="outputs/blockers/item-001.md",
    )

    payload = item.model_dump(mode="json")

    assert payload["status"] == "blocked"
    assert payload["tier_done"] == ["S06"]
    assert payload["blocker"] == "outputs/blockers/item-001.md"


def test_s03_asset_catalog_item_matches_amara_shared_record_format():
    item = AssetCatalogItem(
        asset_path="/Game/AI_Assets/Asteroids/SM_Asteroid_01",
        type="StaticMesh",
        bounds_cm={"x": 120.0, "y": 95.0, "z": 88.0},
        tags=["asset.asteroid", "style.space"],
        approved_use=["background", "midground"],
        quality_flag="approved",
        visual_refs=["outputs/catalog/SM_Asteroid_01_front.png"],
        text_embedding_ref="vec://text/SM_Asteroid_01",
        visual_embedding_ref="vec://clip/SM_Asteroid_01",
        risk="safe",
        source={"path": "E:/panbaidu/小行星资产/SM_Asteroid_01.fbx", "content_hash": "sha256:" + "c" * 64},
    )

    payload = item.to_shared_record()

    assert json.loads(json.dumps(payload, ensure_ascii=False)) == payload
    assert payload["asset_path"] == "/Game/AI_Assets/Asteroids/SM_Asteroid_01"
    assert payload["bounds_cm"]["x"] == 120.0
    assert payload["quality_flag"] == "approved"
    assert payload["source"]["content_hash"].startswith("sha256:")
