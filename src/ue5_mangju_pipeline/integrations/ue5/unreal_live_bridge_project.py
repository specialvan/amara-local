"""Project-oriented UE5 live bridge with strict context requirements."""

from typing import Any


class UnrealProjectBridge:
    """Bridge implementation that validates live context before applying."""

    def __init__(self, unreal_module: Any, project_payload: dict[str, Any]) -> None:
        self._unreal = unreal_module
        self._payload = project_payload
        live_context = project_payload.get("ue5_live_context", {})
        self._context = live_context if isinstance(live_context, dict) else {}

    def apply_sequencer_track(self, shot_id: str, track: dict[str, Any]) -> None:
        _ = track
        level_sequence_path = self._require_context_key("level_sequence_path")
        level_sequence = self._load_asset(level_sequence_path)
        level_seq_lib = getattr(self._unreal, "LevelSequenceEditorBlueprintLibrary", None)
        if level_seq_lib and hasattr(level_seq_lib, "open_level_sequence"):
            level_seq_lib.open_level_sequence(level_sequence)
        self._log(f"[ProjectBridge][Sequencer] {shot_id} -> {level_sequence_path}")

    def apply_niagara_system(self, effect_id: str, system: dict[str, Any]) -> None:
        template = str(system.get("template", ""))
        niagara_asset_map = self._require_context_key("niagara_asset_map")
        if not isinstance(niagara_asset_map, dict):
            raise RuntimeError("ue5_live_context.niagara_asset_map must be an object.")
        asset_path = niagara_asset_map.get(template)
        if not asset_path:
            raise RuntimeError(f"missing niagara asset mapping for template: {template}")
        self._load_asset(str(asset_path))
        self._log(f"[ProjectBridge][Niagara] {effect_id} -> {asset_path}")

    def apply_render_job(self, job_id: str, job: dict[str, Any]) -> None:
        quality = str(job.get("quality", "preview"))
        preset_map = self._require_context_key("render_preset_map")
        if not isinstance(preset_map, dict):
            raise RuntimeError("ue5_live_context.render_preset_map must be an object.")
        preset_path = preset_map.get(quality)
        if not preset_path:
            raise RuntimeError(f"missing render preset mapping for quality: {quality}")
        self._load_asset(str(preset_path))

        get_editor_subsystem = getattr(self._unreal, "get_editor_subsystem", None)
        queue_subsystem_cls = getattr(self._unreal, "MoviePipelineQueueSubsystem", None)
        if get_editor_subsystem and queue_subsystem_cls:
            queue_subsystem = get_editor_subsystem(queue_subsystem_cls)
            if queue_subsystem and hasattr(queue_subsystem, "get_queue"):
                queue_subsystem.get_queue()
        self._log(f"[ProjectBridge][MRQ] {job_id} -> {preset_path}")

    def _require_context_key(self, key: str) -> Any:
        value = self._context.get(key)
        if value in (None, "", {}):
            raise RuntimeError(f"missing required ue5_live_context key: {key}")
        return value

    def _load_asset(self, asset_path: str) -> Any:
        editor_asset_library = getattr(self._unreal, "EditorAssetLibrary", None)
        if editor_asset_library is None or not hasattr(editor_asset_library, "load_asset"):
            raise RuntimeError("unreal.EditorAssetLibrary.load_asset is unavailable.")
        asset = editor_asset_library.load_asset(asset_path)
        if asset is None:
            raise RuntimeError(f"failed to load ue5 asset: {asset_path}")
        return asset

    def _log(self, message: str) -> None:
        log_fn = getattr(self._unreal, "log", None)
        if callable(log_fn):
            log_fn(message)


def build_unreal_bridge(unreal_module: Any, project_payload: dict[str, Any]) -> UnrealProjectBridge:
    """Factory consumed by UE5Runtime.resolve_apply_target()."""
    return UnrealProjectBridge(unreal_module, project_payload)

