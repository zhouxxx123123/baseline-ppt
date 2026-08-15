#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Query the bundled external source and PPT component blueprint catalog."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


DEFAULT_CATALOG = Path(__file__).resolve().parents[1] / "assets" / "reference-source-catalog.json"


def load_catalog(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Catalog not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("Catalog root must be an object")
    return payload


def contains(value: Any, needle: str) -> bool:
    if isinstance(value, str):
        return needle in value.casefold()
    if isinstance(value, list):
        return any(contains(item, needle) for item in value)
    return False


def query(
    catalog: dict[str, Any],
    blueprint_id: str | None = None,
    capability: str | None = None,
) -> dict[str, Any]:
    sources = [item for item in catalog.get("sources", []) if isinstance(item, dict)]
    blueprints = [item for item in catalog.get("blueprints", []) if isinstance(item, dict)]
    source_by_id = {item.get("id"): item for item in sources}

    if blueprint_id:
        matches = [item for item in blueprints if item.get("id") == blueprint_id]
        resolved_sources = []
        for blueprint in matches:
            for source_id in blueprint.get("sourceSuggestions", []):
                source = source_by_id.get(source_id)
                if source is not None and source not in resolved_sources:
                    resolved_sources.append(source)
        return {
            "query": {"blueprint": blueprint_id},
            "blueprints": matches,
            "sources": resolved_sources,
            "count": {"blueprints": len(matches), "sources": len(resolved_sources)},
        }

    if capability:
        needle = capability.casefold()
        matched_sources = [
            item
            for item in sources
            if contains(item.get("categories"), needle)
            or contains(item.get("strengths"), needle)
            or contains(item.get("name"), needle)
        ]
        matched_source_ids = {item.get("id") for item in matched_sources}
        matched_blueprints = [
            item
            for item in blueprints
            if contains(item.get("name"), needle)
            or contains(item.get("roles"), needle)
            or contains(item.get("semanticProps"), needle)
            or bool(set(item.get("sourceSuggestions", [])) & matched_source_ids)
        ]
        return {
            "query": {"capability": capability},
            "blueprints": matched_blueprints,
            "sources": matched_sources,
            "count": {"blueprints": len(matched_blueprints), "sources": len(matched_sources)},
        }

    return {
        "query": {},
        "catalog": catalog.get("catalog"),
        "count": {"blueprints": len(blueprints), "sources": len(sources)},
        "blueprintIds": sorted(item.get("id") for item in blueprints if item.get("id")),
        "sourceIds": sorted(item.get("id") for item in sources if item.get("id")),
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--blueprint", help="Exact component blueprint ID")
    group.add_argument("--capability", help="Capability keyword such as chart, graph, hierarchy, or motion")
    args = parser.parse_args()

    try:
        result = query(load_catalog(args.catalog), args.blueprint, args.capability)
    except ValueError as exc:
        result = {"valid": False, "errors": [str(exc)]}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.blueprint and not result["blueprints"]:
        return 2
    if args.capability and not result["sources"] and not result["blueprints"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
