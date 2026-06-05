import json

from study import cli
from study.cards.embeddings import local_card_embedding
from study.store.models import TechniqueCard
from study.store.retrieval import query_cards
from study.store.sqlite_store import StudyStore


def test_query_cards_searches_title_tags_and_project_graph(tmp_path):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="project/water",
            title="58_Water_Attack",
            source={"path": "study/work/58_Water_Attack.liquigen", "kind": "project_file"},
            content_hash="sha256:" + "a" * 64,
            tools=["LiquiGen"],
            technique_tags=["project.liquigen", "fx.water_attack"],
            project_graph={"metadata": {"app_id": "liquigen", "app_version": "1.0.0-pre-release"}},
            executable_confidence="high",
        )
    )
    store.upsert_card(
        TechniqueCard(
            card_id="project/portal",
            title="29_Water_Portal",
            source={"path": "study/work/29_Water_Portal.liquigen", "kind": "project_file"},
            content_hash="sha256:" + "b" * 64,
            tools=["LiquiGen"],
            technique_tags=["project.liquigen", "fx.portal"],
            project_graph={"metadata": {"app_id": "liquigen"}},
            executable_confidence="high",
        )
    )

    results = query_cards(tmp_path / "study.sqlite", "water attack", limit=3)

    assert [result.card.card_id for result in results] == ["project/water"]
    assert results[0].score > 0
    assert "title" in results[0].matched_fields


def test_kb_query_cli_returns_json_results(tmp_path, capsys):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="project/gravity",
            title="57_gravity",
            source={"path": "study/work/57_gravity.liquigen", "kind": "project_file"},
            content_hash="sha256:" + "c" * 64,
            tools=["LiquiGen"],
            technique_tags=["project.liquigen", "fx.gravity"],
            project_graph={"metadata": {"app_id": "liquigen"}},
            executable_confidence="high",
        )
    )

    exit_code = cli.main(["kb", "query", "--store-db", str(tmp_path / "study.sqlite"), "--query", "gravity", "--json"])

    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert payload["query"] == "gravity"
    assert payload["results"][0]["card_id"] == "project/gravity"
    assert "project_graph" not in payload["results"][0]


def test_kb_query_cli_can_include_payload_fields_for_consumers(tmp_path, capsys):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="project/ue",
            title="AzielArts_Material",
            source={"path": "G:/Project/AzielArts_Material.uproject", "kind": "project_file"},
            content_hash="sha256:" + "e" * 64,
            tools=["UE5"],
            technique_tags=["project.ue_project"],
            project_graph={"metadata": {"config_summary": {"entries_count": 4}}},
            assets=["Content/Maps/Demo.umap"],
            maps_to_templates=["ue.landscape_material"],
            executable_confidence="high",
        )
    )

    exit_code = cli.main(
        [
            "kb",
            "query",
            "--store-db",
            str(tmp_path / "study.sqlite"),
            "--query",
            "config entries",
            "--include-payload",
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    result = payload["results"][0]

    assert exit_code == 0
    assert result["card_id"] == "project/ue"
    assert result["project_graph"]["metadata"]["config_summary"]["entries_count"] == 4
    assert result["assets"] == ["Content/Maps/Demo.umap"]
    assert result["maps_to_templates"] == ["ue.landscape_material"]


def test_query_cards_matches_fragmented_pdf_text_tokens(tmp_path):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="doc/vat",
            title="Lesson PDF",
            source={"path": "study/work/lesson.pdf", "kind": "pdf"},
            content_hash="sha256:" + "d" * 64,
            technique_tags=["doc.lightweight"],
            narration=[
                {
                    "t": "doc",
                    "text": "V\nA\nT\nV\nerte\nx\nAnim\nation\nT\nexture\nHoudini\nSideFX",
                }
            ],
            executable_confidence="low",
        )
    )

    results = query_cards(tmp_path / "study.sqlite", "VAT Houdini", limit=3)

    assert [result.card.card_id for result in results] == ["doc/vat"]
    assert "narration" in results[0].matched_fields


def test_query_cards_searches_template_candidates_and_asset_refs(tmp_path):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="project/water",
            title="58_Water_Attack",
            source={"path": "study/work/58_Water_Attack.liquigen", "kind": "project_file"},
            content_hash="sha256:" + "f" * 64,
            tools=["LiquiGen"],
            technique_tags=["project.liquigen"],
            maps_to_templates=["niagara.water_attack"],
            assets=["Content/Materials/M_Water.uasset"],
            executable_confidence="high",
        )
    )

    template_results = query_cards(tmp_path / "study.sqlite", "niagara water_attack", limit=3)
    asset_results = query_cards(tmp_path / "study.sqlite", "M_Water", limit=3)

    assert [result.card.card_id for result in template_results] == ["project/water"]
    assert "maps_to_templates" in template_results[0].matched_fields
    assert [result.card.card_id for result in asset_results] == ["project/water"]
    assert "assets" in asset_results[0].matched_fields


def test_query_cards_uses_local_embedding_fallback_when_strict_tokens_do_not_all_match(tmp_path):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    water_card = TechniqueCard(
        card_id="project/water",
        title="58_Water_Attack",
        source={"path": "study/work/58_Water_Attack.liquigen", "kind": "project_file"},
        content_hash="sha256:" + "1" * 64,
        tools=["LiquiGen"],
        technique_tags=["project.liquigen", "fx.water_attack"],
        maps_to_templates=["niagara.water_attack"],
        executable_confidence="high",
        embedding_ref="vec://study/local-hash/project/water",
    )
    gravity_card = TechniqueCard(
        card_id="project/gravity",
        title="57_gravity",
        source={"path": "study/work/57_gravity.liquigen", "kind": "project_file"},
        content_hash="sha256:" + "2" * 64,
        tools=["LiquiGen"],
        technique_tags=["project.liquigen", "fx.gravity"],
        maps_to_templates=["niagara.gravity_field"],
        executable_confidence="high",
        embedding_ref="vec://study/local-hash/project/gravity",
    )
    store.upsert_card(water_card, embedding=local_card_embedding(water_card))
    store.upsert_card(gravity_card, embedding=local_card_embedding(gravity_card))

    results = query_cards(tmp_path / "study.sqlite", "water attack impact", limit=3)

    assert [result.card.card_id for result in results] == ["project/water"]
    assert "embedding" in results[0].matched_fields
