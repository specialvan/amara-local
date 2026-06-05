"""Command-line entry points for local Amara workflows."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from amara_local.acceptance import build_acceptance_pack, write_acceptance_pack
from amara_local.assets.catalog import (
    attach_asset_thumbnails,
    build_asset_catalog_from_mcp,
    read_asset_catalogs,
)
from amara_local.assets.store import index_asset_catalog, query_asset_store
from amara_local.backends.official_ue58 import build_official_backend_inventory
from amara_local.config import MCP_URL
from amara_local.driver import build_rollback_plan, run_operation_plan
from amara_local.knowledge.ingest import build_ingest_request
from amara_local.knowledge.refs import technique_refs_from_cards
from amara_local.knowledge.retrieve import retrieve_techniques
from amara_local.manifest import RunManifest
from amara_local.mcp_client import MCPClient, READ_ONLY_INVENTORY_TOOLSETS
from amara_local.orchestrate.planner import build_operation_plan
from amara_local.orchestrate.solver import compute_placement
from amara_local.retrieval.hybrid_rank import hybrid_rank_assets


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "acceptance" and args.acceptance_command == "pack":
        summary = _acceptance_pack(args)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if args.command == "catalog" and args.catalog_command == "build":
        records = _catalog_build(args)
        print(json.dumps(records, ensure_ascii=False, indent=2))
        return 0

    if args.command == "catalog" and args.catalog_command == "index":
        summary = _catalog_index(args)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if args.command == "backend" and args.backend_command == "inventory":
        summary = _backend_inventory(args)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if args.command == "retrieve":
        records = _retrieve_assets(args)
        print(json.dumps(records, ensure_ascii=False, indent=2))
        return 0

    if args.command == "kb" and args.kb_command == "ingest":
        request = _kb_ingest(args)
        print(json.dumps(request, ensure_ascii=False, indent=2))
        return 0

    if args.command == "kb" and args.kb_command == "query":
        cards = _kb_query(args)
        print(json.dumps(cards, ensure_ascii=False, indent=2))
        return 0

    if args.command == "shot" and args.shot_command == "plan":
        plan = _shot_plan(args)
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    if args.command == "shot" and args.shot_command == "apply":
        report = _shot_apply(args)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    if args.command == "shot" and args.shot_command == "rollback":
        report = _shot_rollback(args)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    parser.print_help()
    return 2


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="amara-local")
    subparsers = parser.add_subparsers(dest="command")

    acceptance_parser = subparsers.add_parser("acceptance")
    acceptance_subparsers = acceptance_parser.add_subparsers(
        dest="acceptance_command"
    )

    acceptance_pack_parser = acceptance_subparsers.add_parser("pack")
    acceptance_pack_parser.add_argument("--output", required=True)
    acceptance_pack_parser.add_argument("--pytest-result", default="")
    acceptance_pack_parser.add_argument("--coverage-result", default="")
    acceptance_pack_parser.add_argument("--manifest", default="")
    acceptance_pack_parser.add_argument(
        "--screenshot",
        action="append",
        dest="screenshots",
        default=[],
    )
    acceptance_pack_parser.add_argument(
        "--blocker-report",
        action="append",
        dest="blocker_reports",
        default=[],
    )
    acceptance_pack_parser.add_argument("--retrieval-demo", default="")
    acceptance_pack_parser.add_argument("--kb-query", default="")
    acceptance_pack_parser.add_argument("--seed-comparison", default="")
    acceptance_pack_parser.add_argument("--live-execution", action="store_true")

    catalog_parser = subparsers.add_parser("catalog")
    catalog_subparsers = catalog_parser.add_subparsers(dest="catalog_command")

    catalog_build_parser = catalog_subparsers.add_parser("build")
    catalog_build_parser.add_argument("--output", required=True)
    catalog_build_parser.add_argument("--folder", default="/Game")
    catalog_build_parser.add_argument("--type", default="")
    catalog_build_parser.add_argument("--name", default="")
    catalog_build_parser.add_argument("--limit", type=int, default=100)
    catalog_build_parser.add_argument("--no-recursive", action="store_true")
    catalog_build_parser.add_argument("--capture-thumbnails", action="store_true")
    catalog_build_parser.add_argument(
        "--thumbnail-root",
        default="outputs/catalog/thumbnails",
    )
    catalog_build_parser.add_argument("--mcp-url", default=MCP_URL)

    catalog_index_parser = catalog_subparsers.add_parser("index")
    catalog_index_parser.add_argument(
        "--catalog",
        action="append",
        dest="catalog_paths",
        required=True,
    )
    catalog_index_parser.add_argument("--store-db", required=True)
    catalog_index_parser.add_argument(
        "--embedding-provider",
        choices=["local"],
        default="local",
    )

    backend_parser = subparsers.add_parser("backend")
    backend_subparsers = backend_parser.add_subparsers(dest="backend_command")

    backend_inventory_parser = backend_subparsers.add_parser("inventory")
    backend_inventory_parser.add_argument(
        "--backend",
        choices=["official_ue58_mcp"],
        default="official_ue58_mcp",
    )
    backend_inventory_parser.add_argument("--output", required=True)
    backend_inventory_parser.add_argument("--probe-output", required=True)
    backend_inventory_parser.add_argument("--mcp-url", default=MCP_URL)
    backend_inventory_parser.add_argument("--uproject", default="")
    backend_inventory_parser.add_argument("--ue-version", default="5.8")
    backend_inventory_parser.add_argument("--project-is-copy", action="store_true")
    backend_inventory_parser.add_argument("--captured-at", default="")
    backend_inventory_parser.add_argument("--host-os", default="")
    backend_inventory_parser.add_argument("--actor-limit", type=int, default=50)
    backend_inventory_parser.add_argument("--asset-limit", type=int, default=50)
    backend_inventory_parser.add_argument("--include-editor-image", action="store_true")

    retrieve_parser = subparsers.add_parser("retrieve")
    retrieve_parser.add_argument("--query", required=True)
    retrieve_parser.add_argument(
        "--catalog",
        action="append",
        dest="catalog_paths",
        default=[],
    )
    retrieve_parser.add_argument("--store-db", default="")
    retrieve_parser.add_argument("--limit", type=int, default=10)

    kb_parser = subparsers.add_parser("kb")
    kb_subparsers = kb_parser.add_subparsers(dest="kb_command")

    kb_ingest_parser = kb_subparsers.add_parser("ingest")
    kb_ingest_parser.add_argument(
        "--source",
        action="append",
        dest="sources",
        required=True,
    )
    kb_ingest_parser.add_argument("--store-db", required=True)
    kb_ingest_parser.add_argument("--output", required=True)
    kb_ingest_parser.add_argument("--trace-id", default="")
    kb_ingest_parser.add_argument(
        "--embedding-provider",
        choices=["local", "openai"],
        default="local",
    )

    kb_query_parser = kb_subparsers.add_parser("query")
    kb_query_parser.add_argument("--store-db", required=True)
    kb_query_parser.add_argument("--query", required=True)
    kb_query_parser.add_argument("--limit", type=int, default=5)
    kb_query_parser.add_argument("--no-payload", action="store_true")

    shot_parser = subparsers.add_parser("shot")
    shot_subparsers = shot_parser.add_subparsers(dest="shot_command")

    plan_parser = shot_subparsers.add_parser("plan")
    plan_parser.add_argument("--shot-spec", required=True)
    plan_parser.add_argument("--output", required=True)
    plan_parser.add_argument("--anchor", type=_parse_vec3, default=(0.0, 0.0, 0.0))
    plan_parser.add_argument("--seed", type=int, default=None)
    plan_parser.add_argument("--technique-query", default="")
    plan_parser.add_argument("--technique-store-db", default="")
    plan_parser.add_argument("--technique-limit", type=int, default=3)

    apply_parser = shot_subparsers.add_parser("apply")
    apply_parser.add_argument("--plan", required=True)
    apply_parser.add_argument("--output-root", required=True)
    apply_parser.add_argument("--trace-id", required=True)
    apply_parser.add_argument("--execute", action="store_true")
    apply_parser.add_argument("--mcp-url", default=MCP_URL)

    rollback_parser = shot_subparsers.add_parser("rollback")
    rollback_parser.add_argument("--manifest", required=True)
    rollback_parser.add_argument("--output-root", required=True)
    rollback_parser.add_argument("--trace-id", required=True)
    rollback_parser.add_argument("--execute", action="store_true")
    rollback_parser.add_argument("--mcp-url", default=MCP_URL)
    return parser


def _acceptance_pack(args: argparse.Namespace) -> dict[str, Any]:
    pack = build_acceptance_pack(
        pytest_result=args.pytest_result,
        coverage_result=args.coverage_result,
        manifest_path=args.manifest,
        screenshot_paths=[Path(path) for path in args.screenshots],
        blocker_report_paths=[Path(path) for path in args.blocker_reports],
        retrieval_demo_path=args.retrieval_demo,
        kb_query_path=args.kb_query,
        seed_comparison_path=args.seed_comparison,
        live_execution=args.live_execution,
    )
    output_path = write_acceptance_pack(pack, Path(args.output))
    return {
        "output_path": str(output_path),
        "overall_status": pack["summary"]["overall_status"],
        "gate_statuses": {
            gate["gate"]: gate["status"]
            for gate in pack["gates"]
        },
    }


def _catalog_build(args: argparse.Namespace) -> list[dict[str, Any]]:
    mcp_client = MCPClient(args.mcp_url)
    mcp_client.initialize()
    mcp_client.send_initialized()
    mcp_client.load_recommended_toolsets(READ_ONLY_INVENTORY_TOOLSETS)

    records = build_asset_catalog_from_mcp(
        mcp_client,
        folder_path=args.folder,
        name=args.name,
        asset_type=args.type,
        recursive=not args.no_recursive,
        limit=args.limit,
    )
    if args.capture_thumbnails:
        records = attach_asset_thumbnails(
            mcp_client,
            records,
            thumbnail_root=Path(args.thumbnail_root),
        )
    _write_json(Path(args.output), records)
    return records


def _catalog_index(args: argparse.Namespace) -> dict[str, Any]:
    records = read_asset_catalogs(Path(path) for path in args.catalog_paths)
    return index_asset_catalog(
        records,
        store_db=Path(args.store_db),
        embedding_provider=args.embedding_provider,
    )


def _backend_inventory(args: argparse.Namespace) -> dict[str, Any]:
    if args.backend != "official_ue58_mcp":
        raise ValueError(f"unsupported backend: {args.backend}")

    mcp_client = MCPClient(args.mcp_url)
    inventory, probe = build_official_backend_inventory(
        mcp_client=mcp_client,
        mcp_url=args.mcp_url,
        uproject=args.uproject,
        ue_version=args.ue_version,
        project_is_copy=args.project_is_copy,
        captured_at=args.captured_at or None,
        host_os=args.host_os or None,
        read_only_probe_path=str(Path(args.probe_output)),
        actor_limit=args.actor_limit,
        asset_limit=args.asset_limit,
        include_editor_image=args.include_editor_image,
    )
    _write_json(Path(args.output), inventory)
    _write_json(Path(args.probe_output), probe)
    return {
        "backend_id": inventory["backend_id"],
        "inventory_path": str(Path(args.output)),
        "probe_path": str(Path(args.probe_output)),
        "probe_status": inventory["probe"]["status"],
        "mcp_tools": inventory["counts"]["mcp_tools"],
        "evidence_grade": inventory["evidence_grade"],
    }


def _retrieve_assets(args: argparse.Namespace) -> list[dict[str, Any]]:
    if args.store_db:
        return query_asset_store(
            args.query,
            store_db=Path(args.store_db),
            limit=args.limit,
        )
    if not args.catalog_paths:
        raise ValueError("--catalog or --store-db is required")
    records = read_asset_catalogs(Path(path) for path in args.catalog_paths)
    return hybrid_rank_assets(
        args.query,
        records,
        limit=args.limit,
    )


def _kb_ingest(args: argparse.Namespace) -> dict[str, Any]:
    request = build_ingest_request(
        sources=[Path(source) for source in args.sources],
        store_db=Path(args.store_db),
        output_path=Path(args.output),
        trace_id=args.trace_id,
        embedding_provider=args.embedding_provider,
    )
    _write_json(Path(args.output), request)
    return request


def _kb_query(args: argparse.Namespace) -> list[dict[str, Any]]:
    return retrieve_techniques(
        args.query,
        store_db=Path(args.store_db),
        limit=args.limit,
        include_payload=not args.no_payload,
    )


def _shot_plan(args: argparse.Namespace) -> dict[str, Any]:
    shot_spec = _read_json(Path(args.shot_spec))
    shot_spec = _shot_spec_with_technique_refs(shot_spec, args)
    intent = {"placements": shot_spec.get("placements") or []}
    if args.seed is not None:
        intent["seed"] = args.seed
    placement_positions = compute_placement(args.anchor, intent, seed=args.seed)
    plan = build_operation_plan(shot_spec, placement_positions)
    _write_json(Path(args.output), plan)
    return plan


def _shot_spec_with_technique_refs(
    shot_spec: dict[str, Any],
    args: argparse.Namespace,
) -> dict[str, Any]:
    if not args.technique_query:
        return shot_spec
    if not args.technique_store_db:
        raise ValueError("--technique-store-db is required with --technique-query")

    cards = retrieve_techniques(
        args.technique_query,
        store_db=Path(args.technique_store_db),
        limit=args.technique_limit,
        include_payload=False,
    )
    refs = _dedupe_refs(
        [
            *list(shot_spec.get("technique_refs") or []),
            *technique_refs_from_cards(cards),
        ]
    )
    return {**shot_spec, "technique_refs": refs}


def _shot_apply(args: argparse.Namespace) -> dict[str, Any]:
    plan = _read_json(Path(args.plan))
    mcp_client = _execute_client(args)

    return run_operation_plan(
        plan,
        output_root=args.output_root,
        trace_id=args.trace_id,
        execute=args.execute,
        mcp_client=mcp_client,
    )


def _shot_rollback(args: argparse.Namespace) -> dict[str, Any]:
    manifest = RunManifest.from_json(Path(args.manifest))
    plan = build_rollback_plan(manifest)
    mcp_client = _execute_client(args)

    return run_operation_plan(
        plan,
        output_root=args.output_root,
        trace_id=args.trace_id,
        execute=args.execute,
        mcp_client=mcp_client,
    )


def _execute_client(args: argparse.Namespace) -> MCPClient | None:
    mcp_client = None
    if args.execute:
        mcp_client = MCPClient(args.mcp_url)
        mcp_client.initialize()
        mcp_client.send_initialized()
    return mcp_client


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _dedupe_refs(refs: list[Any]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for ref in refs:
        text = str(ref)
        if not text or text in seen:
            continue
        seen.add(text)
        result.append(text)
    return result


def _parse_vec3(value: str) -> tuple[float, float, float]:
    parts = [part.strip() for part in value.split(",")]
    if len(parts) != 3:
        raise argparse.ArgumentTypeError("expected three comma-separated numbers")
    try:
        return (float(parts[0]), float(parts[1]), float(parts[2]))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "expected three comma-separated numbers"
        ) from exc


if __name__ == "__main__":
    raise SystemExit(main())
