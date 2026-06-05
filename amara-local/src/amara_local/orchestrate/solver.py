"""Pure geometry placement solver for local Amara orchestration."""

from __future__ import annotations

import math
import random
from numbers import Real
from typing import Any

Vec3 = tuple[float, float, float]

DEFAULT_SPACING_CM = 100.0
CIRCLE_RELATIONS = {"around", "circle", "circle_scatter", "circle_scatter_around"}
TARGET_RELATIONS = {"at", "target", "at_target"}
GRID_RELATIONS = {"grid"}
LINE_RELATIONS = {"line"}
SUPPORTED_RELATIONS = CIRCLE_RELATIONS | TARGET_RELATIONS | GRID_RELATIONS | LINE_RELATIONS


def compute_placement(anchor_pos: Any, intent: dict[str, Any] | None, seed: Any = None) -> list[Vec3]:
    anchor = _as_vec3(anchor_pos, "anchor_pos")
    placements = list((intent or {}).get("placements") or [])
    if not placements:
        return []

    intent_seed = (intent or {}).get("seed")
    base_seed = seed if seed is not None else (intent_seed if intent_seed is not None else 0)
    rng = random.Random(base_seed)
    grid_total = sum(
        _placement_count(placement)
        for placement in placements
        if _relation_for(placement) in GRID_RELATIONS
    )
    grid_columns = max(1, math.ceil(math.sqrt(grid_total)))
    grid_index = 0
    line_index = 0
    positions: list[Vec3] = []
    position_bounds: list[Vec3] = []

    for placement in placements:
        relation = _relation_for(placement)
        if relation not in SUPPORTED_RELATIONS:
            raise ValueError(f"Unsupported placement relation: {relation}")

        count = _placement_count(placement)
        spacing = _spacing_cm(placement.get("spacing_cm", DEFAULT_SPACING_CM))
        bounds = _placement_bounds(placement)
        forbidden_zones = _forbidden_zones(placement.get("forbidden_zones", []))
        origin = _placement_origin(anchor, placement)
        placement_rng = (
            random.Random(placement["seed"])
            if placement.get("seed") is not None
            else rng
        )

        for _instance_index in range(count):
            if relation in CIRCLE_RELATIONS:
                candidate = _circle_scatter(origin, spacing, placement_rng)
            elif relation in TARGET_RELATIONS:
                candidate = _target_position(origin, placement)
            elif relation in GRID_RELATIONS:
                candidate = _grid_position(origin, spacing, grid_index, grid_columns)
                grid_index += 1
            else:
                candidate = _line_position(origin, spacing, line_index)
                line_index += 1

            if placement.get("snap"):
                candidate = snap_to_floor(candidate, floor_z=float(placement.get("floor_z", 0.0)))
            candidate = _avoid_forbidden_zones(candidate, spacing, forbidden_zones)
            if placement.get("avoid_intersect"):
                candidate = _avoid_overlaps(
                    candidate,
                    bounds,
                    positions,
                    position_bounds,
                    spacing,
                )
            positions.append(candidate)
            position_bounds.append(bounds)

    return positions


def check_overlap(positions: list[Any], bounds_list: Any) -> list[tuple[int, int]]:
    points = [_as_vec3(position, f"positions[{index}]") for index, position in enumerate(positions)]
    bounds = _bounds_for_positions(bounds_list, len(points))
    conflicts: list[tuple[int, int]] = []

    for first_index in range(len(points)):
        for second_index in range(first_index + 1, len(points)):
            if _aabb_overlap(
                points[first_index],
                bounds[first_index],
                points[second_index],
                bounds[second_index],
            ):
                conflicts.append((first_index, second_index))

    return conflicts


def snap_to_floor(pos: Any, floor_z: float = 0.0) -> Vec3:
    x, y, _z = _as_vec3(pos, "pos")
    return (x, y, float(floor_z))


def _circle_scatter(anchor: Vec3, spacing: float, rng: random.Random) -> Vec3:
    angle = rng.random() * math.tau
    return (
        anchor[0] + math.cos(angle) * spacing,
        anchor[1] + math.sin(angle) * spacing,
        anchor[2],
    )


def _target_position(anchor: Vec3, placement: dict[str, Any]) -> Vec3:
    if "position" not in placement:
        return anchor
    return _as_vec3(placement["position"], "position")


def _grid_position(anchor: Vec3, spacing: float, index: int, columns: int) -> Vec3:
    row, column = divmod(index, columns)
    return (anchor[0] + column * spacing, anchor[1] + row * spacing, anchor[2])


def _line_position(anchor: Vec3, spacing: float, index: int) -> Vec3:
    return (anchor[0] + index * spacing, anchor[1], anchor[2])


def _placement_origin(anchor: Vec3, placement: dict[str, Any]) -> Vec3:
    if "position" not in placement:
        return anchor
    return _as_vec3(placement["position"], "position")


def _placement_count(placement: dict[str, Any]) -> int:
    count = int(placement.get("count", 1))
    if count < 1:
        raise ValueError("placement count must be at least 1")
    return count


def _spacing_cm(value: Any) -> float:
    if isinstance(value, list | tuple):
        if len(value) != 2:
            raise ValueError("spacing_cm range must contain two values")
        return float(min(value))
    return float(value)


def _placement_bounds(placement: dict[str, Any]) -> Vec3:
    for field in ("half_extents", "half_extents_cm", "bounds", "bounds_cm"):
        if field in placement:
            return _as_half_extents(placement[field], field)
    return (0.0, 0.0, 0.0)


def _forbidden_zones(value: Any) -> list[tuple[Vec3, Vec3]]:
    zones: list[tuple[Vec3, Vec3]] = []
    for index, zone in enumerate(value or []):
        if not isinstance(zone, dict):
            raise ValueError("forbidden zone must be a dict")
        if "center" not in zone or "half_extents" not in zone:
            raise ValueError("forbidden zone requires center and half_extents")
        zones.append(
            (
                _as_vec3(zone["center"], f"forbidden_zones[{index}].center"),
                _as_vec3(
                    zone["half_extents"],
                    f"forbidden_zones[{index}].half_extents",
                ),
            )
        )
    return zones


def _avoid_forbidden_zones(
    candidate: Vec3,
    spacing: float,
    forbidden_zones: list[tuple[Vec3, Vec3]],
) -> Vec3:
    adjusted = candidate
    step = spacing if spacing > 0 else DEFAULT_SPACING_CM
    max_attempts = len(forbidden_zones) + 32
    for _attempt in range(max_attempts):
        if not any(
            _point_inside_aabb(adjusted, center, half_extents)
            for center, half_extents in forbidden_zones
        ):
            return adjusted
        adjusted = (adjusted[0] + step, adjusted[1], adjusted[2])
    raise ValueError("candidate could not be moved outside forbidden zones")


def _avoid_overlaps(
    candidate: Vec3,
    candidate_bounds: Vec3,
    positions: list[Vec3],
    position_bounds: list[Vec3],
    spacing: float,
) -> Vec3:
    adjusted = candidate
    step = spacing if spacing > 0 else DEFAULT_SPACING_CM
    max_attempts = len(positions) + 32
    for _attempt in range(max_attempts):
        if not any(
            _aabb_overlap(adjusted, candidate_bounds, position, bounds)
            for position, bounds in zip(positions, position_bounds, strict=True)
        ):
            return adjusted
        adjusted = (adjusted[0] + step, adjusted[1], adjusted[2])
    raise ValueError("candidate could not be moved outside overlaps")


def _point_inside_aabb(point: Vec3, center: Vec3, half_extents: Vec3) -> bool:
    return all(
        abs(point[axis] - center[axis]) <= half_extents[axis]
        for axis in range(3)
    )


def _relation_for(placement: dict[str, Any]) -> str:
    relation = str(placement.get("relation", "")).strip().lower()
    return "_".join(relation.replace("-", " ").replace("_", " ").split())


def _bounds_for_positions(bounds_list: Any, position_count: int) -> list[Vec3]:
    if position_count == 0:
        return []

    if _is_scalar(bounds_list):
        raw_bounds = [bounds_list] * position_count
    else:
        raw_bounds = list(bounds_list or [])
        if len(raw_bounds) == 1 and position_count > 1:
            raw_bounds *= position_count

    if len(raw_bounds) != position_count:
        raise ValueError("bounds_list must contain one bound per position")

    return [_as_half_extents(bound, f"bounds_list[{index}]") for index, bound in enumerate(raw_bounds)]


def _aabb_overlap(first_pos: Vec3, first_bounds: Vec3, second_pos: Vec3, second_bounds: Vec3) -> bool:
    return all(
        abs(first_pos[axis] - second_pos[axis]) <= first_bounds[axis] + second_bounds[axis]
        for axis in range(3)
    )


def _as_half_extents(value: Any, name: str) -> Vec3:
    if _is_scalar(value):
        extent = float(value)
        return (extent, extent, extent)
    return _as_vec3(value, name)


def _as_vec3(value: Any, name: str) -> Vec3:
    if not isinstance(value, list | tuple) or len(value) != 3:
        raise ValueError(f"{name} must be a 3-value position")
    return (float(value[0]), float(value[1]), float(value[2]))


def _is_scalar(value: Any) -> bool:
    return isinstance(value, Real)
