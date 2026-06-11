import datetime as dt
import json
from pathlib import Path

import unreal


DEFAULT_RECEIPT = Path(
    "D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s45/"
    "s45_movie_graph_callback_events.json"
)

CALLBACK_EVENTS = []


def utc_now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def cmd_param(name, default=None):
    try:
        _, _, params = unreal.SystemLibrary.parse_command_line(
            unreal.SystemLibrary.get_command_line()
        )
        for key, value in params.items():
            if key.lower() == name.lower():
                return value
    except Exception:
        pass
    return default


def receipt_path():
    return Path(cmd_param("AmaraToonS45CallbackReceipt", str(DEFAULT_RECEIPT)))


def object_name(obj):
    if obj is None:
        return None
    try:
        return obj.get_name()
    except Exception:
        return str(obj)


def output_data_summary(output_data):
    if output_data is None:
        return {}
    summary = {
        "success": bool(getattr(output_data, "success", False)),
        "graph_data_count": 0,
    }
    try:
        graph_data = getattr(output_data, "graph_data", [])
        summary["graph_data_count"] = len(graph_data)
    except Exception:
        pass
    return summary


def write_receipt():
    path = receipt_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": utc_now(),
        "callback_class": "AmaraToonS45MovieGraphCallback",
        "event_count": len(CALLBACK_EVENTS),
        "events": CALLBACK_EVENTS,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def record_event(event_type, job_copy=None, shot_copy=None, output_data=None):
    CALLBACK_EVENTS.append(
        {
            "event_type": event_type,
            "recorded_at": utc_now(),
            "job_name": object_name(job_copy),
            "shot_name": object_name(shot_copy),
            "output_data": output_data_summary(output_data),
        }
    )
    write_receipt()


@unreal.uclass()
class AmaraToonS45MovieGraphCallback(unreal.MovieGraphScriptBase):
    def _post_init(self):
        unreal.log("Amara S45 Movie Graph callback class registered.")

    @unreal.ufunction(override=True)
    def on_job_start(self, in_job_copy: unreal.MoviePipelineExecutorJob):
        super().on_job_start(in_job_copy)
        record_event("on_job_start", job_copy=in_job_copy)

    @unreal.ufunction(override=True)
    def on_job_finished(
        self,
        in_job_copy: unreal.MoviePipelineExecutorJob,
        in_output_data: unreal.MoviePipelineOutputData,
    ):
        super().on_job_finished(in_job_copy, in_output_data)
        record_event(
            "on_job_finished",
            job_copy=in_job_copy,
            output_data=in_output_data,
        )

    @unreal.ufunction(override=True)
    def on_shot_start(
        self,
        in_job_copy: unreal.MoviePipelineExecutorJob,
        in_shot_copy: unreal.MoviePipelineExecutorShot,
    ):
        super().on_shot_start(in_job_copy, in_shot_copy)
        record_event(
            "on_shot_start",
            job_copy=in_job_copy,
            shot_copy=in_shot_copy,
        )

    @unreal.ufunction(override=True)
    def on_shot_finished(
        self,
        in_job_copy: unreal.MoviePipelineExecutorJob,
        in_shot_copy: unreal.MoviePipelineExecutorShot,
        in_output_data: unreal.MoviePipelineOutputData,
    ):
        super().on_shot_finished(in_job_copy, in_shot_copy, in_output_data)
        record_event(
            "on_shot_finished",
            job_copy=in_job_copy,
            shot_copy=in_shot_copy,
            output_data=in_output_data,
        )

    @unreal.ufunction(override=True)
    def is_per_shot_callback_needed(self):
        return True
