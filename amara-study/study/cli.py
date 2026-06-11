"""Command line interface for the Study knowledge engine."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Sequence

from study.assets.catalog_feed import catalog_asset_directory
from study.cards.embeddings import local_card_embedding
from study.cards.refresh import refresh_store_cards
from study.config import StudySettings
from study.doctor import run_doctor
from study.cards.lightweight import build_document_card, build_project_card
from study.feedback.learning import record_feedback
from study.ingest.duplicates import compare_directory_layouts
from study.ingest.inventory import scan_inventory, summarize_inventory
from study.ingest.inventory import sha256_file
from study.ingest.lightweight_pipeline import learn_project_archives, load_queue_json
from study.ingest.queue import build_ingest_queue
from study.ingest.unpack import unpack_project_archive
from study.parse.documents import extract_document_text
from study.parse.project_files import inspect_project_file
from study.quality.acceptance_pack import build_acceptance_pack
from study.quality.audit import run_quality_audit, write_audit_json, write_audit_markdown
from study.quality.video_batch_acceptance import build_video_batch_acceptance_pack
from study.quality.video_acceptance import build_video_acceptance_pack
from study.store.retrieval import query_cards
from study.store.stats import summarize_store
from study.store.sqlite_store import StudyStore
from study.video.pipeline import run_phase_v1_video_job
from study.video.batch import plan_video_batch, process_video_batch
from study.video.queue import build_video_job, write_video_job
from study.watch.incremental import run_incremental_ingest


PAYLOAD_FIELD_CHOICES = [
    "narration",
    "screen_ocr",
    "vlm_notes",
    "project_graph",
    "assets",
    "asset_details",
    "script_reference_details",
    "maps_to_templates",
    "review_status",
    "embedding_ref",
]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Study local knowledge engine CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    doctor_parser = subparsers.add_parser("doctor", help="Probe local toolchain and source path status")
    doctor_parser.add_argument(
        "--project-root",
        default="",
        help="Repository root containing the study/ directory. Defaults to auto-detection.",
    )
    doctor_parser.add_argument("--json", action="store_true", help="Print full JSON report")
    doctor_parser.add_argument(
        "--init-dirs",
        action="store_true",
        help="Create local study work/output/store directories before reporting.",
    )
    audit_parser = subparsers.add_parser("audit", help="Run local Study quality/IP safety audit.")
    audit_parser.add_argument("--project-root", default="", help="Repository root containing study/.")
    audit_parser.add_argument(
        "--source",
        action="append",
        default=[],
        help="Source directory to audit. Can be passed multiple times. Defaults to configured source whitelist.",
    )
    audit_parser.add_argument("--output", default="", help="Optional JSON output path.")
    audit_parser.add_argument("--markdown-output", default="", help="Optional Markdown output path.")
    audit_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    acceptance_parser = subparsers.add_parser(
        "acceptance-pack",
        help="Generate the local SG1-SG9 Study acceptance evidence pack.",
    )
    acceptance_parser.add_argument("--project-root", default="", help="Repository root containing study/.")
    acceptance_parser.add_argument(
        "--output",
        default="",
        help="Markdown output path. Defaults to study/outputs/STUDY-acceptance-pack.md.",
    )
    acceptance_parser.add_argument(
        "--pytest-result",
        default="not supplied",
        help="Fresh pytest result text to include in the pack, for example '59 passed'.",
    )
    acceptance_parser.add_argument(
        "--coverage-result",
        default="not supplied",
        help="Fresh coverage result text to include in the pack, for example '59 passed, total coverage 90%%'.",
    )
    acceptance_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    inventory_parser = subparsers.add_parser(
        "inventory",
        help="Scan lightweight source inventory and produce a deduped queue.",
    )
    inventory_parser.add_argument("--project-root", default="", help="Repository root containing study/.")
    inventory_parser.add_argument(
        "--source",
        action="append",
        default=[],
        help="Source directory to scan. Can be passed multiple times. Defaults to configured source whitelist.",
    )
    inventory_parser.add_argument("--output", default="", help="Optional inventory JSON output path.")
    inventory_parser.add_argument("--summary-output", default="", help="Optional summary JSON output path.")
    inventory_parser.add_argument("--queue-output", default="", help="Optional lightweight queue JSON output path.")
    inventory_parser.add_argument(
        "--max-bytes",
        type=int,
        default=0,
        help="When >0, defer hashing and skip queueing files larger than this many bytes.",
    )
    inventory_parser.add_argument(
        "--include-heavy-media",
        action="store_true",
        help="Include video/audio items in queue. Default skips them.",
    )
    inventory_parser.add_argument("--json", action="store_true", help="Print JSON summary")

    compare_dirs_parser = subparsers.add_parser(
        "compare-dirs",
        help="Compare two source directories by relative path and size without hashing heavy media.",
    )
    compare_dirs_parser.add_argument("--left", required=True, help="Left source directory.")
    compare_dirs_parser.add_argument("--right", required=True, help="Right source directory.")
    compare_dirs_parser.add_argument("--output", default="", help="Optional JSON report output path.")
    compare_dirs_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    extract_doc_parser = subparsers.add_parser(
        "extract-doc",
        help="Extract lightweight text from a local document/subtitle file.",
    )
    extract_doc_parser.add_argument("--path", required=True, help="Document path to extract.")
    extract_doc_parser.add_argument("--output", default="", help="Optional JSON output path.")
    extract_doc_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    inspect_project_parser = subparsers.add_parser(
        "inspect-project",
        help="Lightweight inspect a .uproject/.usd/.hip engineering file.",
    )
    inspect_project_parser.add_argument("--path", required=True, help="Project file path to inspect.")
    inspect_project_parser.add_argument("--output", default="", help="Optional JSON output path.")
    inspect_project_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    unpack_project_parser = subparsers.add_parser(
        "unpack-project",
        help="Unpack a project zip into local work/ and list lightweight project/doc files.",
    )
    unpack_project_parser.add_argument("--archive", required=True, help="Project archive path.")
    unpack_project_parser.add_argument("--work-dir", default="", help="Work directory. Defaults to study/work.")
    unpack_project_parser.add_argument("--output", default="", help="Optional JSON output path.")
    unpack_project_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    learn_project_parser = subparsers.add_parser(
        "learn-project",
        help="Inspect a lightweight project file and upsert a TechniqueCard into the local store.",
    )
    learn_project_parser.add_argument("--path", required=True, help="Project file path.")
    learn_project_parser.add_argument("--store-db", default="", help="SQLite DB path. Defaults to study/store/study.sqlite.")
    learn_project_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    learn_doc_parser = subparsers.add_parser(
        "learn-doc",
        help="Extract a lightweight document and upsert a TechniqueCard into the local store.",
    )
    learn_doc_parser.add_argument("--path", required=True, help="Document path.")
    learn_doc_parser.add_argument("--store-db", default="", help="SQLite DB path. Defaults to study/store/study.sqlite.")
    learn_doc_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    learn_archives_parser = subparsers.add_parser(
        "learn-archives",
        help="Batch learn project archives from a lightweight queue JSON.",
    )
    learn_archives_parser.add_argument("--queue-json", required=True, help="Queue JSON produced by study inventory.")
    learn_archives_parser.add_argument("--work-dir", default="", help="Work directory. Defaults to study/work.")
    learn_archives_parser.add_argument("--store-db", default="", help="SQLite DB path. Defaults to study/store/study.sqlite.")
    learn_archives_parser.add_argument("--reports-dir", default="", help="Reports directory. Defaults to study/outputs/lightweight/archive_reports.")
    learn_archives_parser.add_argument("--blockers-dir", default="", help="Blockers directory. Defaults to study/outputs/blockers.")
    learn_archives_parser.add_argument("--asset-catalog", default="", help="Asset catalog JSON path. Defaults inside reports dir.")
    learn_archives_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    refresh_cards_parser = subparsers.add_parser(
        "refresh-cards",
        help="Refresh existing lightweight TechniqueCards with current local derivation rules.",
    )
    refresh_cards_parser.add_argument("--project-root", default="", help="Repository root containing study/.")
    refresh_cards_parser.add_argument("--store-db", default="", help="SQLite DB path. Defaults to study/store/study.sqlite.")
    refresh_cards_parser.add_argument("--output", default="", help="Optional JSON summary output path.")
    refresh_cards_parser.add_argument(
        "--prune-invalid",
        action="store_true",
        help="Delete existing cards that current lightweight rules reject as low-signal documents.",
    )
    refresh_cards_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    kb_parser = subparsers.add_parser("kb", help="Read-only Study knowledge base commands.")
    kb_subparsers = kb_parser.add_subparsers(dest="kb_command", required=True)
    kb_query_parser = kb_subparsers.add_parser("query", help="Query local TechniqueCard store.")
    kb_query_parser.add_argument("--query", required=True, help="Search text.")
    kb_query_parser.add_argument("--store-db", default="", help="SQLite DB path. Defaults to study/store/study.sqlite.")
    kb_query_parser.add_argument("--limit", type=int, default=5, help="Maximum result count.")
    kb_query_parser.add_argument("--include-payload", action="store_true", help="Include card project/narration payload fields.")
    kb_query_parser.add_argument(
        "--asset-details-limit",
        type=int,
        default=-1,
        help="When --include-payload is set, cap returned asset_details and report total/truncation metadata.",
    )
    kb_query_parser.add_argument(
        "--payload-field",
        action="append",
        choices=PAYLOAD_FIELD_CHOICES,
        default=[],
        help="Payload field to include. Can be repeated and implies --include-payload for selected fields.",
    )
    kb_query_parser.add_argument(
        "--asset-detail-source",
        action="append",
        default=[],
        help="Filter returned asset_details by source. Can be repeated.",
    )
    kb_query_parser.add_argument(
        "--asset-detail-content-source",
        action="append",
        default=[],
        help="Filter returned asset_details by content_source. Can be repeated.",
    )
    kb_query_parser.add_argument(
        "--asset-detail-plugin-name",
        action="append",
        default=[],
        help="Filter returned asset_details by plugin_name. Can be repeated.",
    )
    kb_query_parser.add_argument(
        "--asset-detail-type",
        action="append",
        default=[],
        help="Filter returned asset_details by inferred_type. Can be repeated.",
    )
    kb_query_parser.add_argument("--output", default="", help="Optional JSON output path.")
    kb_query_parser.add_argument("--json", action="store_true", help="Print JSON payload.")
    kb_stats_parser = kb_subparsers.add_parser("stats", help="Summarize local TechniqueCard store composition.")
    kb_stats_parser.add_argument("--store-db", default="", help="SQLite DB path. Defaults to study/store/study.sqlite.")
    kb_stats_parser.add_argument("--output", default="", help="Optional JSON output path.")
    kb_stats_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    feedback_parser = subparsers.add_parser("feedback", help="Feedback learning loop commands.")
    feedback_subparsers = feedback_parser.add_subparsers(dest="feedback_command", required=True)
    feedback_record_parser = feedback_subparsers.add_parser("record", help="Record card/template usage feedback.")
    feedback_record_parser.add_argument("--store-db", default="", help="SQLite DB path. Defaults to study/store/study.sqlite.")
    feedback_record_parser.add_argument("--card-id", required=True, help="TechniqueCard id that was used.")
    feedback_record_parser.add_argument("--template-id", default="", help="Template id used with the card.")
    feedback_record_parser.add_argument("--used", action="store_true", help="Count this card as used.")
    feedback_record_parser.add_argument("--review-passed", action="store_true", help="Mark the feedback as review-passed.")
    feedback_record_parser.add_argument("--review-failed", action="store_true", help="Mark the feedback as review-failed.")
    feedback_record_parser.add_argument("--note", default="", help="Optional local feedback note.")
    feedback_record_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    catalog_assets_parser = subparsers.add_parser(
        "catalog-assets",
        help="Catalog a local asset directory into amara_local shared asset records.",
    )
    catalog_assets_parser.add_argument("--source", required=True, help="Asset source directory.")
    catalog_assets_parser.add_argument("--catalog", required=True, help="Output/shared asset catalog JSON path.")
    catalog_assets_parser.add_argument("--summary-output", default="", help="Optional summary JSON output path.")
    catalog_assets_parser.add_argument("--max-bytes", type=int, default=0, help="Skip individual files larger than this many bytes when >0.")
    catalog_assets_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    ingest_parser = subparsers.add_parser("ingest", help="Incremental lightweight ingestion.")
    ingest_parser.add_argument("--incremental", action="store_true", help="Run incremental lightweight ingestion.")
    ingest_parser.add_argument("--source", action="append", default=[], help="Source directory to scan. Can be repeated.")
    ingest_parser.add_argument("--state", default="", help="Incremental state JSON path. Defaults to study/outputs/incremental_state.json.")
    ingest_parser.add_argument("--queue-output", default="", help="Optional JSON path for newly queued items.")
    ingest_parser.add_argument("--summary-output", default="", help="Optional summary JSON output path.")
    ingest_parser.add_argument("--store-db", default="", help="SQLite DB path. Defaults to study/store/study.sqlite.")
    ingest_parser.add_argument("--work-dir", default="", help="Work directory. Defaults to study/work.")
    ingest_parser.add_argument("--reports-dir", default="", help="Reports directory. Defaults to study/outputs/incremental_reports.")
    ingest_parser.add_argument("--blockers-dir", default="", help="Blockers directory. Defaults to study/outputs/blockers.")
    ingest_parser.add_argument("--asset-catalog", default="", help="Asset catalog JSON path. Defaults to study/outputs/lightweight/incremental_asset_catalog.json.")
    ingest_parser.add_argument("--max-bytes", type=int, default=0, help="Skip files larger than this many bytes when >0.")
    ingest_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    video_parser = subparsers.add_parser("video", help="Phase V1 bounded video knowledge commands.")
    video_subparsers = video_parser.add_subparsers(dest="video_command", required=True)
    video_plan_parser = video_subparsers.add_parser("plan", help="Write a pending authorized video job JSON.")
    video_plan_parser.add_argument("--source", required=True, help="Video/audio/subtitle file path.")
    video_plan_parser.add_argument("--time-range", required=True, help="Bounded START-END range.")
    video_plan_parser.add_argument("--topic", required=True, help="Technique topic label.")
    video_plan_parser.add_argument("--linked-project-card-id", default="", help="Optional existing project card id.")
    video_plan_parser.add_argument("--max-video-minutes", type=int, default=15, help="Maximum allowed segment length.")
    video_plan_parser.add_argument("--output", required=True, help="Output job JSON path.")
    video_plan_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    video_process_parser = video_subparsers.add_parser("process", help="Run one authorized Phase V1 video segment.")
    video_process_parser.add_argument("--source", required=True, help="Video/audio/subtitle file path.")
    video_process_parser.add_argument("--time-range", required=True, help="Bounded START-END range.")
    video_process_parser.add_argument("--topic", required=True, help="Technique topic label.")
    video_process_parser.add_argument("--transcript", default="", help="Explicit subtitle/transcript file to reuse.")
    video_process_parser.add_argument("--ocr-json", default="", help="Explicit OCR evidence JSON.")
    video_process_parser.add_argument("--frames-dir", default="", help="Frame output directory when local sampling is enabled.")
    video_process_parser.add_argument("--enable-ffmpeg-sampling", action="store_true", help="Run local ffmpeg keyframe sampling for the bounded segment.")
    video_process_parser.add_argument("--enable-local-ocr", action="store_true", help="Run local tesseract OCR on sampled frames.")
    video_process_parser.add_argument("--fps", type=float, default=0.5, help="Frame sampling fps for bounded keyframes.")
    video_process_parser.add_argument("--max-frames", type=int, default=24, help="Maximum sampled frames.")
    video_process_parser.add_argument("--linked-project-card-id", default="", help="Optional existing project card id.")
    video_process_parser.add_argument("--max-video-minutes", type=int, default=15, help="Maximum allowed segment length.")
    video_process_parser.add_argument("--store-db", default="", help="SQLite DB path. Defaults to study/store/study.sqlite.")
    video_process_parser.add_argument("--summary-output", required=True, help="Phase V1 summary JSON output.")
    video_process_parser.add_argument("--blockers-dir", default="", help="Blockers directory. Defaults to study/outputs/blockers.")
    video_process_parser.add_argument("--json", action="store_true", help="Print JSON payload.")
    video_acceptance_parser = video_subparsers.add_parser("acceptance-pack", help="Render VSG1-VSG7 Phase V1 evidence pack.")
    video_acceptance_parser.add_argument("--summary", required=True, help="Phase V1 summary JSON.")
    video_acceptance_parser.add_argument("--output", required=True, help="Markdown output path.")
    video_acceptance_parser.add_argument("--store-db", default="", help="Optional SQLite DB path for VSG6 feedback evidence.")
    video_acceptance_parser.add_argument("--audit-json", default="", help="Optional Study audit JSON path for VSG7 evidence.")
    video_acceptance_parser.add_argument("--json", action="store_true", help="Print JSON payload.")
    video_batch_parser = video_subparsers.add_parser("batch-plan", help="Plan a bounded Phase V2 video batch without processing.")
    video_batch_parser.add_argument("--manifest", required=True, help="JSON manifest containing authorized video jobs.")
    video_batch_parser.add_argument("--queue-output", required=True, help="Output pending VideoJob queue JSON.")
    video_batch_parser.add_argument("--summary-output", required=True, help="Output batch cost summary JSON.")
    video_batch_parser.add_argument("--max-video-minutes", type=int, default=15, help="Maximum allowed segment length.")
    video_batch_parser.add_argument("--max-total-minutes", type=float, default=60.0, help="Maximum total planned video minutes.")
    video_batch_parser.add_argument("--allow-vlm", action="store_true", help="Allow manifest jobs to include the vlm tier.")
    video_batch_parser.add_argument("--json", action="store_true", help="Print JSON payload.")
    video_batch_process_parser = video_subparsers.add_parser("batch-process", help="Process a bounded number of pending Phase V2 video jobs.")
    video_batch_process_parser.add_argument("--queue-json", required=True, help="Input VideoJob queue JSON.")
    video_batch_process_parser.add_argument("--queue-output", default="", help="Updated queue JSON. Defaults to overwriting --queue-json.")
    video_batch_process_parser.add_argument("--summary-output", required=True, help="Aggregate batch process summary JSON.")
    video_batch_process_parser.add_argument("--summaries-dir", required=True, help="Directory for per-job summary JSON files.")
    video_batch_process_parser.add_argument("--store-db", default="", help="SQLite DB path. Defaults to study/store/study.sqlite.")
    video_batch_process_parser.add_argument("--blockers-dir", default="", help="Blockers directory. Defaults to study/outputs/blockers.")
    video_batch_process_parser.add_argument("--max-jobs", type=int, default=1, help="Maximum pending jobs to process in this run.")
    video_batch_process_parser.add_argument("--max-video-minutes", type=int, default=15, help="Maximum allowed segment length.")
    video_batch_process_parser.add_argument("--json", action="store_true", help="Print JSON payload.")
    video_batch_acceptance_parser = video_subparsers.add_parser("batch-acceptance-pack", help="Render BVSG Phase V2 batch evidence pack.")
    video_batch_acceptance_parser.add_argument("--summary", required=True, help="Phase V2 batch process summary JSON.")
    video_batch_acceptance_parser.add_argument("--queue-json", required=True, help="Processed VideoJob queue JSON.")
    video_batch_acceptance_parser.add_argument("--output", required=True, help="Markdown output path.")
    video_batch_acceptance_parser.add_argument("--store-db", default="", help="Optional SQLite DB path for card existence evidence.")
    video_batch_acceptance_parser.add_argument("--json", action="store_true", help="Print JSON payload.")

    args = parser.parse_args(argv)
    if args.command == "doctor":
        project_root = Path(args.project_root) if args.project_root else find_project_root(Path.cwd())
        settings = StudySettings.from_project_root(project_root)
        if args.init_dirs:
            settings.ensure_runtime_dirs()
        report = run_doctor(settings)
        payload = report.to_dict()
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            _print_human_report(payload)
        return 0
    if args.command == "audit":
        project_root = Path(args.project_root) if args.project_root else find_project_root(Path.cwd())
        source_dirs = [Path(source) for source in args.source] if args.source else None
        settings = StudySettings.from_project_root(project_root, source_dirs=source_dirs)
        report = run_quality_audit(settings)
        payload = report.to_dict()
        if args.output:
            write_audit_json(args.output, report)
        if args.markdown_output:
            write_audit_markdown(args.markdown_output, report)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"status: {report.status}")
            for check in report.checks:
                print(f"{check.status}\t{check.name}\t{check.detail}")
        return 0 if report.status != "fail" else 2
    if args.command == "acceptance-pack":
        project_root = Path(args.project_root) if args.project_root else find_project_root(Path.cwd())
        settings = StudySettings.from_project_root(project_root)
        output = Path(args.output) if args.output else settings.outputs_dir / "STUDY-acceptance-pack.md"
        result = build_acceptance_pack(
            project_root,
            output,
            pytest_result=args.pytest_result,
            coverage_result=args.coverage_result,
        )
        payload = result.to_dict()
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(result.output)
        return 0
    if args.command == "inventory":
        project_root = Path(args.project_root) if args.project_root else find_project_root(Path.cwd())
        settings = StudySettings.from_project_root(project_root)
        source_dirs = [Path(source) for source in args.source] if args.source else list(settings.source_dirs)
        max_bytes = int(args.max_bytes) if int(args.max_bytes) > 0 else None
        records = scan_inventory(source_dirs, defer_large_bytes=max_bytes)
        summary = summarize_inventory(records)
        queue = build_ingest_queue(
            records,
            include_heavy_media=bool(args.include_heavy_media),
            max_bytes=max_bytes,
        )
        inventory_payload = [asdict(record) for record in records]
        queue_payload = [item.model_dump(mode="json") for item in queue]
        _write_json_if_requested(args.output, inventory_payload)
        _write_json_if_requested(args.summary_output, summary)
        _write_json_if_requested(args.queue_output, queue_payload)
        payload = {"summary": summary, "queue_count": len(queue_payload)}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"total_files: {summary['total_files']}")
            print(f"queue_count: {len(queue_payload)}")
        return 0
    if args.command == "compare-dirs":
        report = compare_directory_layouts(args.left, args.right)
        payload = report.to_dict()
        _write_json_if_requested(args.output, payload)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"{report.status}: {report.common_count}/{max(report.left_count, report.right_count)} common files")
        return 0
    if args.command == "extract-doc":
        extracted = extract_document_text(args.path)
        payload = {
            "path": str(extracted.path),
            "kind": extracted.kind,
            "title": extracted.title,
            "text": extracted.text,
            "segments": extracted.segments,
        }
        _write_json_if_requested(args.output, payload)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(extracted.title)
        return 0
    if args.command == "inspect-project":
        inspection = inspect_project_file(args.path)
        payload = {
            "path": str(inspection.path),
            "project_type": inspection.project_type,
            "tools": inspection.tools,
            "status": inspection.status,
            "metadata": inspection.metadata,
            "blocker": inspection.blocker,
        }
        _write_json_if_requested(args.output, payload)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"{inspection.project_type}: {inspection.status}")
        return 0
    if args.command == "unpack-project":
        work_dir = Path(args.work_dir) if args.work_dir else StudySettings.from_project_root(find_project_root(Path.cwd())).work_dir
        result = unpack_project_archive(args.archive, work_dir)
        payload = {
            "source_path": str(result.source_path),
            "extract_dir": str(result.extract_dir),
            "status": result.status,
            "blocker": result.blocker,
            "project_files": [
                {
                    "relative_path": item.relative_path,
                    "path": str(item.path),
                    "kind": item.kind,
                }
                for item in result.project_files
            ],
        }
        _write_json_if_requested(args.output, payload)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"{result.status}: {len(result.project_files)} files")
        return 0 if result.status == "done" else 2
    if args.command == "learn-project":
        project_path = Path(args.path)
        inspection = inspect_project_file(project_path)
        card = build_project_card(inspection, content_hash=sha256_file(project_path))
        store = StudyStore(_store_db_path(args.store_db))
        store.initialize()
        store.upsert_card(card, embedding=local_card_embedding(card))
        payload = {"card_id": card.card_id, "title": card.title, "status": inspection.status}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(card.card_id)
        return 0
    if args.command == "learn-doc":
        doc_path = Path(args.path)
        extraction = extract_document_text(doc_path)
        card = build_document_card(extraction, content_hash=sha256_file(doc_path))
        store = StudyStore(_store_db_path(args.store_db))
        store.initialize()
        store.upsert_card(card, embedding=local_card_embedding(card))
        payload = {"card_id": card.card_id, "title": card.title, "status": "done"}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(card.card_id)
        return 0
    if args.command == "learn-archives":
        project_root = find_project_root(Path.cwd())
        settings = StudySettings.from_project_root(project_root)
        summary = learn_project_archives(
            load_queue_json(args.queue_json),
            work_dir=Path(args.work_dir) if args.work_dir else settings.work_dir,
            store_db=_store_db_path(args.store_db),
            reports_dir=Path(args.reports_dir) if args.reports_dir else settings.outputs_dir / "lightweight" / "archive_reports",
            blockers_dir=Path(args.blockers_dir) if args.blockers_dir else settings.outputs_dir / "blockers",
            asset_catalog_path=(Path(args.asset_catalog) if args.asset_catalog else None),
        )
        payload = summary.to_dict()
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"archives_done: {summary.archives_done}/{summary.archives_total}")
            print(f"cards_written: {summary.cards_written}")
        return 0
    if args.command == "refresh-cards":
        project_root = Path(args.project_root) if args.project_root else find_project_root(Path.cwd())
        summary = refresh_store_cards(
            _store_db_path(args.store_db),
            project_root=project_root,
            prune_invalid=bool(args.prune_invalid),
        )
        payload = summary.to_dict()
        _write_json_if_requested(args.output, payload)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"cards_refreshed: {summary.cards_refreshed}/{summary.cards_total}")
            print(f"cards_skipped: {summary.cards_skipped}")
        return 0
    if args.command == "kb" and args.kb_command == "query":
        results = query_cards(_store_db_path(args.store_db), args.query, limit=int(args.limit))
        if int(args.asset_details_limit) < -1:
            raise ValueError("--asset-details-limit must be >= 0")
        asset_details_limit = int(args.asset_details_limit) if int(args.asset_details_limit) >= 0 else None
        payload_fields = set(args.payload_field) if args.payload_field else None
        asset_detail_sources = set(args.asset_detail_source) if args.asset_detail_source else None
        asset_detail_content_sources = (
            set(args.asset_detail_content_source) if args.asset_detail_content_source else None
        )
        asset_detail_plugin_names = set(args.asset_detail_plugin_name) if args.asset_detail_plugin_name else None
        asset_detail_types = set(args.asset_detail_type) if args.asset_detail_type else None
        include_payload = bool(args.include_payload or payload_fields)
        payload = {
            "query": args.query,
            "results": [
                result.to_dict(
                    include_payload=include_payload,
                    asset_details_limit=asset_details_limit,
                    asset_detail_sources=asset_detail_sources,
                    asset_detail_content_sources=asset_detail_content_sources,
                    asset_detail_plugin_names=asset_detail_plugin_names,
                    asset_detail_types=asset_detail_types,
                    payload_fields=payload_fields,
                )
                for result in results
            ],
        }
        _write_json_if_requested(args.output, payload)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            for result in results:
                print(f"{result.card.card_id}\t{result.score:.2f}\t{result.card.title}")
        return 0
    if args.command == "kb" and args.kb_command == "stats":
        payload = summarize_store(_store_db_path(args.store_db))
        _write_json_if_requested(args.output, payload)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"cards_total: {payload['cards_total']}")
            print(f"embeddings: {payload['persisted_embeddings_total']}/{payload['cards_total']}")
            print(f"source_kinds: {json.dumps(payload['by_source_kind'], ensure_ascii=False)}")
            print(f"confidence: {json.dumps(payload['by_executable_confidence'], ensure_ascii=False)}")
            print(f"feedback: {json.dumps(payload['feedback'], ensure_ascii=False)}")
        return 0
    if args.command == "feedback" and args.feedback_command == "record":
        if args.review_passed and args.review_failed:
            raise ValueError("--review-passed and --review-failed are mutually exclusive")
        review_passed = True if args.review_passed else False if args.review_failed else None
        summary = record_feedback(
            _store_db_path(args.store_db),
            card_id=args.card_id,
            template_id=args.template_id,
            used=bool(args.used),
            review_passed=review_passed,
            note=args.note,
        )
        payload = summary.to_dict()
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"{summary.card_id}: uses={summary.uses} passes={summary.review_passes} failures={summary.review_failures}")
        return 0
    if args.command == "catalog-assets":
        summary = catalog_asset_directory(
            args.source,
            args.catalog,
            max_bytes=(int(args.max_bytes) if int(args.max_bytes) > 0 else None),
        )
        _write_json_if_requested(args.summary_output, summary)
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print(f"assets_cataloged: {summary['assets_cataloged']}")
        return 0
    if args.command == "ingest":
        if not args.incremental:
            raise ValueError("only --incremental ingest is currently supported")
        project_root = find_project_root(Path.cwd())
        settings = StudySettings.from_project_root(project_root)
        source_dirs = [Path(source) for source in args.source] if args.source else list(settings.source_dirs)
        summary = run_incremental_ingest(
            source_dirs,
            state_path=Path(args.state) if args.state else settings.outputs_dir / "incremental_state.json",
            work_dir=Path(args.work_dir) if args.work_dir else settings.work_dir,
            store_db=_store_db_path(args.store_db),
            reports_dir=Path(args.reports_dir) if args.reports_dir else settings.outputs_dir / "incremental_reports",
            blockers_dir=Path(args.blockers_dir) if args.blockers_dir else settings.outputs_dir / "blockers",
            asset_catalog_path=Path(args.asset_catalog) if args.asset_catalog else settings.outputs_dir / "lightweight" / "incremental_asset_catalog.json",
            queue_output=(Path(args.queue_output) if args.queue_output else None),
            max_bytes=(int(args.max_bytes) if int(args.max_bytes) > 0 else None),
        )
        payload = summary.to_dict()
        _write_json_if_requested(args.summary_output, payload)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"new_items: {summary.new_items}")
            print(f"skipped_existing: {summary.skipped_existing}")
        return 0
    if args.command == "video" and args.video_command == "plan":
        job = build_video_job(
            args.source,
            time_range=args.time_range,
            topic=args.topic,
            max_video_minutes=int(args.max_video_minutes),
            linked_project_card_id=args.linked_project_card_id,
        )
        write_video_job(job, args.output)
        payload = job.model_dump(mode="json")
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(job.job_id)
        return 0
    if args.command == "video" and args.video_command == "process":
        project_root = find_project_root(Path.cwd())
        settings = StudySettings.from_project_root(project_root)
        summary = run_phase_v1_video_job(
            source=args.source,
            time_range=args.time_range,
            topic=args.topic,
            transcript_path=Path(args.transcript) if args.transcript else None,
            ocr_json_path=Path(args.ocr_json) if args.ocr_json else None,
            frames_dir=Path(args.frames_dir) if args.frames_dir else None,
            enable_ffmpeg_sampling=bool(args.enable_ffmpeg_sampling),
            enable_local_ocr=bool(args.enable_local_ocr),
            fps=float(args.fps),
            max_frames=int(args.max_frames),
            store_db=_store_db_path(args.store_db),
            summary_output=args.summary_output,
            blockers_dir=Path(args.blockers_dir) if args.blockers_dir else settings.outputs_dir / "blockers",
            max_video_minutes=int(args.max_video_minutes),
            linked_project_card_id=args.linked_project_card_id,
        )
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print(summary["card_id"])
        return 0
    if args.command == "video" and args.video_command == "acceptance-pack":
        pack = build_video_acceptance_pack(
            args.summary,
            args.output,
            store_db=Path(args.store_db) if args.store_db else None,
            audit_json=Path(args.audit_json) if args.audit_json else None,
        )
        payload = pack.to_dict()
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(pack.output)
        return 0
    if args.command == "video" and args.video_command == "batch-plan":
        summary = plan_video_batch(
            args.manifest,
            queue_output=args.queue_output,
            summary_output=args.summary_output,
            max_video_minutes=int(args.max_video_minutes),
            max_total_minutes=float(args.max_total_minutes),
            allow_vlm=bool(args.allow_vlm),
        )
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print(args.summary_output)
        return 0
    if args.command == "video" and args.video_command == "batch-process":
        project_root = find_project_root(Path.cwd())
        settings = StudySettings.from_project_root(project_root)
        summary = process_video_batch(
            args.queue_json,
            queue_output=Path(args.queue_output) if args.queue_output else None,
            summary_output=args.summary_output,
            summaries_dir=args.summaries_dir,
            store_db=_store_db_path(args.store_db),
            blockers_dir=Path(args.blockers_dir) if args.blockers_dir else settings.outputs_dir / "blockers",
            max_jobs=int(args.max_jobs),
            max_video_minutes=int(args.max_video_minutes),
        )
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print(args.summary_output)
        return 0
    if args.command == "video" and args.video_command == "batch-acceptance-pack":
        pack = build_video_batch_acceptance_pack(
            args.summary,
            args.queue_json,
            args.output,
            store_db=Path(args.store_db) if args.store_db else None,
        )
        payload = pack.to_dict()
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(pack.output)
        return 0
    return 1


def find_project_root(start: Path) -> Path:
    """Find the root that contains the Study package."""
    start = start.resolve()
    for candidate in (start, *start.parents):
        if (candidate / "amara-study" / "study" / "TASK-BACKLOG.md").exists():
            return candidate
        if (candidate / "study" / "TASK-BACKLOG.md").exists():
            return candidate
    if (start / "TASK-BACKLOG.md").exists() and start.name == "study":
        return start.parent
    return start


def _print_human_report(payload: dict[str, object]) -> None:
    print(f"project_root: {payload['project_root']}")
    print(f"local_first: {payload['local_first']}")
    print(f"external_api_enabled: {payload['external_api_enabled']}")
    print("tools:")
    tools = payload["tools"]
    assert isinstance(tools, dict)
    for name, info in tools.items():
        assert isinstance(info, dict)
        status = "ok" if info["available"] else "missing"
        print(f"  - {name}: {status}")
    blockers = payload["blocked_capabilities"]
    assert isinstance(blockers, list)
    if blockers:
        print("blocked_capabilities:")
        for blocker in blockers:
            print(f"  - {blocker}")


def _write_json_if_requested(path: str, payload: object) -> None:
    if not path:
        return
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _store_db_path(path: str) -> Path:
    if path:
        return Path(path)
    return StudySettings.from_project_root(find_project_root(Path.cwd())).store_dir / "study.sqlite"


if __name__ == "__main__":
    raise SystemExit(main())
