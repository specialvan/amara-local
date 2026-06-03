"""T6: map AI outputs into UE5 project configuration payload."""

import json
from pathlib import Path
from uuid import uuid4

from ue5_mangju_pipeline.data.schema_version import SCHEMA_VERSION
from ue5_mangju_pipeline.integrations.ue5.blueprint_mapper import map_blueprint
from ue5_mangju_pipeline.integrations.ue5.niagara_mapper import map_niagara
from ue5_mangju_pipeline.integrations.ue5.render_job_mapper import map_render_jobs
from ue5_mangju_pipeline.integrations.ue5.sequencer_mapper import map_sequencer


class ProjectAssemblyService:
    """Assemble full UE5-consumable project configuration."""

    def assemble(
        self,
        script_payload: dict,
        storyboard_payload: dict,
        action_payload: dict,
        vfx_payload: dict,
        *,
        auto_save: bool = True,
        batch_enabled: bool = True,
    ) -> dict:
        trace_id = f"trace_{uuid4().hex[:12]}"
        return {
            "schema_version": SCHEMA_VERSION,
            "trace_id": trace_id,
            "script": {
                "scene_count": len(script_payload.get("scenes", [])),
            },
            "blueprint": map_blueprint(action_payload, auto_save=auto_save),
            "sequencer": map_sequencer(storyboard_payload),
            "niagara": map_niagara(vfx_payload, action_payload),
            "render_jobs": map_render_jobs(trace_id),
            "batch": {
                "enabled": batch_enabled,
            },
        }

    def write_batch(self, payloads: list[dict], output_dir: str | Path) -> list[Path]:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        written_files: list[Path] = []

        for payload in payloads:
            trace_id = payload.get("trace_id", f"trace_{uuid4().hex[:12]}")
            file_path = output_path / f"{trace_id}.project_config.json"
            file_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            written_files.append(file_path)
        return written_files

