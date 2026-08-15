#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Validate a PPT Component Registry without external dependencies."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PROP_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
VERSION = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
SCHEMA_VERSIONS = {"1.0"}
CATEGORIES = {"primitive", "content", "data", "diagram", "furniture", "creative"}
PROP_TYPES = {"string", "number", "boolean", "array", "object", "enum", "asset-ref", "node-ref"}
ADAPTERS = {"html", "pptx", "pdf", "png", "video"}
STATUSES = {"native", "mapped", "rendered", "unsupported", "unknown"}
EDITABILITY = {"semantic", "grouped", "flattened", "external", "none", "unknown"}
TRANSFER = {"DIRECT_ASSET", "PRINCIPLE_ONLY", "ADAPTER_REQUIRED", "DO_NOT_USE"}
EVIDENCE_STATES = {"pass", "fail", "unknown", "not-applicable"}
EVIDENCE_CHECKS = {"render", "geometry", "editability", "tokens", "accessibility", "export", "assets"}
EDITABILITY_BY_STATUS = {
    "native": {"semantic", "grouped"},
    "mapped": {"semantic", "grouped"},
    "rendered": {"flattened", "external"},
    "unsupported": {"none"},
    "unknown": {"unknown"},
}
UNKNOWN_LICENSE_STATES = {"unknown", "unverified", "noassertion", "none", "tbd"}
RECOGNIZED_LICENSES = {
    "proprietary",
    "user-owned",
    "public-domain",
    "internal-use",
    "mit",
    "apache-2.0",
    "bsd-2-clause",
    "bsd-3-clause",
    "mpl-2.0",
    "lgpl-2.1-only",
    "lgpl-3.0-only",
    "gpl-2.0-only",
    "gpl-3.0-only",
    "agpl-3.0-only",
    "cc0-1.0",
    "cc-by-4.0",
}
OWNERSHIP_STATES = {"user-owned", "company-owned", "third-party", "public-domain", "unknown"}
UNSTABLE_IDENTITIES = {"latest", "main", "master", "head", "unknown", "trust-me"}


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"File not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc


def text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def require_text(value: Any, label: str, errors: list[str]) -> None:
    if not text(value):
        errors.append(f"{label} is required")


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


def validate_registry(registry: Any, target_adapter: str | None = None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    adapter_coverage = {name: {status: 0 for status in STATUSES} for name in ADAPTERS}

    if not isinstance(registry, dict):
        return {"valid": False, "errors": ["Registry root must be an object"], "warnings": []}

    schema_version = registry.get("schemaVersion")
    require_text(schema_version, "schemaVersion", errors)
    if text(schema_version) and schema_version not in SCHEMA_VERSIONS:
        errors.append(f"schemaVersion {schema_version!r} is not supported")
    library = registry.get("library")
    if not isinstance(library, dict):
        library = {}
        errors.append("library must be an object")
    library_id = library.get("id")
    if not text(library_id) or not SLUG.fullmatch(library_id):
        errors.append("library.id must be a lowercase semantic slug")
    for field in ("name", "version", "source", "ownership", "license"):
        require_text(library.get(field), f"library.{field}", errors)
    if text(library.get("version")) and not VERSION.fullmatch(library["version"]):
        errors.append("library.version must use semantic version form such as 1.0.0")
    library_ownership = str(library.get("ownership", "")).strip().casefold()
    library_license = str(library.get("license", "")).strip().casefold()
    if library_ownership not in OWNERSHIP_STATES:
        errors.append(f"library.ownership must be one of {sorted(OWNERSHIP_STATES)}")
    if library_ownership == "unknown" or library_license in UNKNOWN_LICENSE_STATES:
        warnings.append("library ownership or license is unknown")
    elif library_license not in RECOGNIZED_LICENSES and not library_license.startswith("licenseref-"):
        warnings.append(f"library license {library.get('license')!r} is not recognized; verify it explicitly")

    components = registry.get("components")
    if not isinstance(components, list) or not components:
        components = []
        errors.append("components must be a non-empty array")

    identities: set[tuple[str, str]] = set()
    for index, component in enumerate(components):
        label = f"components[{index}]"
        if not isinstance(component, dict):
            errors.append(f"{label} must be an object")
            continue
        component_id = component.get("id")
        if not text(component_id) or not SLUG.fullmatch(component_id):
            errors.append(f"{label}.id must be a lowercase semantic slug")
        require_text(component.get("name"), f"{label}.name", errors)
        version = component.get("version")
        if not text(version) or not VERSION.fullmatch(version):
            errors.append(f"{label}.version must use semantic version form such as 1.0.0")
        if text(component_id) and text(version):
            identity = (component_id, version)
            if identity in identities:
                errors.append(f"Duplicate component identity: {component_id}@{version}")
            identities.add(identity)
            label = f"component {component_id}@{version}"
        if component.get("category") not in CATEGORIES:
            errors.append(f"{label}.category must be one of {sorted(CATEGORIES)}")

        source = component.get("source")
        if not isinstance(source, dict):
            source = {}
            errors.append(f"{label}.source must be an object")
        for field in ("kind", "location", "license", "ownership", "identity"):
            require_text(source.get(field), f"{label}.source.{field}", errors)
        source_ownership = str(source.get("ownership", "")).strip().casefold()
        source_license = str(source.get("license", "")).strip().casefold()
        source_identity = str(source.get("identity", "")).strip().casefold()
        if source_ownership not in OWNERSHIP_STATES:
            errors.append(f"{label}.source.ownership must be one of {sorted(OWNERSHIP_STATES)}")
        if source_identity in UNSTABLE_IDENTITIES:
            errors.append(f"{label}.source.identity must be an immutable version, commit, or hash")
        if source_license in UNKNOWN_LICENSE_STATES or source_ownership == "unknown":
            warnings.append(f"{label}: source license or ownership is unknown")
        elif source_license not in RECOGNIZED_LICENSES and not source_license.startswith("licenseref-"):
            warnings.append(
                f"{label}: source license {source.get('license')!r} is not recognized; verify it explicitly"
            )
        if not text(source.get("licenseEvidence")):
            warnings.append(f"{label}: source.licenseEvidence is not declared")

        for field in ("semanticTypes", "semanticRoles"):
            values = component.get(field)
            if not isinstance(values, list) or not values or not all(text(value) for value in values):
                errors.append(f"{label}.{field} must be a non-empty array of strings")

        props = component.get("propsSchema")
        if not isinstance(props, dict) or not props:
            props = {}
            errors.append(f"{label}.propsSchema must be a non-empty object")
        for prop_name, descriptor in props.items():
            if not PROP_NAME.fullmatch(prop_name):
                errors.append(f"{label}.propsSchema has invalid prop name {prop_name!r}")
            if not isinstance(descriptor, dict):
                errors.append(f"{label}.propsSchema.{prop_name} must be an object")
                continue
            prop_type = descriptor.get("type")
            if prop_type not in PROP_TYPES:
                errors.append(f"{label}.propsSchema.{prop_name}.type must be one of {sorted(PROP_TYPES)}")
            if prop_type == "enum":
                values = descriptor.get("values")
                if not isinstance(values, list) or not values:
                    errors.append(f"{label}.propsSchema.{prop_name}: enum requires values")
            if "default" in descriptor:
                default = descriptor.get("default")
                if not matches_prop_type(default, prop_type):
                    errors.append(
                        f"{label}.propsSchema.{prop_name}.default does not match type {prop_type!r}"
                    )
                if prop_type == "enum" and default not in descriptor.get("values", []):
                    errors.append(
                        f"{label}.propsSchema.{prop_name}.default is not an allowed enum value"
                    )

        variants = component.get("variants")
        if not isinstance(variants, list) or not variants or not all(text(value) for value in variants):
            errors.append(f"{label}.variants must be a non-empty array of strings")

        tokens = component.get("tokenBindings")
        if not isinstance(tokens, dict) or not tokens:
            errors.append(f"{label}.tokenBindings must be a non-empty object")
        elif not all(text(key) and text(value) for key, value in tokens.items()):
            errors.append(f"{label}.tokenBindings keys and values must be non-empty strings")

        if not isinstance(component.get("layoutConstraints"), dict):
            errors.append(f"{label}.layoutConstraints must be an object")

        adapters = component.get("adapters")
        if not isinstance(adapters, dict):
            adapters = {}
            errors.append(f"{label}.adapters must be an object")
        for required in ("html", "pptx"):
            if required not in adapters:
                errors.append(f"{label}.adapters.{required} is required")
        needs_fallback = False
        for adapter_name, descriptor in adapters.items():
            if adapter_name not in ADAPTERS:
                errors.append(f"{label}.adapters contains unknown adapter {adapter_name!r}")
                continue
            if not isinstance(descriptor, dict):
                errors.append(f"{label}.adapters.{adapter_name} must be an object")
                continue
            status = descriptor.get("status")
            editability = descriptor.get("editability")
            if status not in STATUSES:
                errors.append(f"{label}.adapters.{adapter_name}.status must be one of {sorted(STATUSES)}")
            else:
                adapter_coverage[adapter_name][status] += 1
            if editability not in EDITABILITY:
                errors.append(f"{label}.adapters.{adapter_name}.editability must be one of {sorted(EDITABILITY)}")
            elif status in EDITABILITY_BY_STATUS and editability not in EDITABILITY_BY_STATUS[status]:
                errors.append(
                    f"{label}.adapters.{adapter_name}: status {status!r} cannot claim {editability!r} editability"
                )
            if status in {"native", "mapped", "rendered"} and not text(descriptor.get("implementation")):
                errors.append(f"{label}.adapters.{adapter_name}.implementation is required for status {status}")
            if status in {"native", "mapped", "rendered"} and not text(descriptor.get("rendererVersion")):
                errors.append(f"{label}.adapters.{adapter_name}.rendererVersion is required for status {status}")
            if status in {"native", "mapped"}:
                for mapping in ("propMapping", "tokenMapping"):
                    value = descriptor.get(mapping)
                    if not text(value) and not isinstance(value, dict):
                        errors.append(
                            f"{label}.adapters.{adapter_name}.{mapping} must be a string or object"
                        )
            if status in {"native", "mapped", "rendered"}:
                evidence = descriptor.get("evidence")
                if not isinstance(evidence, dict):
                    errors.append(f"{label}.adapters.{adapter_name}.evidence must be an object")
                else:
                    unknown_checks: list[str] = []
                    for check in sorted(EVIDENCE_CHECKS):
                        state = evidence.get(check)
                        if state not in EVIDENCE_STATES:
                            errors.append(
                                f"{label}.adapters.{adapter_name}.evidence.{check} must be one of "
                                f"{sorted(EVIDENCE_STATES)}"
                            )
                        elif state == "fail":
                            errors.append(f"{label}.adapters.{adapter_name}.evidence.{check} is fail")
                        elif state == "unknown":
                            unknown_checks.append(check)
                    if unknown_checks and (target_adapter is None or adapter_name == target_adapter):
                        warnings.append(
                            f"{label}.adapters.{adapter_name} evidence is unknown for {unknown_checks}"
                        )
            if status in {"unsupported", "unknown"}:
                needs_fallback = True

        fallback = component.get("fallback")
        if not isinstance(fallback, dict) or not text(fallback.get("kind")):
            if needs_fallback:
                errors.append(f"{label}.fallback.kind is required for unsupported or unknown adapters")
            else:
                warnings.append(f"{label}: fallback is not declared")

        validation = component.get("validation")
        if not isinstance(validation, dict):
            validation = {}
            errors.append(f"{label}.validation must be an object")
        for field in ("fixtures", "requiredChecks"):
            values = validation.get(field)
            if not isinstance(values, list) or not values or not all(text(value) for value in values):
                errors.append(f"{label}.validation.{field} must be a non-empty array of strings")

        provenance = component.get("provenance")
        if not isinstance(provenance, dict):
            provenance = {}
            errors.append(f"{label}.provenance must be an object")
        require_text(provenance.get("derivedFrom"), f"{label}.provenance.derivedFrom", errors)
        decision = provenance.get("transferDecision")
        if decision not in TRANSFER:
            errors.append(f"{label}.provenance.transferDecision must be one of {sorted(TRANSFER)}")
        elif decision == "DO_NOT_USE":
            errors.append(f"{label}: DO_NOT_USE component cannot be registered")

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "components": len(components),
            "adapterCoverage": adapter_coverage,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", type=Path)
    parser.add_argument(
        "--target-adapter",
        choices=sorted(ADAPTERS),
        help="Report unknown evidence warnings only for this adapter while validating the full registry",
    )
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failure")
    args = parser.parse_args()

    try:
        result = validate_registry(load_json(args.registry), target_adapter=args.target_adapter)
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
