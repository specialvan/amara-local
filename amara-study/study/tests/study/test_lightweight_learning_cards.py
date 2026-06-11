import json

from study import cli
from study.cards.lightweight import build_document_card, build_project_card
from study.cards.refresh import refresh_store_cards
from study.ingest.inventory import sha256_file
from study.parse.documents import DocumentExtraction, extract_document_text
from study.parse.project_files import inspect_project_file
from study.store.models import TechniqueCard
from study.store.sqlite_store import StudyStore


def test_build_project_card_from_liquigen_inspection(tmp_path):
    project_file = tmp_path / "58_Water_Attack.liquigen"
    project_file.write_bytes(b"\x00app_id\x00liquigen\x00app_version\x001.0.0-pre-release")
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert card.title == "58_Water_Attack"
    assert card.tools == ["LiquiGen"]
    assert card.executable_confidence == "high"
    assert card.project_graph["project_type"] == "liquigen"
    assert card.project_graph["metadata"]["app_id"] == "liquigen"
    assert "fx.water_attack" in card.technique_tags
    assert "niagara.water_attack" in card.maps_to_templates
    assert card.embedding_ref == f"vec://study/local-hash/{card.card_id}"


def test_build_project_card_infers_liquigen_fountain_and_pipe_templates(tmp_path):
    project_file = tmp_path / "44_Fountain_Pipeline.liquigen"
    project_file.write_bytes(
        b"\x00app_id\x00liquigen\x00app_version\x001.0.0-pre-release\x00"
        b"water_fountain emitter pipe_flow pipeline velocity"
    )
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert card.technique_tags == [
        "project.liquigen",
        "fx.water_fountain",
        "fx.pipe_flow",
    ]
    assert card.maps_to_templates == [
        "niagara.water_fountain",
        "niagara.pipe_flow",
    ]


def test_build_project_card_infers_ue_template_candidates_from_lightweight_manifest(tmp_path):
    project_file = tmp_path / "AzielArts_Material.uproject"
    project_file.write_text(
        json.dumps(
            {
                "FileVersion": 3,
                "EngineAssociation": "5.6",
                "Plugins": [{"Name": "Niagara", "Enabled": True}],
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "Config").mkdir()
    (tmp_path / "Config" / "DefaultEngine.ini").write_text(
        "\n".join(
            [
                "[/Script/EngineSettings.GameMapsSettings]",
                "EditorStartupMap=/Game/Maps/Showcase.Showcase",
                "[/Script/Engine.RendererSettings]",
                "r.RayTracing=True",
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "Content" / "Materials").mkdir(parents=True)
    (tmp_path / "Content" / "Maps").mkdir(parents=True)
    (tmp_path / "Content" / "Materials" / "M_Water.uasset").write_bytes(b"asset")
    (tmp_path / "Content" / "Maps" / "Showcase.umap").write_bytes(b"map")
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert "ue.materials" in card.technique_tags
    assert "ue.maps" in card.technique_tags
    assert "ue.ray_tracing" in card.technique_tags
    assert card.maps_to_templates == [
        "niagara.fx_system",
        "ue.material_lookdev",
        "ue.level_map_setup",
        "ue.render_ray_tracing",
    ]


def test_build_project_card_infers_ue_asset_type_tags_from_lightweight_manifest(tmp_path):
    project_file = tmp_path / "TypedAssets.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    for relative_path in [
        "Content/Audio/SoundWav/Step_Mono_01.uasset",
        "Content/Blueprints/BP_Footsteps.uasset",
        "Content/FX/NS_WaterSplash.uasset",
        "Content/Materials/MI_Water.uasset",
        "Content/Meshes/SM_Rock.uasset",
        "Content/PCG/PCG_Scatter.uasset",
        "Content/Textures/T_Foam.uasset",
    ]:
        path = tmp_path / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"uasset")
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert "ue.niagara" in card.technique_tags
    assert "ue.materials" in card.technique_tags
    assert "ue.blueprints" in card.technique_tags
    assert "ue.textures" in card.technique_tags
    assert "ue.audio" in card.technique_tags
    assert "ue.static_meshes" in card.technique_tags
    assert "ue.pcg" in card.technique_tags
    assert card.maps_to_templates == [
        "niagara.fx_system",
        "ue.material_lookdev",
        "ue.blueprint_setup",
        "ue.texture_material_pipeline",
        "ue.audio_cue_setup",
        "ue.pcg_scatter",
    ]


def test_build_project_card_infers_templates_from_plugin_content_assets(tmp_path):
    project_file = tmp_path / "PluginContentProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    for relative_path in [
        "Plugins/FXTools/Content/FX/NS_PluginSplash.uasset",
        "Plugins/FXTools/Content/Materials/M_PluginWater.uasset",
        "Plugins/FXTools/Content/Maps/PluginDemo.umap",
    ]:
        asset_path = tmp_path / relative_path
        asset_path.parent.mkdir(parents=True, exist_ok=True)
        asset_path.write_bytes(b"uasset")
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert card.assets == [
        "Plugins/FXTools/Content/FX/NS_PluginSplash.uasset",
        "Plugins/FXTools/Content/Maps/PluginDemo.umap",
        "Plugins/FXTools/Content/Materials/M_PluginWater.uasset",
    ]
    assert card.asset_details == [
        {
            "reference": "Plugins/FXTools/Content/FX/NS_PluginSplash.uasset",
            "source": "content",
            "inferred_type": "niagara_system",
            "content_source": "plugin",
            "plugin_name": "FXTools",
        },
        {
            "reference": "Plugins/FXTools/Content/Maps/PluginDemo.umap",
            "source": "content",
            "inferred_type": "map",
            "content_source": "plugin",
            "plugin_name": "FXTools",
        },
        {
            "reference": "Plugins/FXTools/Content/Materials/M_PluginWater.uasset",
            "source": "content",
            "inferred_type": "material",
            "content_source": "plugin",
            "plugin_name": "FXTools",
        },
    ]
    assert "ue.niagara" in card.technique_tags
    assert "ue.materials" in card.technique_tags
    assert "ue.maps" in card.technique_tags
    assert card.maps_to_templates == [
        "niagara.fx_system",
        "ue.material_lookdev",
        "ue.level_map_setup",
    ]


def test_build_project_card_infers_templates_from_script_and_collection_asset_types(tmp_path):
    project_file = tmp_path / "ScriptAssets.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    content_dir = tmp_path / "Content"
    for relative_path in [
        "FX/NM_UpdateFoam.uasset",
        "FX/NFS_SampleVelocity.uasset",
        "Materials/MPC_WaterGlobals.uasset",
    ]:
        asset_path = content_dir / relative_path
        asset_path.parent.mkdir(parents=True, exist_ok=True)
        asset_path.write_bytes(b"uasset")
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert "ue.niagara" in card.technique_tags
    assert "ue.materials" in card.technique_tags
    assert card.maps_to_templates == ["niagara.fx_system", "ue.material_lookdev"]


def test_build_project_card_infers_templates_from_additional_niagara_asset_prefixes(tmp_path):
    project_file = tmp_path / "ScriptPrefixAssets.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    content_dir = tmp_path / "Content" / "FX"
    for asset_name in [
        "NPC_WaterGlobals.uasset",
        "NMS_SpawnFoam.uasset",
        "NDI_SplineFlow.uasset",
    ]:
        asset_path = content_dir / asset_name
        asset_path.parent.mkdir(parents=True, exist_ok=True)
        asset_path.write_bytes(b"uasset")
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert "ue.niagara" in card.technique_tags
    assert card.maps_to_templates == ["niagara.fx_system"]


def test_build_project_card_uses_local_uplugin_dependencies_for_template_candidates(tmp_path):
    project_file = tmp_path / "PluginProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    plugin_dir = tmp_path / "Plugins" / "FXTools"
    plugin_dir.mkdir(parents=True)
    (plugin_dir / "FXTools.uplugin").write_text(
        json.dumps(
            {
                "FriendlyName": "FX Tools",
                "Modules": [{"Name": "FXToolsRuntime", "Type": "Runtime"}],
                "Plugins": [{"Name": "Niagara", "Enabled": True}],
            }
        ),
        encoding="utf-8",
    )
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert "ue.niagara" in card.technique_tags
    assert card.maps_to_templates == ["niagara.fx_system"]
    assert card.project_graph["metadata"]["plugin_descriptor_details"][0]["plugins_enabled"] == ["Niagara"]


def test_build_project_card_uses_unreal_build_dependencies_for_template_candidates(tmp_path):
    project_file = tmp_path / "SourceProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    source_dir = tmp_path / "Source" / "SourceProject"
    source_dir.mkdir(parents=True)
    (source_dir / "SourceProject.Build.cs").write_text(
        'PublicDependencyModuleNames.AddRange(new string[] { "Core", "Engine", "Niagara" });',
        encoding="utf-8",
    )
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert "ue.niagara" in card.technique_tags
    assert card.maps_to_templates == ["niagara.fx_system"]
    assert card.project_graph["metadata"]["source_rule_details"][0]["public_dependencies"] == [
        "Core",
        "Engine",
        "Niagara",
    ]


def test_build_project_card_uses_unreal_cpp_source_signals_for_template_candidates(tmp_path):
    project_file = tmp_path / "CppProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    source_dir = tmp_path / "Source" / "CppProject"
    source_dir.mkdir(parents=True)
    (source_dir / "WaterAttackActor.cpp").write_text(
        "\n".join(
            [
                '#include "NiagaraFunctionLibrary.h"',
                '#include "Materials/MaterialInstanceDynamic.h"',
                "void AWaterAttackActor::BeginPlay()",
                "{",
                '  ConstructorHelpers::FObjectFinder<UNiagaraSystem> WaterFx(TEXT("/Game/FX/NS_WaterAttack.NS_WaterAttack"));',
                "  UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), WaterFx.Object, GetActorLocation());",
                "  UMaterialInstanceDynamic* Mid = Mesh->CreateDynamicMaterialInstance(0);",
                "}",
            ]
        ),
        encoding="utf-8",
    )
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert "ue.niagara" in card.technique_tags
    assert "ue.materials" in card.technique_tags
    assert card.maps_to_templates == ["niagara.fx_system", "ue.material_lookdev"]
    assert "/Game/FX/NS_WaterAttack.NS_WaterAttack" in card.assets


def test_build_project_card_infers_unreal_templates_from_source_asset_types(tmp_path):
    project_file = tmp_path / "SourceAssetProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    source_dir = tmp_path / "Source" / "SourceAssetProject"
    source_dir.mkdir(parents=True)
    (source_dir / "AssetPathRegistry.cpp").write_text(
        "\n".join(
            [
                "void RegisterAssetPaths()",
                "{",
                '  const TCHAR* Splash = TEXT("/Game/FX/NS_SourceSplash.NS_SourceSplash");',
                "}",
            ]
        ),
        encoding="utf-8",
    )
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert "ue.niagara" in card.technique_tags
    assert card.maps_to_templates == ["niagara.fx_system"]


def test_build_project_card_includes_unreal_config_asset_references(tmp_path):
    project_file = tmp_path / "ConfigAssetProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    (tmp_path / "Config").mkdir()
    (tmp_path / "Config" / "DefaultGame.ini").write_text(
        "\n".join(
            [
                "[/Script/ConfigAssetProject.FxDefaults]",
                "SplashSystem=/Game/FX/NS_Splash.NS_Splash",
                "WaterMaterial=/Game/Materials/M_Water.M_Water",
            ]
        ),
        encoding="utf-8",
    )
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert card.assets == [
        "/Game/FX/NS_Splash.NS_Splash",
        "/Game/Materials/M_Water.M_Water",
    ]


def test_build_project_card_exposes_unreal_asset_details_for_consumers(tmp_path):
    project_file = tmp_path / "AssetDetailProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    content_dir = tmp_path / "Content" / "FX"
    content_dir.mkdir(parents=True)
    (content_dir / "NS_ContentSplash.uasset").write_bytes(b"")
    (tmp_path / "Config").mkdir()
    (tmp_path / "Config" / "DefaultGame.ini").write_text(
        "\n".join(
            [
                "[/Script/AssetDetailProject.FxDefaults]",
                "ConfigSplash=/Game/FX/NS_ConfigSplash.NS_ConfigSplash",
            ]
        ),
        encoding="utf-8",
    )
    source_dir = tmp_path / "Source" / "AssetDetailProject"
    source_dir.mkdir(parents=True)
    (source_dir / "AssetRegistry.cpp").write_text(
        "\n".join(
            [
                "void RegisterAssetPaths()",
                "{",
                '  const TCHAR* SourceSplash = TEXT("/Game/FX/NS_SourceSplash.NS_SourceSplash");',
                "}",
            ]
        ),
        encoding="utf-8",
    )
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert card.assets == [
        "Content/FX/NS_ContentSplash.uasset",
        "/Game/FX/NS_ConfigSplash.NS_ConfigSplash",
        "/Game/FX/NS_SourceSplash.NS_SourceSplash",
    ]
    assert card.asset_details == [
        {
            "reference": "Content/FX/NS_ContentSplash.uasset",
            "source": "content",
            "inferred_type": "niagara_system",
            "content_source": "project",
        },
        {
            "reference": "/Game/FX/NS_ConfigSplash.NS_ConfigSplash",
            "source": "config",
            "inferred_type": "niagara_system",
            "file": "Config/DefaultGame.ini",
            "section": "/Script/AssetDetailProject.FxDefaults",
            "key": "ConfigSplash",
        },
        {
            "reference": "/Game/FX/NS_SourceSplash.NS_SourceSplash",
            "source": "source_code",
            "inferred_type": "niagara_system",
            "file": "Source/AssetDetailProject/AssetRegistry.cpp",
        },
    ]


def test_build_project_card_infers_unreal_templates_from_config_asset_types(tmp_path):
    project_file = tmp_path / "ConfigFxProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    (tmp_path / "Config").mkdir()
    (tmp_path / "Config" / "DefaultGame.ini").write_text(
        "\n".join(
            [
                "[/Script/ConfigFxProject.FxDefaults]",
                "SplashSystem=/Game/FX/NS_Splash.NS_Splash",
            ]
        ),
        encoding="utf-8",
    )
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert "ue.niagara" in card.technique_tags
    assert card.maps_to_templates == ["niagara.fx_system"]


def test_build_project_card_infers_unreal_tags_from_script_reference_domains(tmp_path):
    project_file = tmp_path / "ScriptDomainProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    (tmp_path / "Config").mkdir()
    (tmp_path / "Config" / "DefaultGame.ini").write_text(
        "\n".join(
            [
                "[/Script/ScriptDomainProject.PreviewDefaults]",
                "PreviewMeshClass=/Script/Engine.StaticMesh",
                "PreviewBlueprintClass=/Script/Engine.Blueprint",
            ]
        ),
        encoding="utf-8",
    )
    source_dir = tmp_path / "Source" / "ScriptDomainProject"
    source_dir.mkdir(parents=True)
    (source_dir / "ScriptDomainRegistry.cpp").write_text(
        "\n".join(
            [
                "void RegisterScriptDomains()",
                "{",
                '  const TCHAR* StaticMeshClass = TEXT("/Script/Engine.StaticMesh");',
                '  const TCHAR* BlueprintClass = TEXT("/Script/Engine.Blueprint");',
                "}",
            ]
        ),
        encoding="utf-8",
    )
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert card.project_graph["metadata"]["config_script_domain_summary"] == {
        "blueprint": 1,
        "static_mesh": 1,
    }
    assert card.project_graph["metadata"]["source_script_domain_summary"] == {
        "blueprint": 1,
        "static_mesh": 1,
    }
    assert "ue.blueprints" in card.technique_tags
    assert "ue.static_meshes" in card.technique_tags
    assert card.maps_to_templates == ["ue.blueprint_setup"]
    assert card.assets == []
    assert card.asset_details == []


def test_build_project_card_exposes_unreal_script_reference_details_for_consumers(tmp_path):
    project_file = tmp_path / "ScriptReferenceProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    (tmp_path / "Config").mkdir()
    (tmp_path / "Config" / "DefaultGame.ini").write_text(
        "\n".join(
            [
                "[/Script/ScriptReferenceProject.FxDefaults]",
                "PreviewMeshClass=/Script/Engine.StaticMesh",
            ]
        ),
        encoding="utf-8",
    )
    source_dir = tmp_path / "Source" / "ScriptReferenceProject"
    source_dir.mkdir(parents=True)
    (source_dir / "ScriptRefs.cpp").write_text(
        "\n".join(
            [
                "void RegisterScriptRefs()",
                "{",
                '  const TCHAR* NiagaraComponentClass = TEXT("/Script/Niagara.NiagaraComponent");',
                "}",
            ]
        ),
        encoding="utf-8",
    )
    inspection = inspect_project_file(project_file)

    card = build_project_card(inspection, content_hash=sha256_file(project_file))

    assert card.script_reference_details == [
        {
            "reference": "/Script/ScriptReferenceProject.FxDefaults",
            "source": "config",
            "module": "ScriptReferenceProject",
            "symbol": "FxDefaults",
            "file": "Config/DefaultGame.ini",
            "section": "/Script/ScriptReferenceProject.FxDefaults",
            "context": "section",
        },
        {
            "reference": "/Script/Engine.StaticMesh",
            "source": "config",
            "module": "Engine",
            "symbol": "StaticMesh",
            "domain": "static_mesh",
            "file": "Config/DefaultGame.ini",
            "section": "/Script/ScriptReferenceProject.FxDefaults",
            "key": "PreviewMeshClass",
            "context": "value",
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
    assert card.assets == []
    assert card.asset_details == []


def test_build_document_card_from_extracted_text(tmp_path):
    document = tmp_path / "water_notes.md"
    document.write_text("# Water Notes\nCurl noise shapes the splash.", encoding="utf-8")
    extracted = extract_document_text(document)

    card = build_document_card(extracted, content_hash=sha256_file(document))

    assert card.title == "Water Notes"
    assert card.tools == []
    assert card.executable_confidence == "low"
    assert card.narration[0]["text"].startswith("# Water Notes")


def test_build_document_card_infers_tools_tags_and_template_candidates_from_text(tmp_path):
    document = tmp_path / "houdini_vat_notes.md"
    document.write_text(
        "\n".join(
            [
                "# Houdini VAT Notes",
                "SideFX Houdini Vertex Animation Texture export.",
                "Curl noise controls the water attack splash direction.",
            ]
        ),
        encoding="utf-8",
    )
    extracted = extract_document_text(document)

    card = build_document_card(extracted, content_hash=sha256_file(document))

    assert card.tools == ["Houdini"]
    assert card.technique_tags == [
        "doc.lightweight",
        "doc.houdini",
        "fx.vertex_animation_texture",
        "fx.noise_controls",
        "fx.water_attack",
    ]
    assert card.maps_to_templates == [
        "houdini.vertex_animation_texture",
        "houdini.noise_controls",
        "niagara.water_attack",
    ]


def test_build_document_card_infers_vat_from_fragmented_pdf_text(tmp_path):
    document = tmp_path / "fragmented_vat.md"
    document.write_text("V\nA\nT\nHoudini\nSideFX", encoding="utf-8")
    extracted = extract_document_text(document)

    card = build_document_card(extracted, content_hash=sha256_file(document))

    assert "fx.vertex_animation_texture" in card.technique_tags
    assert "houdini.vertex_animation_texture" in card.maps_to_templates


def test_build_pdf_document_card_raises_confidence_for_parameter_table(tmp_path):
    document = tmp_path / "vat_parameters.pdf"
    extracted = DocumentExtraction(
        path=document,
        kind="pdf",
        title="VAT Parameters",
        text="\n".join(
            [
                "Houdini Vertex Animation Texture",
                "Parameter Value",
                "Position Texture VAT_Pos.exr",
                "Rotation Texture VAT_Rot.exr",
                "Frame Count 128",
            ]
        ),
    )

    card = build_document_card(extracted, content_hash="sha256:" + "5" * 64)

    assert card.executable_confidence == "mid"
    assert "fx.vertex_animation_texture" in card.technique_tags


def test_learn_project_cli_writes_card_to_store(tmp_path, capsys):
    project_file = tmp_path / "MoonAttack.uproject"
    project_file.write_text('{"FileVersion": 3, "Modules": [{"Name": "MoonAttack"}]}', encoding="utf-8")
    db_path = tmp_path / "study.sqlite"

    exit_code = cli.main(["learn-project", "--path", str(project_file), "--store-db", str(db_path), "--json"])

    payload = json.loads(capsys.readouterr().out)
    stored = StudyStore(db_path).get_card(payload["card_id"])
    embedding = StudyStore(db_path).get_embedding(payload["card_id"])

    assert exit_code == 0
    assert stored is not None
    assert stored.executable_confidence == "high"
    assert stored.embedding_ref == f"vec://study/local-hash/{stored.card_id}"
    assert embedding is not None
    assert len(embedding) == 64
    assert stored.project_graph["metadata"]["modules"] == ["MoonAttack"]


def test_learn_doc_cli_writes_card_to_store(tmp_path, capsys):
    document = tmp_path / "notes.md"
    document.write_text("# Notes\nA readable technique note.", encoding="utf-8")
    db_path = tmp_path / "study.sqlite"

    exit_code = cli.main(["learn-doc", "--path", str(document), "--store-db", str(db_path), "--json"])

    payload = json.loads(capsys.readouterr().out)
    stored = StudyStore(db_path).get_card(payload["card_id"])
    embedding = StudyStore(db_path).get_embedding(payload["card_id"])

    assert exit_code == 0
    assert stored is not None
    assert stored.title == "Notes"
    assert stored.executable_confidence == "low"
    assert stored.embedding_ref == f"vec://study/local-hash/{stored.card_id}"
    assert embedding is not None
    assert len(embedding) == 64


def test_refresh_store_cards_rebuilds_document_templates_without_changing_card_id(tmp_path):
    document = tmp_path / "vat_notes.md"
    document.write_text("V\nA\nT\nHoudini\nSideFX", encoding="utf-8")
    content_hash = sha256_file(document)
    old_card = TechniqueCard(
        card_id=f"doc/{document.stem}/legacy",
        title="Old VAT Notes",
        source={"path": str(document), "kind": "doc"},
        content_hash=content_hash,
        technique_tags=["doc.lightweight"],
        executable_confidence="low",
        embedding_ref="vec://study/local-hash/legacy",
    )
    db_path = tmp_path / "study.sqlite"
    store = StudyStore(db_path)
    store.initialize()
    store.upsert_card(old_card)

    summary = refresh_store_cards(db_path)

    stored = StudyStore(db_path).get_card(old_card.card_id)
    embedding = StudyStore(db_path).get_embedding(old_card.card_id)
    assert summary.cards_refreshed == 1
    assert summary.refreshed_card_ids == [old_card.card_id]
    assert stored is not None
    assert stored.card_id == old_card.card_id
    assert stored.tools == ["Houdini"]
    assert "fx.vertex_animation_texture" in stored.technique_tags
    assert stored.maps_to_templates == ["houdini.vertex_animation_texture"]
    assert stored.embedding_ref == old_card.embedding_ref
    assert embedding is not None
    assert len(embedding) == 64


def test_refresh_store_cards_can_prune_documents_rejected_by_current_rules(tmp_path):
    document = tmp_path / "免责声明.txt"
    document.write_text("【免责声明】资源仅用于学习和研究使用，不得用于任何商业或者非法用途。", encoding="utf-8")
    old_card = TechniqueCard(
        card_id=f"doc/{document.stem}/legacy",
        title="Old Disclaimer",
        source={"path": str(document), "kind": "doc"},
        content_hash=sha256_file(document),
        technique_tags=["doc.lightweight"],
        executable_confidence="low",
        embedding_ref="vec://study/local-hash/legacy",
    )
    db_path = tmp_path / "study.sqlite"
    store = StudyStore(db_path)
    store.initialize()
    store.upsert_card(old_card, embedding=[0.0] * 64)

    summary = refresh_store_cards(db_path, prune_invalid=True)

    store = StudyStore(db_path)
    assert summary.cards_total == 1
    assert summary.cards_refreshed == 0
    assert summary.cards_skipped == 0
    assert summary.cards_pruned == 1
    assert summary.pruned_card_ids == [old_card.card_id]
    assert store.get_card(old_card.card_id) is None
    assert store.get_embedding(old_card.card_id) is None


def test_refresh_store_cards_resolves_repo_root_relative_source_paths(tmp_path):
    repo_root = tmp_path / "repo"
    document = repo_root / "study" / "work" / "vat_notes.md"
    document.parent.mkdir(parents=True)
    document.write_text("V\nA\nT\nHoudini\nSideFX", encoding="utf-8")
    old_card = TechniqueCard(
        card_id=f"doc/{document.stem}/legacy",
        title="Old VAT Notes",
        source={"path": "study/work/vat_notes.md", "kind": "doc"},
        content_hash=sha256_file(document),
        technique_tags=["doc.lightweight"],
        executable_confidence="low",
        embedding_ref="vec://study/local-hash/legacy",
    )
    db_path = repo_root / "study" / "store" / "study.sqlite"
    store = StudyStore(db_path)
    store.initialize()
    store.upsert_card(old_card)

    summary = refresh_store_cards(db_path, project_root=repo_root)

    stored = StudyStore(db_path).get_card(old_card.card_id)
    assert summary.cards_refreshed == 1
    assert summary.cards_skipped == 0
    assert stored is not None
    assert stored.source == old_card.source
    assert stored.tools == ["Houdini"]
    assert "fx.vertex_animation_texture" in stored.technique_tags
    assert stored.maps_to_templates == ["houdini.vertex_animation_texture"]


def test_refresh_store_cards_resolves_study_root_relative_source_paths(tmp_path):
    repo_root = tmp_path / "repo"
    project_file = repo_root / "study" / "work" / "58_Water_Attack.liquigen"
    project_file.parent.mkdir(parents=True)
    project_file.write_bytes(b"\x00app_id\x00liquigen\x00app_version\x001.0.0-pre-release")
    old_card = TechniqueCard(
        card_id=f"project/{project_file.stem}/legacy",
        title="Old Water Attack",
        source={"path": "work/58_Water_Attack.liquigen", "kind": "project_file"},
        content_hash=sha256_file(project_file),
        technique_tags=[],
        executable_confidence="high",
        embedding_ref="vec://study/local-hash/legacy",
    )
    db_path = repo_root / "study" / "store" / "study.sqlite"
    store = StudyStore(db_path)
    store.initialize()
    store.upsert_card(old_card)

    summary = refresh_store_cards(db_path, project_root=repo_root)

    stored = StudyStore(db_path).get_card(old_card.card_id)
    assert summary.cards_refreshed == 1
    assert summary.cards_skipped == 0
    assert stored is not None
    assert stored.source == old_card.source
    assert "fx.water_attack" in stored.technique_tags
    assert stored.maps_to_templates == ["niagara.water_attack"]


def test_refresh_cards_cli_reports_refresh_summary(tmp_path, capsys):
    document = tmp_path / "vat_notes.md"
    document.write_text("V\nA\nT\nHoudini\nSideFX", encoding="utf-8")
    old_card = TechniqueCard(
        card_id=f"doc/{document.stem}/legacy",
        title="Old VAT Notes",
        source={"path": str(document), "kind": "doc"},
        content_hash=sha256_file(document),
        technique_tags=["doc.lightweight"],
        executable_confidence="low",
        embedding_ref="vec://study/local-hash/legacy",
    )
    db_path = tmp_path / "study.sqlite"
    store = StudyStore(db_path)
    store.initialize()
    store.upsert_card(old_card)

    output = tmp_path / "refresh_summary.json"

    exit_code = cli.main(["refresh-cards", "--store-db", str(db_path), "--output", str(output), "--json"])

    payload = json.loads(capsys.readouterr().out)
    output_payload = json.loads(output.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert payload["cards_total"] == 1
    assert payload["cards_refreshed"] == 1
    assert payload["refreshed_card_ids"] == [old_card.card_id]
    assert output_payload == payload


def test_refresh_cards_cli_accepts_project_root_for_repo_relative_sources(tmp_path, capsys):
    repo_root = tmp_path / "repo"
    document = repo_root / "study" / "work" / "vat_notes.md"
    document.parent.mkdir(parents=True)
    document.write_text("V\nA\nT\nHoudini\nSideFX", encoding="utf-8")
    old_card = TechniqueCard(
        card_id=f"doc/{document.stem}/legacy",
        title="Old VAT Notes",
        source={"path": "study/work/vat_notes.md", "kind": "doc"},
        content_hash=sha256_file(document),
        technique_tags=["doc.lightweight"],
        executable_confidence="low",
        embedding_ref="vec://study/local-hash/legacy",
    )
    db_path = repo_root / "study" / "store" / "study.sqlite"
    store = StudyStore(db_path)
    store.initialize()
    store.upsert_card(old_card)

    exit_code = cli.main(
        [
            "refresh-cards",
            "--store-db",
            str(db_path),
            "--project-root",
            str(repo_root),
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["cards_total"] == 1
    assert payload["cards_refreshed"] == 1
    assert payload["cards_skipped"] == 0


def test_refresh_cards_cli_can_prune_invalid_document_cards(tmp_path, capsys):
    document = tmp_path / "empty_notes.txt"
    document.write_text("", encoding="utf-8")
    old_card = TechniqueCard(
        card_id=f"doc/{document.stem}/legacy",
        title="Old Empty Notes",
        source={"path": str(document), "kind": "doc"},
        content_hash=sha256_file(document),
        technique_tags=["doc.lightweight"],
        executable_confidence="low",
        embedding_ref="vec://study/local-hash/legacy",
    )
    db_path = tmp_path / "study.sqlite"
    store = StudyStore(db_path)
    store.initialize()
    store.upsert_card(old_card, embedding=[0.0] * 64)

    exit_code = cli.main(["refresh-cards", "--store-db", str(db_path), "--prune-invalid", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert payload["cards_total"] == 1
    assert payload["cards_refreshed"] == 0
    assert payload["cards_pruned"] == 1
    assert payload["pruned_card_ids"] == [old_card.card_id]
    assert StudyStore(db_path).get_card(old_card.card_id) is None
