#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Validate a WorkforceOS structured presentation package without dependencies."""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any


SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SCHEMA_VERSIONS = {"1.0"}
TARGET_ADAPTERS = {"html", "pptx", "pdf", "png", "video"}
NODE_TYPES = {
    "text",
    "media",
    "metric",
    "table",
    "chart",
    "diagram",
    "code",
    "citation",
    "group",
    "shape",
    "creative",
}
EVIDENCE_STATES = {"pass", "fail", "unknown"}


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"File not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc


def nonempty_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def matches_prop_type(value: Any, prop_type: Any) -> bool:
    if prop_type in {"string", "asset-ref", "node-ref"}:
        return isinstance(value, str)
    if prop_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if prop_type == "boolean":
        return isinstance(value, bool)
    if prop_type == "array":
        return isinstance(value, list)
    if prop_type == "object":
        return isinstance(value, dict)
    if prop_type == "enum":
        return isinstance(value, (str, int, float)) and not isinstance(value, bool)
    return True


def validate_slug(value: Any, label: str, errors: list[str]) -> None:
    if not nonempty_text(value) or not SLUG.fullmatch(value):
        errors.append(f"{label} must be a lowercase semantic slug")


def validate_component_registry_contract(
    registry: Any,
    target_adapter: str | None = None,
) -> dict[str, Any]:
    validator_path = (
        Path(__file__).resolve().parents[2]
        / "import-ppt-component-library"
        / "scripts"
        / "validate_component_registry.py"
    )
    if not validator_path.exists():
        return {
            "valid": False,
            "errors": [f"Component Registry validator is not installed: {validator_path}"],
            "warnings": [],
        }
    spec = importlib.util.spec_from_file_location("validate_component_registry", validator_path)
    if spec is None or spec.loader is None:
        return {"valid": False, "errors": [f"Could not load {validator_path}"], "warnings": []}
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate_registry(registry, target_adapter=target_adapter)


def validate_package(
    package: Any,
    style_pack: Any | None,
    target_minutes: float | None,
    component_registry: Any | None = None,
    target_adapter: str | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(package, dict):
        return {"valid": False, "errors": ["Package root must be an object"], "warnings": []}

    schema_version = package.get("schemaVersion")
    if not nonempty_text(schema_version):
        errors.append("schemaVersion is required")
    elif schema_version not in SCHEMA_VERSIONS:
        errors.append(f"schemaVersion {schema_version!r} is not supported")

    if target_adapter is not None and target_adapter not in TARGET_ADAPTERS:
        errors.append(f"target adapter must be one of {sorted(TARGET_ADAPTERS)}")

    component_ref = package.get("componentRegistryRef")
    components: dict[tuple[str, str], dict[str, Any]] = {}
    component_ids: set[str] = set()
    component_library: dict[str, Any] = {}
    if component_registry is not None:
        if not isinstance(component_registry, dict):
            errors.append("component registry root must be an object")
        else:
            registry_result = validate_component_registry_contract(component_registry, target_adapter)
            errors.extend(f"component registry: {item}" for item in registry_result.get("errors", []))
            warnings.extend(f"component registry: {item}" for item in registry_result.get("warnings", []))
            raw_library = component_registry.get("library")
            if isinstance(raw_library, dict):
                component_library = raw_library
            else:
                errors.append("component registry library must be an object")
            raw_components = component_registry.get("components")
            if not isinstance(raw_components, list):
                errors.append("component registry components must be an array")
            else:
                for index, component in enumerate(raw_components):
                    if not isinstance(component, dict):
                        errors.append(f"component registry components[{index}] must be an object")
                        continue
                    component_id = component.get("id")
                    component_version = component.get("version")
                    if nonempty_text(component_id) and nonempty_text(component_version):
                        components[(component_id, component_version)] = component
                        component_ids.add(component_id)

    if component_ref is not None:
        if not isinstance(component_ref, dict):
            errors.append("componentRegistryRef must be an object")
        elif component_registry is None:
            errors.append("componentRegistryRef is declared but --component-registry was not supplied")
        else:
            for field in ("id", "version"):
                if not nonempty_text(component_ref.get(field)):
                    errors.append(f"componentRegistryRef.{field} is required")
                elif component_ref.get(field) != component_library.get(field):
                    errors.append(
                        f"componentRegistryRef.{field} does not match component registry library.{field}"
                    )
        if target_adapter is None:
            warnings.append("componentRegistryRef is declared but target adapter was not specified")

    deck = package.get("deck")
    if not isinstance(deck, dict):
        deck = {}
        errors.append("deck must be an object")

    validate_slug(deck.get("id"), "deck.id", errors)
    for field in ("title", "goal", "taskType", "presentationMode", "stylePackId"):
        if not nonempty_text(deck.get(field)):
            errors.append(f"deck.{field} is required")
    audience = deck.get("audience")
    if not isinstance(audience, list) or not audience or not all(nonempty_text(x) for x in audience):
        errors.append("deck.audience must be a non-empty array of strings")

    registry = package.get("layoutRegistry")
    if not isinstance(registry, list) or not registry:
        registry = []
        errors.append("layoutRegistry must be a non-empty array")

    layouts: dict[str, dict[str, Any]] = {}
    for index, layout in enumerate(registry):
        if not isinstance(layout, dict):
            errors.append(f"layoutRegistry[{index}] must be an object")
            continue
        layout_id = layout.get("id")
        validate_slug(layout_id, f"layoutRegistry[{index}].id", errors)
        if nonempty_text(layout_id):
            if layout_id in layouts:
                errors.append(f"Duplicate layout id: {layout_id}")
            layouts[layout_id] = layout
        allowed = layout.get("allowedNodeTypes")
        if not isinstance(allowed, list) or not allowed:
            errors.append(f"layout {layout_id or index}: allowedNodeTypes must be a non-empty array")
        elif any(value not in NODE_TYPES for value in allowed):
            errors.append(f"layout {layout_id or index}: contains an unknown allowedNodeType")
        allowed_components = layout.get("allowedComponents")
        if allowed_components is not None and (
            not isinstance(allowed_components, list)
            or not all(nonempty_text(value) for value in allowed_components)
        ):
            errors.append(f"layout {layout_id or index}: allowedComponents must be an array of strings")
        elif isinstance(allowed_components, list) and component_registry is not None:
            unknown_components = sorted(set(allowed_components) - component_ids)
            if unknown_components:
                errors.append(
                    f"layout {layout_id or index}: allowedComponents contains unknown IDs {unknown_components}"
                )
        for field in ("contentShapes", "requiredRoles", "capabilities"):
            values = layout.get(field)
            if not isinstance(values, list) or not values or not all(nonempty_text(value) for value in values):
                errors.append(f"layout {layout_id or index}: {field} must be a non-empty array of strings")
        component_constraints = layout.get("componentConstraints")
        if component_constraints is not None:
            if not isinstance(component_constraints, dict):
                errors.append(f"layout {layout_id or index}: componentConstraints must be an object")
            else:
                for component_id, constraint in component_constraints.items():
                    constraint_label = f"layout {layout_id or index}: componentConstraints.{component_id}"
                    if not isinstance(constraint, dict):
                        errors.append(f"{constraint_label} must be an object")
                        continue
                    if component_registry is not None and component_id not in component_ids:
                        errors.append(f"{constraint_label} references an unknown component")
                    minimum = constraint.get("min", 0)
                    maximum = constraint.get("max")
                    if not isinstance(minimum, int) or isinstance(minimum, bool) or minimum < 0:
                        errors.append(f"{constraint_label}.min must be a non-negative integer")
                    if maximum is not None and (
                        not isinstance(maximum, int) or isinstance(maximum, bool) or maximum < 0
                    ):
                        errors.append(f"{constraint_label}.max must be a non-negative integer")
                    if (
                        isinstance(minimum, int)
                        and not isinstance(minimum, bool)
                        and isinstance(maximum, int)
                        and not isinstance(maximum, bool)
                        and maximum < minimum
                    ):
                        errors.append(f"{constraint_label}.max must be greater than or equal to min")

    assets = package.get("assets", [])
    if not isinstance(assets, list):
        assets = []
        errors.append("assets must be an array")
    asset_ids: set[str] = set()
    for index, asset in enumerate(assets):
        if not isinstance(asset, dict):
            errors.append(f"assets[{index}] must be an object")
            continue
        asset_id = asset.get("id")
        validate_slug(asset_id, f"assets[{index}].id", errors)
        if nonempty_text(asset_id):
            if asset_id in asset_ids:
                errors.append(f"Duplicate asset id: {asset_id}")
            asset_ids.add(asset_id)
        for field in ("kind", "source", "license"):
            if not nonempty_text(asset.get(field)):
                errors.append(f"asset {asset_id or index}: {field} is required")
        if not nonempty_text(asset.get("path")) and not nonempty_text(asset.get("url")):
            errors.append(f"asset {asset_id or index}: path or url is required")
        if asset.get("license") == "unknown":
            warnings.append(f"asset {asset_id or index}: license is unknown")

    slides = package.get("slides")
    if not isinstance(slides, list) or not slides:
        slides = []
        errors.append("slides must be a non-empty array")

    slide_ids: set[str] = set()
    planned_minutes = 0.0
    formal = deck.get("presentationMode") == "formal"

    for index, slide in enumerate(slides):
        label = f"slide[{index}]"
        if not isinstance(slide, dict):
            errors.append(f"{label} must be an object")
            continue
        slide_id = slide.get("id")
        validate_slug(slide_id, f"{label}.id", errors)
        if nonempty_text(slide_id):
            if slide_id in slide_ids:
                errors.append(f"Duplicate slide id: {slide_id}")
            slide_ids.add(slide_id)
            label = f"slide {slide_id}"
        for field in ("title", "purpose", "layoutId"):
            if not nonempty_text(slide.get(field)):
                errors.append(f"{label}: {field} is required")

        layout_id = slide.get("layoutId")
        layout = layouts.get(layout_id)
        if nonempty_text(layout_id) and layout is None:
            errors.append(f"{label}: layoutId {layout_id!r} is not registered")
        if layout and target_adapter is not None and target_adapter not in layout.get("capabilities", []):
            errors.append(f"{label}: layout {layout_id} does not support target adapter {target_adapter}")

        content = slide.get("content")
        if not isinstance(content, list) or not content:
            errors.append(f"{label}: content must be a non-empty array")
            content = []
        node_ids: set[str] = set()
        roles: set[str] = set()
        component_counts: dict[str, int] = {}
        for node_index, node in enumerate(content):
            node_label = f"{label}.content[{node_index}]"
            if not isinstance(node, dict):
                errors.append(f"{node_label} must be an object")
                continue
            node_id = node.get("id")
            validate_slug(node_id, f"{node_label}.id", errors)
            if nonempty_text(node_id):
                if node_id in node_ids:
                    errors.append(f"{label}: duplicate node id {node_id}")
                node_ids.add(node_id)
            node_type = node.get("type")
            if node_type not in NODE_TYPES:
                errors.append(f"{node_label}.type must be one of {sorted(NODE_TYPES)}")
            role = node.get("role")
            if nonempty_text(role):
                roles.add(role)
            if node_type == "text" and not nonempty_text(node.get("text")):
                errors.append(f"{node_label}: text node requires non-empty text")
            asset_id = node.get("assetId")
            if nonempty_text(asset_id) and asset_id not in asset_ids:
                errors.append(f"{node_label}: assetId {asset_id!r} is not registered")
            if layout and node_type not in set(layout.get("allowedNodeTypes", [])):
                errors.append(f"{node_label}: node type {node_type!r} is not allowed by {layout_id}")
            component_id = node.get("componentId")
            if component_id is not None:
                if not nonempty_text(component_id):
                    errors.append(f"{node_label}.componentId must be a non-empty string")
                elif component_ref is None:
                    errors.append(f"{node_label}: componentId requires top-level componentRegistryRef")
                elif component_registry is None:
                    errors.append(f"{node_label}: componentId requires --component-registry")
                else:
                    component_counts[component_id] = component_counts.get(component_id, 0) + 1
                    component_version = node.get("componentVersion")
                    if not nonempty_text(component_version):
                        errors.append(f"{node_label}: componentVersion is required")
                        component = None
                    else:
                        component = components.get((component_id, component_version))
                    if component is None and nonempty_text(component_version):
                        versions = sorted(version for registered_id, version in components if registered_id == component_id)
                        if versions:
                            errors.append(
                                f"{node_label}: component {component_id!r} version {component_version!r} "
                                f"is not registered; available versions are {versions}"
                            )
                        else:
                            errors.append(f"{node_label}: componentId {component_id!r} is not registered")
                    elif component is not None:
                        semantic_types = component.get("semanticTypes", [])
                        if node_type not in semantic_types:
                            errors.append(
                                f"{node_label}: component {component_id!r} does not support node type {node_type!r}"
                            )
                        semantic_roles = component.get("semanticRoles", [])
                        if nonempty_text(role) and isinstance(semantic_roles, list) and role not in semantic_roles:
                            errors.append(
                                f"{node_label}: role {role!r} is not declared by component {component_id!r}"
                            )
                        if target_adapter is not None:
                            adapter = component.get("adapters", {}).get(target_adapter)
                            if not isinstance(adapter, dict):
                                errors.append(
                                    f"{node_label}: component {component_id!r} has no {target_adapter} adapter"
                                )
                            else:
                                status = adapter.get("status")
                                if status in {"unsupported", "unknown", None}:
                                    errors.append(
                                        f"{node_label}: component {component_id!r} cannot resolve target adapter "
                                        f"{target_adapter}; status is {status!r}"
                                    )
                                elif (
                                    target_adapter == "pptx"
                                    and adapter.get("editability") in {"flattened", "external"}
                                ):
                                    warnings.append(
                                        f"{node_label}: component {component_id!r} is "
                                        f"{adapter.get('editability')} in {target_adapter}"
                                    )
                        props = node.get("props")
                        if not isinstance(props, dict):
                            errors.append(f"{node_label}: component reference requires props object")
                            props = {}
                        props_schema = component.get("propsSchema", {})
                        if isinstance(props_schema, dict):
                            required_props = [
                                name
                                for name, descriptor in props_schema.items()
                                if isinstance(descriptor, dict) and descriptor.get("required") is True
                            ]
                            missing_props = [name for name in required_props if name not in props]
                            if missing_props:
                                errors.append(
                                    f"{node_label}: component {component_id!r} is missing required props {missing_props}"
                                )
                            unknown_props = sorted(set(props) - set(props_schema))
                            if unknown_props:
                                warnings.append(
                                    f"{node_label}: component {component_id!r} has undeclared props {unknown_props}"
                                )
                            for prop_name, value in props.items():
                                descriptor = props_schema.get(prop_name)
                                if not isinstance(descriptor, dict):
                                    continue
                                prop_type = descriptor.get("type")
                                if not matches_prop_type(value, prop_type):
                                    errors.append(
                                        f"{node_label}: prop {prop_name!r} does not match declared type {prop_type!r}"
                                    )
                                if prop_type == "enum" and value not in descriptor.get("values", []):
                                    errors.append(
                                        f"{node_label}: prop {prop_name!r} is not an allowed enum value"
                                    )
                                if prop_type == "asset-ref" and value not in asset_ids:
                                    errors.append(
                                        f"{node_label}: prop {prop_name!r} references unknown asset {value!r}"
                                    )
                        allowed_components = layout.get("allowedComponents") if layout else None
                        if isinstance(allowed_components, list) and component_id not in allowed_components:
                            errors.append(
                                f"{node_label}: component {component_id!r} is not allowed by layout {layout_id}"
                            )
            elif "componentVersion" in node:
                errors.append(f"{node_label}: componentVersion requires componentId")
            if node_type == "creative":
                for field in ("renderer", "rendererVersion", "authoritativeState", "reducedMotion"):
                    if not nonempty_text(node.get(field)):
                        errors.append(f"{node_label}: creative node requires {field}")
                if not isinstance(node.get("fallback"), dict):
                    errors.append(f"{node_label}: creative node requires fallback object")
                tiers = node.get("performanceTiers")
                if not isinstance(tiers, list) or not tiers:
                    errors.append(f"{node_label}: creative node requires performanceTiers")

        if layout:
            required_roles = layout.get("requiredRoles", [])
            if isinstance(required_roles, list):
                missing = [role for role in required_roles if role not in roles]
                if missing:
                    errors.append(f"{label}: layout {layout_id} is missing roles {missing}")
            component_constraints = layout.get("componentConstraints", {})
            if isinstance(component_constraints, dict):
                for component_id, constraint in component_constraints.items():
                    if not isinstance(constraint, dict):
                        continue
                    count = component_counts.get(component_id, 0)
                    minimum = constraint.get("min", 0)
                    maximum = constraint.get("max")
                    if isinstance(minimum, int) and not isinstance(minimum, bool) and count < minimum:
                        errors.append(
                            f"{label}: layout {layout_id} requires at least {minimum} instance(s) of {component_id}"
                        )
                    if (
                        isinstance(maximum, int)
                        and not isinstance(maximum, bool)
                        and count > maximum
                    ):
                        errors.append(
                            f"{label}: layout {layout_id} allows at most {maximum} instance(s) of {component_id}"
                        )

        notes = slide.get("speakerNotes")
        if formal and not isinstance(notes, dict):
            errors.append(f"{label}: formal presentation requires speakerNotes")
        if isinstance(notes, dict):
            for field in ("purpose", "transition"):
                if not nonempty_text(notes.get(field)):
                    errors.append(f"{label}.speakerNotes.{field} is required")
            talk = notes.get("talk")
            if not isinstance(talk, list) or not talk or not all(nonempty_text(x) for x in talk):
                errors.append(f"{label}.speakerNotes.talk must be a non-empty array of strings")
            elif len(talk) < 3 or len(talk) > 5:
                warnings.append(f"{label}: speakerNotes.talk has {len(talk)} items; 3-5 is the default")
            minutes = notes.get("minutes")
            if minutes is not None:
                try:
                    minutes_value = float(minutes)
                    if minutes_value <= 0:
                        raise ValueError
                    planned_minutes += minutes_value
                except (TypeError, ValueError):
                    errors.append(f"{label}.speakerNotes.minutes must be greater than zero")

    declared_target = target_minutes if target_minutes is not None else deck.get("targetMinutes")
    if declared_target is not None:
        try:
            target_value = float(declared_target)
            if target_value <= 0:
                raise ValueError
            if planned_minutes > target_value * 0.9 + 1e-9:
                errors.append(
                    f"planned speaker time {planned_minutes:g} min exceeds 90% of target {target_value:g} min"
                )
        except (TypeError, ValueError):
            errors.append("target minutes must be greater than zero")

    validation = package.get("validation", {})
    if not isinstance(validation, dict):
        validation = {}
        errors.append("validation must be an object")
    representatives = validation.get("representativeSlideIds", [])
    if not isinstance(representatives, list) or not representatives:
        warnings.append("validation.representativeSlideIds is empty")
        representatives = []
    for slide_id in representatives:
        if slide_id not in slide_ids:
            errors.append(f"representative slide id {slide_id!r} does not exist")

    evidence = validation.get("evidence", [])
    if not isinstance(evidence, list):
        evidence = []
        errors.append("validation.evidence must be an array")
    evidenced: set[str] = set()
    for index, item in enumerate(evidence):
        if not isinstance(item, dict):
            errors.append(f"validation.evidence[{index}] must be an object")
            continue
        slide_id = item.get("slideId")
        if slide_id not in slide_ids:
            errors.append(f"validation.evidence[{index}].slideId does not exist")
        else:
            evidenced.add(slide_id)
        if not nonempty_text(item.get("viewport")):
            errors.append(f"validation.evidence[{index}].viewport is required")
        for field in ("structure", "render", "export"):
            if item.get(field) not in EVIDENCE_STATES:
                errors.append(f"validation.evidence[{index}].{field} must be pass, fail, or unknown")
            elif item.get(field) == "fail":
                errors.append(f"validation.evidence[{index}].{field} is fail")
    for slide_id in representatives:
        if slide_id not in evidenced:
            warnings.append(f"representative slide {slide_id} has no evidence row")

    if isinstance(style_pack, dict):
        if style_pack.get("id") != deck.get("stylePackId"):
            errors.append("style pack id does not match deck.stylePackId")
        supported = style_pack.get("layoutIds")
        if isinstance(supported, list):
            unsupported = sorted(set(layouts) - set(supported))
            if unsupported:
                errors.append(f"style pack does not declare layouts: {unsupported}")
        else:
            errors.append("style pack layoutIds must be an array")
        if target_adapter is not None:
            output_capabilities = style_pack.get("outputCapabilities")
            if not isinstance(output_capabilities, list) or target_adapter not in output_capabilities:
                errors.append(f"style pack does not support target adapter {target_adapter}")

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "slides": len(slides),
            "layouts": len(layouts),
            "assets": len(assets),
            "plannedMinutes": planned_minutes,
            "representativeSlides": len(representatives),
            "referencedComponents": sum(
                1
                for slide in slides
                if isinstance(slide, dict)
                for node in slide.get("content", [])
                if isinstance(node, dict) and nonempty_text(node.get("componentId"))
            ),
            "targetAdapter": target_adapter,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path, help="Path to deck package JSON")
    parser.add_argument("--style-pack", type=Path, help="Optional Style Pack JSON")
    parser.add_argument("--component-registry", type=Path, help="Optional Component Registry JSON")
    parser.add_argument("--target-adapter", choices=sorted(TARGET_ADAPTERS), help="Validate one output adapter")
    parser.add_argument("--target-minutes", type=float, help="Override target duration")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failure")
    args = parser.parse_args()

    try:
        package = load_json(args.deck)
        style_pack = load_json(args.style_pack) if args.style_pack else None
        component_registry = load_json(args.component_registry) if args.component_registry else None
        result = validate_package(
            package,
            style_pack,
            args.target_minutes,
            component_registry,
            args.target_adapter,
        )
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
