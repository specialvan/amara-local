"""Map action payloads into Blueprint-friendly configuration."""


def map_blueprint(action_payload: dict, auto_save: bool = True) -> dict:
    animation_states: list[dict] = []
    for action in action_payload.get("actions", []):
        animation_states.append(
            {
                "action_id": action.get("action_id"),
                "shot_id": action.get("shot_id"),
                "animation_state_key": action.get("animation_state_key"),
                "timing": {
                    "startup": action.get("startup"),
                    "charge": action.get("charge"),
                    "burst": action.get("burst"),
                    "recovery": action.get("recovery"),
                },
                "hit_react": action.get("hit_react", ""),
                "displacement": action.get("displacement", ""),
                "facial_change": action.get("facial_change", ""),
            }
        )
    return {"auto_save": auto_save, "animation_states": animation_states}

