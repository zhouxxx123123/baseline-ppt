#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Unit tests for the dependency-free Component Registry validator."""

from __future__ import annotations

import copy
import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = ROOT / "scripts" / "validate_component_registry.py"
EXAMPLE_PATH = ROOT / "assets" / "component-registry.example.json"

SPEC = importlib.util.spec_from_file_location("validate_component_registry", VALIDATOR_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load {VALIDATOR_PATH}")
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


class RegistryValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.example = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))

    def test_example_is_valid(self) -> None:
        result = VALIDATOR.validate_registry(copy.deepcopy(self.example))
        self.assertTrue(result["valid"], result)
        self.assertTrue(any("evidence is unknown" in item for item in result["warnings"]))

    def test_completed_adapter_evidence_clears_warnings(self) -> None:
        approved = copy.deepcopy(self.example)
        for component in approved["components"]:
            for adapter in component["adapters"].values():
                for check in adapter.get("evidence", {}):
                    adapter["evidence"][check] = "pass"
        result = VALIDATOR.validate_registry(approved)
        self.assertTrue(result["valid"], result)
        self.assertEqual([], result["warnings"])

    def test_target_adapter_filters_unrelated_unknown_evidence(self) -> None:
        result = VALIDATOR.validate_registry(copy.deepcopy(self.example), target_adapter="html")
        self.assertTrue(result["valid"], result)
        self.assertTrue(result["warnings"])
        self.assertTrue(all("adapters.html" in item for item in result["warnings"]))

    def test_missing_required_adapter_is_rejected(self) -> None:
        broken = copy.deepcopy(self.example)
        del broken["components"][0]["adapters"]["pptx"]
        result = VALIDATOR.validate_registry(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("adapters.pptx is required" in item for item in result["errors"]))

    def test_do_not_use_component_is_rejected(self) -> None:
        broken = copy.deepcopy(self.example)
        broken["components"][0]["provenance"]["transferDecision"] = "DO_NOT_USE"
        result = VALIDATOR.validate_registry(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("DO_NOT_USE" in item for item in result["errors"]))

    def test_camel_case_props_are_allowed(self) -> None:
        changed = copy.deepcopy(self.example)
        changed["components"][0]["propsSchema"]["autoAdvance"] = {"type": "boolean"}
        result = VALIDATOR.validate_registry(changed)
        self.assertTrue(result["valid"], result)

    def test_invalid_default_type_is_rejected(self) -> None:
        broken = copy.deepcopy(self.example)
        broken["components"][0]["propsSchema"]["value"]["default"] = "eighteen"
        result = VALIDATOR.validate_registry(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("default does not match" in item for item in result["errors"]))

    def test_prerelease_and_build_semver_is_allowed(self) -> None:
        changed = copy.deepcopy(self.example)
        changed["components"][0]["version"] = "1.0.0-beta.1+build.7"
        result = VALIDATOR.validate_registry(changed)
        self.assertTrue(result["valid"], result)

    def test_multiple_versions_of_one_component_are_allowed(self) -> None:
        changed = copy.deepcopy(self.example)
        older = copy.deepcopy(changed["components"][0])
        older["version"] = "0.9.0"
        changed["components"].append(older)
        result = VALIDATOR.validate_registry(changed)
        self.assertTrue(result["valid"], result)

    def test_status_editability_mismatch_is_rejected(self) -> None:
        broken = copy.deepcopy(self.example)
        broken["components"][0]["adapters"]["html"]["editability"] = "flattened"
        result = VALIDATOR.validate_registry(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("cannot claim" in item for item in result["errors"]))

    def test_unknown_license_case_is_warned(self) -> None:
        changed = copy.deepcopy(self.example)
        changed["components"][0]["source"]["license"] = "NOASSERTION"
        result = VALIDATOR.validate_registry(changed)
        self.assertTrue(any("license or ownership is unknown" in item for item in result["warnings"]))

    def test_unrecognized_license_is_warned(self) -> None:
        changed = copy.deepcopy(self.example)
        changed["components"][0]["source"]["license"] = "trust-me"
        result = VALIDATOR.validate_registry(changed)
        self.assertTrue(any("not recognized" in item for item in result["warnings"]))

    def test_unknown_schema_version_is_rejected(self) -> None:
        broken = copy.deepcopy(self.example)
        broken["schemaVersion"] = "banana"
        result = VALIDATOR.validate_registry(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("not supported" in item for item in result["errors"]))


if __name__ == "__main__":
    unittest.main()
