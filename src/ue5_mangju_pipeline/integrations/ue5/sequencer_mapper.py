"""Map storyboard shots into Sequencer tracks."""


def map_sequencer(storyboard_payload: dict) -> dict:
    tracks: list[dict] = []
    for shot in storyboard_payload.get("shots", []):
        tracks.append(
            {
                "shot_id": shot.get("shot_id"),
                "beat_id": shot.get("beat_id"),
                "duration_sec": shot.get("duration_sec"),
                "shot_size": shot.get("shot_size"),
                "camera_motion": shot.get("camera_motion"),
                "focus": shot.get("focus"),
                "transition": shot.get("transition"),
            }
        )
    return {"tracks": tracks}

