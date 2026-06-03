"""UE5 live context validator for asset-path preflight checks."""

from typing import Any

from ue5_mangju_pipeline.integrations.ue5.runtime import UE5Runtime

_DEFAULT_TEMPLATES = ["sword_aura", "trail", "ink"]
_DEFAULT_RENDER_QUALITIES = ["preview", "final"]


class UE5LiveContextValidator:
    """Validate UE5 live context mappings and optional live asset existence."""

    def __init__(self, runtime: UE5Runtime | None = None) -> None:
        self._runtime = runtime or UE5Runtime()

    def validate(
        self,
        live_context: dict[str, Any],
        *,
        project_payload: dict[str, Any] | None = None,
        live_check: bool = False,
    ) -> dict[str, Any]:
        project = project_payload if isinstance(project_payload, dict) else {}
        issues: list[dict[str, str]] = []

        level_sequence_path = live_context.get("level_sequence_path")
        niagara_asset_map = live_context.get("niagara_asset_map")
        render_preset_map = live_context.get("render_preset_map")

        if not isinstance(level_sequence_path, str) or not level_sequence_path:
            issues.append(
                self._issue(
                    level="error",
                    code="missing_key",
                    message="missing required key: level_sequence_path",
                    suggestion="set ue5_live_context.level_sequence_path to a valid LevelSequence asset path",
                )
            )
        if not isinstance(niagara_asset_map, dict):
            issues.append(
                self._issue(
                    level="error",
                    code="missing_key",
                    message="missing required key: niagara_asset_map",
                    suggestion="set ue5_live_context.niagara_asset_map to an object",
                )
            )
            niagara_asset_map = {}
        if not isinstance(render_preset_map, dict):
            issues.append(
                self._issue(
                    level="error",
                    code="missing_key",
                    message="missing required key: render_preset_map",
                    suggestion="set ue5_live_context.render_preset_map to an object",
                )
            )
            render_preset_map = {}

        required_templates = self._required_templates(project)
        required_qualities = self._required_render_qualities(project)

        for template in required_templates:
            if template not in niagara_asset_map:
                issues.append(
                    self._issue(
                        level="error",
                        code="missing_template_mapping",
                        message=f"missing niagara mapping for template: {template}",
                        suggestion=f"add ue5_live_context.niagara_asset_map['{template}']",
                    )
                )
        for quality in required_qualities:
            if quality not in render_preset_map:
                issues.append(
                    self._issue(
                        level="error",
                        code="missing_render_preset",
                        message=f"missing render preset mapping for quality: {quality}",
                        suggestion=f"add ue5_live_context.render_preset_map['{quality}']",
                    )
                )

        if live_check:
            unreal_module = self._resolve_unreal_or_issue(issues)
            if unreal_module is not None:
                asset_paths = []
                if isinstance(level_sequence_path, str) and level_sequence_path:
                    asset_paths.append(level_sequence_path)
                asset_paths.extend(
                    str(niagara_asset_map[template])
                    for template in required_templates
                    if template in niagara_asset_map and niagara_asset_map[template]
                )
                asset_paths.extend(
                    str(render_preset_map[quality])
                    for quality in required_qualities
                    if quality in render_preset_map and render_preset_map[quality]
                )
                for path in asset_paths:
                    if not self._asset_exists(unreal_module, path):
                        issues.append(
                            self._issue(
                                level="error",
                                code="asset_not_found",
                                message=f"ue5 asset not found: {path}",
                                suggestion="verify asset path in Content Browser and update live context mapping",
                            )
                        )

        error_count = sum(1 for issue in issues if issue["level"] == "error")
        warning_count = sum(1 for issue in issues if issue["level"] == "warning")
        status = "pass" if error_count == 0 else "fail"

        return {
            "status": status,
            "summary": {
                "issue_count": len(issues),
                "error_count": error_count,
                "warning_count": warning_count,
            },
            "issues": issues,
            "checks": {
                "required_templates": required_templates,
                "required_render_qualities": required_qualities,
                "live_check": live_check,
            },
        }

    def _required_templates(self, project_payload: dict[str, Any]) -> list[str]:
        templates = []
        for system in project_payload.get("niagara", {}).get("systems", []):
            template = str(system.get("template", "")).strip()
            if template and template not in templates:
                templates.append(template)
        return templates or list(_DEFAULT_TEMPLATES)

    def _required_render_qualities(self, project_payload: dict[str, Any]) -> list[str]:
        render_jobs = project_payload.get("render_jobs", {})
        if isinstance(render_jobs, dict) and render_jobs:
            return list(render_jobs.keys())
        return list(_DEFAULT_RENDER_QUALITIES)

    def _resolve_unreal_or_issue(self, issues: list[dict[str, str]]) -> Any | None:
        try:
            return self._runtime.require_unreal()
        except RuntimeError:
            issues.append(
                self._issue(
                    level="error",
                    code="unreal_unavailable",
                    message="unreal python module unavailable for live context check",
                    suggestion="run validate-ue5-context --live inside UE5 python runtime",
                )
            )
            return None

    def _asset_exists(self, unreal_module: Any, asset_path: str) -> bool:
        editor_asset_library = getattr(unreal_module, "EditorAssetLibrary", None)
        if editor_asset_library is None:
            return False
        if hasattr(editor_asset_library, "does_asset_exist"):
            return bool(editor_asset_library.does_asset_exist(asset_path))
        if hasattr(editor_asset_library, "load_asset"):
            return editor_asset_library.load_asset(asset_path) is not None
        return False

    def _issue(self, *, level: str, code: str, message: str, suggestion: str) -> dict[str, str]:
        return {
            "level": level,
            "code": code,
            "message": message,
            "suggestion": suggestion,
        }

