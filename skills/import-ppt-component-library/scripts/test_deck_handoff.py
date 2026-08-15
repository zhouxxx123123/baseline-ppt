#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Contract tests for Component Registry handoff to build-workforceos-ppt."""

from __future__ import annotations

import copy
import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUILD_VALIDATOR_PATH = ROOT.parent / "build-workforceos-ppt" / "scripts" / "validate_deck_package.py"
DECK_PATH = ROOT / "assets" / "deck-with-component.example.json"
REGISTRY_PATH = ROOT / "assets" / "component-registry.example.json"

SPEC = importlib.util.spec_from_file_location("validate_deck_package", BUILD_VALIDATOR_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load {BUILD_VALIDATOR_PATH}")
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


class DeckHandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.deck = json.loads(DECK_PATH.read_text(encoding="utf-8"))
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        for component in cls.registry["components"]:
            for adapter in component["adapters"].values():
                for check in adapter.get("evidence", {}):
                    adapter["evidence"][check] = "pass"

    def validate(self, deck: dict) -> dict:
        return VALIDATOR.validate_package(deck, None, None, copy.deepcopy(self.registry), "html")

    def validate_with_registry(self, deck: dict, registry: dict, target: str = "html") -> dict:
        return VALIDATOR.validate_package(deck, None, None, registry, target)

    def test_example_handoff_is_valid(self) -> None:
        result = self.validate(copy.deepcopy(self.deck))
        self.assertTrue(result["valid"], result)
        self.assertEqual([], result["warnings"])
        self.assertEqual(7, result["metrics"]["referencedComponents"])

    def test_component_requires_registry_reference(self) -> None:
        broken = copy.deepcopy(self.deck)
        del broken["componentRegistryRef"]
        result = self.validate(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("componentRegistryRef" in item for item in result["errors"]))

    def test_missing_required_prop_is_rejected(self) -> None:
        broken = copy.deepcopy(self.deck)
        del broken["slides"][0]["content"][1]["props"]["label"]
        result = self.validate(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("missing required props" in item for item in result["errors"]))

    def test_wrong_prop_type_is_rejected(self) -> None:
        broken = copy.deepcopy(self.deck)
        broken["slides"][0]["content"][1]["props"]["value"] = "eighteen"
        result = self.validate(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("declared type" in item for item in result["errors"]))

    def test_layout_component_allowlist_is_enforced(self) -> None:
        broken = copy.deepcopy(self.deck)
        broken["slides"][0]["content"][1]["componentId"] = "timeline"
        broken["slides"][0]["content"][1]["props"] = {
            "events": [{"id": "start", "date": "Now", "label": "Start"}]
        }
        result = self.validate(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("not allowed by layout" in item for item in result["errors"]))

    def test_invalid_registry_cannot_be_bypassed(self) -> None:
        broken_registry = copy.deepcopy(self.registry)
        broken_registry["components"][0]["adapters"]["html"]["editability"] = "flattened"
        result = self.validate_with_registry(copy.deepcopy(self.deck), broken_registry)
        self.assertFalse(result["valid"])
        self.assertTrue(any("component registry:" in item for item in result["errors"]))

    def test_target_adapter_support_is_enforced(self) -> None:
        broken_registry = copy.deepcopy(self.registry)
        adapter = broken_registry["components"][0]["adapters"]["html"]
        adapter["status"] = "unsupported"
        adapter["editability"] = "none"
        result = self.validate_with_registry(copy.deepcopy(self.deck), broken_registry)
        self.assertFalse(result["valid"])
        self.assertTrue(any("cannot resolve target adapter" in item for item in result["errors"]))

    def test_target_adapter_filters_unrelated_registry_warnings(self) -> None:
        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        result = self.validate_with_registry(copy.deepcopy(self.deck), registry, "html")
        registry_warnings = [item for item in result["warnings"] if item.startswith("component registry:")]
        self.assertTrue(registry_warnings)
        self.assertTrue(all("adapters.html" in item for item in registry_warnings))

    def test_layout_target_capability_is_enforced(self) -> None:
        broken = copy.deepcopy(self.deck)
        broken["layoutRegistry"][0]["capabilities"].remove("html")
        result = self.validate(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("does not support target adapter" in item for item in result["errors"]))

    def test_registered_older_component_version_can_resolve(self) -> None:
        registry = copy.deepcopy(self.registry)
        older = copy.deepcopy(registry["components"][0])
        older["version"] = "0.9.0"
        registry["components"].append(older)
        deck = copy.deepcopy(self.deck)
        deck["slides"][0]["content"][1]["componentVersion"] = "0.9.0"
        result = self.validate_with_registry(deck, registry)
        self.assertTrue(result["valid"], result)


if __name__ == "__main__":
    unittest.main()
