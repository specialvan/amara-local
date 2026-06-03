"""T9: generate styleboard profile from script and storyboard payload."""

from ue5_mangju_pipeline.data.models.style import StyleProfileModel, StyleboardPayloadModel
from ue5_mangju_pipeline.data.schema_version import SCHEMA_VERSION

_EMOTION_PALETTE_MAP = {
    "紧绷": ["#111111", "#2A2A2A", "#5C5C5C"],
    "紧张": ["#101319", "#384454", "#8595A8"],
    "愤怒": ["#1F0C0C", "#6F2020", "#C24646"],
    "悲伤": ["#0F1722", "#3E566E", "#92A6BE"],
}

_DEFAULT_PALETTE = ["#1A1A1A", "#404040", "#B0B0B0"]


class StyleboardGenerationService:
    """Create material/LUT/post-process friendly style profile."""

    def generate(self, script_payload: dict, storyboard_payload: dict) -> dict:
        primary_emotion = self._pick_emotion(script_payload)
        palette = _EMOTION_PALETTE_MAP.get(primary_emotion, _DEFAULT_PALETTE)
        average_duration = self._average_shot_duration(storyboard_payload)

        profile = StyleProfileModel(
            palette=palette,
            contrast=self._clamp(0.55 + (0.25 if average_duration < 2.5 else 0.1), 0.2, 1.2),
            paper_texture=self._clamp(0.45 + (0.1 if primary_emotion in {"紧绷", "紧张"} else 0.0), 0.1, 1.0),
            ink_bleed=self._clamp(0.35 + (0.15 if primary_emotion in {"悲伤", "愤怒"} else 0.05), 0.1, 1.0),
            edge_softness=self._clamp(0.22 + (0.08 if average_duration > 2.8 else 0.0), 0.0, 1.0),
            constraints=[
                "保持同场景色调稳定，不跨镜头突变",
                "角色轮廓优先清晰，特效颜色不盖过主体",
                "墨渗与纸感参数按情绪缓慢过渡",
            ],
        )
        return StyleboardPayloadModel(schema_version=SCHEMA_VERSION, style_profile=profile).model_dump(mode="python")

    def _pick_emotion(self, script_payload: dict) -> str:
        scenes = script_payload.get("scenes", [])
        if not scenes:
            return "中性"
        emotion = str(scenes[0].get("emotion", "中性"))
        return emotion or "中性"

    def _average_shot_duration(self, storyboard_payload: dict) -> float:
        shots = storyboard_payload.get("shots", [])
        if not shots:
            return 2.0
        duration = sum(float(shot.get("duration_sec", 2.0)) for shot in shots)
        return duration / max(len(shots), 1)

    def _clamp(self, value: float, lower: float, upper: float) -> float:
        return round(max(lower, min(value, upper)), 3)

