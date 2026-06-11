import json

from study import cli
from study.cards.embeddings import local_card_embedding, local_text_embedding
from study.store.models import TechniqueCard
from study.store.retrieval import query_cards
from study.store.stats import summarize_store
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


def test_query_cards_does_not_compact_cjk_tokens_across_plain_spaces(tmp_path):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="doc/cjk-spaced",
            title="CJK spaced notes",
            source={"path": "study/work/cjk.txt", "kind": "doc"},
            content_hash="sha256:" + "e" * 64,
            narration=[
                {
                    "t": "doc",
                    "text": "水 攻 uses separate labels here, followed by spray impact notes",
                }
            ],
            executable_confidence="low",
        )
    )

    results = query_cards(tmp_path / "study.sqlite", "水攻", limit=3)

    assert results == []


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


def test_query_cards_searches_and_returns_asset_details_for_consumers(tmp_path, capsys):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="project/typed-assets",
            title="Typed Asset Project",
            source={"path": "study/work/TypedAssetProject.uproject", "kind": "project_file"},
            content_hash="sha256:" + "a" * 64,
            technique_tags=["project.ue_project"],
            asset_details=[
                {
                    "reference": "/Game/FX/NS_ConfigSplash.NS_ConfigSplash",
                    "source": "config",
                    "inferred_type": "niagara_system",
                    "file": "Config/DefaultGame.ini",
                }
            ],
            executable_confidence="low",
        )
    )

    results = query_cards(tmp_path / "study.sqlite", "niagara_system DefaultGame", limit=3)

    assert [result.card.card_id for result in results] == ["project/typed-assets"]
    assert "asset_details" in results[0].matched_fields

    exit_code = cli.main(
        [
            "kb",
            "query",
            "--store-db",
            str(tmp_path / "study.sqlite"),
            "--query",
            "niagara_system DefaultGame",
            "--include-payload",
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert payload["results"][0]["asset_details"] == [
        {
            "reference": "/Game/FX/NS_ConfigSplash.NS_ConfigSplash",
            "source": "config",
            "inferred_type": "niagara_system",
            "file": "Config/DefaultGame.ini",
        }
    ]


def test_query_cards_searches_and_returns_script_reference_details_for_consumers(tmp_path, capsys):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="project/script-refs",
            title="Script Reference Project",
            source={"path": "study/work/ScriptReferenceProject.uproject", "kind": "project_file"},
            content_hash="sha256:" + "b" * 64,
            tools=["UE5"],
            technique_tags=["project.ue_project", "ue.niagara"],
            script_reference_details=[
                {
                    "reference": "/Script/Engine.StaticMesh",
                    "source": "config",
                    "module": "Engine",
                    "symbol": "StaticMesh",
                    "domain": "static_mesh",
                    "file": "Config/DefaultGame.ini",
                    "key": "PreviewMeshClass",
                },
                {
                    "reference": "/Script/Niagara.NiagaraComponent",
                    "source": "source_code",
                    "module": "Niagara",
                    "symbol": "NiagaraComponent",
                    "domain": "niagara",
                    "file": "Source/ScriptReferenceProject/ScriptRefs.cpp",
                },
            ],
            executable_confidence="low",
        )
    )

    results = query_cards(tmp_path / "study.sqlite", "NiagaraComponent source_code", limit=3)

    assert [result.card.card_id for result in results] == ["project/script-refs"]
    assert "script_reference_details" in results[0].matched_fields

    exit_code = cli.main(
        [
            "kb",
            "query",
            "--store-db",
            str(tmp_path / "study.sqlite"),
            "--query",
            "NiagaraComponent source_code",
            "--payload-field",
            "script_reference_details",
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    result = payload["results"][0]

    assert exit_code == 0
    assert "project_graph" not in result
    assert "assets" not in result
    assert "asset_details" not in result
    assert result["script_reference_details"] == [
        {
            "reference": "/Script/Engine.StaticMesh",
            "source": "config",
            "module": "Engine",
            "symbol": "StaticMesh",
            "domain": "static_mesh",
            "file": "Config/DefaultGame.ini",
            "key": "PreviewMeshClass",
        },
        {
            "reference": "/Script/Niagara.NiagaraComponent",
            "source": "source_code",
            "module": "Niagara",
            "symbol": "NiagaraComponent",
            "domain": "niagara",
            "file": "Source/ScriptReferenceProject/ScriptRefs.cpp",
        },
    ]


def test_kb_query_cli_can_write_compact_asset_details_payload(tmp_path, capsys):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="project/typed-assets",
            title="Typed Asset Project",
            source={"path": "study/work/TypedAssetProject.uproject", "kind": "project_file"},
            content_hash="sha256:" + "b" * 64,
            technique_tags=["project.ue_project"],
            project_graph={"metadata": {"config_asset_type_summary": {"niagara_system": 1}}},
            asset_details=[
                {
                    "reference": "/Game/FX/NS_ConfigSplash.NS_ConfigSplash",
                    "source": "config",
                    "inferred_type": "niagara_system",
                },
                {
                    "reference": "Content/Materials/M_ConfigSplash.uasset",
                    "source": "content",
                    "inferred_type": "material",
                },
            ],
            maps_to_templates=["niagara.fx_system"],
            executable_confidence="low",
        )
    )
    output = tmp_path / "typed_asset_query.json"

    exit_code = cli.main(
        [
            "kb",
            "query",
            "--store-db",
            str(tmp_path / "study.sqlite"),
            "--query",
            "config niagara_system",
            "--include-payload",
            "--asset-details-limit",
            "1",
            "--payload-field",
            "asset_details",
            "--payload-field",
            "maps_to_templates",
            "--output",
            str(output),
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    output_payload = json.loads(output.read_text(encoding="utf-8"))
    result = payload["results"][0]

    assert exit_code == 0
    assert output_payload == payload
    assert "project_graph" not in result
    assert "assets" not in result
    assert result["maps_to_templates"] == ["niagara.fx_system"]
    assert result["asset_details_total"] == 2
    assert result["asset_details_truncated"] is True
    assert result["asset_details"] == [
        {
            "reference": "/Game/FX/NS_ConfigSplash.NS_ConfigSplash",
            "source": "config",
            "inferred_type": "niagara_system",
        }
    ]


def test_kb_query_cli_can_filter_asset_details_by_source_and_type(tmp_path, capsys):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="project/typed-assets",
            title="Typed Asset Project",
            source={"path": "study/work/TypedAssetProject.uproject", "kind": "project_file"},
            content_hash="sha256:" + "c" * 64,
            technique_tags=["project.ue_project"],
            project_graph={"metadata": {"config_summary": {"entries_count": 2}}},
            asset_details=[
                {
                    "reference": "/Game/Maps/L_Example.L_Example",
                    "source": "config",
                    "inferred_type": "map",
                    "file": "Config/DefaultEngine.ini",
                },
                {
                    "reference": "Content/Materials/M_ConfigSplash.uasset",
                    "source": "content",
                    "inferred_type": "material",
                },
                {
                    "reference": "/Game/FX/NS_ConfigSplash.NS_ConfigSplash",
                    "source": "config",
                    "inferred_type": "niagara_system",
                },
            ],
            executable_confidence="low",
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
            "--payload-field",
            "asset_details",
            "--asset-detail-source",
            "config",
            "--asset-detail-type",
            "map",
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    result = payload["results"][0]

    assert exit_code == 0
    assert result["asset_details_total"] == 3
    assert result["asset_details_filtered_total"] == 1
    assert result["asset_details_truncated"] is False
    assert result["asset_details"] == [
        {
            "reference": "/Game/Maps/L_Example.L_Example",
            "source": "config",
            "inferred_type": "map",
            "file": "Config/DefaultEngine.ini",
        }
    ]


def test_kb_query_cli_can_filter_asset_details_by_content_source(tmp_path, capsys):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="project/content-origin-assets",
            title="Content Origin Project",
            source={"path": "study/work/ContentOriginProject.uproject", "kind": "project_file"},
            content_hash="sha256:" + "d" * 64,
            technique_tags=["project.ue_project"],
            project_graph={"metadata": {"ue_assets_count": 3}},
            asset_details=[
                {
                    "reference": "Content/Materials/M_ProjectWater.uasset",
                    "source": "content",
                    "content_source": "project",
                    "inferred_type": "material",
                },
                {
                    "reference": "Plugins/FXTools/Content/FX/NS_PluginSplash.uasset",
                    "source": "content",
                    "content_source": "plugin",
                    "plugin_name": "FXTools",
                    "inferred_type": "niagara_system",
                },
                {
                    "reference": "/Game/Maps/L_Startup.L_Startup",
                    "source": "config",
                    "inferred_type": "map",
                },
            ],
            executable_confidence="low",
        )
    )

    exit_code = cli.main(
        [
            "kb",
            "query",
            "--store-db",
            str(tmp_path / "study.sqlite"),
            "--query",
            "content origin",
            "--payload-field",
            "asset_details",
            "--asset-detail-source",
            "content",
            "--asset-detail-content-source",
            "plugin",
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    result = payload["results"][0]

    assert exit_code == 0
    assert result["asset_details_total"] == 3
    assert result["asset_details_filtered_total"] == 1
    assert result["asset_details_truncated"] is False
    assert result["asset_details"] == [
        {
            "reference": "Plugins/FXTools/Content/FX/NS_PluginSplash.uasset",
            "source": "content",
            "content_source": "plugin",
            "plugin_name": "FXTools",
            "inferred_type": "niagara_system",
        }
    ]


def test_kb_query_cli_can_filter_asset_details_by_plugin_name(tmp_path, capsys):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="project/plugin-origin-assets",
            title="Plugin Origin Project",
            source={"path": "study/work/PluginOriginProject.uproject", "kind": "project_file"},
            content_hash="sha256:" + "e" * 64,
            technique_tags=["project.ue_project"],
            project_graph={"metadata": {"ue_assets_count": 4}},
            asset_details=[
                {
                    "reference": "Plugins/FXTools/Content/FX/NS_PluginSplash.uasset",
                    "source": "content",
                    "content_source": "plugin",
                    "plugin_name": "FXTools",
                    "inferred_type": "niagara_system",
                },
                {
                    "reference": "Plugins/FluidPack/Content/Materials/M_PluginWater.uasset",
                    "source": "content",
                    "content_source": "plugin",
                    "plugin_name": "FluidPack",
                    "inferred_type": "material",
                },
                {
                    "reference": "Content/Materials/M_ProjectWater.uasset",
                    "source": "content",
                    "content_source": "project",
                    "inferred_type": "material",
                },
            ],
            executable_confidence="low",
        )
    )

    exit_code = cli.main(
        [
            "kb",
            "query",
            "--store-db",
            str(tmp_path / "study.sqlite"),
            "--query",
            "plugin origin",
            "--payload-field",
            "asset_details",
            "--asset-detail-source",
            "content",
            "--asset-detail-content-source",
            "plugin",
            "--asset-detail-plugin-name",
            "FXTools",
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    result = payload["results"][0]

    assert exit_code == 0
    assert result["asset_details_total"] == 3
    assert result["asset_details_filtered_total"] == 1
    assert result["asset_details_truncated"] is False
    assert result["asset_details"] == [
        {
            "reference": "Plugins/FXTools/Content/FX/NS_PluginSplash.uasset",
            "source": "content",
            "content_source": "plugin",
            "plugin_name": "FXTools",
            "inferred_type": "niagara_system",
        }
    ]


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
        asset_details=[
            {
                "reference": "/Game/FX/NS_WaterAttack.NS_WaterAttack",
                "source": "config",
                "inferred_type": "niagara_system",
            },
            {
                "reference": "Content/Materials/M_Water.uasset",
                "source": "content",
                "content_source": "project",
                "inferred_type": "material",
            },
            {
                "reference": "Plugins/FXTools/Content/FX/NS_PluginWater.uasset",
                "source": "content",
                "content_source": "plugin",
                "plugin_name": "FXTools",
                "inferred_type": "niagara_system",
            },
        ],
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


def test_query_cards_skips_non_local_hash_vectors_for_local_embedding_fallback(tmp_path):
    store = StudyStore(tmp_path / "study.sqlite")
    store.initialize()
    semantic_card = TechniqueCard(
        card_id="project/semantic-water",
        title="Water Materials",
        source={"path": "study/work/SemanticWater.uproject", "kind": "project_file"},
        content_hash="sha256:" + "3" * 64,
        tools=["UE5"],
        technique_tags=["ue.materials"],
        maps_to_templates=["ue.material_lookdev"],
        executable_confidence="low",
        embedding_ref="vec://study/bge-m3/project/semantic-water",
    )
    store.upsert_card(semantic_card, embedding=local_text_embedding("water impact"))

    results = query_cards(tmp_path / "study.sqlite", "water impact", limit=3)

    assert results == []


def test_summarize_store_reports_card_distribution_embedding_and_feedback(tmp_path):
    store_db = tmp_path / "study.sqlite"
    store = StudyStore(store_db)
    store.initialize()
    project_card = TechniqueCard(
        card_id="project/water",
        title="58_Water_Attack",
        source={"path": "study/work/58_Water_Attack.liquigen", "kind": "project_file"},
        content_hash="sha256:" + "1" * 64,
        tools=["LiquiGen"],
        technique_tags=["project.liquigen", "fx.water_attack"],
        asset_details=[
            {
                "reference": "/Game/FX/NS_WaterAttack.NS_WaterAttack",
                "source": "config",
                "inferred_type": "niagara_system",
            },
            {
                "reference": "Content/Materials/M_Water.uasset",
                "source": "content",
                "content_source": "project",
                "inferred_type": "material",
            },
            {
                "reference": "Plugins/FXTools/Content/FX/NS_PluginWater.uasset",
                "source": "content",
                "content_source": "plugin",
                "plugin_name": "FXTools",
                "inferred_type": "niagara_system",
            },
        ],
        script_reference_details=[
            {
                "reference": "/Script/Engine.StaticMesh",
                "source": "config",
                "module": "Engine",
                "symbol": "StaticMesh",
                "domain": "static_mesh",
            },
            {
                "reference": "/Script/Niagara.NiagaraComponent",
                "source": "source_code",
                "module": "Niagara",
                "symbol": "NiagaraComponent",
                "domain": "niagara",
            },
        ],
        maps_to_templates=["niagara.water_attack"],
        executable_confidence="high",
        embedding_ref="vec://study/local-hash/project/water",
    )
    doc_card = TechniqueCard(
        card_id="doc/vat",
        title="VAT Houdini PDF",
        source={"path": "study/work/vat.pdf", "kind": "pdf"},
        content_hash="sha256:" + "2" * 64,
        tools=["Houdini"],
        technique_tags=["doc.lightweight", "fx.vertex_animation_texture"],
        maps_to_templates=["houdini.vertex_animation_texture"],
        executable_confidence="low",
    )
    video_card = TechniqueCard(
        card_id="video/water",
        title="Water Attack Video Segment",
        source={"path": "study/work/video_fixture/lesson.mp4", "kind": "video"},
        content_hash="sha256:" + "3" * 64,
        tools=["UE5", "Niagara"],
        technique_tags=["video.phase_v1", "fx.water_attack"],
        maps_to_templates=["niagara.water_attack"],
        screen_ocr=[{"t": "00:00:02", "text": "Curl Noise Strength 200"}],
        executable_confidence="mid",
        embedding_ref="vec://study/local-hash/video/water",
    )
    semantic_card = TechniqueCard(
        card_id="project/semantic-water",
        title="Semantic Water Material",
        source={"path": "study/work/SemanticWater.uproject", "kind": "project_file"},
        content_hash="sha256:" + "4" * 64,
        tools=["UE5"],
        technique_tags=["ue.materials"],
        maps_to_templates=["ue.material_lookdev"],
        executable_confidence="low",
        embedding_ref="vec://study/bge-m3/project/semantic-water",
    )
    store.upsert_card(project_card, embedding=local_card_embedding(project_card))
    store.upsert_card(doc_card)
    store.upsert_card(video_card, embedding=local_card_embedding(video_card))
    store.upsert_card(semantic_card, embedding=local_text_embedding("semantic water material"))
    store.record_feedback(
        "project/water",
        template_id="niagara.water_attack",
        used=True,
        review_passed=True,
        note="passed",
    )

    stats = summarize_store(store_db)

    assert stats["cards_total"] == 4
    assert stats["by_source_kind"] == {"pdf": 1, "project_file": 2, "video": 1}
    assert stats["by_executable_confidence"] == {"high": 1, "low": 2, "mid": 1}
    assert stats["by_review_status"] == {"auto": 3, "curated": 1}
    assert stats["by_tool"] == {"Houdini": 1, "LiquiGen": 1, "Niagara": 1, "UE5": 2}
    assert stats["by_template"] == {
        "houdini.vertex_animation_texture": 1,
        "niagara.water_attack": 2,
        "ue.material_lookdev": 1,
    }
    assert stats["asset_details_total"] == 3
    assert stats["cards_with_asset_details"] == 1
    assert stats["by_asset_detail_source"] == {"config": 1, "content": 2}
    assert stats["by_asset_detail_content_source"] == {"plugin": 1, "project": 1}
    assert stats["by_asset_detail_plugin_name"] == {"FXTools": 1}
    assert stats["by_asset_detail_inferred_type"] == {"material": 1, "niagara_system": 2}
    assert stats["script_reference_details_total"] == 2
    assert stats["cards_with_script_reference_details"] == 1
    assert stats["by_script_reference_source"] == {"config": 1, "source_code": 1}
    assert stats["by_script_reference_module"] == {"Engine": 1, "Niagara": 1}
    assert stats["by_script_reference_domain"] == {"niagara": 1, "static_mesh": 1}
    assert stats["embedding_refs_total"] == 3
    assert stats["persisted_embeddings_total"] == 3
    assert stats["cards_missing_embedding_ref"] == 1
    assert stats["cards_missing_persisted_embedding"] == 1
    assert stats["by_embedding_ref_provider"] == {"bge-m3": 1, "local-hash": 2}
    assert stats["by_persisted_embedding_ref_provider"] == {"bge-m3": 1, "local-hash": 2}
    assert stats["feedback"] == {
        "cards_with_feedback": 1,
        "uses": 1,
        "review_passes": 1,
        "review_failures": 0,
    }


def test_kb_stats_cli_returns_store_observability_json(tmp_path, capsys):
    store_db = tmp_path / "study.sqlite"
    store = StudyStore(store_db)
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id="project/gravity",
            title="57_gravity",
            source={"path": "study/work/57_gravity.liquigen", "kind": "project_file"},
            content_hash="sha256:" + "4" * 64,
            tools=["LiquiGen"],
            technique_tags=["project.liquigen", "fx.gravity"],
            asset_details=[
                {
                    "reference": "/Game/FX/NS_Gravity.NS_Gravity",
                    "source": "source_code",
                    "inferred_type": "niagara_system",
                }
            ],
            maps_to_templates=["niagara.gravity_field"],
            executable_confidence="high",
        )
    )

    output = tmp_path / "stats.json"

    exit_code = cli.main(["kb", "stats", "--store-db", str(store_db), "--output", str(output), "--json"])

    payload = json.loads(capsys.readouterr().out)
    output_payload = json.loads(output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert payload["cards_total"] == 1
    assert payload["by_source_kind"] == {"project_file": 1}
    assert payload["asset_details_total"] == 1
    assert payload["by_asset_detail_source"] == {"source_code": 1}
    assert payload["by_asset_detail_plugin_name"] == {}
    assert output_payload == payload
    assert payload["by_template"] == {"niagara.gravity_field": 1}
