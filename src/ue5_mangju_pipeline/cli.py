"""Command line interface for pipeline execution."""

import argparse
import json
from pathlib import Path

from ue5_mangju_pipeline.cli_apply import prepare_bundle_for_apply
from ue5_mangju_pipeline.integrations.ue5.context_validator import UE5LiveContextValidator
from ue5_mangju_pipeline.orchestrator.pipeline_runner import (
    apply_ue5_project,
    run_governed_pipeline,
    run_preview_pipeline,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="UE5 manga motion pipeline CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    preview_parser = subparsers.add_parser("run-preview", help="Run minimum preview pipeline")
    preview_parser.add_argument("--script", required=True, help="Path to script text file")
    preview_parser.add_argument(
        "--artifacts-dir",
        default="outputs/pipeline",
        help="Directory for generated artifacts",
    )
    governed_parser = subparsers.add_parser("run-governed", help="Run governed pipeline with T9-T11")
    governed_parser.add_argument("--script", required=True, help="Path to script text file")
    governed_parser.add_argument(
        "--artifacts-dir",
        default="outputs/pipeline",
        help="Directory for generated pipeline artifacts",
    )
    governed_parser.add_argument(
        "--learning-dir",
        default="outputs/learning",
        help="Directory for learning log artifacts",
    )
    governed_parser.add_argument(
        "--feedback",
        default="",
        help="Human feedback text for learning logs",
    )
    governed_parser.add_argument(
        "--pipeline-version",
        default="0.1.0",
        help="Pipeline version recorded in learning logs",
    )
    apply_parser = subparsers.add_parser("apply-ue5", help="Apply generated project bundle to UE5")
    apply_parser.add_argument("--bundle", required=True, help="Path to pipeline bundle JSON file")
    apply_parser.add_argument(
        "--live",
        action="store_true",
        help="Apply in live mode (requires Unreal Python runtime). Default is dry-run.",
    )
    apply_parser.add_argument(
        "--bridge-module",
        default="",
        help="Optional custom bridge module path for live apply.",
    )
    apply_parser.add_argument(
        "--disable-bridge",
        action="store_true",
        help="Disable bridge fallback and require direct unreal.apply_* hooks.",
    )
    apply_parser.add_argument(
        "--live-context-json",
        default="",
        help="Optional JSON file path merged into project.ue5_live_context.",
    )
    validate_parser = subparsers.add_parser("validate-ue5-context", help="Validate UE5 live context mappings")
    validate_parser.add_argument("--live-context-json", required=True, help="Path to live context JSON file")
    validate_parser.add_argument(
        "--bundle",
        default="",
        help="Optional bundle JSON used to infer required templates/render qualities",
    )
    validate_parser.add_argument(
        "--live",
        action="store_true",
        help="Enable UE5 runtime asset existence checks",
    )
    validate_parser.add_argument(
        "--output",
        default="",
        help="Optional output path for full validation report JSON",
    )

    args = parser.parse_args()

    if args.command == "run-preview":
        script_path = Path(args.script)
        script_text = script_path.read_text(encoding="utf-8")
        payload = run_preview_pipeline(script_text=script_text, artifacts_dir=args.artifacts_dir)
        print(json.dumps({"trace_id": payload["project"]["trace_id"]}, ensure_ascii=False))
        return 0
    if args.command == "run-governed":
        script_path = Path(args.script)
        script_text = script_path.read_text(encoding="utf-8")
        payload = run_governed_pipeline(
            script_text=script_text,
            artifacts_dir=args.artifacts_dir,
            learning_dir=args.learning_dir,
            human_feedback=args.feedback,
            pipeline_version=args.pipeline_version,
        )
        print(
            json.dumps(
                {
                    "trace_id": payload["project"]["trace_id"],
                    "issue_count": payload["validation"]["summary"]["issue_count"],
                },
                ensure_ascii=False,
            )
        )
        return 0
    if args.command == "apply-ue5":
        bundle_path = Path(args.bundle)
        bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
        prepared_bundle = prepare_bundle_for_apply(
            bundle,
            bridge_module=(args.bridge_module or None),
            disable_bridge=bool(args.disable_bridge),
            live_context_json=(args.live_context_json or None),
        )
        result = apply_ue5_project(prepared_bundle, dry_run=not args.live)
        print(
            json.dumps(
                {
                    "trace_id": result["trace_id"],
                    "mode": result["mode"],
                    "summary": result["summary"],
                },
                ensure_ascii=False,
            )
        )
        return 0
    if args.command == "validate-ue5-context":
        context_path = Path(args.live_context_json)
        live_context = json.loads(context_path.read_text(encoding="utf-8"))
        project_payload = None
        if args.bundle:
            bundle_path = Path(args.bundle)
            bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
            if isinstance(bundle, dict):
                project = bundle.get("project")
                if isinstance(project, dict):
                    project_payload = project

        report = UE5LiveContextValidator().validate(
            live_context,
            project_payload=project_payload,
            live_check=bool(args.live),
        )
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

        print(
            json.dumps(
                {
                    "status": report["status"],
                    "issue_count": report["summary"]["issue_count"],
                    "error_count": report["summary"]["error_count"],
                    "warning_count": report["summary"]["warning_count"],
                },
                ensure_ascii=False,
            )
        )
        return 0 if report["status"] == "pass" else 2

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
