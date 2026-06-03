"""T3: generate storyboard shots from structured script payload."""

from ue5_mangju_pipeline.data.models.storyboard import ShotModel, StoryboardModel
from ue5_mangju_pipeline.data.schema_version import SCHEMA_VERSION

_SHOT_SIZE_SEQUENCE = ["wide", "medium", "close_up"]


class StoryboardGenerationService:
    """Generate beat-aligned shots from script payload."""

    def generate(self, script_payload: dict) -> dict:
        shots: list[ShotModel] = []
        shot_index = 1

        for scene in script_payload.get("scenes", []):
            scene_characters = scene.get("characters", [])
            for beat in scene.get("beats", []):
                beat_text = beat.get("beat", "")
                shots.append(
                    ShotModel(
                        shot_id=f"shot_{shot_index:03d}",
                        beat_id=beat.get("beat_id", f"beat_{shot_index:03d}"),
                        shot_size=self._pick_shot_size(shot_index),
                        duration_sec=self._estimate_duration(beat_text),
                        camera_motion=self._pick_camera_motion(beat_text),
                        focus=self._pick_focus(beat_text, scene_characters),
                        transition=self._pick_transition(shot_index, beat_text),
                    )
                )
                shot_index += 1

        return StoryboardModel(schema_version=SCHEMA_VERSION, shots=shots).model_dump(mode="python")

    def _pick_shot_size(self, shot_index: int) -> str:
        return _SHOT_SIZE_SEQUENCE[(shot_index - 1) % len(_SHOT_SIZE_SEQUENCE)]

    def _estimate_duration(self, beat_text: str) -> float:
        duration = len(beat_text) / 8.0
        duration = max(1.5, duration)
        duration = min(6.0, duration)
        return round(duration, 2)

    def _pick_camera_motion(self, beat_text: str) -> str:
        if any(token in beat_text for token in ("逼近", "冲", "突进")):
            return "dolly_in"
        if any(token in beat_text for token in ("后撤", "退", "拉开")):
            return "dolly_out"
        if any(token in beat_text for token in ("同时出手", "爆发", "交锋")):
            return "handheld_push"
        return "static"

    def _pick_focus(self, beat_text: str, scene_characters: list[str]) -> str:
        for character in scene_characters:
            if character and character in beat_text:
                return character
        if scene_characters:
            return scene_characters[0]
        return "主体动作"

    def _pick_transition(self, shot_index: int, beat_text: str) -> str:
        if shot_index == 1:
            return "cut_in"
        if "同时" in beat_text or "突然" in beat_text:
            return "smash_cut"
        return "cut"

