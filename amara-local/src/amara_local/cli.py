"""Command-line entry points for local Amara workflows."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from amara_local.acceptance import (
    build_acceptance_pack,
    build_seed_comparison,
    build_v2_escape_hatch_probe_plan,
    build_v2_readiness_pack,
    discover_acceptance_evidence,
    discover_v2_readiness_evidence,
    write_acceptance_pack,
    write_seed_comparison,
    write_v2_readiness_pack,
)
from amara_local.assets.catalog import (
    attach_asset_thumbnails,
    build_asset_catalog_from_mcp,
    read_asset_catalogs,
)
from amara_local.assets.store import index_asset_catalog, query_asset_store
from amara_local.backends.monolith import DEFAULT_ENDPOINT as MONOLITH_ENDPOINT
from amara_local.backends.monolith import build_monolith_preflight_inventory
from amara_local.backends.official_ue58 import build_official_backend_inventory
from amara_local.backends.preflight import ReadOnlyProtocolProbe, probe_tcp_endpoint
from amara_local.backends.risk_registry import (
    build_backend_risk_register,
    risk_only_backend_ids,
    validate_backend_risk_register,
)
from amara_local.backends.router import get_backend
from amara_local.backends.vibeue import DEFAULT_ENDPOINT as VIBEUE_ENDPOINT
from amara_local.backends.vibeue import build_vibeue_preflight_inventory
from amara_local.config import ACTIVE_UE_VERSION_LABEL, MCP_URL, WRITE_SCOPE
from amara_local.config import is_active_ue_version, is_frozen_backup_ue_version
from amara_local.context.gdep import (
    blocked_gdep_context_evidence,
    build_gdep_context_evidence,
    collect_gdep_context_evidence,
)
from amara_local.context.refs import context_refs_from_evidence
from amara_local.context.unreal_api_mcp import (
    blocked_unreal_api_context_evidence,
    build_unreal_api_context_evidence,
)
from amara_local.driver import build_rollback_plan, run_operation_plan
from amara_local.knowledge.ingest import build_ingest_request
from amara_local.knowledge.refs import technique_refs_from_cards
from amara_local.knowledge.retrieve import retrieve_techniques
from amara_local.knowledge.skill_packs import skill_packs_from_cards
from amara_local.manifest import RunManifest
from amara_local.mcp_client import MCPClient, READ_ONLY_INVENTORY_TOOLSETS
from amara_local.orchestrate.planner import build_operation_plan
from amara_local.orchestrate.solver import compute_placement
from amara_local.retrieval.hybrid_rank import hybrid_rank_assets
from amara_local.ue_launcher import DEFAULT_UE58_ROOT, DEFAULT_UE_START_TIMEOUT_SECONDS
from amara_local.ue_launcher import ensure_ue_mcp_running

SIMPLE_VP_INK_TECHNIQUE_REF = "fx.ink_burst@amara_simple_vp#00:00:00"
SIMPLE_VP_CAMERA_TECHNIQUE_REF = "camera.push_in@amara_simple_vp#00:00:10"
SIMPLE_VP_SKILL_PACK_CARD_ID = "vp.ink-impact.camera-push-in.v1"


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "acceptance" and args.acceptance_command == "pack":
        summary = _acceptance_pack(args)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        if args.fail_on_not_ready and summary["overall_status"] != "ready":
            return 1
        return 0

    if args.command == "acceptance" and args.acceptance_command == "seed-compare":
        summary = _acceptance_seed_compare(args)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if args.command == "acceptance" and args.acceptance_command == "v2-readiness":
        summary = _acceptance_v2_readiness(args)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        if args.fail_on_not_ready and summary["overall_status"] != "ready":
            return 1
        return 0

    if (
        args.command == "acceptance"
        and args.acceptance_command == "v2-escape-hatch-probe"
    ):
        summary = _acceptance_v2_escape_hatch_probe(args)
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
        if args.backend == "official_ue58_mcp":
            error = _active_ue58_inventory_target_error(args.ue_version)
            if error:
                print(error, file=sys.stderr)
                return 2
        summary = _backend_inventory(args)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if args.command == "backend" and args.backend_command == "risk-register":
        summary = _backend_risk_register(args)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if args.command == "context" and args.context_command == "collect":
        evidence = _context_collect(args)
        print(json.dumps(evidence, ensure_ascii=False, indent=2))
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

    if args.command == "vp" and args.vp_command == "simple":
        summary = _vp_simple(args)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if args.command == "vp" and args.vp_command == "probe-ue58-mcp":
        summary = _vp_probe_ue58_mcp(args)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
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
    acceptance_pack_parser.add_argument("--evidence-root", default="")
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
    acceptance_pack_parser.add_argument("--plan", default="")
    acceptance_pack_parser.add_argument("--dry-run-report", default="")
    acceptance_pack_parser.add_argument("--seed-comparison", default="")
    acceptance_pack_parser.add_argument("--safety-checklist", default="")
    acceptance_pack_parser.add_argument("--live-execution", action="store_true")
    acceptance_pack_parser.add_argument("--summary-output", default="")
    acceptance_pack_parser.add_argument("--fail-on-not-ready", action="store_true")

    acceptance_seed_compare_parser = acceptance_subparsers.add_parser("seed-compare")
    acceptance_seed_compare_parser.add_argument("--shot-spec", required=True)
    acceptance_seed_compare_parser.add_argument("--output", required=True)
    acceptance_seed_compare_parser.add_argument(
        "--anchor",
        type=_parse_vec3,
        default=(0.0, 0.0, 0.0),
    )
    acceptance_seed_compare_parser.add_argument("--seed", type=int, default=0)
    acceptance_seed_compare_parser.add_argument("--runs", type=int, default=2)

    acceptance_v2_parser = acceptance_subparsers.add_parser("v2-readiness")
    acceptance_v2_parser.add_argument("--output", required=True)
    acceptance_v2_parser.add_argument("--evidence-root", default="")
    acceptance_v2_parser.add_argument(
        "--enabled-backend",
        action="append",
        dest="enabled_backends",
        default=[],
    )
    acceptance_v2_parser.add_argument(
        "--backend-inventory",
        action="append",
        dest="backend_inventories",
        default=[],
    )
    acceptance_v2_parser.add_argument(
        "--planner-evidence",
        action="append",
        dest="planner_evidence",
        default=[],
    )
    acceptance_v2_parser.add_argument(
        "--context-evidence",
        action="append",
        dest="context_evidence",
        default=[],
    )
    acceptance_v2_parser.add_argument(
        "--risk-register",
        action="append",
        dest="risk_registers",
        default=[],
    )
    acceptance_v2_parser.add_argument("--backend-parity-report", default="")
    acceptance_v2_parser.add_argument("--escape-hatch-report", default="")
    acceptance_v2_parser.add_argument("--summary-output", default="")
    acceptance_v2_parser.add_argument("--fail-on-not-ready", action="store_true")

    acceptance_v2_escape_parser = acceptance_subparsers.add_parser(
        "v2-escape-hatch-probe"
    )
    acceptance_v2_escape_parser.add_argument("--output-root", required=True)
    acceptance_v2_escape_parser.add_argument("--trace-id", required=True)
    acceptance_v2_escape_parser.add_argument(
        "--shot-id",
        default="V2_G11_ESCAPE_HATCH_CONTROL",
    )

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
        choices=["official_ue58_mcp", "vibeue", "monolith"],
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
    backend_inventory_parser.add_argument(
        "--community-protocol-probe-fixture",
        default="",
        help=(
            "Local JSON payload for an explicit community backend read-only "
            "protocol probe. No live protocol calls are made."
        ),
    )

    backend_risk_parser = backend_subparsers.add_parser("risk-register")
    backend_risk_parser.add_argument("--output", required=True)
    backend_risk_parser.add_argument("--captured-at", default="")

    context_parser = subparsers.add_parser("context")
    context_subparsers = context_parser.add_subparsers(dest="context_command")

    context_collect_parser = context_subparsers.add_parser("collect")
    context_collect_parser.add_argument(
        "--source",
        choices=["unreal_api_mcp", "gdep"],
        required=True,
    )
    context_collect_parser.add_argument("--query", required=True)
    context_collect_parser.add_argument("--output", required=True)
    context_collect_parser.add_argument("--payload-json", default="")
    context_collect_parser.add_argument("--project-root", default="")
    context_collect_parser.add_argument("--endpoint", default="")
    context_collect_parser.add_argument("--captured-at", default="")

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
    retrieve_parser.add_argument("--output", default="")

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
    kb_query_parser.add_argument("--output", default="")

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
    plan_parser.add_argument(
        "--context-evidence",
        action="append",
        dest="context_evidence",
        default=[],
    )

    apply_parser = shot_subparsers.add_parser("apply")
    apply_parser.add_argument("--plan", required=True)
    apply_parser.add_argument("--output-root", required=True)
    apply_parser.add_argument("--trace-id", required=True)
    apply_parser.add_argument("--execute", action="store_true")
    apply_parser.add_argument("--mcp-url", default=MCP_URL)
    apply_parser.add_argument(
        "--backend",
        choices=["official_ue58_mcp"],
        default="",
    )

    rollback_parser = shot_subparsers.add_parser("rollback")
    rollback_parser.add_argument("--manifest", required=True)
    rollback_parser.add_argument("--output-root", required=True)
    rollback_parser.add_argument("--trace-id", required=True)
    rollback_parser.add_argument("--execute", action="store_true")
    rollback_parser.add_argument("--mcp-url", default=MCP_URL)
    rollback_parser.add_argument(
        "--backend",
        choices=["official_ue58_mcp"],
        default="",
    )

    vp_parser = subparsers.add_parser("vp")
    vp_subparsers = vp_parser.add_subparsers(dest="vp_command")

    simple_vp_parser = vp_subparsers.add_parser("simple")
    simple_vp_parser.add_argument("--output-root", required=True)
    simple_vp_parser.add_argument("--trace-id", required=True)
    simple_vp_parser.add_argument("--shot-id", default="SHOT_AI_SIMPLE_VP_001")
    simple_vp_parser.add_argument("--host-level", default="/Game/Levels/MetaHumanSample")
    simple_vp_parser.add_argument(
        "--source-asset",
        action="append",
        dest="source_assets",
        default=[],
    )
    simple_vp_parser.add_argument("--write-scope", default=WRITE_SCOPE)
    simple_vp_parser.add_argument("--duration-seconds", type=float, default=5.0)
    simple_vp_parser.add_argument("--anchor", type=_parse_vec3, default=(0.0, 0.0, 0.0))
    simple_vp_parser.add_argument("--seed", type=int, default=42117)
    simple_vp_parser.add_argument("--placement-query", default="ink shard")
    simple_vp_parser.add_argument("--placement-relation", default="line")
    simple_vp_parser.add_argument("--placement-target", default="hero")
    simple_vp_parser.add_argument("--placement-spacing-cm", type=float, default=120.0)
    simple_vp_parser.add_argument("--focal-mm", type=float, default=50.0)
    simple_vp_parser.add_argument("--look-at", default="hero")
    simple_vp_parser.add_argument("--intensity", type=float, default=0.8)
    simple_vp_parser.add_argument("--burst", type=int, default=180)
    simple_vp_parser.add_argument("--lifetime", type=float, default=1.2)
    simple_vp_parser.add_argument("--curl", type=float, default=0.5)
    simple_vp_parser.add_argument("--acceptance-pack-output", default="")
    simple_vp_parser.add_argument("--acceptance-summary-output", default="")
    simple_vp_parser.add_argument("--pytest-result", default="")
    simple_vp_parser.add_argument("--coverage-result", default="")
    simple_vp_parser.add_argument("--retrieval-demo", default="")
    simple_vp_parser.add_argument("--kb-query", default="")
    simple_vp_parser.add_argument("--safety-checklist", default="")
    simple_vp_parser.add_argument(
        "--blocker-report",
        action="append",
        dest="blocker_reports",
        default=[],
    )
    simple_vp_parser.add_argument("--execute", action="store_true")
    simple_vp_parser.add_argument("--mcp-url", default=MCP_URL)
    simple_vp_parser.add_argument(
        "--auto-start-ue",
        dest="auto_start_ue",
        action="store_true",
        default=True,
        help="Start UE5.8 automatically before execute when MCP is not reachable.",
    )
    simple_vp_parser.add_argument(
        "--no-auto-start-ue",
        dest="auto_start_ue",
        action="store_false",
        help="Do not start UE5.8 automatically before execute.",
    )
    simple_vp_parser.add_argument("--ue-root", default=DEFAULT_UE58_ROOT)
    simple_vp_parser.add_argument("--uproject", default="")
    simple_vp_parser.add_argument(
        "--ue-start-timeout-seconds",
        type=float,
        default=DEFAULT_UE_START_TIMEOUT_SECONDS,
    )
    simple_vp_parser.add_argument(
        "--backend",
        choices=["official_ue58_mcp"],
        default="official_ue58_mcp",
    )
    simple_vp_parser.add_argument(
        "--asset-mode",
        choices=["blockout", "real"],
        default="blockout",
        help=(
            "Stage/hero asset source mode. 'blockout' uses BasicShapes proxies "
            "(default, locked to V1 dual-captures trace). 'real' uses curated "
            "Fab entries: White Castle scene + Polyart GarretCelShaded hero. "
            "Requires Fab assets imported to /Game/FabImport/."
        ),
    )

    probe_ue58_mcp_parser = vp_subparsers.add_parser(
        "probe-ue58-mcp",
        help=(
            "One-shot read-only probe of a live UE5.8 ModelContextProtocol "
            "endpoint. Boots initialize + tools/list + a tools/load_toolset "
            "for every toolsets the official UE5.8 MCP adaptation guide "
            "considers important, then emits a JSON verdict under "
            "claude-review/docs/v3/. Use this BEFORE running `vp simple "
            "--asset-mode real --execute` so the failure mode is provable."
        ),
    )
    probe_ue58_mcp_parser.add_argument(
        "--output",
        default="outputs/probe/ue58-mcp-inventory.json",
        help="Where to write the full backend inventory JSON.",
    )
    probe_ue58_mcp_parser.add_argument(
        "--probe-output",
        default="outputs/probe/ue58-mcp-probe.json",
        help="Where to write the raw probe JSON (initialize + tools/list).",
    )
    probe_ue58_mcp_parser.add_argument(
        "--summary-output",
        default="",
        help=(
            "Optional compact summary JSON path. When set, the verdict block "
            "is duplicated to this path so it can be embedded in handoff docs "
            "without the full inventory payload."
        ),
    )
    probe_ue58_mcp_parser.add_argument(
        "--mcp-url",
        default=MCP_URL,
        help="UE5.8 ModelContextProtocol endpoint, e.g. http://127.0.0.1:8000/mcp.",
    )
    probe_ue58_mcp_parser.add_argument(
        "--uproject",
        default="",
        help="Absolute .uproject path the UE5.8 editor was launched against.",
    )
    probe_ue58_mcp_parser.add_argument(
        "--ue-version",
        default="5.8",
        help="UE version label; only 5.8 is allowed by the official backend.",
    )
    probe_ue58_mcp_parser.add_argument(
        "--project-is-copy",
        action="store_true",
        help=(
            "Mark the project as an engine-independent copy (default for "
            "freshly-created projects like UE5_8_TSET)."
        ),
    )
    probe_ue58_mcp_parser.add_argument(
        "--actor-limit",
        type=int,
        default=50,
        help="Maximum actors to enumerate during the read-only inventory.",
    )
    probe_ue58_mcp_parser.add_argument(
        "--asset-limit",
        type=int,
        default=50,
        help="Maximum assets to enumerate during the read-only inventory.",
    )
    probe_ue58_mcp_parser.add_argument(
        "--include-editor-image",
        action="store_true",
        help=(
            "Capture one editor viewport screenshot during the probe "
            "(requires the editor viewport to be reachable)."
        ),
    )
    probe_ue58_mcp_parser.add_argument(
        "--expected-toolsets",
        action="append",
        dest="expected_toolsets",
        default=[],
        help=(
            "Repeatable. Names the probe MUST observe in tools/list; "
            "missing any of these flips the verdict to blocked. Defaults to "
            "UE58_MCP_ADAPTATION_TOOLSETS when the list is empty."
        ),
    )
    probe_ue58_mcp_parser.add_argument(
        "--fail-on-blocked",
        action="store_true",
        help=(
            "Exit non-zero when the probe verdict is blocked. Default: "
            "always exit 0 so the JSON can be embedded even on failure."
        ),
    )

    return parser


def _acceptance_pack(args: argparse.Namespace) -> dict[str, Any]:
    discovered = (
        discover_acceptance_evidence(Path(args.evidence_root))
        if args.evidence_root
        else {}
    )
    pack = build_acceptance_pack(
        pytest_result=args.pytest_result,
        coverage_result=args.coverage_result,
        manifest_path=args.manifest or discovered.get("manifest_path"),
        screenshot_paths=(
            [Path(path) for path in args.screenshots]
            or discovered.get("screenshot_paths")
        ),
        blocker_report_paths=(
            [Path(path) for path in args.blocker_reports]
            or discovered.get("blocker_report_paths")
        ),
        retrieval_demo_path=args.retrieval_demo or discovered.get("retrieval_demo_path"),
        kb_query_path=args.kb_query or discovered.get("kb_query_path"),
        plan_path=args.plan or discovered.get("plan_path"),
        dry_run_report_path=(
            args.dry_run_report or discovered.get("dry_run_report_path")
        ),
        seed_comparison_path=(
            args.seed_comparison or discovered.get("seed_comparison_path")
        ),
        safety_checklist_path=(
            args.safety_checklist or discovered.get("safety_checklist_path")
        ),
        live_execution=args.live_execution,
    )
    output_path = write_acceptance_pack(pack, Path(args.output))
    summary = {
        "output_path": str(output_path),
        "overall_status": pack["summary"]["overall_status"],
        "vp_completion": pack["summary"]["vp_completion"],
        "vp_complete": pack["summary"]["vp_complete"],
        "gate_statuses": {
            gate["gate"]: gate["status"]
            for gate in pack["gates"]
        },
        "gate_gaps": {
            gate["gate"]: gate["gap"]
            for gate in pack["gates"]
        },
    }
    if args.evidence_root:
        summary["discovered_evidence"] = _acceptance_discovered_evidence_summary(
            discovered
        )
    if args.summary_output:
        summary["summary_output_path"] = str(Path(args.summary_output))
        _write_json(Path(args.summary_output), summary)
    return summary


def _acceptance_discovered_evidence_summary(discovered: dict[str, Any]) -> dict[str, Any]:
    return {
        "manifest_path": _optional_path(discovered.get("manifest_path")),
        "screenshot_paths": [
            str(path) for path in discovered.get("screenshot_paths") or []
        ],
        "blocker_report_paths": [
            str(path) for path in discovered.get("blocker_report_paths") or []
        ],
        "retrieval_demo_path": _optional_path(discovered.get("retrieval_demo_path")),
        "kb_query_path": _optional_path(discovered.get("kb_query_path")),
        "plan_path": _optional_path(discovered.get("plan_path")),
        "dry_run_report_path": _optional_path(
            discovered.get("dry_run_report_path")
        ),
        "seed_comparison_path": _optional_path(discovered.get("seed_comparison_path")),
        "safety_checklist_path": _optional_path(
            discovered.get("safety_checklist_path")
        ),
    }


def _optional_path(path: Any) -> str:
    return str(path) if path else ""


def _acceptance_seed_compare(args: argparse.Namespace) -> dict[str, Any]:
    shot_spec = _read_json(Path(args.shot_spec))
    comparison = build_seed_comparison(
        shot_spec,
        anchor=args.anchor,
        seed=args.seed,
        run_count=args.runs,
    )
    output_path = write_seed_comparison(comparison, Path(args.output))
    return {
        "output_path": str(output_path),
        "status": comparison["status"],
        "seed": comparison["seed"],
        "run_count": comparison["run_count"],
        "operation_plan_match": comparison["matching"]["operation_plan"],
        "placement_match": comparison["matching"]["placements"],
    }


def _acceptance_v2_readiness(args: argparse.Namespace) -> dict[str, Any]:
    discovered = (
        discover_v2_readiness_evidence(Path(args.evidence_root))
        if args.evidence_root
        else {
            "backend_inventory_paths": [],
            "backend_parity_report_path": None,
            "escape_hatch_report_path": None,
            "planner_evidence_paths": [],
            "context_evidence_paths": [],
            "risk_register_paths": [],
        }
    )
    backend_inventory_paths = [
        *list(discovered["backend_inventory_paths"]),
        *[Path(path) for path in args.backend_inventories],
    ]
    backend_parity_report_path = (
        args.backend_parity_report
        or discovered["backend_parity_report_path"]
    )
    escape_hatch_report_path = (
        args.escape_hatch_report
        or discovered["escape_hatch_report_path"]
    )
    planner_evidence_paths = [
        *list(discovered["planner_evidence_paths"]),
        *[Path(path) for path in args.planner_evidence],
    ]
    context_evidence_paths = [
        *list(discovered["context_evidence_paths"]),
        *[Path(path) for path in args.context_evidence],
    ]
    risk_register_paths = [
        *list(discovered["risk_register_paths"]),
        *[Path(path) for path in args.risk_registers],
    ]
    pack = build_v2_readiness_pack(
        backend_inventory_paths=backend_inventory_paths,
        backend_parity_report_path=backend_parity_report_path,
        escape_hatch_report_path=escape_hatch_report_path,
        enabled_backend_ids=args.enabled_backends,
        planner_evidence_paths=planner_evidence_paths,
        context_evidence_paths=context_evidence_paths,
        risk_register_paths=risk_register_paths,
    )
    output_path = write_v2_readiness_pack(pack, Path(args.output))
    summary = {
        "output_path": str(output_path),
        "overall_status": pack["summary"]["overall_status"],
        "enabled_backend_ids": list(pack["evidence"]["enabled_backend_ids"]),
        "r3_evidence": dict(pack["evidence"]["r3"].get("summary") or {}),
        "gate_statuses": {
            gate["gate"]: gate["status"]
            for gate in pack["gates"]
        },
        "gate_gaps": {
            gate["gate"]: gate["gap"]
            for gate in pack["gates"]
        },
    }
    if args.evidence_root:
        summary["discovered_evidence"] = _v2_discovered_evidence_summary(
            discovered
        )
    if risk_register_paths:
        summary["risk_evidence"] = dict(pack["evidence"]["risk"]["summary"])
    if pack["summary"].get("policy_gaps"):
        summary["policy_gaps"] = list(pack["summary"]["policy_gaps"])
    if args.summary_output:
        summary["summary_output_path"] = str(Path(args.summary_output))
        _write_json(Path(args.summary_output), summary)
    return summary


def _acceptance_v2_escape_hatch_probe(args: argparse.Namespace) -> dict[str, Any]:
    report = run_operation_plan(
        build_v2_escape_hatch_probe_plan(shot_id=args.shot_id),
        output_root=Path(args.output_root),
        trace_id=args.trace_id,
        execute=True,
        mcp_client=object(),
    )
    return {
        "trace_id": report["trace_id"],
        "status": report["status"],
        "report_path": str(Path(args.output_root) / args.trace_id / "report.json"),
        "blocker_path": str(report["blocker_path"]),
        "approval_request_path": str(report.get("approval_request_path") or ""),
        "blockers": list(report["blockers"]),
    }


def _v2_discovered_evidence_summary(discovered: dict[str, Any]) -> dict[str, Any]:
    return {
        "backend_inventory_paths": [
            str(path) for path in discovered["backend_inventory_paths"]
        ],
        "backend_parity_report_path": (
            str(discovered["backend_parity_report_path"])
            if discovered["backend_parity_report_path"] is not None
            else ""
        ),
        "escape_hatch_report_path": (
            str(discovered["escape_hatch_report_path"])
            if discovered["escape_hatch_report_path"] is not None
            else ""
        ),
        "planner_evidence_paths": [
            str(path) for path in discovered["planner_evidence_paths"]
        ],
        "context_evidence_paths": [
            str(path) for path in discovered["context_evidence_paths"]
        ],
        "risk_register_paths": [
            str(path) for path in discovered["risk_register_paths"]
        ],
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
    if args.backend == "official_ue58_mcp":
        _assert_active_ue58_inventory_target(args.ue_version)
        if args.community_protocol_probe_fixture:
            raise ValueError(
                "--community-protocol-probe-fixture is only supported for "
                "community backend preflight"
            )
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
    elif args.backend == "vibeue":
        inventory, probe = build_vibeue_preflight_inventory(
            endpoint=_community_backend_endpoint(args, VIBEUE_ENDPOINT),
            uproject=args.uproject,
            ue_version=args.ue_version,
            project_is_copy=args.project_is_copy,
            captured_at=args.captured_at or None,
            host_os=args.host_os or None,
            read_only_probe_path=str(Path(args.probe_output)),
            tcp_probe=probe_tcp_endpoint,
            read_only_probe=_community_protocol_probe_fixture(args),
        )
    elif args.backend == "monolith":
        inventory, probe = build_monolith_preflight_inventory(
            endpoint=_community_backend_endpoint(args, MONOLITH_ENDPOINT),
            uproject=args.uproject,
            ue_version=args.ue_version,
            project_is_copy=args.project_is_copy,
            captured_at=args.captured_at or None,
            host_os=args.host_os or None,
            read_only_probe_path=str(Path(args.probe_output)),
            tcp_probe=probe_tcp_endpoint,
            read_only_probe=_community_protocol_probe_fixture(args),
        )
    else:
        raise ValueError(f"unsupported backend: {args.backend}")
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


def _assert_active_ue58_inventory_target(ue_version: str) -> None:
    error = _active_ue58_inventory_target_error(ue_version)
    if error:
        raise ValueError(error)


def _vp_probe_ue58_mcp(args: argparse.Namespace) -> dict[str, Any]:
    """Run a one-shot read-only probe against a live UE5.8 MCP endpoint.

    Wraps :func:`build_official_backend_inventory` with a vp-friendly verdict so
    the user can answer "is the UE5.8 editor actually exposing MCP right now?"
    in one command. Output JSON contains the full backend inventory plus a
    compact ``verdict`` block that downstream docs (handoff, V3 review, ops
    dashboard) can embed without dragging the whole payload around.
    """

    expected_toolsets = (
        list(args.expected_toolsets)
        if args.expected_toolsets
        else list(READ_ONLY_INVENTORY_TOOLSETS)
    )
    expected_toolsets_set = set(expected_toolsets)

    inventory: dict[str, Any]
    probe: dict[str, Any]
    error: str | None = None
    try:
        mcp_client = MCPClient(args.mcp_url)
        inventory, probe = build_official_backend_inventory(
            mcp_client=mcp_client,
            mcp_url=args.mcp_url,
            uproject=args.uproject,
            ue_version=args.ue_version,
            project_is_copy=args.project_is_copy,
            captured_at=None,
            host_os=None,
            read_only_probe_path=str(Path(args.probe_output)),
            actor_limit=args.actor_limit,
            asset_limit=args.asset_limit,
            include_editor_image=args.include_editor_image,
        )
    except Exception as exc:  # noqa: BLE001 - surfaced as blocker evidence.
        error = str(exc)
        inventory = {
            "schema_version": "1.1",
            "backend_id": "official_ue58_mcp",
            "probe": {
                "status": "blocked",
                "error": error,
            },
        }
        probe = {
            "backend_id": "official_ue58_mcp",
            "endpoint": args.mcp_url,
            "error": error,
        }

    verdict = _ue58_probe_verdict(
        inventory=inventory,
        probe=probe,
        expected_toolsets=expected_toolsets_set,
        probe_error=error,
    )
    inventory["verdict"] = verdict

    _write_json(Path(args.output), inventory)
    _write_json(Path(args.probe_output), probe)

    read_only_inventory = (
        probe.get("read_only_inventory", {})
        if isinstance(probe, dict)
        else {}
    )
    actors = (
        read_only_inventory.get("actors", {})
        if isinstance(read_only_inventory, dict)
        else {}
    )
    assets = (
        read_only_inventory.get("assets", {})
        if isinstance(read_only_inventory, dict)
        else {}
    )

    summary = {
        "verdict": verdict["status"],
        "verdict_reasons": list(verdict["reasons"]),
        "missing_toolsets": list(verdict["missing_toolsets"]),
        "observed_toolsets": list(verdict["observed_toolsets"]),
        "mcp_tools": inventory.get("counts", {}).get("mcp_tools", 0),
        "actor_count": actors.get("count", 0) if isinstance(actors, dict) else 0,
        "asset_count": assets.get("count", 0) if isinstance(assets, dict) else 0,
        "session_id": probe.get("session_id"),
        "endpoint": args.mcp_url,
        "uproject": args.uproject,
        "inventory_path": str(Path(args.output)),
        "probe_path": str(Path(args.probe_output)),
    }
    if args.summary_output:
        _write_json(Path(args.summary_output), summary)
        summary["summary_output_path"] = str(Path(args.summary_output))
    summary["expected_toolsets"] = sorted(expected_toolsets_set)
    summary["fail_on_blocked"] = bool(args.fail_on_blocked)
    if args.fail_on_blocked and verdict["status"] != "ready":
        raise SystemExit(2)
    return summary


def _ue58_probe_verdict(
    *,
    inventory: dict[str, Any],
    probe: dict[str, Any],
    expected_toolsets: set[str],
    probe_error: str | None,
) -> dict[str, Any]:
    """Reduce a backend inventory into a single vp-friendly status."""

    if probe_error:
        return {
            "status": "blocked",
            "reasons": [f"probe failed: {probe_error}"],
            "missing_toolsets": sorted(expected_toolsets),
            "observed_toolsets": [],
        }

    probe_status = (
        inventory.get("probe", {}).get("status") if isinstance(inventory, dict) else None
    )
    observed_toolsets = {
        toolset.get("name")
        for toolset in probe.get("toolsets", [])
        if isinstance(toolset, dict) and isinstance(toolset.get("name"), str)
    }
    missing_toolsets = sorted(expected_toolsets - observed_toolsets)
    reasons: list[str] = []
    status = "ready"
    if probe_status and probe_status != "read_only_passed":
        status = "blocked"
        reasons.append(f"probe status is {probe_status!r}, not read_only_passed")
    if not probe.get("session_id"):
        status = "blocked"
        reasons.append("missing MCP session id from initialize")
    if missing_toolsets:
        status = "blocked"
        reasons.append(
            "missing expected toolsets: " + ", ".join(missing_toolsets)
        )
    mcp_tool_count = inventory.get("counts", {}).get("mcp_tools", 0)
    if not isinstance(mcp_tool_count, int) or mcp_tool_count <= 0:
        status = "blocked"
        reasons.append("tools/list returned zero callable MCP tools")

    if not reasons:
        reasons.append(
            "initialize succeeded, session id present, all expected toolsets "
            "discoverable, tools/list returned callable tools"
        )
    return {
        "status": status,
        "reasons": reasons,
        "missing_toolsets": missing_toolsets,
        "observed_toolsets": sorted(observed_toolsets),
    }


def _active_ue58_inventory_target_error(ue_version: str) -> str | None:
    if is_active_ue_version(ue_version):
        return None
    if is_frozen_backup_ue_version(ue_version):
        return (
            "UE5.7 is frozen backup/reference only; active plugin development "
            f"targets {ACTIVE_UE_VERSION_LABEL}."
        )
    return (
        f"unsupported active UE version for official_ue58_mcp: {ue_version}. "
        f"Active plugin development targets {ACTIVE_UE_VERSION_LABEL}."
    )


def _backend_risk_register(args: argparse.Namespace) -> dict[str, Any]:
    register = build_backend_risk_register(
        captured_at=args.captured_at,
    )
    _write_json(Path(args.output), register)
    return {
        "register_path": str(Path(args.output)),
        "risk_only_backend_ids": risk_only_backend_ids(register),
        "invalid_entries": validate_backend_risk_register(register),
    }


def _community_backend_endpoint(args: argparse.Namespace, default: str) -> str:
    return default if args.mcp_url == MCP_URL else args.mcp_url


def _community_protocol_probe_fixture(
    args: argparse.Namespace,
) -> ReadOnlyProtocolProbe | None:
    fixture_path = getattr(args, "community_protocol_probe_fixture", "")
    if not fixture_path:
        return None
    fixture = Path(fixture_path)
    payload = _read_json(fixture)
    if not isinstance(payload, dict):
        raise ValueError("--community-protocol-probe-fixture must contain a JSON object")
    payload = dict(payload)
    manifest_path_text = str(payload.get("manifest_path") or "")
    manifest_path = Path(manifest_path_text)
    if manifest_path_text.strip() and not manifest_path.is_absolute():
        payload["manifest_path"] = str(fixture.parent / manifest_path)

    def read_only_probe(endpoint: str) -> dict[str, Any]:
        return {
            **payload,
            "endpoint": endpoint,
            "fixture_path": str(Path(fixture_path)),
        }

    return read_only_probe


def _context_collect(args: argparse.Namespace) -> dict[str, Any]:
    payload = _read_json(Path(args.payload_json)) if args.payload_json else None
    captured_at = args.captured_at or None

    if args.source == "unreal_api_mcp":
        evidence = (
            build_unreal_api_context_evidence(
                query=args.query,
                payload=payload,
                endpoint=args.endpoint,
                captured_at=captured_at,
            )
            if payload
            else blocked_unreal_api_context_evidence(
                query=args.query,
                blocker=(
                    "unreal_api_mcp context payload is required when no live "
                    "probe is configured"
                ),
                endpoint=args.endpoint,
                captured_at=captured_at,
            )
        )
    elif args.source == "gdep":
        if payload:
            evidence = build_gdep_context_evidence(
                query=args.query,
                payload=payload,
                endpoint=args.endpoint,
                captured_at=captured_at,
            )
        elif args.project_root:
            evidence = collect_gdep_context_evidence(
                query=args.query,
                project_root=Path(args.project_root),
                endpoint=args.endpoint,
                captured_at=captured_at,
            )
        else:
            evidence = blocked_gdep_context_evidence(
                query=args.query,
                blocker=(
                    "gdep context payload is required when no live probe is configured"
                ),
                endpoint=args.endpoint,
                captured_at=captured_at,
            )
    else:
        raise ValueError(f"unsupported context source: {args.source}")

    _write_json(Path(args.output), evidence)
    return evidence


def _retrieve_assets(args: argparse.Namespace) -> list[dict[str, Any]]:
    if args.store_db:
        records = query_asset_store(
            args.query,
            store_db=Path(args.store_db),
            limit=args.limit,
        )
        if args.output:
            _write_json(Path(args.output), records)
        return records
    if not args.catalog_paths:
        raise ValueError("--catalog or --store-db is required")
    records = read_asset_catalogs(Path(path) for path in args.catalog_paths)
    ranked = hybrid_rank_assets(
        args.query,
        records,
        limit=args.limit,
    )
    if args.output:
        _write_json(Path(args.output), ranked)
    return ranked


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
    cards = retrieve_techniques(
        args.query,
        store_db=Path(args.store_db),
        limit=args.limit,
        include_payload=not args.no_payload,
    )
    if args.output:
        _write_json(Path(args.output), cards)
    return cards


def _shot_plan(args: argparse.Namespace) -> dict[str, Any]:
    shot_spec = _read_json(Path(args.shot_spec))
    shot_spec = _shot_spec_with_technique_refs(shot_spec, args)
    shot_spec = _shot_spec_with_context_refs(shot_spec, args)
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
        include_payload=True,
    )
    refs = _dedupe_refs(
        [
            *list(shot_spec.get("technique_refs") or []),
            *technique_refs_from_cards(cards),
        ]
    )
    skill_packs = _dedupe_skill_packs(
        [
            *list(shot_spec.get("skill_packs") or []),
            *skill_packs_from_cards(
                cards,
                retrieval_query=args.technique_query,
            ),
        ]
    )
    return {**shot_spec, "technique_refs": refs, "skill_packs": skill_packs}


def _shot_spec_with_context_refs(
    shot_spec: dict[str, Any],
    args: argparse.Namespace,
) -> dict[str, Any]:
    paths = [Path(path) for path in getattr(args, "context_evidence", [])]
    if not paths:
        return shot_spec
    evidence = [_read_json(path) for path in paths]
    context_refs = _dedupe_context_refs(
        [
            *list(shot_spec.get("context_refs") or []),
            *context_refs_from_evidence(
                evidence,
                evidence_paths=[str(path) for path in paths],
            ),
        ]
    )
    return {**shot_spec, "context_refs": context_refs}


def _shot_apply(args: argparse.Namespace) -> dict[str, Any]:
    plan = _read_json(Path(args.plan))
    mcp_client = _execute_client(args)
    backend_preview = _backend_preview(args, plan)

    return run_operation_plan(
        plan,
        output_root=args.output_root,
        trace_id=args.trace_id,
        execute=args.execute,
        mcp_client=mcp_client,
        backend_preview=backend_preview,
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


def _vp_simple(args: argparse.Namespace) -> dict[str, Any]:
    shot_spec = _simple_vp_shot_spec(args)
    placement_positions = compute_placement(
        args.anchor,
        {"placements": shot_spec["placements"], "seed": args.seed},
        seed=args.seed,
    )
    plan = build_operation_plan(shot_spec, placement_positions)

    trace_dir = Path(args.output_root) / args.trace_id
    shot_spec_path = trace_dir / "shot_spec.json"
    seed_comparison_path = trace_dir / "seed_compare.json"
    _write_json(shot_spec_path, shot_spec)
    write_seed_comparison(
        build_seed_comparison(
            shot_spec,
            anchor=args.anchor,
            seed=args.seed,
        ),
        seed_comparison_path,
    )

    backend_preview = _backend_preview(args, plan)
    dry_run_report_path = _vp_simple_dry_run_preflight_report(
        args=args,
        plan=plan,
        backend_preview=backend_preview,
        shot_spec_path=shot_spec_path,
        seed_comparison_path=seed_comparison_path,
    )

    ue_launch = _ensure_ue_for_simple_vp_execute(args)
    mcp_client = _execute_client(args)
    report = run_operation_plan(
        plan,
        output_root=args.output_root,
        trace_id=args.trace_id,
        execute=args.execute,
        mcp_client=mcp_client,
        backend_preview=backend_preview,
    )
    report_path = trace_dir / "report.json"
    report["workflow"] = "amara_local.simple_virtual_production"
    report["shot_spec_path"] = str(shot_spec_path)
    report["seed_comparison_path"] = str(seed_comparison_path)
    if ue_launch is not None:
        report["ue_launch"] = ue_launch
    _write_json(report_path, report)
    acceptance_summary = _vp_simple_acceptance_summary(
        args=args,
        report=report,
        plan_path=Path(report["plan_path"]),
        report_path=report_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_comparison_path,
    )
    operation_kinds = [
        str(operation.get("kind") or "")
        for operation in report.get("operations") or []
        if isinstance(operation, dict)
    ]
    summary_dry_run_report_path = (
        dry_run_report_path
        if dry_run_report_path is not None
        else (report_path if not args.execute else None)
    )
    summary = {
        "workflow": "amara_local.simple_virtual_production",
        "status": report["status"],
        "execute": report["execute"],
        "backend_id": (
            report.get("backend_preview", {}).get("backend_id")
            if isinstance(report.get("backend_preview"), dict)
            else ""
        ),
        "shot_id": shot_spec["shot_id"],
        "shot_spec_path": str(shot_spec_path),
        "plan_path": str(report["plan_path"]),
        "report_path": str(report_path),
        "dry_run_report_path": (
            str(summary_dry_run_report_path)
            if summary_dry_run_report_path is not None
            else ""
        ),
        "manifest_path": str(report["manifest_path"]),
        "seed_comparison_path": str(seed_comparison_path),
        "screenshots": list(report["screenshots"]),
        "blockers": list(report["blockers"]),
        "operation_kinds": operation_kinds,
    }
    if ue_launch is not None:
        summary["ue_launch"] = ue_launch
    if acceptance_summary is not None:
        summary["acceptance"] = acceptance_summary
    return summary


def _ensure_ue_for_simple_vp_execute(args: argparse.Namespace) -> dict[str, Any] | None:
    if not args.execute:
        return None
    if not getattr(args, "auto_start_ue", False):
        return {
            "enabled": False,
            "status": "disabled",
            "started": False,
            "ready": False,
            "mcp_url": args.mcp_url,
        }
    return ensure_ue_mcp_running(
        mcp_url=args.mcp_url,
        ue_root=args.ue_root,
        uproject=args.uproject,
        timeout_seconds=args.ue_start_timeout_seconds,
    )


def _vp_simple_dry_run_preflight_report(
    *,
    args: argparse.Namespace,
    plan: dict[str, Any],
    backend_preview: dict[str, Any] | None,
    shot_spec_path: Path,
    seed_comparison_path: Path,
) -> Path | None:
    if not args.execute or not args.acceptance_pack_output:
        return None

    dry_run_trace_id = f"{args.trace_id}-dry-run"
    dry_run_report = run_operation_plan(
        plan,
        output_root=args.output_root,
        trace_id=dry_run_trace_id,
        execute=False,
        backend_preview=backend_preview,
    )
    dry_run_report_path = Path(args.output_root) / dry_run_trace_id / "report.json"
    dry_run_report["workflow"] = "amara_local.simple_virtual_production"
    dry_run_report["shot_spec_path"] = str(shot_spec_path)
    dry_run_report["seed_comparison_path"] = str(seed_comparison_path)
    _write_json(dry_run_report_path, dry_run_report)
    return dry_run_report_path


def _vp_simple_acceptance_summary(
    *,
    args: argparse.Namespace,
    report: dict[str, Any],
    plan_path: Path,
    report_path: Path,
    dry_run_report_path: Path | None,
    seed_comparison_path: Path,
) -> dict[str, Any] | None:
    if not args.acceptance_pack_output:
        return None

    manifest_path = Path(report["manifest_path"]) if args.execute else None
    pack = build_acceptance_pack(
        pytest_result=args.pytest_result,
        coverage_result=args.coverage_result,
        manifest_path=manifest_path,
        screenshot_paths=[Path(path) for path in report.get("screenshots") or []],
        blocker_report_paths=[Path(path) for path in args.blocker_reports],
        retrieval_demo_path=args.retrieval_demo or None,
        kb_query_path=args.kb_query or None,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path or report_path,
        seed_comparison_path=seed_comparison_path,
        safety_checklist_path=args.safety_checklist or None,
        live_execution=args.execute,
    )
    output_path = write_acceptance_pack(
        pack,
        Path(args.acceptance_pack_output),
    )
    summary = {
        "output_path": str(output_path),
        "overall_status": pack["summary"]["overall_status"],
        "vp_completion": pack["summary"]["vp_completion"],
        "vp_complete": pack["summary"]["vp_complete"],
        "gate_statuses": {
            gate["gate"]: gate["status"]
            for gate in pack["gates"]
        },
        "gate_gaps": {
            gate["gate"]: gate["gap"]
            for gate in pack["gates"]
        },
    }
    if args.acceptance_summary_output:
        summary["summary_output_path"] = str(Path(args.acceptance_summary_output))
        _write_json(Path(args.acceptance_summary_output), summary)
    return summary


def _simple_vp_shot_spec(args: argparse.Namespace) -> dict[str, Any]:
    return {
        "shot_id": args.shot_id,
        "duration_seconds": args.duration_seconds,
        "host_level": args.host_level,
        "write_scope": _write_scope_value(args.write_scope),
        "anchor": [float(args.anchor[0]), float(args.anchor[1]), float(args.anchor[2])],
        "source_assets": list(args.source_assets),
        "technique_refs": [
            SIMPLE_VP_INK_TECHNIQUE_REF,
            SIMPLE_VP_CAMERA_TECHNIQUE_REF,
        ],
        "skill_packs": [
            {
                "pack_id": "study.vp.ink-impact.camera-push-in.v1",
                "load_mode": "bundled_simple_vp",
                "loader": "amara_local.vp.simple",
                "card_id": SIMPLE_VP_SKILL_PACK_CARD_ID,
                "title": "Simple VP ink impact with push-in camera",
                "technique_ref": SIMPLE_VP_INK_TECHNIQUE_REF,
                "technique_tags": [
                    "fx.ink_burst",
                    "camera.push_in",
                    "ue.niagara",
                ],
                "template_candidates": [
                    "niagara.ink_impact",
                    "camera.push_in",
                ],
                "backend_capabilities": ["niagara", "sequencer"],
                "backend_candidates": ["official_ue58_mcp"],
                "tools": ["UE5.8", "Niagara", "Sequencer"],
                "executable_confidence": "high",
                "provenance": {
                    "kind": "study.technique_card",
                    "card_id": SIMPLE_VP_SKILL_PACK_CARD_ID,
                    "source": {
                        "path": (
                            "docs/opus-research/"
                            "2026-06-19-handoff-ue58-simple-vp-preflight.md"
                        ),
                        "kind": "implementation_handoff",
                        "time_range": "00:00:00-00:00:10",
                    },
                    "technique_ref": SIMPLE_VP_INK_TECHNIQUE_REF,
                    "review_status": "implementation_verified",
                },
            }
        ],
        "placements": [
            {
                "asset_query": args.placement_query,
                "relation": args.placement_relation,
                "target": args.placement_target,
                "spacing_cm": args.placement_spacing_cm,
                "snap": "floor",
                "seed": args.seed,
            }
        ],
        "camera": {
            "type": "push_in",
            "focal_mm": args.focal_mm,
            "look_at": args.look_at,
        },
        "fx": {
            "template": "niagara.ink_impact",
            "params": {
                "intensity": args.intensity,
                "burst": args.burst,
                "lifetime": args.lifetime,
                "curl": args.curl,
            },
        },
        "requires_human_review": ["composition", "fx_readability"],
        "asset_mode": getattr(args, "asset_mode", "blockout"),
    }


def _write_scope_value(value: str) -> str:
    return value if value.endswith("/") else f"{value}/"


def _execute_client(args: argparse.Namespace) -> MCPClient | None:
    mcp_client = None
    if args.execute:
        backend_name = getattr(args, "backend", "")
        if backend_name:
            backend = get_backend(
                backend_name,
                mcp_url=args.mcp_url,
                client_factory=MCPClient,
            )
            backend.initialize()
            return backend
        mcp_client = MCPClient(args.mcp_url)
        mcp_client.initialize()
        mcp_client.send_initialized()
    return mcp_client


def _backend_preview(
    args: argparse.Namespace,
    plan: dict[str, Any],
) -> dict[str, Any] | None:
    backend_name = getattr(args, "backend", "")
    if not backend_name:
        return None

    backend = get_backend(
        backend_name,
        mcp_url=args.mcp_url,
        client_factory=MCPClient,
    )
    calls = []
    errors = []
    for operation in plan.get("operations") or []:
        try:
            backend_calls = backend.compile(operation)
        except ValueError as exc:
            errors.append(
                {
                    "kind": str(operation.get("kind", "")),
                    "error": str(exc),
                }
            )
            continue
        for backend_call in backend_calls:
            calls.append(
                {
                    "kind": operation.get("kind", ""),
                    "tool": backend_call.tool,
                    "arguments": backend_call.arguments,
                    "safety_class": backend_call.safety_class.value,
                }
            )
    preview = {
        "backend_id": backend.backend_id,
        "mode": "dry_run_compile",
        "calls": calls,
    }
    if errors:
        preview["errors"] = errors
    return preview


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


def _dedupe_skill_packs(packs: list[Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for pack in packs:
        if not isinstance(pack, dict):
            continue
        pack_id = str(pack.get("pack_id") or pack.get("card_id") or "")
        key = pack_id or json.dumps(pack, ensure_ascii=False, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        result.append(pack)
    return result


def _dedupe_context_refs(refs: list[Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for ref in refs:
        if not isinstance(ref, dict):
            continue
        key = "|".join(
            [
                str(ref.get("source_id") or ""),
                str(ref.get("query") or ""),
                str(ref.get("evidence_path") or ""),
            ]
        )
        if key in seen:
            continue
        seen.add(key)
        result.append(ref)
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
