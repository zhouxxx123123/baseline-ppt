#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Tests for deck-to-core-component compilation."""

from __future__ import annotations

import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
DECK_PATH = ROOT / "assets" / "deck-with-component.example.json"
sys.path.insert(0, str(SCRIPTS))

SPEC = importlib.util.spec_from_file_location("compile_deck_components", SCRIPTS / "compile_deck_components.py")
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load compile_deck_components.py")
COMPILER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(COMPILER)


class DeckComponentCompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.deck = json.loads(DECK_PATH.read_text(encoding="utf-8"))

    def test_demo_deck_compiles_all_seven_components(self) -> None:
        for target in ("html", "pptx"):
            with self.subTest(target=target):
                result = COMPILER.compile_deck_components(copy.deepcopy(self.deck), target)
                self.assertEqual(7, result["metrics"]["compiled"])
                self.assertEqual([], result["unresolved"])
                self.assertEqual(7, len({item["componentId"] for item in result["instances"]}))

    def test_slide_and_node_identity_are_preserved(self) -> None:
        result = COMPILER.compile_deck_components(copy.deepcopy(self.deck), "pptx")
        metric = next(item for item in result["instances"] if item["componentId"] == "metric-card")
        self.assertEqual("registered-metric-card", metric["slideId"])
        self.assertEqual("automation-metric", metric["nodeId"])
        self.assertEqual("自动化覆盖率", metric["semanticProps"]["label"])

    def test_wrong_component_version_is_rejected(self) -> None:
        broken = copy.deepcopy(self.deck)
        broken["slides"][0]["content"][1]["componentVersion"] = "2.0.0"
        with self.assertRaises(COMPILER.ComponentInputError):
            COMPILER.compile_deck_components(broken, "html")

    def test_non_core_component_is_reported(self) -> None:
        changed = copy.deepcopy(self.deck)
        changed["slides"][0]["content"][1]["componentId"] = "custom-widget"
        result = COMPILER.compile_deck_components(changed, "html")
        self.assertEqual(6, result["metrics"]["compiled"])
        self.assertEqual("custom-widget", result["unresolved"][0]["componentId"])


if __name__ == "__main__":
    unittest.main()
