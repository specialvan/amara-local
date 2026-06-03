"""T1: parse natural language scripts into stable structured JSON."""

import re

from ue5_mangju_pipeline.data.models.script import BeatModel, SceneModel, ScriptModel
from ue5_mangju_pipeline.data.schema_version import SCHEMA_VERSION

_SCENE_PATTERN = re.compile(r"^(?:场景|scene)\s*[:：]\s*(.+)$", re.IGNORECASE)
_CHARACTER_PATTERN = re.compile(
    r"^(?:角色|角色列表|character|characters)\s*[:：]\s*(.+)$", re.IGNORECASE
)
_EMOTION_PATTERN = re.compile(r"^(?:情绪|emotion)\s*[:：]\s*(.+)$", re.IGNORECASE)
_CONFLICT_PATTERN = re.compile(r"^(?:冲突|conflict)\s*[:：]\s*(.+)$", re.IGNORECASE)
_BEAT_HEADER_PATTERN = re.compile(r"^(?:节拍|beats?)\s*[:：]?\s*$", re.IGNORECASE)
_DIALOGUE_PATTERN = re.compile(r"^([\u4e00-\u9fffA-Za-z0-9_]{1,12})\s*[:：]")
_BULLET_PREFIX_PATTERN = re.compile(r"^\s*(?:\d+[\.\、]|[-*])\s*")
_GENERIC_METADATA_PATTERN = re.compile(
    r"^(?:场景|scene|角色|角色列表|character|characters|情绪|emotion|冲突|conflict)\s*[:：]",
    re.IGNORECASE,
)
_METADATA_PREFIXES = {
    "场景",
    "scene",
    "角色",
    "角色列表",
    "character",
    "characters",
    "情绪",
    "emotion",
    "冲突",
    "conflict",
    "节拍",
    "beat",
    "beats",
}

_EMOTION_HINTS = {
    "紧张": ["紧张", "紧绷", "压迫", "屏息", "逼近"],
    "愤怒": ["怒", "咬牙", "嘶吼", "暴起"],
    "悲伤": ["哭", "泪", "哽咽", "沉默"],
}

_CONFLICT_HINTS = ["对峙", "争夺", "追逐", "逼近", "出手", "拦路", "交锋", "冲突"]


class ScriptStructuringService:
    """Transform script text into deterministic schema shape."""

    def parse_script(self, text: str) -> dict:
        lines = self._normalize_lines(text)
        scene_name = self._extract_value(lines, _SCENE_PATTERN) or "未命名场景"
        explicit_characters = self._extract_characters(lines)
        inferred_characters = self._infer_characters_from_dialogue(lines)
        characters = self._merge_unique(explicit_characters, inferred_characters)
        emotion = self._extract_value(lines, _EMOTION_PATTERN) or self._infer_emotion(text)
        conflict = self._extract_value(lines, _CONFLICT_PATTERN) or self._infer_conflict(text)
        beats = self._extract_beats(lines, emotion=emotion, conflict=conflict)

        scene = SceneModel(
            scene_id="scene_001",
            scene=scene_name,
            characters=characters,
            emotion=emotion,
            conflict=conflict,
            beats=beats,
        )
        payload = ScriptModel(schema_version=SCHEMA_VERSION, scenes=[scene])
        return payload.model_dump(mode="python")

    def _normalize_lines(self, text: str) -> list[str]:
        return [line.strip() for line in text.splitlines() if line.strip()]

    def _extract_value(self, lines: list[str], pattern: re.Pattern[str]) -> str:
        for line in lines:
            match = pattern.match(line)
            if match:
                return match.group(1).strip()
        return ""

    def _extract_characters(self, lines: list[str]) -> list[str]:
        raw = self._extract_value(lines, _CHARACTER_PATTERN)
        if not raw:
            return []
        parts = [token.strip() for token in re.split(r"[，,、/|]", raw) if token.strip()]
        return self._dedupe(parts)

    def _infer_characters_from_dialogue(self, lines: list[str]) -> list[str]:
        names: list[str] = []
        for line in lines:
            match = _DIALOGUE_PATTERN.match(line)
            if match:
                candidate = match.group(1).strip()
                if candidate.lower() in _METADATA_PREFIXES or candidate in _METADATA_PREFIXES:
                    continue
                names.append(candidate)
        return self._dedupe(names)

    def _merge_unique(self, left: list[str], right: list[str]) -> list[str]:
        return self._dedupe(left + right)

    def _infer_emotion(self, text: str) -> str:
        for emotion, hints in _EMOTION_HINTS.items():
            if any(hint in text for hint in hints):
                return emotion
        return "中性"

    def _infer_conflict(self, text: str) -> str:
        if any(hint in text for hint in _CONFLICT_HINTS):
            return "对抗冲突"
        return "未定义冲突"

    def _extract_beats(self, lines: list[str], emotion: str, conflict: str) -> list[BeatModel]:
        beat_lines = self._collect_beat_lines(lines)
        if not beat_lines:
            beat_lines = self._collect_narrative_lines(lines)
        if not beat_lines:
            beat_lines = ["剧情未提供明确节拍。"]

        beats: list[BeatModel] = []
        for idx, line in enumerate(beat_lines, start=1):
            normalized = _BULLET_PREFIX_PATTERN.sub("", line).strip()
            if not normalized:
                continue
            beats.append(
                BeatModel(
                    beat_id=f"beat_{idx:03d}",
                    beat=normalized,
                    emotion=emotion,
                    conflict=conflict,
                )
            )
        return beats

    def _collect_beat_lines(self, lines: list[str]) -> list[str]:
        beat_lines: list[str] = []
        in_beats = False
        for line in lines:
            if _BEAT_HEADER_PATTERN.match(line):
                in_beats = True
                continue
            if in_beats:
                if _GENERIC_METADATA_PATTERN.match(line):
                    in_beats = False
                    continue
                beat_lines.append(line)
        return beat_lines

    def _collect_narrative_lines(self, lines: list[str]) -> list[str]:
        narrative: list[str] = []
        for line in lines:
            if _GENERIC_METADATA_PATTERN.match(line):
                continue
            if _BEAT_HEADER_PATTERN.match(line):
                continue
            narrative.append(line)
        if len(narrative) == 1 and "。" in narrative[0]:
            split_lines = [item.strip() for item in narrative[0].split("。") if item.strip()]
            if split_lines:
                return [f"{item}。" for item in split_lines]
        return narrative

    def _dedupe(self, values: list[str]) -> list[str]:
        seen: set[str] = set()
        ordered: list[str] = []
        for value in values:
            if value not in seen:
                seen.add(value)
                ordered.append(value)
        return ordered
