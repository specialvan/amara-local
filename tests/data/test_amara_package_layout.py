from __future__ import annotations

import tomllib
from pathlib import Path

from study.config import StudySettings


REPO_ROOT = Path(__file__).resolve().parents[2]


def test_amara_engineering_packages_are_top_level_boundaries() -> None:
    expected_paths = [
        REPO_ROOT / "amara-local" / "src" / "amara_local" / "cli.py",
        REPO_ROOT / "amara-local" / "docs" / "opus-research" / "HANDOFF.md",
        REPO_ROOT / "amara-local" / "opus-review",
        REPO_ROOT / "amara-study" / "study" / "cli.py",
        REPO_ROOT / "amara-study" / "study" / "HANDOFF.md",
        REPO_ROOT / "amara-study" / "opus-review",
        REPO_ROOT / "amara-research" / "README.md",
        REPO_ROOT / "amara-research" / "backend_inventory.schema.json",
        REPO_ROOT / "amara-research" / "backends" / "official_ue58_mcp.md",
        REPO_ROOT / "amara-research" / "opus-review",
    ]

    missing = [str(path.relative_to(REPO_ROOT)) for path in expected_paths if not path.exists()]

    assert missing == []


def test_pyproject_discovers_three_amara_package_roots() -> None:
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    assert pyproject["tool"]["pytest"]["ini_options"]["pythonpath"] == [
        "src",
        "amara-local/src",
        "amara-study",
        ".",
    ]
    assert pyproject["tool"]["pytest"]["ini_options"]["testpaths"] == [
        "tests",
        "amara-local/src/amara_local/tests",
        "amara-study/study/tests",
    ]
    assert pyproject["tool"]["setuptools"]["packages"]["find"]["where"] == [
        "src",
        "amara-local/src",
        "amara-study",
    ]


def test_study_defaults_runtime_paths_under_amara_study_package() -> None:
    settings = StudySettings.from_project_root(REPO_ROOT)

    assert settings.work_dir == REPO_ROOT / "amara-study" / "study" / "work"
    assert settings.outputs_dir == REPO_ROOT / "amara-study" / "study" / "outputs"
    assert settings.store_dir == REPO_ROOT / "amara-study" / "study" / "store"


def test_root_does_not_keep_outer_amara_handoff_or_review_entries() -> None:
    forbidden_entries = [
        REPO_ROOT / "OPUS_REVIEW_HANDOFF.md",
        REPO_ROOT / "opus-review",
        REPO_ROOT / "UE-AMARA",
        REPO_ROOT / "research",
    ]

    existing = [path.name for path in forbidden_entries if path.exists()]

    assert existing == []


def test_gitignore_uses_packaged_amara_runtime_paths() -> None:
    gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")

    assert "amara-study/study/work/" in gitignore
    assert "amara-study/study/store/*.sqlite" in gitignore
    assert "amara-research/我拆了 UE 5.8 的 AI 插件源码，Epic 在下一盘很大的棋.html" in gitignore
    assert "\nstudy/" not in gitignore
    assert "\nresearch/" not in gitignore
