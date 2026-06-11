import gzip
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
        {"relative_path": "Content/Maps/Demo.umap", "type": "map", "inferred_type": "map"},
        {"relative_path": "Content/Materials/M_Water.uasset", "type": "asset", "inferred_type": "material"},
    ]
    assert result.metadata["asset_summary"] == {"asset": 1, "map": 1}
    assert result.metadata["ue_asset_type_summary"] == {"map": 1, "material": 1}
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


def test_lightweight_uproject_parser_extracts_config_asset_references(tmp_path):
    project_file = tmp_path / "ConfigAssetProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    (tmp_path / "Config").mkdir()
    (tmp_path / "Config" / "DefaultGame.ini").write_text(
        "\n".join(
            [
                "[/Script/ConfigAssetProject.FxDefaults]",
                "SplashSystem=/Game/FX/NS_Splash.NS_Splash",
                "WaterMaterial=/Game/Materials/M_Water.M_Water",
                "SecurityToken=/Game/Secrets/DoNotExpose.DoNotExpose",
            ]
        ),
        encoding="utf-8",
    )

    result = inspect_project_file(project_file)

    assert result.metadata["config_asset_references"] == [
        {
            "file": "Config/DefaultGame.ini",
            "section": "/Script/ConfigAssetProject.FxDefaults",
            "key": "SplashSystem",
            "value": "/Game/FX/NS_Splash.NS_Splash",
            "reference": "/Game/FX/NS_Splash.NS_Splash",
            "inferred_type": "niagara_system",
        },
        {
            "file": "Config/DefaultGame.ini",
            "section": "/Script/ConfigAssetProject.FxDefaults",
            "key": "WaterMaterial",
            "value": "/Game/Materials/M_Water.M_Water",
            "reference": "/Game/Materials/M_Water.M_Water",
            "inferred_type": "material",
        },
    ]
    assert result.metadata["config_asset_type_summary"] == {"material": 1, "niagara_system": 1}
    assert result.metadata["map_references"] == []


def test_lightweight_uproject_parser_summarizes_local_uplugin_descriptors(tmp_path):
    project_file = tmp_path / "PluginProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    plugin_dir = tmp_path / "Plugins" / "FXTools"
    plugin_dir.mkdir(parents=True)
    (plugin_dir / "FXTools.uplugin").write_text(
        json.dumps(
            {
                "FriendlyName": "FX Tools",
                "VersionName": "1.2.3",
                "Category": "VFX",
                "CanContainContent": True,
                "EnabledByDefault": False,
                "Modules": [
                    {"Name": "FXToolsRuntime", "Type": "Runtime", "LoadingPhase": "Default"},
                    {"Name": "FXToolsEditor", "Type": "Editor"},
                ],
                "Plugins": [
                    {"Name": "Niagara", "Enabled": True},
                    {"Name": "ChaosNiagara", "Enabled": False},
                ],
            }
        ),
        encoding="utf-8",
    )

    result = inspect_project_file(project_file)

    assert result.metadata["plugin_descriptors"] == ["Plugins/FXTools/FXTools.uplugin"]
    assert result.metadata["plugin_descriptor_details"] == [
        {
            "relative_path": "Plugins/FXTools/FXTools.uplugin",
            "friendly_name": "FX Tools",
            "version_name": "1.2.3",
            "category": "VFX",
            "can_contain_content": True,
            "enabled_by_default": False,
            "modules": [
                {"name": "FXToolsRuntime", "type": "Runtime", "loading_phase": "Default"},
                {"name": "FXToolsEditor", "type": "Editor", "loading_phase": ""},
            ],
            "plugins_enabled": ["Niagara"],
        }
    ]


def test_lightweight_uproject_parser_summarizes_unreal_source_rule_files(tmp_path):
    project_file = tmp_path / "SourceProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    source_dir = tmp_path / "Source" / "SourceProject"
    source_dir.mkdir(parents=True)
    (source_dir / "SourceProject.Build.cs").write_text(
        "\n".join(
            [
                "using UnrealBuildTool;",
                "public class SourceProject : ModuleRules",
                "{",
                "  public SourceProject(ReadOnlyTargetRules Target) : base(Target)",
                "  {",
                '    PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "Niagara" });',
                '    PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "UMG" });',
                '    DynamicallyLoadedModuleNames.AddRange(new string[] { "AssetRegistry" });',
                "  }",
                "}",
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "Source" / "SourceProjectEditor.Target.cs").write_text(
        "\n".join(
            [
                "using UnrealBuildTool;",
                "public class SourceProjectEditorTarget : TargetRules",
                "{",
                "  public SourceProjectEditorTarget(TargetInfo Target) : base(Target)",
                "  {",
                "    Type = TargetType.Editor;",
                "    DefaultBuildSettings = BuildSettingsVersion.V5;",
                '    ExtraModuleNames.AddRange(new string[] { "SourceProject" });',
                "  }",
                "}",
            ]
        ),
        encoding="utf-8",
    )

    result = inspect_project_file(project_file)

    assert result.metadata["source_rule_files"] == [
        "Source/SourceProject/SourceProject.Build.cs",
        "Source/SourceProjectEditor.Target.cs",
    ]
    assert result.metadata["source_rule_details"] == [
        {
            "relative_path": "Source/SourceProject/SourceProject.Build.cs",
            "rule_type": "module",
            "module_name": "SourceProject",
            "public_dependencies": ["Core", "CoreUObject", "Engine", "Niagara"],
            "private_dependencies": ["Slate", "UMG"],
            "dynamic_dependencies": ["AssetRegistry"],
        },
        {
            "relative_path": "Source/SourceProjectEditor.Target.cs",
            "rule_type": "target",
            "target_name": "SourceProjectEditorTarget",
            "target_type": "Editor",
            "extra_modules": ["SourceProject"],
        },
    ]


def test_lightweight_uproject_parser_summarizes_unreal_cpp_source_files(tmp_path):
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
                '  Mid->SetScalarParameterValue(TEXT("FoamAmount"), 1.0f);',
                "}",
            ]
        ),
        encoding="utf-8",
    )

    result = inspect_project_file(project_file)

    assert result.metadata["source_code_files"] == ["Source/CppProject/WaterAttackActor.cpp"]
    assert result.metadata["source_code_details"] == [
        {
            "relative_path": "Source/CppProject/WaterAttackActor.cpp",
            "api_mentions": [
                "UNiagaraFunctionLibrary",
                "UNiagaraSystem",
                "UMaterialInstanceDynamic",
                "CreateDynamicMaterialInstance",
                "SetScalarParameterValue",
            ],
            "asset_references": ["/Game/FX/NS_WaterAttack.NS_WaterAttack"],
            "asset_reference_details": [
                {
                    "reference": "/Game/FX/NS_WaterAttack.NS_WaterAttack",
                    "inferred_type": "niagara_system",
                },
            ],
            "parameter_signals": [
                {"api": "SetScalarParameterValue", "name": "FoamAmount", "value": "1.0f"},
            ],
        }
    ]


def test_lightweight_uproject_parser_scans_plugin_source_rule_files(tmp_path):
    project_file = tmp_path / "PluginSourceProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    plugin_source = tmp_path / "Plugins" / "FXTools" / "Source" / "FXToolsRuntime"
    plugin_source.mkdir(parents=True)
    (plugin_source / "FXToolsRuntime.Build.cs").write_text(
        "\n".join(
            [
                "using UnrealBuildTool;",
                "public class FXToolsRuntime : ModuleRules",
                "{",
                "  public FXToolsRuntime(ReadOnlyTargetRules Target) : base(Target)",
                "  {",
                '    PublicDependencyModuleNames.AddRange(new string[] { "Core", "Niagara" });',
                '    PrivateDependencyModuleNames.Add("RenderCore");',
                "  }",
                "}",
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "Plugins" / "FXTools" / "Source" / "FXToolsEditor.Target.cs").write_text(
        "\n".join(
            [
                "using UnrealBuildTool;",
                "public class FXToolsEditorTarget : TargetRules",
                "{",
                "  public FXToolsEditorTarget(TargetInfo Target) : base(Target)",
                "  {",
                "    Type = TargetType.Editor;",
                '    ExtraModuleNames.AddRange(new string[] { "FXToolsRuntime" });',
                "  }",
                "}",
            ]
        ),
        encoding="utf-8",
    )

    result = inspect_project_file(project_file)

    assert result.metadata["source_rule_files"] == [
        "Plugins/FXTools/Source/FXToolsEditor.Target.cs",
        "Plugins/FXTools/Source/FXToolsRuntime/FXToolsRuntime.Build.cs",
    ]
    assert result.metadata["source_rule_details"] == [
        {
            "relative_path": "Plugins/FXTools/Source/FXToolsEditor.Target.cs",
            "rule_type": "target",
            "target_name": "FXToolsEditorTarget",
            "target_type": "Editor",
            "extra_modules": ["FXToolsRuntime"],
        },
        {
            "relative_path": "Plugins/FXTools/Source/FXToolsRuntime/FXToolsRuntime.Build.cs",
            "rule_type": "module",
            "module_name": "FXToolsRuntime",
            "public_dependencies": ["Core", "Niagara"],
            "private_dependencies": ["RenderCore"],
            "dynamic_dependencies": [],
        },
    ]


def test_lightweight_uproject_parser_scans_plugin_cpp_source_files(tmp_path):
    project_file = tmp_path / "PluginCppProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    plugin_source = tmp_path / "Plugins" / "FXTools" / "Source" / "FXToolsRuntime" / "Private"
    plugin_source.mkdir(parents=True)
    (plugin_source / "FXImpactLibrary.cpp").write_text(
        "\n".join(
            [
                '#include "NiagaraComponent.h"',
                "void UFXImpactLibrary::Apply(UNiagaraComponent* NiagaraComp)",
                "{",
                '  NiagaraComp->SetNiagaraVariableFloat(TEXT("User.ImpactScale"), 3.0f);',
                '  ConstructorHelpers::FObjectFinder<UStaticMesh> Mesh(TEXT("/Game/Props/SM_ImpactProxy.SM_ImpactProxy"));',
                "}",
            ]
        ),
        encoding="utf-8",
    )

    result = inspect_project_file(project_file)

    assert result.metadata["source_code_files"] == [
        "Plugins/FXTools/Source/FXToolsRuntime/Private/FXImpactLibrary.cpp"
    ]
    assert result.metadata["source_code_details"] == [
        {
            "relative_path": "Plugins/FXTools/Source/FXToolsRuntime/Private/FXImpactLibrary.cpp",
            "api_mentions": [
                "UNiagaraComponent",
                "UStaticMesh",
            ],
            "asset_references": ["/Game/Props/SM_ImpactProxy.SM_ImpactProxy"],
            "asset_reference_details": [
                {
                    "reference": "/Game/Props/SM_ImpactProxy.SM_ImpactProxy",
                    "inferred_type": "static_mesh",
                },
            ],
            "parameter_signals": [
                {"api": "SetNiagaraVariableFloat", "name": "User.ImpactScale", "value": "3.0f"},
            ],
        }
    ]
    assert result.metadata["source_asset_type_summary"] == {"static_mesh": 1}


def test_lightweight_uproject_parser_summarizes_source_asset_reference_types(tmp_path):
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
                '  const TCHAR* Proxy = TEXT("/Game/Props/SM_SourceProxy.SM_SourceProxy");',
                "}",
            ]
        ),
        encoding="utf-8",
    )

    result = inspect_project_file(project_file)

    assert result.metadata["source_asset_type_summary"] == {
        "niagara_system": 1,
        "static_mesh": 1,
    }


def test_lightweight_uproject_parser_summarizes_unreal_cpp_parameter_signals(tmp_path):
    project_file = tmp_path / "ParameterProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    source_dir = tmp_path / "Source" / "ParameterProject"
    source_dir.mkdir(parents=True)
    (source_dir / "ParameterActor.cpp").write_text(
        "\n".join(
            [
                "void AParameterActor::ApplyFx()",
                "{",
                '  Mid->SetScalarParameterValue(TEXT("FoamAmount"), 1.0f);',
                '  NiagaraComp->SetVariableFloat(TEXT("User.SplashStrength"), 200.0f);',
                '  NiagaraComp->SetNiagaraVariableVec3(FString("User.Direction"), Direction);',
                '  Mid->SetScalarParameterValue(TEXT("ApiToken"), 123.0f);',
                "}",
            ]
        ),
        encoding="utf-8",
    )

    result = inspect_project_file(project_file)

    assert result.metadata["source_code_details"] == [
        {
            "relative_path": "Source/ParameterProject/ParameterActor.cpp",
            "api_mentions": ["SetScalarParameterValue"],
            "asset_references": [],
            "parameter_signals": [
                {"api": "SetScalarParameterValue", "name": "FoamAmount", "value": "1.0f"},
                {"api": "SetVariableFloat", "name": "User.SplashStrength", "value": "200.0f"},
                {"api": "SetNiagaraVariableVec3", "name": "User.Direction", "value": "Direction"},
                {"api": "SetScalarParameterValue", "name": "ApiToken", "value": "<redacted>"},
            ],
        }
    ]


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


def test_lightweight_uproject_manifest_keeps_rare_asset_types_in_truncated_sample(tmp_path):
    project_file = tmp_path / "RareTypesProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    content_dir = tmp_path / "Content"
    generic_dir = content_dir / "A_Generic"
    generic_dir.mkdir(parents=True)
    for index in range(210):
        (generic_dir / f"Asset_{index:03d}.uasset").write_bytes(b"uasset")
    rare_dir = content_dir / "Z_Rare"
    rare_dir.mkdir()
    (rare_dir / "NS_FinalSplash.uasset").write_bytes(b"uasset")

    result = inspect_project_file(project_file)
    sampled_paths = [asset["relative_path"] for asset in result.metadata["ue_assets"]]
    sampled_types = [asset["inferred_type"] for asset in result.metadata["ue_assets"]]

    assert len(result.metadata["ue_assets"]) == 200
    assert result.metadata["ue_assets_count"] == 211
    assert result.metadata["ue_assets_truncated"] is True
    assert result.metadata["ue_asset_type_summary"] == {"asset": 210, "niagara_system": 1}
    assert "Content/Z_Rare/NS_FinalSplash.uasset" in sampled_paths
    assert "niagara_system" in sampled_types


def test_lightweight_uproject_manifest_infers_common_ue_asset_types(tmp_path):
    project_file = tmp_path / "TypedAssets.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    content_dir = tmp_path / "Content"
    for relative_path in [
        "Audio/SoundWav/Step_Mono_01.uasset",
        "Blueprints/BP_Footsteps.uasset",
        "FX/NE_Splash.uasset",
        "FX/NS_WaterSplash.uasset",
        "Materials/M_Water.uasset",
        "Materials/MI_Water.uasset",
        "Meshes/SK_Character.uasset",
        "Meshes/SM_Rock.uasset",
        "PCG/PCG_Scatter.uasset",
        "Textures/T_Foam.uasset",
        "Maps/Demo.umap",
    ]:
        path = content_dir / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"uasset")

    result = inspect_project_file(project_file)

    inferred = {
        asset["relative_path"]: asset["inferred_type"]
        for asset in result.metadata["ue_assets"]
    }
    assert inferred == {
        "Content/Audio/SoundWav/Step_Mono_01.uasset": "audio",
        "Content/Blueprints/BP_Footsteps.uasset": "blueprint",
        "Content/FX/NE_Splash.uasset": "niagara_emitter",
        "Content/FX/NS_WaterSplash.uasset": "niagara_system",
        "Content/Maps/Demo.umap": "map",
        "Content/Materials/M_Water.uasset": "material",
        "Content/Materials/MI_Water.uasset": "material_instance",
        "Content/Meshes/SK_Character.uasset": "skeletal_mesh",
        "Content/Meshes/SM_Rock.uasset": "static_mesh",
        "Content/PCG/PCG_Scatter.uasset": "pcg_graph",
        "Content/Textures/T_Foam.uasset": "texture",
    }
    assert result.metadata["ue_asset_type_summary"] == {
        "audio": 1,
        "blueprint": 1,
        "map": 1,
        "material": 1,
        "material_instance": 1,
        "niagara_emitter": 1,
        "niagara_system": 1,
        "pcg_graph": 1,
        "skeletal_mesh": 1,
        "static_mesh": 1,
        "texture": 1,
    }


def test_lightweight_uproject_manifest_infers_ue_script_and_collection_asset_types(tmp_path):
    project_file = tmp_path / "ScriptAssets.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    content_dir = tmp_path / "Content"
    for relative_path in [
        "FX/NM_UpdateFoam.uasset",
        "FX/NFS_SampleVelocity.uasset",
        "Materials/MPC_WaterGlobals.uasset",
    ]:
        path = content_dir / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"uasset")

    result = inspect_project_file(project_file)

    inferred = {
        asset["relative_path"]: asset["inferred_type"]
        for asset in result.metadata["ue_assets"]
    }
    assert inferred == {
        "Content/FX/NFS_SampleVelocity.uasset": "niagara_function_script",
        "Content/FX/NM_UpdateFoam.uasset": "niagara_module_script",
        "Content/Materials/MPC_WaterGlobals.uasset": "material_parameter_collection",
    }
    assert result.metadata["ue_asset_type_summary"] == {
        "material_parameter_collection": 1,
        "niagara_function_script": 1,
        "niagara_module_script": 1,
    }


def test_lightweight_uproject_manifest_infers_additional_niagara_asset_prefixes(tmp_path):
    project_file = tmp_path / "NiagaraScriptAssets.uproject"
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

    result = inspect_project_file(project_file)

    inferred = {
        asset["relative_path"]: asset["inferred_type"]
        for asset in result.metadata["ue_assets"]
    }
    assert inferred == {
        "Content/FX/NDI_SplineFlow.uasset": "niagara_dynamic_input_script",
        "Content/FX/NMS_SpawnFoam.uasset": "niagara_module_script",
        "Content/FX/NPC_WaterGlobals.uasset": "niagara_parameter_collection",
    }
    assert result.metadata["ue_asset_type_summary"] == {
        "niagara_dynamic_input_script": 1,
        "niagara_module_script": 1,
        "niagara_parameter_collection": 1,
    }


def test_lightweight_uproject_manifest_scans_plugin_content_assets(tmp_path):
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

    result = inspect_project_file(project_file)

    assert result.metadata["ue_assets"] == [
        {
            "relative_path": "Plugins/FXTools/Content/FX/NS_PluginSplash.uasset",
            "type": "asset",
            "inferred_type": "niagara_system",
        },
        {
            "relative_path": "Plugins/FXTools/Content/Maps/PluginDemo.umap",
            "type": "map",
            "inferred_type": "map",
        },
        {
            "relative_path": "Plugins/FXTools/Content/Materials/M_PluginWater.uasset",
            "type": "asset",
            "inferred_type": "material",
        },
    ]
    assert result.metadata["ue_assets_count"] == 3
    assert result.metadata["asset_summary"] == {"asset": 2, "map": 1}
    assert result.metadata["ue_asset_type_summary"] == {
        "map": 1,
        "material": 1,
        "niagara_system": 1,
    }


def test_lightweight_uproject_manifest_summarizes_content_asset_origins(tmp_path):
    project_file = tmp_path / "ContentOriginProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    for relative_path in [
        "Content/Materials/M_ProjectWater.uasset",
        "Content/Textures/T_ProjectFoam.uasset",
        "Plugins/FXTools/Content/FX/NS_PluginSplash.uasset",
        "Plugins/FXTools/Content/Materials/M_PluginWater.uasset",
        "Plugins/WaterPack/Content/Maps/PluginDemo.umap",
    ]:
        asset_path = tmp_path / relative_path
        asset_path.parent.mkdir(parents=True, exist_ok=True)
        asset_path.write_bytes(b"uasset")

    result = inspect_project_file(project_file)

    assert result.metadata["ue_asset_content_source_summary"] == {"plugin": 3, "project": 2}
    assert result.metadata["ue_asset_plugin_name_summary"] == {"FXTools": 2, "WaterPack": 1}
    assert result.metadata["ue_asset_type_by_content_source"] == {
        "plugin": {"map": 1, "material": 1, "niagara_system": 1},
        "project": {"material": 1, "texture": 1},
    }
    assert result.metadata["ue_asset_type_by_plugin_name"] == {
        "FXTools": {"material": 1, "niagara_system": 1},
        "WaterPack": {"map": 1},
    }


def test_lightweight_uproject_parser_extracts_local_plugin_mount_asset_references(tmp_path):
    project_file = tmp_path / "PluginMountProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    plugin_dir = tmp_path / "Plugins" / "FXTools"
    plugin_dir.mkdir(parents=True)
    (plugin_dir / "FXTools.uplugin").write_text('{"CanContainContent": true}', encoding="utf-8")
    (tmp_path / "Config").mkdir()
    (tmp_path / "Config" / "DefaultGame.ini").write_text(
        "\n".join(
            [
                "[/Script/PluginMountProject.FxDefaults]",
                "PluginSplash=/FXTools/FX/NS_PluginSplash.NS_PluginSplash",
                "ExternalSplash=/OtherPack/FX/NS_ExternalSplash.NS_ExternalSplash",
            ]
        ),
        encoding="utf-8",
    )
    source_dir = tmp_path / "Source" / "PluginMountProject"
    source_dir.mkdir(parents=True)
    (source_dir / "PluginMountRegistry.cpp").write_text(
        "\n".join(
            [
                "void RegisterPluginPaths()",
                "{",
                '  const TCHAR* PluginFx = TEXT("/FXTools/FX/NS_SourcePluginSplash.NS_SourcePluginSplash");',
                '  const TCHAR* ExternalFx = TEXT("/OtherPack/FX/NS_SourceExternal.NS_SourceExternal");',
                "}",
            ]
        ),
        encoding="utf-8",
    )

    result = inspect_project_file(project_file)

    assert result.metadata["asset_reference_roots"] == ["Game", "Engine", "FXTools"]
    assert result.metadata["config_asset_references"] == [
        {
            "file": "Config/DefaultGame.ini",
            "section": "/Script/PluginMountProject.FxDefaults",
            "key": "PluginSplash",
            "value": "/FXTools/FX/NS_PluginSplash.NS_PluginSplash",
            "reference": "/FXTools/FX/NS_PluginSplash.NS_PluginSplash",
            "inferred_type": "niagara_system",
        }
    ]
    assert result.metadata["source_code_details"] == [
        {
            "relative_path": "Source/PluginMountProject/PluginMountRegistry.cpp",
            "api_mentions": [],
            "asset_references": ["/FXTools/FX/NS_SourcePluginSplash.NS_SourcePluginSplash"],
            "asset_reference_details": [
                {
                    "reference": "/FXTools/FX/NS_SourcePluginSplash.NS_SourcePluginSplash",
                    "inferred_type": "niagara_system",
                },
            ],
        }
    ]
    assert result.metadata["config_asset_type_summary"] == {"niagara_system": 1}
    assert result.metadata["source_asset_type_summary"] == {"niagara_system": 1}


def test_lightweight_uproject_parser_extracts_enabled_builtin_asset_reference_roots(tmp_path):
    project_file = tmp_path / "BuiltinRootProject.uproject"
    project_file.write_text(
        json.dumps(
            {
                "FileVersion": 3,
                "Plugins": [
                    {"Name": "Niagara", "Enabled": True},
                    {"Name": "Invalid-Root", "Enabled": True},
                    {"Name": "DisabledPack", "Enabled": False},
                ],
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "Config").mkdir()
    (tmp_path / "Config" / "DefaultGame.ini").write_text(
        "\n".join(
            [
                "[/Script/BuiltinRootProject.FxDefaults]",
                "EngineMat=/Engine/EngineMaterials/M_Default.M_Default",
                "NiagaraSystem=/Niagara/FX/NS_EnabledPlugin.NS_EnabledPlugin",
                "DisabledSystem=/DisabledPack/FX/NS_Disabled.NS_Disabled",
                "UnknownSystem=/UnknownPack/FX/NS_Unknown.NS_Unknown",
            ]
        ),
        encoding="utf-8",
    )
    source_dir = tmp_path / "Source" / "BuiltinRootProject"
    source_dir.mkdir(parents=True)
    (source_dir / "BuiltinRootRegistry.cpp").write_text(
        "\n".join(
            [
                "void RegisterBuiltinPaths()",
                "{",
                '  const TCHAR* EngineMat = TEXT("/Engine/EngineMaterials/M_SourceDefault.M_SourceDefault");',
                '  const TCHAR* NiagaraFx = TEXT("/Niagara/FX/NS_SourceEnabled.NS_SourceEnabled");',
                '  const TCHAR* DisabledFx = TEXT("/DisabledPack/FX/NS_SourceDisabled.NS_SourceDisabled");',
                "}",
            ]
        ),
        encoding="utf-8",
    )

    result = inspect_project_file(project_file)

    assert result.metadata["asset_reference_roots"] == ["Game", "Engine", "Niagara"]
    assert result.metadata["config_asset_references"] == [
        {
            "file": "Config/DefaultGame.ini",
            "section": "/Script/BuiltinRootProject.FxDefaults",
            "key": "EngineMat",
            "value": "/Engine/EngineMaterials/M_Default.M_Default",
            "reference": "/Engine/EngineMaterials/M_Default.M_Default",
            "inferred_type": "material",
        },
        {
            "file": "Config/DefaultGame.ini",
            "section": "/Script/BuiltinRootProject.FxDefaults",
            "key": "NiagaraSystem",
            "value": "/Niagara/FX/NS_EnabledPlugin.NS_EnabledPlugin",
            "reference": "/Niagara/FX/NS_EnabledPlugin.NS_EnabledPlugin",
            "inferred_type": "niagara_system",
        },
    ]
    assert result.metadata["source_code_details"] == [
        {
            "relative_path": "Source/BuiltinRootProject/BuiltinRootRegistry.cpp",
            "api_mentions": [],
            "asset_references": [
                "/Engine/EngineMaterials/M_SourceDefault.M_SourceDefault",
                "/Niagara/FX/NS_SourceEnabled.NS_SourceEnabled",
            ],
            "asset_reference_details": [
                {
                    "reference": "/Engine/EngineMaterials/M_SourceDefault.M_SourceDefault",
                    "inferred_type": "material",
                },
                {
                    "reference": "/Niagara/FX/NS_SourceEnabled.NS_SourceEnabled",
                    "inferred_type": "niagara_system",
                },
            ],
        }
    ]
    assert result.metadata["config_asset_type_summary"] == {"material": 1, "niagara_system": 1}
    assert result.metadata["source_asset_type_summary"] == {"material": 1, "niagara_system": 1}


def test_lightweight_uproject_parser_extracts_script_references_without_asset_leakage(tmp_path):
    project_file = tmp_path / "ScriptReferenceProject.uproject"
    project_file.write_text('{"FileVersion": 3}', encoding="utf-8")
    (tmp_path / "Config").mkdir()
    (tmp_path / "Config" / "DefaultEngine.ini").write_text(
        "\n".join(
            [
                "[/Script/Niagara.NiagaraSettings]",
                "PreviewSystemClass=/Script/Niagara.NiagaraSystem",
                "FallbackMap=/Game/Maps/Preview.Preview",
            ]
        ),
        encoding="utf-8",
    )
    source_dir = tmp_path / "Source" / "ScriptReferenceProject"
    source_dir.mkdir(parents=True)
    (source_dir / "ScriptReferenceRegistry.cpp").write_text(
        "\n".join(
            [
                "void RegisterScriptReferences()",
                "{",
                '  const TCHAR* NiagaraClass = TEXT("/Script/Niagara.NiagaraSystem");',
                '  const TCHAR* EngineClass = TEXT("/Script/Engine.MaterialInterface");',
                "}",
            ]
        ),
        encoding="utf-8",
    )

    result = inspect_project_file(project_file)

    assert result.metadata["config_script_references"] == [
        {
            "file": "Config/DefaultEngine.ini",
            "section": "/Script/Niagara.NiagaraSettings",
            "reference": "/Script/Niagara.NiagaraSettings",
            "module": "Niagara",
            "symbol": "NiagaraSettings",
            "context": "section",
        },
        {
            "file": "Config/DefaultEngine.ini",
            "section": "/Script/Niagara.NiagaraSettings",
            "key": "PreviewSystemClass",
            "value": "/Script/Niagara.NiagaraSystem",
            "reference": "/Script/Niagara.NiagaraSystem",
            "module": "Niagara",
            "symbol": "NiagaraSystem",
            "context": "value",
        },
    ]
    assert result.metadata["config_script_module_summary"] == {"Niagara": 2}
    assert result.metadata["source_code_details"] == [
        {
            "relative_path": "Source/ScriptReferenceProject/ScriptReferenceRegistry.cpp",
            "api_mentions": [],
            "asset_references": [],
            "script_references": [
                "/Script/Niagara.NiagaraSystem",
                "/Script/Engine.MaterialInterface",
            ],
            "script_reference_details": [
                {
                    "reference": "/Script/Niagara.NiagaraSystem",
                    "module": "Niagara",
                    "symbol": "NiagaraSystem",
                },
                {
                    "reference": "/Script/Engine.MaterialInterface",
                    "module": "Engine",
                    "symbol": "MaterialInterface",
                },
            ],
        }
    ]
    assert result.metadata["source_script_module_summary"] == {"Engine": 1, "Niagara": 1}
    assert result.metadata["config_asset_references"] == [
        {
            "file": "Config/DefaultEngine.ini",
            "section": "/Script/Niagara.NiagaraSettings",
            "key": "FallbackMap",
            "value": "/Game/Maps/Preview.Preview",
            "reference": "/Game/Maps/Preview.Preview",
            "inferred_type": "map",
        }
    ]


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
    hip_file.write_bytes(b"\x00/obj/water_attack\x00popnet\x00curlnoise\x00hip binary payload")

    result = inspect_project_file(hip_file, hython_available=False)

    assert result.status == "blocked"
    assert result.project_type == "houdini"
    assert result.tools == ["Houdini"]
    assert "hython" in result.blocker.lower()
    assert result.metadata["hython_status"] == "unavailable"
    assert result.metadata["trusted_node_graph_available"] is False
    assert result.metadata["trusted_node_graph_blocker"] == "hython_unavailable"
    assert result.metadata["inspection_confidence"] == "low"
    assert result.metadata["best_effort_confidence"] == "low"
    assert result.metadata["best_effort_bytes_scanned"] == hip_file.stat().st_size
    assert result.metadata["best_effort_truncated"] is False
    assert "/obj/water_attack" in result.metadata["best_effort_strings"]
    assert "popnet" in result.metadata["best_effort_strings"]


def test_houdini_hip_parser_distinguishes_available_hython_from_best_effort_confidence(tmp_path):
    hip_file = tmp_path / "scene_with_hython.hip"
    hip_file.write_bytes(b"\x00/obj/impact\x00pyro_solver\x00")

    result = inspect_project_file(hip_file, hython_available=True)

    assert result.status == "blocked"
    assert "not implemented" in result.blocker.lower()
    assert result.metadata["hython_available"] is True
    assert result.metadata["hython_status"] == "available_unimplemented"
    assert result.metadata["trusted_node_graph_available"] is False
    assert result.metadata["trusted_node_graph_blocker"] == "hython_integration_unimplemented"
    assert result.metadata["inspection_confidence"] == "low"
    assert result.metadata["best_effort_confidence"] == "low"
    assert "/obj/impact" in result.metadata["best_effort_strings"]


def test_houdini_hip_parser_extracts_strings_from_gzip_payload_without_hython(tmp_path):
    hip_file = tmp_path / "compressed_scene.hip"
    payload = (
        b"\x00/obj/water_attack\x00popnet\x00curlnoise\x00"
        b'{"type": "attribwrangle", "parm": "amplitude"}'
    )
    hip_file.write_bytes(gzip.compress(payload))

    result = inspect_project_file(hip_file, hython_available=False)

    assert result.status == "blocked"
    assert result.metadata["inspection_confidence"] == "low"
    assert result.metadata["best_effort_decoded_payloads"][0]["decoder"] == "gzip"
    assert result.metadata["best_effort_decoded_payloads"][0]["bytes"] == len(payload)
    assert result.metadata["best_effort_decoded_payloads"][0]["strings_count"] >= 6
    assert "/obj/water_attack" in result.metadata["best_effort_strings"]
    assert "attribwrangle" in result.metadata["best_effort_strings"]
    assert "amplitude" in result.metadata["best_effort_strings"]


def test_houdini_hip_parser_extracts_strings_from_embedded_gzip_payload_without_hython(tmp_path):
    hip_file = tmp_path / "container_scene.hiplc"
    payload = (
        b"\x00/obj/container_water\x00pyro_solver\x00"
        b'{"node": "volumewrangle", "parm": "density_scale"}'
    )
    hip_file.write_bytes(b"HouLC\x00metadata\x00" + gzip.compress(payload) + b"\x00trailer")

    result = inspect_project_file(hip_file, hython_available=False)

    assert result.status == "blocked"
    assert result.metadata["inspection_confidence"] == "low"
    assert result.metadata["best_effort_decoded_payloads"][0]["decoder"] == "gzip"
    assert result.metadata["best_effort_decoded_payloads"][0]["offset"] > 0
    assert result.metadata["best_effort_decoded_payloads"][0]["bytes"] == len(payload)
    assert "/obj/container_water" in result.metadata["best_effort_strings"]
    assert "volumewrangle" in result.metadata["best_effort_strings"]
    assert "density_scale" in result.metadata["best_effort_strings"]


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
