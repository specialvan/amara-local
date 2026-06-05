"""VSG1-VSG7 evidence pack for Phase V1 video loop."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from study.store.sqlite_store import StudyStore


@dataclass(frozen=True)
class VideoAcceptancePack:
    output: str
    vsg_statuses: dict[str, str]
    evidence: dict[str, str]

    def to_dict(self) -> dict[str, object]:
        return {"output": self.output, "vsg_statuses": self.vsg_statuses, "evidence": self.evidence}


def build_video_acceptance_pack(
    summary_path: str | Path,
    output_path: str | Path,
    *,
    store_db: str | Path | None = None,
    audit_json: str | Path | None = None,
) -> VideoAcceptancePack:
    summary = json.loads(Path(summary_path).read_text(encoding="utf-8-sig"))
    statuses = {str(key): str(value) for key, value in summary.get("vsg_statuses", {}).items()}
    evidence = _gate_evidence()
    _apply_feedback_evidence(statuses, evidence, summary, store_db=store_db)
    _apply_audit_evidence(statuses, evidence, audit_json=audit_json)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(_render_markdown(summary, statuses, evidence), encoding="utf-8")
    return VideoAcceptancePack(output=str(output), vsg_statuses=statuses, evidence=evidence)


def _apply_feedback_evidence(
    statuses: dict[str, str],
    evidence: dict[str, str],
    summary: dict[str, object],
    *,
    store_db: str | Path | None,
) -> None:
    if store_db is None:
        return
    store_path = Path(store_db)
    if not store_path.exists():
        evidence["VSG6"] = f"feedback store missing: {store_path}"
        return
    feedback = StudyStore(store_path).get_feedback_summary(str(summary.get("card_id", "")))
    uses = int(feedback["uses"])
    review_passes = int(feedback["review_passes"])
    review_failures = int(feedback["review_failures"])
    evidence["VSG6"] = f"feedback uses={uses} review_passes={review_passes}"
    if uses > 0 and review_passes > 0:
        statuses["VSG6"] = "pass"
    elif uses > 0 and review_failures > 0:
        statuses["VSG6"] = "blocked"


def _apply_audit_evidence(
    statuses: dict[str, str],
    evidence: dict[str, str],
    *,
    audit_json: str | Path | None,
) -> None:
    if audit_json is None:
        return
    audit_path = Path(audit_json)
    if not audit_path.exists():
        evidence["VSG7"] = f"audit file missing: {audit_path}"
        return
    audit = json.loads(audit_path.read_text(encoding="utf-8-sig"))
    audit_status = str(audit.get("status", "missing"))
    evidence["VSG7"] = f"audit status={audit_status}"
    if audit_status == "pass":
        statuses["VSG7"] = "pass"
    elif audit_status == "fail":
        statuses["VSG7"] = "blocked"


def _render_markdown(summary: dict[str, object], statuses: dict[str, str], evidence: dict[str, str]) -> str:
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
    for gate in ["VSG1", "VSG2", "VSG3", "VSG4", "VSG5", "VSG6", "VSG7"]:
        lines.append(f"| `{gate}` | `{statuses.get(gate, 'missing')}` | {evidence[gate]} |")
    return "\n".join(lines) + "\n"


def _gate_evidence() -> dict[str, str]:
    return {
        "VSG1": "bounded job summary exists",
        "VSG2": "narration_chunks > 0",
        "VSG3": "ocr_entries > 0",
        "VSG4": "timeline_steps > 0",
        "VSG5": "card_id written to Study store",
        "VSG6": "feedback command must be run after card use",
        "VSG7": "audit command must be run with local policy",
    }
