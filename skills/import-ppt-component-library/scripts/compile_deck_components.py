#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Compile all bundled core component references in a structured deck package."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from compile_core_component import COMPONENT_IDS, COMPONENT_VERSION, ComponentInputError, compile_component


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ComponentInputError(f"could not read deck package: {exc}") from exc


def compile_deck_components(
    deck_package: Any,
    target: str,
    *,
    width: float = 10.0,
    height: float = 5.2,
) -> dict[str, Any]:
    if not isinstance(deck_package, dict):
        raise ComponentInputError("deck package must be an object")
    deck = deck_package.get("deck")
    if not isinstance(deck, dict) or not isinstance(deck.get("id"), str):
        raise ComponentInputError("deck.id is required")
    slides = deck_package.get("slides")
    if not isinstance(slides, list):
        raise ComponentInputError("slides must be an array")
    instances: list[dict[str, Any]] = []
    unresolved: list[dict[str, str]] = []
    for slide_index, slide in enumerate(slides):
        if not isinstance(slide, dict):
            raise ComponentInputError(f"slides[{slide_index}] must be an object")
        slide_id = slide.get("id")
        if not isinstance(slide_id, str) or not slide_id:
            raise ComponentInputError(f"slides[{slide_index}].id is required")
        content = slide.get("content", [])
        if not isinstance(content, list):
            raise ComponentInputError(f"slide {slide_id}.content must be an array")
        for node_index, node in enumerate(content):
            if not isinstance(node, dict):
                raise ComponentInputError(f"slide {slide_id}.content[{node_index}] must be an object")
            component_id = node.get("componentId")
            if component_id is None:
                continue
            node_id = node.get("id")
            if not isinstance(node_id, str) or not node_id:
                raise ComponentInputError(f"slide {slide_id}.content[{node_index}].id is required")
            if component_id not in COMPONENT_IDS:
                unresolved.append({"slideId": slide_id, "nodeId": node_id, "componentId": str(component_id)})
                continue
            version = node.get("componentVersion")
            if version != COMPONENT_VERSION:
                raise ComponentInputError(
                    f"slide {slide_id} node {node_id} requests {component_id}@{version}; "
                    f"the bundled compiler supports {COMPONENT_VERSION}"
                )
            compiled = compile_component(component_id, node.get("props"), target, width=width, height=height)
            instances.append({
                "slideId": slide_id,
                "nodeId": node_id,
                "role": node.get("role"),
                "componentId": component_id,
                "componentVersion": version,
                "semanticProps": compiled["semanticProps"],
                "compiled": compiled["output"],
            })
    return {
        "schemaVersion": "1.0",
        "deckId": deck["id"],
        "target": target,
        "instances": instances,
        "unresolved": unresolved,
        "metrics": {"compiled": len(instances), "unresolved": len(unresolved)},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path)
    parser.add_argument("--target", choices=["html", "pptx"], required=True)
    parser.add_argument("--width", type=float, default=10.0)
    parser.add_argument("--height", type=float, default=5.2)
    parser.add_argument("--strict", action="store_true", help="Fail when a non-core component is unresolved")
    args = parser.parse_args()
    try:
        result = compile_deck_components(load_json(args.deck), args.target, width=args.width, height=args.height)
    except ComponentInputError as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    if args.strict and result["unresolved"]:
        result["valid"] = False
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 3
    result["valid"] = True
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
