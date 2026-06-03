"""Template bridge that exposes apply_* hooks using Unreal Python runtime."""

from typing import Any


class UnrealLiveBridgeTemplate:
    """Default live bridge used by UE5Runtime for apply-ue5 live mode."""

    def __init__(self, unreal_module: Any, project_payload: dict[str, Any]) -> None:
        self._unreal = unreal_module
        self._payload = project_payload
        self._live_context = project_payload.get("ue5_live_context", {})

    def apply_sequencer_track(self, shot_id: str, track: dict[str, Any]) -> None:
        self._log(f"[Sequencer] apply track {shot_id}")

        level_sequence_path = self._live_context.get("level_sequence_path")
        editor_asset_library = getattr(self._unreal, "EditorAssetLibrary", None)
        if level_sequence_path and editor_asset_library and hasattr(editor_asset_library, "load_asset"):
            level_sequence = editor_asset_library.load_asset(level_sequence_path)
            if level_sequence and hasattr(self._unreal, "LevelSequenceEditorBlueprintLibrary"):
                level_seq_lib = self._unreal.LevelSequenceEditorBlueprintLibrary
                if hasattr(level_seq_lib, "open_level_sequence"):
                    level_seq_lib.open_level_sequence(level_sequence)
        # Track section creation/editing is project-specific and should be implemented
        # in a custom bridge module with direct sequence bindings.

    def apply_niagara_system(self, effect_id: str, system: dict[str, Any]) -> None:
        self._log(f"[Niagara] apply system {effect_id}")

        niagara_asset_map = self._live_context.get("niagara_asset_map", {})
        template_name = str(system.get("template", ""))
        niagara_asset_path = niagara_asset_map.get(template_name)
        editor_asset_library = getattr(self._unreal, "EditorAssetLibrary", None)
        if niagara_asset_path and editor_asset_library and hasattr(editor_asset_library, "load_asset"):
            editor_asset_library.load_asset(niagara_asset_path)
        # Parameter binding to Niagara user params should be implemented in
        # a project-specific bridge for exact system parameter names.

    def apply_render_job(self, job_id: str, job: dict[str, Any]) -> None:
        self._log(f"[MRQ] apply render job {job_id}")

        get_editor_subsystem = getattr(self._unreal, "get_editor_subsystem", None)
        queue_subsystem_cls = getattr(self._unreal, "MoviePipelineQueueSubsystem", None)
        if get_editor_subsystem and queue_subsystem_cls:
            queue_subsystem = get_editor_subsystem(queue_subsystem_cls)
            if queue_subsystem and hasattr(queue_subsystem, "get_queue"):
                queue_subsystem.get_queue()
        # Queue job details (map/sequence/preset/output) should be customized in
        # a project-specific bridge module.

    def _log(self, message: str) -> None:
        log_fn = getattr(self._unreal, "log", None)
        if callable(log_fn):
            log_fn(message)


def build_unreal_bridge(unreal_module: Any, project_payload: dict[str, Any]) -> UnrealLiveBridgeTemplate:
    """Factory consumed by UE5Runtime.resolve_apply_target()."""
    return UnrealLiveBridgeTemplate(unreal_module, project_payload)

