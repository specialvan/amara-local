"""Configuration for the local Study knowledge engine."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

DEFAULT_SOURCE_DIRS: tuple[str, ...] = (
    "E:/panbaidu/Houdini more特效第五期",
    "E:/panbaidu/月神三彩世界",
    "E:/panbaidu/RedefineFX LiquiGen工程",
    "E:/panbaidu/韩国方舟第九期",
    "G:/LiquiGen实时流体&UE5",
    "E:/panbaidu/小行星资产",
)


@dataclass(frozen=True)
class StudySettings:
    """Runtime settings that keep processing local and source paths read-only."""

    project_root: Path
    source_dirs: tuple[Path, ...]
    work_dir: Path
    outputs_dir: Path
    store_dir: Path
    local_first: bool = True
    enable_vlm: bool = False
    allow_external_api: bool = False

    @classmethod
    def from_project_root(
        cls,
        project_root: str | Path,
        *,
        source_dirs: list[str | Path] | tuple[str | Path, ...] | None = None,
        local_first: bool = True,
        enable_vlm: bool = False,
        allow_external_api: bool = False,
    ) -> "StudySettings":
        root = Path(project_root)
        configured_sources = DEFAULT_SOURCE_DIRS if source_dirs is None else tuple(str(path) for path in source_dirs)
        study_root = _resolve_study_root(root)
        return cls(
            project_root=root,
            source_dirs=tuple(Path(path) for path in configured_sources),
            work_dir=study_root / "work",
            outputs_dir=study_root / "outputs",
            store_dir=study_root / "store",
            local_first=local_first,
            enable_vlm=enable_vlm,
            allow_external_api=allow_external_api,
        )

    def ensure_runtime_dirs(self) -> None:
        """Create writable local processing directories under study/ only."""
        for directory in (self.work_dir, self.outputs_dir, self.outputs_dir / "blockers", self.store_dir):
            directory.mkdir(parents=True, exist_ok=True)


def _resolve_study_root(root: Path) -> Path:
    packaged_study_root = root / "amara-study" / "study"
    if packaged_study_root.exists():
        return packaged_study_root
    return root / "study"
