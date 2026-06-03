"""T5: generate VFX parameters from action plans."""

from pathlib import Path

import yaml

from ue5_mangju_pipeline.data.models.vfx import VfxEffectModel, VfxPayloadModel
from ue5_mangju_pipeline.data.schema_version import SCHEMA_VERSION


class VfxParameterGenerationService:
    """Generate Niagara/material-friendly parameters with reusable templates."""

    def __init__(self) -> None:
        self._templates = self._load_templates()

    def generate(self, action_payload: dict) -> dict:
        effects: list[VfxEffectModel] = []
        for index, action in enumerate(action_payload.get("actions", []), start=1):
            template_name = self._pick_template(action.get("animation_state_key", ""))
            template = self._templates[template_name]
            intensity = max(0.5, float(action.get("charge", 0.0)) + float(action.get("burst", 0.0)))
            recovery = float(action.get("recovery", 0.0))
            burst = float(action.get("burst", 0.0))

            effects.append(
                VfxEffectModel(
                    effect_id=f"effect_{index:03d}",
                    template=template_name,
                    emission_rate=round(float(template["emission_rate"]) * intensity, 2),
                    lifetime=round(float(template["lifetime"]) + recovery * 0.5, 2),
                    color_curve=list(template["color_curve"]),
                    alpha_curve=self._scaled_alpha_curve(template["alpha_curve"], intensity),
                    noise_strength=round(float(template["noise_strength"]) + burst * 0.2, 2),
                )
            )

        return VfxPayloadModel(schema_version=SCHEMA_VERSION, effects=effects).model_dump(mode="python")

    def _pick_template(self, animation_state_key: str) -> str:
        if any(token in animation_state_key for token in ("attack", "burst", "impact")):
            return "sword_aura"
        if "evade" in animation_state_key:
            return "trail"
        return "ink"

    def _scaled_alpha_curve(self, alpha_curve: list[float], intensity: float) -> list[float]:
        scaled: list[float] = []
        for idx, value in enumerate(alpha_curve):
            if idx == 0 or idx == len(alpha_curve) - 1:
                scaled.append(float(value))
                continue
            scaled.append(round(min(1.0, float(value) * intensity), 3))
        return scaled

    def _load_templates(self) -> dict[str, dict]:
        template_dir = Path(__file__).resolve().parent.parent / "templates" / "vfx"
        templates: dict[str, dict] = {}
        for template_file in sorted(template_dir.glob("*.yaml")):
            with template_file.open("r", encoding="utf-8") as file:
                data = yaml.safe_load(file) or {}
                template_name = str(data.get("template", template_file.stem))
                templates[template_name] = data
        return templates

