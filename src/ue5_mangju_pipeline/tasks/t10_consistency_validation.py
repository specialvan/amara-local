"""T10: validate consistency across script, storyboard, action, vfx, style."""

from ue5_mangju_pipeline.data.models.validation_report import (
    ValidationIssueModel,
    ValidationReportModel,
    ValidationSummaryModel,
)
from ue5_mangju_pipeline.data.schema_version import SCHEMA_VERSION


class ConsistencyValidationService:
    """Generate deviation report and correction guidance."""

    def validate(
        self,
        script_payload: dict,
        storyboard_payload: dict,
        action_payload: dict,
        vfx_payload: dict,
        style_payload: dict,
        *,
        trace_id: str = "trace_validation",
    ) -> dict:
        issues: list[ValidationIssueModel] = []

        issues.extend(self._check_character_consistency(script_payload, storyboard_payload))
        issues.extend(self._check_rhythm_consistency(storyboard_payload, action_payload))
        issues.extend(self._check_vfx_action_match(action_payload, vfx_payload))
        issues.extend(self._check_style_consistency(style_payload))

        summary = ValidationSummaryModel(
            issue_count=len(issues),
            high_severity_count=sum(1 for issue in issues if issue.severity == "high"),
        )
        suggestions = self._dedupe([issue.suggestion for issue in issues if issue.suggestion])

        return ValidationReportModel(
            schema_version=SCHEMA_VERSION,
            trace_id=trace_id,
            summary=summary,
            issues=issues,
            suggestions=suggestions,
        ).model_dump(mode="python")

    def _check_character_consistency(self, script_payload: dict, storyboard_payload: dict) -> list[ValidationIssueModel]:
        valid_characters = set()
        for scene in script_payload.get("scenes", []):
            for name in scene.get("characters", []):
                if name:
                    valid_characters.add(str(name))

        issues: list[ValidationIssueModel] = []
        for shot in storyboard_payload.get("shots", []):
            focus = str(shot.get("focus", ""))
            if focus and focus not in valid_characters and focus not in {"主体动作", "环境", "道具"}:
                issues.append(
                    ValidationIssueModel(
                        issue_id=f"issue_character_{shot.get('shot_id', 'unknown')}",
                        category="character_consistency",
                        severity="high",
                        description=f"镜头焦点 '{focus}' 未出现在角色列表中。",
                        suggestion="将 focus 修正为已登记角色，或补充角色字段。",
                    )
                )
        return issues

    def _check_rhythm_consistency(self, storyboard_payload: dict, action_payload: dict) -> list[ValidationIssueModel]:
        shots = storyboard_payload.get("shots", [])
        actions = action_payload.get("actions", [])
        issues: list[ValidationIssueModel] = []

        if len(shots) != len(actions):
            issues.append(
                ValidationIssueModel(
                    issue_id="issue_rhythm_count",
                    category="rhythm_consistency",
                    severity="high",
                    description="镜头数量与动作数量不一致。",
                    suggestion="按 shot_id 对齐动作数量，确保一镜一动作单元。",
                )
            )

        shot_duration = {shot.get("shot_id"): float(shot.get("duration_sec", 0.0)) for shot in shots}
        for action in actions:
            shot_id = action.get("shot_id")
            target_duration = shot_duration.get(shot_id)
            if target_duration is None:
                continue
            phase_sum = (
                float(action.get("startup", 0.0))
                + float(action.get("charge", 0.0))
                + float(action.get("burst", 0.0))
                + float(action.get("recovery", 0.0))
            )
            if abs(phase_sum - target_duration) > 0.35:
                issues.append(
                    ValidationIssueModel(
                        issue_id=f"issue_rhythm_duration_{shot_id}",
                        category="rhythm_consistency",
                        severity="medium",
                        description=f"动作时序总长({phase_sum:.2f})与镜头时长({target_duration:.2f})偏差过大。",
                        suggestion="重新按镜头时长分配 startup/charge/burst/recovery。",
                    )
                )
        return issues

    def _check_vfx_action_match(self, action_payload: dict, vfx_payload: dict) -> list[ValidationIssueModel]:
        actions = action_payload.get("actions", [])
        effects = vfx_payload.get("effects", [])
        issues: list[ValidationIssueModel] = []

        if len(actions) != len(effects):
            issues.append(
                ValidationIssueModel(
                    issue_id="issue_vfx_count",
                    category="vfx_action_match",
                    severity="high",
                    description="特效数量与动作单元数量不一致。",
                    suggestion="确保每个动作单元至少映射一个特效参数集。",
                )
            )

        for action, effect in zip(actions, effects):
            state = str(action.get("animation_state_key", ""))
            template = str(effect.get("template", ""))
            if "attack" in state and template not in {"sword_aura", "trail"}:
                issues.append(
                    ValidationIssueModel(
                        issue_id=f"issue_vfx_template_{action.get('action_id', 'unknown')}",
                        category="vfx_action_match",
                        severity="medium",
                        description=f"攻击状态 '{state}' 与模板 '{template}' 匹配度较低。",
                        suggestion="攻击状态优先使用 sword_aura 或 trail 模板。",
                    )
                )
        return issues

    def _check_style_consistency(self, style_payload: dict) -> list[ValidationIssueModel]:
        profile = style_payload.get("style_profile", {})
        palette = profile.get("palette", [])
        contrast = float(profile.get("contrast", 0.0))
        edge_softness = float(profile.get("edge_softness", 0.0))

        issues: list[ValidationIssueModel] = []
        if len(palette) < 3:
            issues.append(
                ValidationIssueModel(
                    issue_id="issue_style_palette",
                    category="style_consistency",
                    severity="medium",
                    description="调色板颜色数量不足，风格稳定性较低。",
                    suggestion="至少提供三档主色以支撑镜头内外统一。",
                )
            )
        if not 0.2 <= contrast <= 1.2:
            issues.append(
                ValidationIssueModel(
                    issue_id="issue_style_contrast",
                    category="style_consistency",
                    severity="medium",
                    description="对比度参数超出推荐区间(0.2-1.2)。",
                    suggestion="将 contrast 调整到推荐区间内。",
                )
            )
        if not 0.0 <= edge_softness <= 1.0:
            issues.append(
                ValidationIssueModel(
                    issue_id="issue_style_edge_softness",
                    category="style_consistency",
                    severity="low",
                    description="边缘柔化参数越界。",
                    suggestion="将 edge_softness 调整到 0.0-1.0。",
                )
            )
        return issues

    def _dedupe(self, values: list[str]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for value in values:
            if value not in seen:
                seen.add(value)
                out.append(value)
        return out

