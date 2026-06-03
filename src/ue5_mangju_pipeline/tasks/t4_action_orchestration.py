"""T4: transform storyboard shots into action timeline payload."""

from ue5_mangju_pipeline.data.models.action import ActionPlanModel, ActionUnitModel
from ue5_mangju_pipeline.data.schema_version import SCHEMA_VERSION


class ActionOrchestrationService:
    """Generate shot-aligned action phases for Animation Blueprint mapping."""

    def generate(self, storyboard_payload: dict) -> dict:
        actions: list[ActionUnitModel] = []
        for index, shot in enumerate(storyboard_payload.get("shots", []), start=1):
            duration = float(shot.get("duration_sec", 2.0))
            startup, charge, burst, recovery = self._split_duration(duration)
            camera_motion = shot.get("camera_motion", "static")
            transition = shot.get("transition", "cut")
            shot_size = shot.get("shot_size", "medium")

            actions.append(
                ActionUnitModel(
                    action_id=f"action_{index:03d}",
                    shot_id=shot.get("shot_id", f"shot_{index:03d}"),
                    startup=startup,
                    charge=charge,
                    burst=burst,
                    recovery=recovery,
                    hit_react=self._pick_hit_react(transition),
                    displacement=self._pick_displacement(camera_motion),
                    facial_change=self._pick_facial_change(shot_size),
                    animation_state_key=self._pick_animation_state(camera_motion, transition),
                )
            )

        return ActionPlanModel(schema_version=SCHEMA_VERSION, actions=actions).model_dump(mode="python")

    def _split_duration(self, duration: float) -> tuple[float, float, float, float]:
        startup = round(duration * 0.2, 2)
        charge = round(duration * 0.25, 2)
        burst = round(duration * 0.3, 2)
        recovery = round(duration - startup - charge - burst, 2)
        if recovery <= 0:
            recovery = 0.1
        return startup, charge, burst, recovery

    def _pick_animation_state(self, camera_motion: str, transition: str) -> str:
        if transition == "smash_cut":
            return "combat_impact"
        if camera_motion == "dolly_in":
            return "combat_attack"
        if camera_motion == "dolly_out":
            return "combat_evade"
        if camera_motion == "handheld_push":
            return "combat_burst"
        return "combat_ready"

    def _pick_hit_react(self, transition: str) -> str:
        if transition == "smash_cut":
            return "heavy_hit"
        return "light_hit"

    def _pick_displacement(self, camera_motion: str) -> str:
        if camera_motion == "dolly_in":
            return "forward_step"
        if camera_motion == "dolly_out":
            return "back_step"
        return "hold_position"

    def _pick_facial_change(self, shot_size: str) -> str:
        if shot_size == "close_up":
            return "intense"
        if shot_size == "wide":
            return "focused"
        return "neutral_focus"

