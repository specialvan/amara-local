"""Lightweight engineering-file inspection."""

from __future__ import annotations

import gzip
import json
import re
import shutil
import zlib
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class ProjectFileInspection:
    path: Path
    project_type: str
    tools: list[str]
    status: str
    metadata: dict[str, object] = field(default_factory=dict)
    blocker: str = ""


def inspect_project_file(path: str | Path, *, hython_available: bool | None = None) -> ProjectFileInspection:
    project_path = Path(path)
    suffix = project_path.suffix.lower()
    if suffix == ".uproject":
        return _inspect_uproject(project_path)
    if suffix in {".usd", ".usda", ".usdc"}:
        return _inspect_usd(project_path)
    if suffix in {".hip", ".hiplc", ".hipnc", ".hda"}:
        return _inspect_houdini(project_path, hython_available=hython_available)
    if suffix == ".liquigen":
        return _inspect_liquigen(project_path)
    return ProjectFileInspection(
        path=project_path,
        project_type="unknown",
        tools=[],
        status="blocked",
        blocker=f"unsupported project file type: {suffix}",
    )


def _inspect_uproject(path: Path) -> ProjectFileInspection:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    modules = [item.get("Name", "") for item in payload.get("Modules", []) if isinstance(item, dict)]
    plugins_enabled = [
        item.get("Name", "")
        for item in payload.get("Plugins", [])
        if isinstance(item, dict) and bool(item.get("Enabled"))
    ]
    local_manifest = _scan_ue_project_manifest(path.parent, enabled_plugins=[name for name in plugins_enabled if name])
    return ProjectFileInspection(
        path=path,
        project_type="ue_project",
        tools=["UE5"],
        status="done",
        metadata={
            "engine_association": payload.get("EngineAssociation", ""),
            "file_version": payload.get("FileVersion"),
            "modules": [name for name in modules if name],
            "plugins_enabled": [name for name in plugins_enabled if name],
            **local_manifest,
        },
    )


def _scan_ue_project_manifest(
    project_dir: Path,
    *,
    limit: int = 200,
    enabled_plugins: list[str] | None = None,
) -> dict[str, object]:
    config_files = _relative_files(project_dir / "Config", project_dir, {".ini"}, limit=limit)
    plugin_descriptors = _relative_files(project_dir / "Plugins", project_dir, {".uplugin"}, limit=limit)
    asset_reference_roots = _ue_asset_reference_roots(
        project_dir,
        plugin_descriptors,
        enabled_plugins=enabled_plugins or [],
    )
    source_rule_files = _source_rule_files(project_dir, limit=limit)
    source_code_files = _source_code_files(project_dir, limit=limit)
    ue_asset_paths = _ue_content_asset_files(project_dir, plugin_descriptors)
    config_summary = _summarize_ini_configs(project_dir, config_files)
    config_script_references = _config_script_references(
        config_summary["sections"],
        config_summary["entries"],
    )
    config_asset_references = _config_asset_references(
        config_summary["entries"],
        reference_roots=asset_reference_roots,
    )
    source_code_details = _summarize_source_code_files(
        project_dir,
        source_code_files,
        reference_roots=asset_reference_roots,
    )
    ue_asset_sample_paths = _sample_ue_asset_paths(ue_asset_paths, limit=limit)
    ue_assets = [
        {
            "relative_path": relative_path,
            "type": "map" if Path(relative_path).suffix.lower() == ".umap" else "asset",
            "inferred_type": _infer_ue_asset_type(relative_path),
        }
        for relative_path in ue_asset_sample_paths
    ]
    asset_summary = {
        "asset": sum(1 for path in ue_asset_paths if Path(path).suffix.lower() == ".uasset"),
        "map": sum(1 for path in ue_asset_paths if Path(path).suffix.lower() == ".umap"),
    }
    return {
        "config_files": config_files,
        "plugin_descriptors": plugin_descriptors,
        "plugin_descriptor_details": _summarize_plugin_descriptors(project_dir, plugin_descriptors),
        "asset_reference_roots": asset_reference_roots,
        "source_rule_files": source_rule_files,
        "source_rule_details": _summarize_source_rule_files(project_dir, source_rule_files),
        "source_code_files": source_code_files,
        "source_code_details": source_code_details,
        "source_asset_type_summary": _source_asset_type_summary(source_code_details),
        "source_script_module_summary": _script_module_summary_from_source_details(source_code_details),
        "source_script_domain_summary": _script_domain_summary_from_source_details(source_code_details),
        "config_summary": config_summary,
        "map_references": _map_references(config_summary["entries"], reference_roots=asset_reference_roots),
        "config_asset_references": config_asset_references,
        "config_asset_type_summary": _config_asset_type_summary(config_asset_references),
        "config_script_references": config_script_references,
        "config_script_module_summary": _script_module_summary(config_script_references),
        "config_script_domain_summary": _script_domain_summary(config_script_references),
        "ue_assets": ue_assets,
        "ue_assets_count": len(ue_asset_paths),
        "ue_assets_limit": limit,
        "ue_assets_truncated": len(ue_asset_paths) > limit,
        "ue_assets_sample_strategy": "sorted_prefix_with_type_representatives",
        "asset_summary": asset_summary,
        "ue_asset_type_summary": _ue_asset_type_summary(ue_asset_paths),
        **_ue_asset_content_origin_summaries(ue_asset_paths),
    }


def _source_rule_files(project_dir: Path, *, limit: int | None) -> list[str]:
    files = [
        path.relative_to(project_dir).as_posix()
        for source_dir in _ue_source_roots(project_dir)
        for path in sorted(item for item in source_dir.rglob("*.cs") if item.is_file())
        if path.name.endswith((".Build.cs", ".Target.cs"))
    ]
    files = sorted(_dedupe_strings(files))
    return files[:limit] if limit is not None else files


def _summarize_source_rule_files(project_dir: Path, source_rule_files: list[str]) -> list[dict[str, object]]:
    details: list[dict[str, object]] = []
    for relative_file in source_rule_files:
        path = project_dir / relative_file
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        if path.name.endswith(".Build.cs"):
            details.append(_summarize_build_rule(relative_file, text))
        elif path.name.endswith(".Target.cs"):
            details.append(_summarize_target_rule(relative_file, text))
    return details


def _summarize_build_rule(relative_file: str, text: str) -> dict[str, object]:
    return {
        "relative_path": relative_file,
        "rule_type": "module",
        "module_name": _first_regex_group(text, r"class\s+(\w+)\s*:\s*ModuleRules"),
        "public_dependencies": _rule_string_array(text, "PublicDependencyModuleNames"),
        "private_dependencies": _rule_string_array(text, "PrivateDependencyModuleNames"),
        "dynamic_dependencies": _rule_string_array(text, "DynamicallyLoadedModuleNames"),
    }


def _summarize_target_rule(relative_file: str, text: str) -> dict[str, object]:
    return {
        "relative_path": relative_file,
        "rule_type": "target",
        "target_name": _first_regex_group(text, r"class\s+(\w+)\s*:\s*TargetRules"),
        "target_type": _first_regex_group(text, r"Type\s*=\s*TargetType\.(\w+)"),
        "extra_modules": _rule_string_array(text, "ExtraModuleNames"),
    }


def _source_code_files(project_dir: Path, *, limit: int | None) -> list[str]:
    suffixes = {".cpp", ".cc", ".cxx", ".h", ".hpp", ".inl"}
    files = [
        path.relative_to(project_dir).as_posix()
        for source_dir in _ue_source_roots(project_dir)
        for path in sorted(item for item in source_dir.rglob("*") if item.is_file())
        if path.suffix.lower() in suffixes
    ]
    files = sorted(_dedupe_strings(files))
    return files[:limit] if limit is not None else files


def _ue_source_roots(project_dir: Path) -> list[Path]:
    roots: list[Path] = []
    project_source = project_dir / "Source"
    if project_source.exists():
        roots.append(project_source)
    plugins_dir = project_dir / "Plugins"
    if plugins_dir.exists():
        roots.extend(
            path
            for path in sorted(plugins_dir.rglob("Source"))
            if path.is_dir()
        )
    return roots


def _summarize_source_code_files(
    project_dir: Path,
    source_code_files: list[str],
    *,
    reference_roots: list[str],
) -> list[dict[str, object]]:
    details: list[dict[str, object]] = []
    for relative_file in source_code_files:
        path = project_dir / relative_file
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        asset_references = _ue_asset_references(text, reference_roots=reference_roots)
        script_references = _ue_script_references(text)
        detail: dict[str, object] = {
            "relative_path": relative_file,
            "api_mentions": _source_api_mentions(text),
            "asset_references": asset_references,
        }
        asset_reference_details = _asset_reference_details(asset_references)
        if asset_reference_details:
            detail["asset_reference_details"] = asset_reference_details
        script_reference_details = _script_reference_details(script_references)
        if script_reference_details:
            detail["script_references"] = script_references
            detail["script_reference_details"] = script_reference_details
        parameter_signals = _source_parameter_signals(text)
        if parameter_signals:
            detail["parameter_signals"] = parameter_signals
        details.append(detail)
    return details


def _source_api_mentions(text: str) -> list[str]:
    api_tokens = [
        "UNiagaraFunctionLibrary",
        "UNiagaraComponent",
        "UNiagaraSystem",
        "UNiagaraEmitter",
        "UMaterialInstanceDynamic",
        "UMaterialInterface",
        "UMaterialParameterCollection",
        "CreateDynamicMaterialInstance",
        "SetScalarParameterValue",
        "SetVectorParameterValue",
        "SetTextureParameterValue",
        "UStaticMesh",
        "USkeletalMesh",
        "UBlueprint",
        "UUserWidget",
    ]
    return [token for token in api_tokens if token in text]


def _game_asset_references(text: str) -> list[str]:
    return _ue_asset_references(text, reference_roots=["Game"])


def _ue_asset_references(text: str, *, reference_roots: list[str]) -> list[str]:
    roots = [root for root in reference_roots if re.fullmatch(r"[A-Za-z0-9_]+", root)]
    if not roots:
        return []
    root_pattern = "|".join(re.escape(root) for root in roots)
    return _dedupe_strings(re.findall(rf"/(?:{root_pattern})/[A-Za-z0-9_./-]+", text))


def _ue_script_references(text: str) -> list[str]:
    return _dedupe_strings(re.findall(r"/Script/[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)?", text))


def _script_reference_details(references: list[str]) -> list[dict[str, str]]:
    details: list[dict[str, str]] = []
    for reference in references:
        module, symbol = _script_reference_parts(reference)
        details.append({"reference": reference, "module": module, "symbol": symbol})
    return details


def _script_reference_parts(reference: str) -> tuple[str, str]:
    match = re.fullmatch(r"/Script/([A-Za-z0-9_]+)(?:\.([A-Za-z0-9_]+))?", reference)
    if not match:
        return "", ""
    return match.group(1), match.group(2) or ""


def _asset_reference_details(references: list[str]) -> list[dict[str, str]]:
    return [
        {
            "reference": reference,
            "inferred_type": _infer_ue_asset_type(reference),
        }
        for reference in references
    ]


_PARAMETER_SIGNAL_APIS = (
    "SetScalarParameterValue",
    "SetVectorParameterValue",
    "SetTextureParameterValue",
    "SetFloatParameter",
    "SetVectorParameter",
    "SetColorParameter",
    "SetBoolParameter",
    "SetIntParameter",
    "SetNiagaraVariableFloat",
    "SetNiagaraVariableBool",
    "SetNiagaraVariableInt32",
    "SetNiagaraVariableVec2",
    "SetNiagaraVariableVec3",
    "SetNiagaraVariableVec4",
    "SetNiagaraVariableLinearColor",
    "SetNiagaraVariableQuat",
    "SetNiagaraVariableObject",
    "SetVariableFloat",
    "SetVariableBool",
    "SetVariableInt",
    "SetVariableInt32",
    "SetVariableVec2",
    "SetVariableVec3",
    "SetVariableVec4",
    "SetVariableLinearColor",
    "SetVariableQuat",
    "SetVariableObject",
)


def _source_parameter_signals(text: str, *, limit: int = 80) -> list[dict[str, str]]:
    signals: list[dict[str, str]] = []
    api_pattern = "|".join(re.escape(api) for api in _PARAMETER_SIGNAL_APIS)
    pattern = re.compile(rf"\b({api_pattern})\s*\(")
    for match in pattern.finditer(text):
        arguments_text = _balanced_call_arguments(text, match.end() - 1)
        if arguments_text is None:
            continue
        arguments = _split_top_level_arguments(arguments_text)
        if len(arguments) < 2:
            continue
        name = _argument_string_literal(arguments[0])
        if not name:
            continue
        value = _redact_config_value(name, _compact_expression(arguments[1]))
        signals.append({"api": match.group(1), "name": name, "value": value})
        if len(signals) >= limit:
            break
    return signals


def _balanced_call_arguments(text: str, open_paren_index: int) -> str | None:
    if open_paren_index >= len(text) or text[open_paren_index] != "(":
        return None
    depth = 1
    quote: str | None = None
    escaped = False
    start = open_paren_index + 1
    for index in range(start, len(text)):
        char = text[index]
        if quote:
            if escaped:
                escaped = False
                continue
            if char == "\\":
                escaped = True
                continue
            if char == quote:
                quote = None
            continue
        if char in {"'", '"'}:
            quote = char
            continue
        if char == "(":
            depth += 1
            continue
        if char == ")":
            depth -= 1
            if depth == 0:
                return text[start:index]
    return None


def _split_top_level_arguments(arguments_text: str) -> list[str]:
    arguments: list[str] = []
    quote: str | None = None
    escaped = False
    depth = 0
    start = 0
    pairs = {"(": ")", "[": "]", "{": "}"}
    closing = set(pairs.values())
    for index, char in enumerate(arguments_text):
        if quote:
            if escaped:
                escaped = False
                continue
            if char == "\\":
                escaped = True
                continue
            if char == quote:
                quote = None
            continue
        if char in {"'", '"'}:
            quote = char
            continue
        if char in pairs:
            depth += 1
            continue
        if char in closing and depth > 0:
            depth -= 1
            continue
        if char == "," and depth == 0:
            arguments.append(arguments_text[start:index].strip())
            start = index + 1
    tail = arguments_text[start:].strip()
    if tail:
        arguments.append(tail)
    return arguments


def _argument_string_literal(argument: str) -> str:
    strings = _quoted_strings(argument)
    return strings[0] if strings else ""


def _compact_expression(value: str, *, limit: int = 120) -> str:
    compact = " ".join(value.strip().rstrip(";").split())
    return compact[:limit]


def _rule_string_array(text: str, collection_name: str) -> list[str]:
    values: list[str] = []
    pattern = re.compile(rf"{re.escape(collection_name)}\s*\.\s*AddRange\s*\((.*?)\)", re.DOTALL)
    for match in pattern.finditer(text):
        values.extend(_quoted_strings(match.group(1)))
    single_pattern = re.compile(rf"{re.escape(collection_name)}\s*\.\s*Add\s*\(\s*\"([^\"]+)\"\s*\)")
    values.extend(match.group(1) for match in single_pattern.finditer(text))
    return _dedupe_strings(values)


def _quoted_strings(value: str) -> list[str]:
    return [match.group(1) for match in re.finditer(r"\"([^\"]+)\"", value)]


def _first_regex_group(text: str, pattern: str) -> str:
    match = re.search(pattern, text)
    return match.group(1) if match else ""


def _dedupe_strings(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result


def _summarize_plugin_descriptors(project_dir: Path, plugin_descriptors: list[str]) -> list[dict[str, object]]:
    details: list[dict[str, object]] = []
    for relative_file in plugin_descriptors:
        path = project_dir / relative_file
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            details.append({"relative_path": relative_file, "status": "invalid_json", "error": exc.msg})
            continue
        if not isinstance(payload, dict):
            details.append({"relative_path": relative_file, "status": "non_object"})
            continue
        details.append(
            {
                "relative_path": relative_file,
                "friendly_name": _json_string(payload.get("FriendlyName")),
                "version_name": _json_string(payload.get("VersionName")),
                "category": _json_string(payload.get("Category")),
                "can_contain_content": bool(payload.get("CanContainContent")),
                "enabled_by_default": bool(payload.get("EnabledByDefault")),
                "modules": _plugin_descriptor_modules(payload),
                "plugins_enabled": _plugin_descriptor_enabled_plugins(payload),
            }
        )
    return details


def _plugin_descriptor_modules(payload: dict[str, object]) -> list[dict[str, str]]:
    modules = payload.get("Modules", [])
    if not isinstance(modules, list):
        return []
    summary: list[dict[str, str]] = []
    for item in modules:
        if not isinstance(item, dict):
            continue
        name = _json_string(item.get("Name"))
        if not name:
            continue
        summary.append(
            {
                "name": name,
                "type": _json_string(item.get("Type")),
                "loading_phase": _json_string(item.get("LoadingPhase")),
            }
        )
    return summary


def _plugin_descriptor_enabled_plugins(payload: dict[str, object]) -> list[str]:
    plugins = payload.get("Plugins", [])
    if not isinstance(plugins, list):
        return []
    names: list[str] = []
    for item in plugins:
        if isinstance(item, dict) and bool(item.get("Enabled")):
            name = _json_string(item.get("Name"))
            if name:
                names.append(name)
    return names


def _json_string(value: object) -> str:
    return value if isinstance(value, str) else ""


def _relative_files(root: Path, project_dir: Path, suffixes: set[str], *, limit: int | None) -> list[str]:
    if not root.exists():
        return []
    files = [
        path.relative_to(project_dir).as_posix()
        for path in sorted(item for item in root.rglob("*") if item.is_file())
        if path.suffix.lower() in suffixes
    ]
    return files[:limit] if limit is not None else files


def _ue_content_asset_files(project_dir: Path, plugin_descriptors: list[str]) -> list[str]:
    content_roots = [project_dir / "Content"]
    plugins_dir = project_dir / "Plugins"
    if plugins_dir.exists():
        content_roots.extend(path for path in sorted(plugins_dir.rglob("Content")) if path.is_dir())
    content_roots.extend((project_dir / descriptor).parent / "Content" for descriptor in plugin_descriptors)
    files: list[str] = []
    seen_roots: set[Path] = set()
    for content_root in content_roots:
        if content_root in seen_roots:
            continue
        seen_roots.add(content_root)
        files.extend(_relative_files(content_root, project_dir, {".uasset", ".umap"}, limit=None))
    return sorted(_dedupe_strings(files))


def _ue_asset_reference_roots(
    project_dir: Path,
    plugin_descriptors: list[str],
    *,
    enabled_plugins: list[str],
) -> list[str]:
    plugin_roots: set[str] = set()
    plugin_roots.update(enabled_plugins)
    for descriptor in plugin_descriptors:
        descriptor_path = Path(descriptor)
        if descriptor_path.stem:
            plugin_roots.add(descriptor_path.stem)
    plugins_dir = project_dir / "Plugins"
    if plugins_dir.exists():
        for content_dir in sorted(path for path in plugins_dir.rglob("Content") if path.is_dir()):
            plugin_dir = content_dir.parent
            if plugin_dir.name:
                plugin_roots.add(plugin_dir.name)
    safe_plugin_roots = sorted(
        root
        for root in plugin_roots
        if root not in {"Game", "Engine"} and re.fullmatch(r"[A-Za-z0-9_]+", root)
    )
    return ["Game", "Engine", *safe_plugin_roots]


def _summarize_ini_configs(
    project_dir: Path,
    config_files: list[str],
    *,
    entry_limit: int = 120,
    value_limit: int = 240,
) -> dict[str, object]:
    entries: list[dict[str, str]] = []
    sections: list[dict[str, str]] = []
    entries_count = 0
    current_section = ""
    for relative_file in config_files:
        path = project_dir / relative_file
        current_section = ""
        for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if not line or line.startswith(("#", ";")):
                continue
            if line.startswith("[") and line.endswith("]"):
                current_section = line[1:-1].strip()
                sections.append({"file": relative_file, "section": current_section})
                continue
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            entry = {
                "file": relative_file,
                "section": current_section,
                "key": key.strip(),
                "value": _redact_config_value(key.strip(), value.strip()[:value_limit]),
            }
            entries_count += 1
            if len(entries) < entry_limit:
                entries.append(entry)
    return {
        "files_count": len(config_files),
        "sections_count": len(sections),
        "sections": sections[:entry_limit],
        "entries_count": entries_count,
        "entries_limit": entry_limit,
        "entries_truncated": entries_count > entry_limit,
        "entries": entries,
    }


def _map_references(entries: list[dict[str, str]], *, reference_roots: list[str]) -> list[dict[str, str]]:
    references: list[dict[str, str]] = []
    for entry in entries:
        key = entry["key"].lower().lstrip("+-")
        if "map" in key or any(
            _infer_ue_asset_type(reference) == "map"
            for reference in _ue_asset_references(entry["value"], reference_roots=reference_roots)
        ):
            references.append(entry)
    return references


def _config_asset_references(
    entries: list[dict[str, str]],
    *,
    reference_roots: list[str],
) -> list[dict[str, str]]:
    references: list[dict[str, str]] = []
    seen: set[tuple[str, str, str, str]] = set()
    for entry in entries:
        for reference in _ue_asset_references(entry["value"], reference_roots=reference_roots):
            key = (entry["file"], entry["section"], entry["key"], reference)
            if key in seen:
                continue
            seen.add(key)
            references.append(
                {
                    **entry,
                    "reference": reference,
                    "inferred_type": _infer_ue_asset_type(reference),
                }
            )
    return references


def _config_script_references(
    sections: list[dict[str, str]],
    entries: list[dict[str, str]],
) -> list[dict[str, str]]:
    references: list[dict[str, str]] = []
    seen: set[tuple[str, str, str, str, str]] = set()
    for section in sections:
        for reference in _ue_script_references(section["section"]):
            module, symbol = _script_reference_parts(reference)
            key = ("section", section["file"], section["section"], "", reference)
            if key in seen:
                continue
            seen.add(key)
            references.append(
                {
                    "file": section["file"],
                    "section": section["section"],
                    "reference": reference,
                    "module": module,
                    "symbol": symbol,
                    "context": "section",
                }
            )
    for entry in entries:
        for reference in _ue_script_references(entry["value"]):
            module, symbol = _script_reference_parts(reference)
            key = ("value", entry["file"], entry["section"], entry["key"], reference)
            if key in seen:
                continue
            seen.add(key)
            references.append(
                {
                    **entry,
                    "reference": reference,
                    "module": module,
                    "symbol": symbol,
                    "context": "value",
                }
            )
    return references


def _config_asset_type_summary(references: list[dict[str, str]]) -> dict[str, int]:
    counts = Counter(_infer_ue_asset_type(reference["reference"]) for reference in references)
    return {asset_type: counts[asset_type] for asset_type in sorted(counts)}


def _script_module_summary(references: list[dict[str, str]]) -> dict[str, int]:
    counts = Counter(reference["module"] for reference in references if reference.get("module"))
    return {module: counts[module] for module in sorted(counts)}


def _script_domain_summary(references: list[dict[str, str]]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for reference in references:
        domain = _script_reference_domain(reference.get("module", ""), reference.get("symbol", ""))
        if domain:
            counts[domain] += 1
    return {domain: counts[domain] for domain in sorted(counts)}


def _script_module_summary_from_source_details(details: list[dict[str, object]]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for detail in details:
        script_reference_details = detail.get("script_reference_details", [])
        if not isinstance(script_reference_details, list):
            continue
        for reference_detail in script_reference_details:
            if not isinstance(reference_detail, dict):
                continue
            module = reference_detail.get("module")
            if isinstance(module, str) and module:
                counts[module] += 1
    return {module: counts[module] for module in sorted(counts)}


def _script_domain_summary_from_source_details(details: list[dict[str, object]]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for detail in details:
        script_reference_details = detail.get("script_reference_details", [])
        if not isinstance(script_reference_details, list):
            continue
        for reference_detail in script_reference_details:
            if not isinstance(reference_detail, dict):
                continue
            module = reference_detail.get("module")
            symbol = reference_detail.get("symbol")
            if not isinstance(module, str) or not isinstance(symbol, str):
                continue
            domain = _script_reference_domain(module, symbol)
            if domain:
                counts[domain] += 1
    return {domain: counts[domain] for domain in sorted(counts)}


def _script_reference_domain(module: str, symbol: str) -> str:
    text = f"{module}.{symbol}".lower().replace("_", "")
    if "niagara" in text:
        return "niagara"
    if "material" in text:
        return "material"
    if "skeletalmesh" in text:
        return "skeletal_mesh"
    if "staticmesh" in text:
        return "static_mesh"
    if "blueprint" in text:
        return "blueprint"
    if "texture" in text:
        return "texture"
    if "pcg" in text:
        return "pcg"
    if "audio" in text or "sound" in text:
        return "audio"
    return ""


def _source_asset_type_summary(details: list[dict[str, object]]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for detail in details:
        asset_reference_details = detail.get("asset_reference_details", [])
        if isinstance(asset_reference_details, list) and asset_reference_details:
            for reference_detail in asset_reference_details:
                if not isinstance(reference_detail, dict):
                    continue
                inferred_type = reference_detail.get("inferred_type")
                if isinstance(inferred_type, str):
                    counts[inferred_type] += 1
                    continue
                reference = reference_detail.get("reference")
                if isinstance(reference, str):
                    counts[_infer_ue_asset_type(reference)] += 1
            continue
        asset_references = detail.get("asset_references", [])
        if not isinstance(asset_references, list):
            continue
        counts.update(_infer_ue_asset_type(reference) for reference in asset_references if isinstance(reference, str))
    return {asset_type: counts[asset_type] for asset_type in sorted(counts)}


def _ue_asset_type_summary(relative_paths: list[str]) -> dict[str, int]:
    counts = Counter(_infer_ue_asset_type(relative_path) for relative_path in relative_paths)
    return {asset_type: counts[asset_type] for asset_type in sorted(counts)}


def _ue_asset_content_origin_summaries(relative_paths: list[str]) -> dict[str, object]:
    content_sources: Counter[str] = Counter()
    plugin_names: Counter[str] = Counter()
    types_by_content_source: dict[str, Counter[str]] = {}
    types_by_plugin_name: dict[str, Counter[str]] = {}
    for relative_path in relative_paths:
        content_source, plugin_name = _ue_asset_content_origin(relative_path)
        inferred_type = _infer_ue_asset_type(relative_path)
        content_sources[content_source] += 1
        types_by_content_source.setdefault(content_source, Counter())[inferred_type] += 1
        if content_source == "plugin" and plugin_name:
            plugin_names[plugin_name] += 1
            types_by_plugin_name.setdefault(plugin_name, Counter())[inferred_type] += 1
    return {
        "ue_asset_content_source_summary": _sorted_counter(content_sources),
        "ue_asset_plugin_name_summary": _sorted_counter(plugin_names),
        "ue_asset_type_by_content_source": _sorted_nested_counters(types_by_content_source),
        "ue_asset_type_by_plugin_name": _sorted_nested_counters(types_by_plugin_name),
    }


def _ue_asset_content_origin(relative_path: str) -> tuple[str, str]:
    parts = relative_path.replace("\\", "/").split("/")
    if len(parts) >= 4 and parts[0] == "Plugins" and parts[2] == "Content":
        return "plugin", parts[1]
    if parts and parts[0] == "Content":
        return "project", ""
    return "unknown", ""


def _sorted_counter(counts: Counter[str]) -> dict[str, int]:
    return {key: counts[key] for key in sorted(counts)}


def _sorted_nested_counters(counts_by_key: dict[str, Counter[str]]) -> dict[str, dict[str, int]]:
    return {key: _sorted_counter(counts_by_key[key]) for key in sorted(counts_by_key)}


def _sample_ue_asset_paths(relative_paths: list[str], *, limit: int) -> list[str]:
    sample = list(relative_paths[:limit])
    if len(relative_paths) <= limit or limit <= 0:
        return sample

    sampled_types = {_infer_ue_asset_type(relative_path) for relative_path in sample}
    representatives_by_type: dict[str, str] = {}
    for relative_path in relative_paths:
        asset_type = _infer_ue_asset_type(relative_path)
        representatives_by_type.setdefault(asset_type, relative_path)

    missing_representatives = [
        representative
        for asset_type, representative in sorted(representatives_by_type.items())
        if asset_type not in sampled_types
    ]
    if not missing_representatives:
        return sample

    sample_set = set(sample)
    protected_paths = set(missing_representatives)
    for representative in missing_representatives:
        if representative in sample_set:
            continue
        if len(sample) >= limit:
            removable_index = next(
                (index for index in range(len(sample) - 1, -1, -1) if sample[index] not in protected_paths),
                len(sample) - 1,
            )
            sample_set.remove(sample.pop(removable_index))
        sample.append(representative)
        sample_set.add(representative)
    return sample


def _infer_ue_asset_type(relative_path: str) -> str:
    path = Path(relative_path)
    suffix = path.suffix.lower()
    if suffix == ".umap":
        return "map"

    name = path.stem.lower()
    normalized_path = path.as_posix().lower()
    if "/maps/" in normalized_path or "/map/" in normalized_path:
        return "map"
    if name.startswith("ne_"):
        return "niagara_emitter"
    # Specific Niagara prefixes must be checked before the generic
    # ns_/"niagara"-in-path fallback below: in conventional UE projects these
    # script/collection assets live under a Content/Niagara/ folder, so the
    # path-based fallback would otherwise shadow them into niagara_system.
    if name.startswith(("nm_", "nms_")):
        return "niagara_module_script"
    if name.startswith("npc_"):
        return "niagara_parameter_collection"
    if name.startswith("ndi_"):
        return "niagara_dynamic_input_script"
    if name.startswith(("nfs_", "nfn_")):
        return "niagara_function_script"
    if name.startswith("ns_") or ("niagara" in normalized_path and "emitter" not in normalized_path):
        return "niagara_system"
    if name.startswith("pcg_") or "/pcg/" in normalized_path or "pcg" in name:
        return "pcg_graph"
    if name.startswith("mpc_"):
        return "material_parameter_collection"
    if name.startswith("mi_"):
        return "material_instance"
    if name.startswith("mf_"):
        return "material_function"
    if name.startswith("m_") or "/materials/" in normalized_path or "/material/" in normalized_path:
        return "material"
    if name.startswith("bp_") or "/blueprints/" in normalized_path or "/blueprint/" in normalized_path:
        return "blueprint"
    if name.startswith("t_") or "/textures/" in normalized_path or "/texture/" in normalized_path:
        return "texture"
    if name.startswith("sm_"):
        return "static_mesh"
    if name.startswith("sk_"):
        return "skeletal_mesh"
    if "/audio/" in normalized_path or "sound" in normalized_path or "wav" in normalized_path:
        return "audio"
    return "asset"


def _redact_config_value(key: str, value: str) -> str:
    sensitive_terms = ("token", "secret", "password", "credential", "api_key", "apikey")
    normalized_key = key.lower().lstrip("+-")
    if any(term in normalized_key for term in sensitive_terms):
        return "<redacted>"
    return value


def _inspect_usd(path: Path) -> ProjectFileInspection:
    header = path.read_text(encoding="utf-8", errors="replace")[:1000]
    return ProjectFileInspection(
        path=path,
        project_type="usd",
        tools=["USD"],
        status="done",
        metadata={"header": header},
    )


def _inspect_houdini(path: Path, *, hython_available: bool | None) -> ProjectFileInspection:
    has_hython = shutil.which("hython") is not None if hython_available is None else hython_available
    if not has_hython:
        metadata = _houdini_best_effort_metadata(
            path,
            hython_available=has_hython,
            hython_status="unavailable",
            trusted_node_graph_blocker="hython_unavailable",
        )
        return ProjectFileInspection(
            path=path,
            project_type="houdini",
            tools=["Houdini"],
            status="blocked",
            metadata=metadata,
            blocker="hython is required for trustworthy Houdini .hip/.hda node graph extraction",
        )
    metadata = _houdini_best_effort_metadata(
        path,
        hython_available=has_hython,
        hython_status="available_unimplemented",
        trusted_node_graph_blocker="hython_integration_unimplemented",
    )
    return ProjectFileInspection(
        path=path,
        project_type="houdini",
        tools=["Houdini"],
        status="blocked",
        metadata=metadata,
        blocker="hython integration is not implemented in the lightweight inspector",
    )


def _houdini_best_effort_metadata(
    path: Path,
    *,
    hython_available: bool,
    hython_status: str,
    trusted_node_graph_blocker: str,
    max_scan_bytes: int = 2_000_000,
    max_decode_bytes: int = 20_000_000,
) -> dict[str, object]:
    file_size = path.stat().st_size
    with path.open("rb") as handle:
        data = handle.read(max_scan_bytes)
    strings = _best_effort_strings(data)
    decoded_payloads: list[dict[str, object]] = []
    for offset, decoded_data in _gzip_decoded_houdini_payloads(
        path,
        data,
        file_size=file_size,
        max_decode_bytes=max_decode_bytes,
    ):
        decoded_strings = _best_effort_strings(decoded_data)
        strings = _dedupe_strings(strings + decoded_strings)
        decoded_payloads.append(
            {
                "decoder": "gzip",
                "offset": offset,
                "bytes": len(decoded_data),
                "strings_count": len(decoded_strings),
            }
        )
    return {
        "file_size": file_size,
        "hython_available": hython_available,
        "hython_status": hython_status,
        "trusted_node_graph_available": False,
        "trusted_node_graph_blocker": trusted_node_graph_blocker,
        "inspection_confidence": "low",
        "best_effort_confidence": "low",
        "best_effort_bytes_scanned": len(data),
        "best_effort_truncated": file_size > len(data),
        "best_effort_decoded_payloads": decoded_payloads,
        "best_effort_strings_count": len(strings),
        "best_effort_strings": strings[:80],
    }


def _gzip_decoded_houdini_payloads(
    path: Path,
    data: bytes,
    *,
    file_size: int,
    max_decode_bytes: int,
    max_payloads: int = 4,
) -> list[tuple[int, bytes]]:
    if file_size <= max_decode_bytes and file_size > len(data):
        data = path.read_bytes()
    payloads: list[tuple[int, bytes]] = []
    for match in re.finditer(rb"\x1f\x8b", data):
        decoded = _decode_gzip_member(data[match.start() :], max_decode_bytes=max_decode_bytes)
        if decoded is None:
            continue
        payloads.append((match.start(), decoded))
        if len(payloads) >= max_payloads:
            break
    return payloads


def _decode_gzip_member(data: bytes, *, max_decode_bytes: int) -> bytes | None:
    try:
        decoded = gzip.decompress(data)
    except (EOFError, OSError):
        try:
            decompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
            decoded = decompressor.decompress(data, max_decode_bytes + 1)
            decoded += decompressor.flush()
        except zlib.error:
            return None
    if len(decoded) > max_decode_bytes:
        return None
    return decoded


def _inspect_liquigen(path: Path) -> ProjectFileInspection:
    data = path.read_bytes()
    strings = _printable_strings(data)
    metadata: dict[str, object] = {
        "file_size": path.stat().st_size,
        "strings": strings[:100],
    }
    if "app_id" in strings:
        app_id_index = strings.index("app_id")
        if app_id_index + 1 < len(strings):
            metadata["app_id"] = strings[app_id_index + 1]
    if "app_version" in strings:
        version_index = strings.index("app_version")
        if version_index + 1 < len(strings):
            metadata["app_version"] = strings[version_index + 1]
    return ProjectFileInspection(
        path=path,
        project_type="liquigen",
        tools=["LiquiGen"],
        status="done",
        metadata=metadata,
    )


def _printable_strings(data: bytes) -> list[str]:
    matches = re.findall(rb"[\x20-\x7E]{3,80}", data)
    return [match.decode("ascii", errors="ignore") for match in matches]


def _best_effort_strings(data: bytes) -> list[str]:
    strings = _printable_strings(data)
    tokens = [
        token
        for value in strings
        for token in re.findall(r"[A-Za-z_][A-Za-z0-9_./:-]{2,80}", value)
    ]
    return _dedupe_strings(strings + tokens)
