#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Validate the governed external source and component blueprint catalog."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
VERSION = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
SCHEMA_VERSIONS = {"1.0"}
CATALOG_LICENSES = {"AGPL-3.0-only"}
DECISIONS = {"DIRECT_ASSET", "PRINCIPLE_ONLY", "ADAPTER_REQUIRED", "DO_NOT_USE"}
RISKS = {"low", "medium", "high"}
REVIEW_STATUSES = {"verified-primary-source", "conditional"}
LICENSE_SCOPES = {"repository", "repository-with-notices", "directory-specific", "restricted-custom"}
CATEGORIES = {"primitive", "content", "data", "diagram", "furniture", "creative"}
NODE_TYPES = {"text", "media", "metric", "table", "chart", "diagram", "group", "shape", "creative"}


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"File not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def string_list(value: Any) -> bool:
    return isinstance(value, list) and bool(value) and all(nonempty(item) for item in value)


def github_url(value: Any) -> bool:
    if not nonempty(value):
        return False
    parsed = urlparse(value)
    return parsed.scheme == "https" and parsed.netloc.lower() == "github.com" and bool(parsed.path.strip("/"))


def validate_catalog(payload: Any) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(payload, dict):
        return {"valid": False, "errors": ["Catalog root must be an object"], "warnings": []}

    schema_version = payload.get("schemaVersion")
    if schema_version not in SCHEMA_VERSIONS:
        errors.append(f"schemaVersion must be one of {sorted(SCHEMA_VERSIONS)}")
    if payload.get("catalogLicense") not in CATALOG_LICENSES:
        errors.append(f"catalogLicense must be one of {sorted(CATALOG_LICENSES)}")

    catalog = payload.get("catalog")
    if not isinstance(catalog, dict):
        catalog = {}
        errors.append("catalog must be an object")
    catalog_id = catalog.get("id")
    if not nonempty(catalog_id) or not SLUG.fullmatch(catalog_id):
        errors.append("catalog.id must be a lowercase semantic slug")
    catalog_version = catalog.get("version")
    if not nonempty(catalog_version) or not VERSION.fullmatch(catalog_version):
        errors.append("catalog.version must use semantic version form")
    try:
        date.fromisoformat(catalog.get("reviewedAt"))
    except (TypeError, ValueError):
        errors.append("catalog.reviewedAt must use YYYY-MM-DD")
    if not nonempty(catalog.get("policy")):
        errors.append("catalog.policy is required")

    sources = payload.get("sources")
    if not isinstance(sources, list) or not sources:
        sources = []
        errors.append("sources must be a non-empty array")

    source_ids: set[str] = set()
    source_decisions: dict[str, str] = {}
    for index, source in enumerate(sources):
        label = f"sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{label} must be an object")
            continue
        source_id = source.get("id")
        if not nonempty(source_id) or not SLUG.fullmatch(source_id):
            errors.append(f"{label}.id must be a lowercase semantic slug")
        else:
            if source_id in source_ids:
                errors.append(f"Duplicate source id: {source_id}")
            source_ids.add(source_id)
            label = f"source {source_id}"
        for field in ("name", "license", "htmlStrategy", "pptxStrategy"):
            if not nonempty(source.get(field)):
                errors.append(f"{label}.{field} is required")
        for field in ("repository", "licenseUrl"):
            if not github_url(source.get(field)):
                errors.append(f"{label}.{field} must be an HTTPS GitHub URL")
        if source.get("licenseScope") not in LICENSE_SCOPES:
            errors.append(f"{label}.licenseScope must be one of {sorted(LICENSE_SCOPES)}")
        if source.get("reviewStatus") not in REVIEW_STATUSES:
            errors.append(f"{label}.reviewStatus must be one of {sorted(REVIEW_STATUSES)}")
        if not string_list(source.get("categories")):
            errors.append(f"{label}.categories must be a non-empty array of strings")
        if not string_list(source.get("strengths")):
            errors.append(f"{label}.strengths must be a non-empty array of strings")
        decision = source.get("defaultTransferDecision")
        if decision not in DECISIONS:
            errors.append(f"{label}.defaultTransferDecision must be one of {sorted(DECISIONS)}")
        elif nonempty(source_id):
            source_decisions[source_id] = decision
        risk = source.get("risk")
        if risk not in RISKS:
            errors.append(f"{label}.risk must be one of {sorted(RISKS)}")
        if source.get("reviewStatus") == "conditional" and decision in {"DIRECT_ASSET", "ADAPTER_REQUIRED"}:
            errors.append(f"{label}: conditional sources cannot default to {decision}")
        license_text = str(source.get("license", "")).casefold()
        if ("mixed" in license_text or "commons clause" in license_text) and risk == "low":
            errors.append(f"{label}: mixed or restricted licensing cannot be low risk")
        if source.get("licenseScope") in {"directory-specific", "restricted-custom"} and risk == "low":
            errors.append(f"{label}: scoped or custom licensing cannot be low risk")

    blueprints = payload.get("blueprints")
    if not isinstance(blueprints, list) or not blueprints:
        blueprints = []
        errors.append("blueprints must be a non-empty array")

    blueprint_ids: set[str] = set()
    for index, blueprint in enumerate(blueprints):
        label = f"blueprints[{index}]"
        if not isinstance(blueprint, dict):
            errors.append(f"{label} must be an object")
            continue
        blueprint_id = blueprint.get("id")
        if not nonempty(blueprint_id) or not SLUG.fullmatch(blueprint_id):
            errors.append(f"{label}.id must be a lowercase semantic slug")
        else:
            if blueprint_id in blueprint_ids:
                errors.append(f"Duplicate blueprint id: {blueprint_id}")
            blueprint_ids.add(blueprint_id)
            label = f"blueprint {blueprint_id}"
        if not nonempty(blueprint.get("name")):
            errors.append(f"{label}.name is required")
        if blueprint.get("category") not in CATEGORIES:
            errors.append(f"{label}.category must be one of {sorted(CATEGORIES)}")
        if blueprint.get("nodeType") not in NODE_TYPES:
            errors.append(f"{label}.nodeType must be one of {sorted(NODE_TYPES)}")
        for field in ("roles", "semanticProps", "sourceSuggestions"):
            if not string_list(blueprint.get(field)):
                errors.append(f"{label}.{field} must be a non-empty array of strings")
        for field in ("htmlStrategy", "pptxStrategy"):
            if not nonempty(blueprint.get(field)):
                errors.append(f"{label}.{field} is required")
        suggestions = blueprint.get("sourceSuggestions", [])
        if isinstance(suggestions, list):
            unknown = sorted(set(suggestions) - source_ids)
            if unknown:
                errors.append(f"{label}.sourceSuggestions contains unknown IDs {unknown}")
            forbidden = sorted(
                source_id
                for source_id in suggestions
                if source_decisions.get(source_id) == "DO_NOT_USE"
            )
            if forbidden:
                errors.append(f"{label}.sourceSuggestions contains DO_NOT_USE sources {forbidden}")

    decision_counts = Counter(source_decisions.values())
    category_counts = Counter(
        blueprint.get("category") for blueprint in blueprints if isinstance(blueprint, dict)
    )
    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "sources": len(sources),
            "blueprints": len(blueprints),
            "sourcesByDecision": dict(sorted(decision_counts.items())),
            "blueprintsByCategory": dict(sorted(category_counts.items())),
        },
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failure")
    args = parser.parse_args()

    try:
        result = validate_catalog(load_json(args.catalog))
    except ValueError as exc:
        result = {"valid": False, "errors": [str(exc)], "warnings": []}

    if args.strict and result.get("warnings"):
        result["valid"] = False
        result["errors"] = list(result.get("errors", [])) + [
            f"strict mode: {len(result['warnings'])} warning(s)"
        ]

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("valid") else 1


if __name__ == "__main__":
    sys.exit(main())
