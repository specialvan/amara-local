import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class RunManifest:
    trace_id: str
    mode: str
    shot_id: str
    plan_path: str
    tool_calls: list
    writes: list
    screenshots: list[str]
    rollback: dict
    blockers: list[str]
    human_review: list[str]

    def __post_init__(self):
        if self.mode not in {"dry_run", "execute"}:
            raise ValueError("mode must be 'dry_run' or 'execute'")

    def to_json(self, path) -> None:
        manifest_path = Path(path)
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        with manifest_path.open("w", encoding="utf-8") as handle:
            json.dump(asdict(self), handle, ensure_ascii=False, indent=2)

    @staticmethod
    def from_json(path) -> "RunManifest":
        manifest_path = Path(path)
        with manifest_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return RunManifest(**payload)
