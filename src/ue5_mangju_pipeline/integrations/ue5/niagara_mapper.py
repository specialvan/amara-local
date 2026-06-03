"""Map VFX payloads into Niagara system configuration."""


def map_niagara(vfx_payload: dict, action_payload: dict) -> dict:
    systems: list[dict] = []
    actions = action_payload.get("actions", [])
    for index, effect in enumerate(vfx_payload.get("effects", [])):
        linked_action = actions[index] if index < len(actions) else {}
        systems.append(
            {
                "effect_id": effect.get("effect_id"),
                "shot_id": linked_action.get("shot_id"),
                "template": effect.get("template"),
                "emission_rate": effect.get("emission_rate"),
                "lifetime": effect.get("lifetime"),
                "color_curve": effect.get("color_curve", []),
                "alpha_curve": effect.get("alpha_curve", []),
                "noise_strength": effect.get("noise_strength"),
            }
        )
    return {"systems": systems}

