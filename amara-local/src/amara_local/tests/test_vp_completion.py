from amara_local.vp_completion import build_vp_completion, detect_stage_status


def _operation(
    kind,
    *,
    tool="",
    asset_path="",
    asset_source="",
    is_blockout=None,
    asset_state="",
):
    operation = {
        "kind": kind,
        "tool": tool,
        "arguments": {},
    }
    if asset_path:
        operation["arguments"]["asset_path"] = asset_path
    if asset_source:
        operation["asset_source"] = asset_source
    if is_blockout is not None:
        operation["is_blockout"] = is_blockout
    if asset_state:
        operation["asset_state"] = asset_state
    return operation


def _current_simple_vp_plan():
    return {
        "operations": [
            _operation(
                "add_stage_floor_to_scene",
                asset_path="/Engine/BasicShapes/Cube",
                asset_source="blockout",
                is_blockout=True,
            ),
            _operation(
                "add_hero_body_to_scene",
                asset_path="/Engine/BasicShapes/Cylinder",
                asset_source="blockout",
                is_blockout=True,
            ),
            _operation(
                "create_niagara_system",
                tool="NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem",
            ),
            _operation("add_ink_impact_to_scene", asset_path="/Game/AI_Drafts/NS_Ink"),
            _operation("add_push_in_camera_to_scene"),
            _operation("create_push_in_sequence"),
            _operation("set_push_in_display_rate"),
            _operation("set_push_in_playback_range"),
            _operation("set_push_in_work_range"),
            _operation("add_key_light_to_scene"),
            _operation("configure_key_light_component_core"),
            _operation(
                "capture_composition_clean_screenshot",
                tool="ToolsetRegistry.EditorAppToolset.CaptureViewport",
            ),
        ]
    }


def _stage_statuses(completion):
    return {
        stage["stage"]: stage["status"]
        for stage in completion["stages"]
    }


def test_vp_completion_reports_current_baseline_as_placeholder():
    completion = build_vp_completion(plan=_current_simple_vp_plan())

    assert _stage_statuses(completion) == {
        "set": "placeholder",
        "assets": "placeholder",
        "camera": "real",
        "lighting": "placeholder",
        "fx": "placeholder",
        "sequence": "real",
        "animation": "absent",
        "render": "placeholder",
    }
    assert completion["vp_complete"] is False


def test_vp_completion_marks_real_asset_stage():
    stage = detect_stage_status(
        "assets",
        plan={
            "operations": [
                _operation(
                    "add_hero_body_to_scene",
                    asset_path="/Game/Characters/SK_HeroMain",
                    asset_source="real",
                )
            ]
        },
    )

    assert stage["status"] == "real"
    assert "non-BasicShapes" in stage["signal"]


def test_vp_completion_blockout_basicshape_is_placeholder():
    stage = detect_stage_status(
        "assets",
        plan={
            "operations": [
                _operation(
                    "add_hero_body_to_scene",
                    asset_path="/Engine/BasicShapes/Cylinder",
                    asset_source="blockout",
                    is_blockout=True,
                )
            ]
        },
    )

    assert stage["status"] == "placeholder"


def test_vp_completion_render_stage_real_for_mrq():
    capture_stage = detect_stage_status(
        "render",
        plan={
            "operations": [
                _operation(
                    "capture_composition_clean_screenshot",
                    tool="ToolsetRegistry.EditorAppToolset.CaptureViewport",
                )
            ]
        },
    )
    mrq_stage = detect_stage_status(
        "render",
        report={"render_executor": "MRQ", "output_hash": "sha256:abc"},
    )

    assert capture_stage["status"] == "placeholder"
    assert mrq_stage["status"] == "real"


def test_vp_completion_marks_real_character_animation():
    stage = detect_stage_status(
        "animation",
        plan={
            "operations": [
                _operation("add_dark_knight_animation_track"),
                _operation(
                    "set_dark_knight_animation_clip",
                    tool=(
                        "animation_toolset.toolsets.sequencer."
                        "SequencerTools.set_section_animation"
                    ),
                    asset_path=(
                        "/Game/Dark_Knight/Dark_Knight_Male/Animations/"
                        "Anim_DKM_Attack_01"
                    ),
                ),
            ]
        },
    )

    assert stage["status"] == "real"


def test_vp_completion_treats_reserved_state_as_placeholder():
    # T1 review MAJOR M1: a registry entry with state=reserved claims a
    # real kind slot before the underlying Fab asset is wired in. The
    # completion detector must downgrade it to placeholder so reserved
    # slots cannot mark a stage as real without a real asset. The set
    # detector covers the kind prefix below; the assets detector falls
    # back to placeholder via the same BasicShapes blacklist path.
    plan = {
        "operations": [
            _operation(
                "add_stage_floor_to_scene",
                asset_path="/Engine/BasicShapes/Cube",
                asset_source="real",
                asset_state="reserved",
            ),
        ]
    }

    set_stage = detect_stage_status("set", plan=plan)

    assert set_stage["status"] == "placeholder"
