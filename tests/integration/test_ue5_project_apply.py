import json
from pathlib import Path

import pytest

from ue5_mangju_pipeline.integrations.ue5.project_applier import UE5ProjectApplier
from ue5_mangju_pipeline.integrations.ue5.runtime import UE5Runtime
from ue5_mangju_pipeline.orchestrator.pipeline_runner import apply_ue5_project, run_preview_pipeline


def _project_payload() -> dict:
    return {
        "schema_version": "1.0.0",
        "trace_id": "trace_apply_001",
        "blueprint": {
            "animation_states": [
                {"shot_id": "shot_001", "animation_state_key": "combat_attack"}
            ]
        },
        "sequencer": {
            "tracks": [
                {
                    "shot_id": "shot_001",
                    "duration_sec": 2.0,
                    "shot_size": "medium",
                    "camera_motion": "dolly_in",
                    "focus": "阿青",
                    "transition": "cut",
                }
            ]
        },
        "niagara": {
            "systems": [
                {
                    "effect_id": "effect_001",
                    "shot_id": "shot_001",
                    "template": "sword_aura",
                    "emission_rate": 120.0,
                    "lifetime": 1.2,
                    "color_curve": ["#7CC6FF", "#E6F6FF", "#A3D8FF"],
                    "alpha_curve": [0.0, 0.8, 0.2],
                    "noise_strength": 0.4,
                }
            ]
        },
        "render_jobs": {
            "preview": {
                "job_id": "trace_apply_001_preview",
                "quality": "preview",
                "resolution": "1280x720",
                "aa_samples": 2,
                "output_format": "mp4",
            },
            "final": {
                "job_id": "trace_apply_001_final",
                "quality": "final",
                "resolution": "3840x2160",
                "aa_samples": 8,
                "output_format": "exr_sequence",
            },
        },
    }


def test_ue5_project_apply_supports_dry_run_without_unreal() -> None:
    result = UE5ProjectApplier().apply(_project_payload(), dry_run=True)

    assert result["mode"] == "dry_run"
    assert result["summary"]["sequencer_tracks"] == 1
    assert result["summary"]["niagara_systems"] == 1
    assert result["summary"]["render_jobs"] == 2


def test_ue5_project_apply_requires_unreal_for_live_apply() -> None:
    with pytest.raises(RuntimeError):
        UE5ProjectApplier().apply(_project_payload(), dry_run=False)


def test_ue5_project_apply_can_use_injected_unreal_module() -> None:
    class FakeUnreal:
        def __init__(self) -> None:
            self.calls: list[tuple[str, str]] = []

        def apply_sequencer_track(self, shot_id: str, data: dict) -> None:
            self.calls.append(("sequencer", shot_id))

        def apply_niagara_system(self, effect_id: str, data: dict) -> None:
            self.calls.append(("niagara", effect_id))

        def apply_render_job(self, job_id: str, data: dict) -> None:
            self.calls.append(("mrq", job_id))

    fake_unreal = FakeUnreal()
    runtime = UE5Runtime(unreal_module=fake_unreal)
    result = UE5ProjectApplier(runtime=runtime).apply(_project_payload(), dry_run=False)

    assert result["mode"] == "live"
    assert ("sequencer", "shot_001") in fake_unreal.calls
    assert ("niagara", "effect_001") in fake_unreal.calls
    assert ("mrq", "trace_apply_001_preview") in fake_unreal.calls
    assert ("mrq", "trace_apply_001_final") in fake_unreal.calls


def test_ue5_project_apply_live_target_without_hooks_fails() -> None:
    class FakeUnrealWithoutHooks:
        pass

    runtime = UE5Runtime(unreal_module=FakeUnrealWithoutHooks())
    payload = _project_payload()
    payload["disable_ue5_bridge"] = True
    with pytest.raises(RuntimeError):
        UE5ProjectApplier(runtime=runtime).apply(payload, dry_run=False)


def test_ue5_project_apply_can_use_bridge_factory_hooks() -> None:
    class FakeUnrealWithoutHooks:
        pass

    class FakeBridge:
        def __init__(self) -> None:
            self.calls: list[tuple[str, str]] = []

        def apply_sequencer_track(self, shot_id: str, data: dict) -> None:
            self.calls.append(("sequencer", shot_id))

        def apply_niagara_system(self, effect_id: str, data: dict) -> None:
            self.calls.append(("niagara", effect_id))

        def apply_render_job(self, job_id: str, data: dict) -> None:
            self.calls.append(("mrq", job_id))

    bridge = FakeBridge()

    def bridge_factory(unreal_module: object, payload: dict) -> object:
        return bridge

    runtime = UE5Runtime(unreal_module=FakeUnrealWithoutHooks(), bridge_factory=bridge_factory)
    result = UE5ProjectApplier(runtime=runtime).apply(_project_payload(), dry_run=False)

    assert result["mode"] == "live"
    assert ("sequencer", "shot_001") in bridge.calls
    assert ("niagara", "effect_001") in bridge.calls
    assert ("mrq", "trace_apply_001_preview") in bridge.calls
    assert ("mrq", "trace_apply_001_final") in bridge.calls


def test_ue5_project_apply_invalid_explicit_bridge_module_fails() -> None:
    class FakeUnrealWithoutHooks:
        pass

    runtime = UE5Runtime(unreal_module=FakeUnrealWithoutHooks())
    payload = _project_payload()
    payload["ue5_bridge_module"] = "non.existing.bridge.module"

    with pytest.raises(RuntimeError):
        UE5ProjectApplier(runtime=runtime).apply(payload, dry_run=False)


def test_apply_ue5_project_from_pipeline_bundle(tmp_path: Path) -> None:
    bundle = run_preview_pipeline("暮色中两人对峙，随后交锋。", artifacts_dir=tmp_path)

    result = apply_ue5_project(bundle, dry_run=True)
    assert result["trace_id"] == bundle["project"]["trace_id"]
    assert result["mode"] == "dry_run"

    bundle_path = tmp_path / "bundle.json"
    bundle_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    loaded_bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    loaded_result = apply_ue5_project(loaded_bundle, dry_run=True)
    assert loaded_result["mode"] == "dry_run"


def test_ue5_project_apply_can_use_project_bridge_module() -> None:
    class FakeEditorAssetLibrary:
        def load_asset(self, path: str) -> dict:
            return {"asset_path": path}

    class FakeLevelSequenceEditorBlueprintLibrary:
        @staticmethod
        def open_level_sequence(level_sequence: object) -> None:
            _ = level_sequence

    class FakeQueueSubsystem:
        @staticmethod
        def get_queue() -> object:
            return object()

    class FakeUnreal:
        EditorAssetLibrary = FakeEditorAssetLibrary()
        LevelSequenceEditorBlueprintLibrary = FakeLevelSequenceEditorBlueprintLibrary()

        @staticmethod
        def get_editor_subsystem(cls: object) -> object:
            _ = cls
            return FakeQueueSubsystem()

        class MoviePipelineQueueSubsystem:
            pass

        @staticmethod
        def log(message: str) -> None:
            _ = message

    payload = _project_payload()
    payload["ue5_bridge_module"] = "ue5_mangju_pipeline.integrations.ue5.unreal_live_bridge_project"
    payload["ue5_live_context"] = {
        "level_sequence_path": "/Game/Cinematics/LS_Test",
        "niagara_asset_map": {"sword_aura": "/Game/VFX/NS_SwordAura"},
        "render_preset_map": {
            "preview": "/Game/MRQ/Preset_Preview",
            "final": "/Game/MRQ/Preset_Final",
        },
    }

    runtime = UE5Runtime(unreal_module=FakeUnreal())
    result = UE5ProjectApplier(runtime=runtime).apply(payload, dry_run=False)

    assert result["mode"] == "live"
    assert result["summary"]["sequencer_tracks"] == 1
    assert result["summary"]["niagara_systems"] == 1
    assert result["summary"]["render_jobs"] == 2


def test_ue5_project_apply_project_bridge_requires_live_context_keys() -> None:
    class FakeEditorAssetLibrary:
        def load_asset(self, path: str) -> dict:
            return {"asset_path": path}

    class FakeUnreal:
        EditorAssetLibrary = FakeEditorAssetLibrary()

        @staticmethod
        def log(message: str) -> None:
            _ = message

    payload = _project_payload()
    payload["ue5_bridge_module"] = "ue5_mangju_pipeline.integrations.ue5.unreal_live_bridge_project"
    payload["ue5_live_context"] = {}

    runtime = UE5Runtime(unreal_module=FakeUnreal())
    with pytest.raises(RuntimeError):
        UE5ProjectApplier(runtime=runtime).apply(payload, dry_run=False)
