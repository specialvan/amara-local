"""Machine-readable virtual-production completion status."""

from __future__ import annotations

from typing import Any, Callable


BASICSHAPES_ASSETS = frozenset(
    {
        "/Engine/BasicShapes/Cube",
        "/Engine/BasicShapes/Sphere",
        "/Engine/BasicShapes/Cylinder",
        "/Engine/BasicShapes/Cone",
    }
)

VP_STAGE_IDS = (
    "set",
    "assets",
    "camera",
    "lighting",
    "fx",
    "sequence",
    "animation",
    "render",
)


def build_vp_completion(
    *,
    plan: dict[str, Any] | None = None,
    report: dict[str, Any] | None = None,
    manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    plan = plan if isinstance(plan, dict) else {}
    report = report if isinstance(report, dict) else {}
    manifest = manifest if isinstance(manifest, dict) else {}
    stages = [
        _stage_result(stage_id, detector, plan=plan, report=report, manifest=manifest)
        for stage_id, detector in _DETECTORS
    ]
    return {
        "stages": stages,
        "vp_complete": all(stage["status"] == "real" for stage in stages),
    }


def detect_stage_status(
    stage_id: str,
    *,
    plan: dict[str, Any] | None = None,
    report: dict[str, Any] | None = None,
    manifest: dict[str, Any] | None = None,
) -> dict[str, str]:
    detectors = dict(_DETECTORS)
    try:
        detector = detectors[stage_id]
    except KeyError as exc:
        raise ValueError(f"unknown VP completion stage: {stage_id}") from exc
    return _stage_result(
        stage_id,
        detector,
        plan=plan if isinstance(plan, dict) else {},
        report=report if isinstance(report, dict) else {},
        manifest=manifest if isinstance(manifest, dict) else {},
    )


def _stage_result(
    stage_id: str,
    detector: Callable[[dict[str, Any], dict[str, Any], dict[str, Any]], tuple[str, str]],
    *,
    plan: dict[str, Any],
    report: dict[str, Any],
    manifest: dict[str, Any],
) -> dict[str, str]:
    status, signal = detector(plan, report, manifest)
    return {"stage": stage_id, "status": status, "signal": signal}


def _detect_set(
    plan: dict[str, Any], report: dict[str, Any], manifest: dict[str, Any]
) -> tuple[str, str]:
    return _detect_asset_group(
        plan,
        prefixes=(
            "add_stage_",
            "add_white_castle_",
            "add_mw_landscape_",
            "add_backdrop_",
        ),
        label="stage",
    )


def _detect_assets(
    plan: dict[str, Any], report: dict[str, Any], manifest: dict[str, Any]
) -> tuple[str, str]:
    return _detect_asset_group(
        plan,
        prefixes=(
            "add_hero_",
            "add_garret_celshade_",
            "add_elaracelshade_",
            "add_dark_knight_",
        ),
        label="hero",
    )


def _detect_asset_group(
    plan: dict[str, Any],
    *,
    prefix: str | None = None,
    prefixes: tuple[str, ...] | None = None,
    label: str,
) -> tuple[str, str]:
    if prefixes is None:
        prefixes = (prefix,) if prefix else ()
    operations = _operations(plan)
    asset_operations = [
        operation
        for operation in operations
        if any(_operation_kind(operation).startswith(p) for p in prefixes)
    ]
    if not asset_operations:
        return "absent", f"no {label} asset operations"
    if any(_asset_operation_is_real(operation) for operation in asset_operations):
        return "real", f"{label} contains non-BasicShapes or registry real asset"
    return "placeholder", f"{label} uses blockout/BasicShapes assets only"


def _asset_operation_is_real(operation: dict[str, Any]) -> bool:
    arguments = operation.get("arguments")
    asset_path = arguments.get("asset_path") if isinstance(arguments, dict) else None
    asset_source = operation.get("asset_source")
    # T1 review MAJOR M1: a `reserved` registry entry still claims a real
    # kind slot but is not yet wired to a real Fab asset. Treat it as
    # placeholder so reserved slots cannot sneak a "real" final-stage
    # actor through the gate.
    if operation.get("asset_state") == "reserved":
        return False
    if asset_source == "real":
        return True
    if asset_source == "blockout" or operation.get("is_blockout") is True:
        return False
    return isinstance(asset_path, str) and asset_path not in BASICSHAPES_ASSETS


def _detect_camera(
    plan: dict[str, Any], report: dict[str, Any], manifest: dict[str, Any]
) -> tuple[str, str]:
    kinds = _operation_kinds(plan)
    has_camera_actor = "add_push_in_camera_to_scene" in kinds or any(
        kind.startswith("add_") and "camera" in kind for kind in kinds
    )
    has_push_in_track = any(
        kind in kinds
        for kind in (
            "create_push_in_sequence",
            "set_push_in_display_rate",
            "set_push_in_playback_range",
            "set_push_in_work_range",
        )
    )
    if has_camera_actor and has_push_in_track:
        return "real", "camera actor and push-in sequencer operations present"
    if has_camera_actor or has_push_in_track:
        return "placeholder", "camera actor or push-in track is incomplete"
    return "absent", "no camera operation"


def _detect_lighting(
    plan: dict[str, Any], report: dict[str, Any], manifest: dict[str, Any]
) -> tuple[str, str]:
    kinds = _operation_kinds(plan)
    has_skylight = any("skylight" in kind.lower() for kind in kinds)
    has_ppv = any(
        token in kind.lower()
        for kind in kinds
        for token in ("postprocess", "post_process", "ppv")
    )
    has_exposure = any("exposure" in _json_text(operation).lower() for operation in _operations(plan))
    if has_skylight and has_ppv and has_exposure:
        return "real", "SkyLight, PostProcessVolume, and exposure configuration present"
    if any("light" in kind.lower() for kind in kinds):
        return "placeholder", "lighting lacks SkyLight/PostProcessVolume/exposure"
    return "absent", "no lighting operations"


def _detect_fx(
    plan: dict[str, Any], report: dict[str, Any], manifest: dict[str, Any]
) -> tuple[str, str]:
    if _has_visible_fx_signal(report) or _has_visible_fx_signal(manifest):
        return "real", "visible FX signal present in report/manifest"
    if any("niagara" in kind.lower() or "ink_impact" in kind for kind in _operation_kinds(plan)):
        return "placeholder", "FX operations present without visible non-black evidence"
    return "absent", "no FX operation"


def _detect_sequence(
    plan: dict[str, Any], report: dict[str, Any], manifest: dict[str, Any]
) -> tuple[str, str]:
    kinds = _operation_kinds(plan)
    required = {
        "create_push_in_sequence",
        "set_push_in_display_rate",
        "set_push_in_playback_range",
        "set_push_in_work_range",
    }
    if required.issubset(kinds):
        return "real", "sequencer create/range/display-rate chain present"
    if any("sequence" in kind or "sequencer" in kind for kind in kinds):
        return "placeholder", "sequencer chain is incomplete"
    return "absent", "no sequencer operations"


def _detect_animation(
    plan: dict[str, Any], report: dict[str, Any], manifest: dict[str, Any]
) -> tuple[str, str]:
    kinds = _operation_kinds(plan)
    operations_text = " ".join(_json_text(operation) for operation in _operations(plan))
    has_anim_clip = (
        "set_dark_knight_animation_clip" in kinds
        or "set_section_animation" in operations_text
    )
    has_skeletal_track = (
        "add_dark_knight_animation_track" in kinds
        or "MovieSceneSkeletalAnimationTrack" in operations_text
    )
    has_anim_asset = "Anim_DKM_" in operations_text or "anim_sequence_path" in operations_text
    if has_anim_clip and has_skeletal_track and has_anim_asset:
        return "real", "Skeletal animation section uses a Dark Knight AnimSequence"
    if any("animation" in kind.lower() for kind in kinds):
        return "placeholder", "animation chain is incomplete"
    return "absent", "no character animation operation"


def _detect_render(
    plan: dict[str, Any], report: dict[str, Any], manifest: dict[str, Any]
) -> tuple[str, str]:
    executor = _render_executor(report) or _render_executor(manifest)
    has_hash = _has_output_hash(report) or _has_output_hash(manifest)
    if executor in {"MRQ", "MovieGraph"} and has_hash:
        return "real", f"{executor} output with hash present"
    if any("CaptureViewport" in str(operation.get("tool") or "") for operation in _operations(plan)):
        return "placeholder", "render evidence is editor CaptureViewport screenshot"
    return "absent", "no render output evidence"


def _render_executor(payload: dict[str, Any]) -> str:
    for key in ("executor", "render_executor", "renderExecutor"):
        value = payload.get(key)
        normalized = _normalize_executor(value)
        if normalized:
            return normalized
    render = payload.get("render")
    if isinstance(render, dict):
        for key in ("executor", "backend", "type"):
            normalized = _normalize_executor(render.get(key))
            if normalized:
                return normalized
    return ""


def _normalize_executor(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    normalized = value.lower()
    if "moviegraph" in normalized or "movie_graph" in normalized:
        return "MovieGraph"
    if "mrq" in normalized or "movie render queue" in normalized:
        return "MRQ"
    return ""


def _has_output_hash(payload: dict[str, Any]) -> bool:
    for key in ("output_hash", "outputHash", "sha256", "hash"):
        if _non_empty_string(payload.get(key)):
            return True
    render = payload.get("render")
    if isinstance(render, dict):
        return _has_output_hash(render)
    outputs = payload.get("outputs")
    if isinstance(outputs, list):
        return any(isinstance(item, dict) and _has_output_hash(item) for item in outputs)
    return False


def _has_visible_fx_signal(payload: dict[str, Any]) -> bool:
    if payload.get("visible_niagara") is True:
        return True
    fx = payload.get("fx")
    if isinstance(fx, dict):
        if fx.get("visible_niagara") is True:
            return True
        if _non_empty_string(fx.get("hash")) and _truthy_positive(fx.get("non_black_pixels")):
            return True
    layers = payload.get("layers")
    if isinstance(layers, list):
        for layer in layers:
            if not isinstance(layer, dict):
                continue
            name = str(layer.get("name") or layer.get("layer") or "").lower()
            if "fx" in name and _non_empty_string(layer.get("hash")) and _truthy_positive(
                layer.get("non_black_pixels")
            ):
                return True
    return False


def _truthy_positive(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


def _operations(plan: dict[str, Any]) -> list[dict[str, Any]]:
    operations = plan.get("operations")
    return [operation for operation in operations if isinstance(operation, dict)] if isinstance(operations, list) else []


def _operation_kinds(plan: dict[str, Any]) -> set[str]:
    return {_operation_kind(operation) for operation in _operations(plan)}


def _operation_kind(operation: dict[str, Any]) -> str:
    kind = operation.get("kind")
    return kind.strip() if isinstance(kind, str) else ""


def _json_text(value: Any) -> str:
    try:
        return str(value) if isinstance(value, str) else repr(value)
    except Exception:  # noqa: BLE001 - defensive only for arbitrary evidence.
        return ""


def _non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


_DETECTORS: tuple[
    tuple[str, Callable[[dict[str, Any], dict[str, Any], dict[str, Any]], tuple[str, str]]],
    ...,
] = (
    ("set", _detect_set),
    ("assets", _detect_assets),
    ("camera", _detect_camera),
    ("lighting", _detect_lighting),
    ("fx", _detect_fx),
    ("sequence", _detect_sequence),
    ("animation", _detect_animation),
    ("render", _detect_render),
)
