"""Build render job configuration blocks."""


def map_render_jobs(trace_id: str) -> dict:
    return {
        "preview": {
            "job_id": f"{trace_id}_preview",
            "quality": "preview",
            "resolution": "1280x720",
            "aa_samples": 2,
            "output_format": "mp4",
        },
        "final": {
            "job_id": f"{trace_id}_final",
            "quality": "final",
            "resolution": "3840x2160",
            "aa_samples": 8,
            "output_format": "exr_sequence",
        },
    }

