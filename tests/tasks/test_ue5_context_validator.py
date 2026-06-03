from ue5_mangju_pipeline.integrations.ue5.context_validator import UE5LiveContextValidator
from ue5_mangju_pipeline.integrations.ue5.runtime import UE5Runtime


def _project_payload() -> dict:
    return {
        "trace_id": "trace_ctx_001",
        "niagara": {
            "systems": [
                {"template": "sword_aura"},
                {"template": "trail"},
                {"template": "ink"},
            ]
        },
        "render_jobs": {
            "preview": {"quality": "preview"},
            "final": {"quality": "final"},
        },
    }


def _valid_context() -> dict:
    return {
        "level_sequence_path": "/Game/Cinematics/LS_Comic_Main",
        "niagara_asset_map": {
            "sword_aura": "/Game/VFX/NS_SwordAura",
            "trail": "/Game/VFX/NS_Trail",
            "ink": "/Game/VFX/NS_Ink",
        },
        "render_preset_map": {
            "preview": "/Game/MRQ/Preset_Preview",
            "final": "/Game/MRQ/Preset_Final",
        },
    }


def test_context_validator_passes_valid_structural_context() -> None:
    report = UE5LiveContextValidator().validate(_valid_context(), project_payload=_project_payload(), live_check=False)

    assert report["status"] == "pass"
    assert report["summary"]["issue_count"] == 0


def test_context_validator_reports_missing_required_keys() -> None:
    report = UE5LiveContextValidator().validate(
        {"niagara_asset_map": {}, "render_preset_map": {}},
        project_payload=_project_payload(),
        live_check=False,
    )

    assert report["status"] == "fail"
    assert report["summary"]["error_count"] >= 1
    codes = {issue["code"] for issue in report["issues"]}
    assert "missing_key" in codes


def test_context_validator_reports_missing_template_mapping() -> None:
    context = _valid_context()
    del context["niagara_asset_map"]["trail"]

    report = UE5LiveContextValidator().validate(context, project_payload=_project_payload(), live_check=False)

    assert report["status"] == "fail"
    codes = {issue["code"] for issue in report["issues"]}
    assert "missing_template_mapping" in codes


def test_context_validator_live_check_reports_missing_assets() -> None:
    class FakeEditorAssetLibrary:
        @staticmethod
        def does_asset_exist(path: str) -> bool:
            return path != "/Game/VFX/NS_Trail"

    class FakeUnreal:
        EditorAssetLibrary = FakeEditorAssetLibrary()

    runtime = UE5Runtime(unreal_module=FakeUnreal())
    report = UE5LiveContextValidator(runtime=runtime).validate(
        _valid_context(),
        project_payload=_project_payload(),
        live_check=True,
    )

    assert report["status"] == "fail"
    codes = {issue["code"] for issue in report["issues"]}
    assert "asset_not_found" in codes


def test_context_validator_live_check_reports_unreal_unavailable() -> None:
    report = UE5LiveContextValidator().validate(
        _valid_context(),
        project_payload=_project_payload(),
        live_check=True,
    )

    assert report["status"] == "fail"
    codes = {issue["code"] for issue in report["issues"]}
    assert "unreal_unavailable" in codes

