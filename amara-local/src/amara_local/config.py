"""Configuration contract for local Amara integration."""

ACTIVE_UE_VERSION = "5.8"
ACTIVE_UE_VERSION_LABEL = "UE5.8"
ACTIVE_UE_BACKEND_ID = "official_ue58_mcp"
FROZEN_BACKUP_UE_VERSIONS = ["5.7"]

WRITE_SCOPE = "/Game/AI_Drafts/"
ACTOR_PREFIX = "AI_Draft_"
PROTECTED_ASSETS = ["/Game/Sequencer/MetaHumanSample_Sequence"]
DRY_RUN_DEFAULT = True
EMBEDDING_PROVIDER = "local"
MCP_URL = "http://127.0.0.1:8586/mcp"


def normalize_ue_version(value: str) -> str:
    """Normalize user-facing UE version labels for policy checks."""

    normalized = value.strip().lower().replace("unreal engine", "")
    normalized = normalized.replace("ue", "").replace(" ", "")
    return normalized


def is_active_ue_version(value: str) -> bool:
    return normalize_ue_version(value) == ACTIVE_UE_VERSION


def is_frozen_backup_ue_version(value: str) -> bool:
    return normalize_ue_version(value) in FROZEN_BACKUP_UE_VERSIONS
