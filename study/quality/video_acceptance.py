"""VSG1-VSG7 evidence pack for Phase V1 video loop."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class VideoAcceptancePack:
    output: str
    vsg_statuses: dict[str, str]

    def to_dict(self) -> dict[str, object]:
        return {"output": self.output, "vsg_statuses": self.vsg_statuses}


def build_video_acceptance_pack(summary_path: str | Path, output_path: str | Path) -> VideoAcceptancePack:
    summary = json.loads(Path(summary_path).read_text(encoding="utf-8-sig"))
    statuses = {str(key): str(value) for key, value in summary.get("vsg_statuses", {}).items()}
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(_render_markdown(summary, statuses), encoding="utf-8")
    return VideoAcceptancePack(output=str(output), vsg_statuses=statuses)


def _render_markdown(summary: dict[str, object], statuses: dict[str, str]) -> str:
    cost = summary.get("cost", {}) if isinstance(summary.get("cost"), dict) else {}
    lines = [
        "# Video Phase V1 Acceptance Pack",
        "",
        f"- status: `{summary.get('status', 'missing')}`",
        f"- card_id: `{summary.get('card_id', 'missing')}`",
        f"- narration_chunks: `{summary.get('narration_chunks', 0)}`",
        f"- ocr_entries: `{summary.get('ocr_entries', 0)}`",
        f"- timeline_steps: `{summary.get('timeline_steps', 0)}`",
        f"- video_minutes: `{cost.get('video_minutes', 0)}`",
        f"- vlm_calls: `{cost.get('vlm_calls', 0)}`",
        "",
        "| Gate | Status | Evidence |",
        "| --- | --- | --- |",
    ]
    evidence = {
        "VSG1": "bounded job summary exists",
        "VSG2": "narration_chunks > 0",
        "VSG3": "ocr_entries > 0",
        "VSG4": "timeline_steps > 0",
        "VSG5": "card_id written to Study store",
        "VSG6": "feedback command must be run after card use",
        "VSG7": "audit command must be run with local policy",
    }
    for gate in ["VSG1", "VSG2", "VSG3", "VSG4", "VSG5", "VSG6", "VSG7"]:
        lines.append(f"| `{gate}` | `{statuses.get(gate, 'missing')}` | {evidence[gate]} |")
    return "\n".join(lines) + "\n"
