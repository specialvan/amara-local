import pytest

from amara_local.orchestrate.solver import (
    check_overlap,
    compute_placement,
    snap_to_floor,
)


def test_compute_placement_returns_empty_list_for_empty_placements():
    assert compute_placement((10.0, 20.0, 30.0), {"placements": []}) == []


def test_circle_scatter_is_reproducible_with_same_seed():
    anchor = (0.0, 0.0, 25.0)
    intent = {
        "placements": [
            {"relation": "circle_scatter", "spacing_cm": 120.0},
            {"relation": "circle_scatter", "spacing_cm": 120.0},
        ]
    }

    first = compute_placement(anchor, intent, seed=42)
    second = compute_placement(anchor, intent, seed=42)

    assert first == second


def test_circle_scatter_changes_with_different_seed():
    anchor = (0.0, 0.0, 25.0)
    intent = {"placements": [{"relation": "circle_scatter", "spacing_cm": 120.0}]}

    first = compute_placement(anchor, intent, seed=1)
    second = compute_placement(anchor, intent, seed=2)

    assert first != second


def test_circle_scatter_is_deterministic_without_explicit_seed():
    anchor = (0.0, 0.0, 25.0)
    intent = {"placements": [{"relation": "circle scatter around", "spacing_cm": 120.0}]}

    first = compute_placement(anchor, intent)
    second = compute_placement(anchor, intent)

    assert first == second


def test_placement_seed_overrides_call_seed_for_scatter():
    anchor = (0.0, 0.0, 25.0)
    intent = {"placements": [{"relation": "circle scatter around", "spacing_cm": 120.0, "seed": 7}]}

    first = compute_placement(anchor, intent, seed=1)
    second = compute_placement(anchor, intent, seed=999)

    assert first == second


def test_supported_relation_names_are_explicit():
    anchor = (10.0, 20.0, 30.0)
    intent = {
        "placements": [
            {"relation": "circle", "spacing_cm": 100.0},
            {"relation": "circle_scatter", "spacing_cm": 100.0},
            {"relation": "circle scatter around", "spacing_cm": 100.0},
            {"relation": "around", "spacing_cm": 100.0},
            {"relation": "at", "position": (1.0, 2.0, 3.0)},
            {"relation": "target", "position": [4.0, 5.0, 6.0]},
            {"relation": "at target", "position": [7.0, 8.0, 9.0]},
            {"relation": "grid", "spacing_cm": 50.0},
            {"relation": "grid", "spacing_cm": 50.0},
            {"relation": "line", "spacing_cm": 75.0},
            {"relation": "line", "spacing_cm": 75.0},
        ]
    }

    positions = compute_placement(anchor, intent, seed=7)

    assert len(positions) == len(intent["placements"])
    assert positions[4] == (1.0, 2.0, 3.0)
    assert positions[5] == (4.0, 5.0, 6.0)
    assert positions[6] == (7.0, 8.0, 9.0)
    assert positions[7] == anchor
    assert positions[8] == (60.0, 20.0, 30.0)
    assert positions[9] == anchor
    assert positions[10] == (85.0, 20.0, 30.0)


def test_relative_relations_can_use_position_as_origin():
    intent = {
        "placements": [
            {"relation": "grid", "position": (100.0, 200.0, 300.0), "spacing_cm": 10.0},
            {"relation": "line", "position": (50.0, 60.0, 70.0), "spacing_cm": 5.0},
        ]
    }

    assert compute_placement((0.0, 0.0, 0.0), intent) == [
        (100.0, 200.0, 300.0),
        (50.0, 60.0, 70.0),
    ]


def test_compute_placement_expands_count_and_accepts_spacing_range():
    intent = {
        "placements": [
            {
                "relation": "line",
                "count": 3,
                "spacing_cm": [120.0, 220.0],
                "snap": "floor",
            }
        ]
    }

    positions = compute_placement((10.0, 20.0, 30.0), intent)

    assert positions == [
        (10.0, 20.0, 0.0),
        (130.0, 20.0, 0.0),
        (250.0, 20.0, 0.0),
    ]


def test_compute_placement_moves_candidates_outside_forbidden_zones():
    intent = {
        "placements": [
            {
                "relation": "line",
                "count": 3,
                "spacing_cm": 100.0,
                "forbidden_zones": [
                    {
                        "center": [0.0, 0.0, 0.0],
                        "half_extents": [50.0, 50.0, 50.0],
                    }
                ],
            }
        ]
    }

    positions = compute_placement((0.0, 0.0, 0.0), intent)

    assert positions == [
        (100.0, 0.0, 0.0),
        (100.0, 0.0, 0.0),
        (200.0, 0.0, 0.0),
    ]


def test_compute_placement_rejects_invalid_forbidden_zone_shape():
    intent = {
        "placements": [
            {
                "relation": "at",
                "forbidden_zones": [{"center": [0.0, 0.0, 0.0]}],
            }
        ]
    }

    with pytest.raises(ValueError, match="forbidden zone"):
        compute_placement((0.0, 0.0, 0.0), intent)


def test_compute_placement_separates_overlapping_candidates_when_requested():
    intent = {
        "placements": [
            {
                "relation": "line",
                "count": 3,
                "spacing_cm": 40.0,
                "bounds": [30.0, 10.0, 10.0],
                "avoid_intersect": True,
            }
        ]
    }

    positions = compute_placement((0.0, 0.0, 0.0), intent)

    assert positions == [
        (0.0, 0.0, 0.0),
        (80.0, 0.0, 0.0),
        (160.0, 0.0, 0.0),
    ]
    assert check_overlap(positions, [(30.0, 10.0, 10.0)] * 3) == []


def test_compute_placement_keeps_overlaps_without_avoid_intersect():
    intent = {
        "placements": [
            {
                "relation": "line",
                "count": 2,
                "spacing_cm": 40.0,
                "bounds": [30.0, 10.0, 10.0],
            }
        ]
    }

    positions = compute_placement((0.0, 0.0, 0.0), intent)

    assert positions == [(0.0, 0.0, 0.0), (40.0, 0.0, 0.0)]
    assert check_overlap(positions, [(30.0, 10.0, 10.0)] * 2) == [(0, 1)]


def test_snap_truthy_placement_sets_z_to_floor():
    positions = compute_placement(
        (0.0, 0.0, 35.0),
        {"placements": [{"relation": "at", "position": (10.0, 20.0, 99.0), "snap": True}]},
    )

    assert positions == [(10.0, 20.0, 0.0)]


def test_snap_to_floor_sets_requested_floor_z():
    assert snap_to_floor((1.0, 2.0, 3.0), floor_z=-12.5) == (1.0, 2.0, -12.5)


def test_check_overlap_returns_conflicting_index_pairs_for_overlapping_bounds():
    positions = [(0.0, 0.0, 0.0), (8.0, 0.0, 0.0), (100.0, 0.0, 0.0)]
    bounds = [(5.0, 5.0, 5.0), (5.0, 5.0, 5.0), 5.0]

    assert check_overlap(positions, bounds) == [(0, 1)]


def test_check_overlap_returns_no_conflicts_for_distant_bounds():
    positions = [(0.0, 0.0, 0.0), (30.0, 0.0, 0.0)]
    bounds = [5.0, (5.0, 5.0, 5.0)]

    assert check_overlap(positions, bounds) == []


def test_compute_placement_rejects_illegal_relation():
    with pytest.raises(ValueError):
        compute_placement((0.0, 0.0, 0.0), {"placements": [{"relation": "spiral"}]})
