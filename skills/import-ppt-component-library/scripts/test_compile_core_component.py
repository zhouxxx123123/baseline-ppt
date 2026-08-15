#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Tests for the original core PPT component compiler."""

from __future__ import annotations

import copy
import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMPILER_PATH = ROOT / "scripts" / "compile_core_component.py"
FIXTURES_PATH = ROOT / "assets" / "core-component-fixtures.json"
REGISTRY_PATH = ROOT / "assets" / "component-registry.example.json"

SPEC = importlib.util.spec_from_file_location("compile_core_component", COMPILER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load {COMPILER_PATH}")
COMPILER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(COMPILER)


class CoreComponentCompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fixtures = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))["fixtures"]
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))

    def test_every_registered_component_has_two_fixtures(self) -> None:
        counts: dict[str, int] = {}
        for fixture in self.fixtures:
            counts[fixture["componentId"]] = counts.get(fixture["componentId"], 0) + 1
        registered = {item["id"] for item in self.registry["components"]}
        self.assertEqual(COMPILER.COMPONENT_IDS, registered)
        self.assertEqual(registered, set(counts))
        self.assertTrue(all(counts[component_id] >= 2 for component_id in registered))

    def test_every_fixture_compiles_to_both_targets(self) -> None:
        for fixture in self.fixtures:
            for target in ("html", "pptx"):
                with self.subTest(fixture=fixture["id"], target=target):
                    result = COMPILER.compile_component(fixture["componentId"], fixture["props"], target)
                    self.assertEqual(fixture["componentId"], result["componentId"])
                    self.assertEqual(target, result["target"])
                    self.assertEqual("1.0.0", result["componentVersion"])

    def test_html_is_semantic_and_escapes_content(self) -> None:
        result = COMPILER.compile_component(
            "metric-card",
            {"value": 7, "label": "<script>alert(1)</script>"},
            "html",
        )
        markup = result["output"]["markup"]
        self.assertIn('data-component="metric-card"', markup)
        self.assertEqual("assets/core-component-styles.css", result["output"]["stylesheet"])
        self.assertNotIn("<script>", markup)
        self.assertIn("&lt;script&gt;", markup)

    def test_chart_pptx_plan_uses_editable_native_chart(self) -> None:
        result = COMPILER.compile_component(
            "trend-line",
            {"categories": ["A", "B"], "series": [{"name": "Actual", "values": [1, 2]}]},
            "pptx",
        )
        chart = next(item for item in result["output"]["operations"] if item["op"] == "chart")
        self.assertTrue(chart["editable"])
        self.assertTrue(chart["dataEditable"])
        self.assertEqual("line", chart["chartType"])

    def test_diagram_pptx_plans_never_flatten(self) -> None:
        for fixture in self.fixtures:
            if fixture["componentId"] not in {"process-flow", "architecture-map", "org-chart", "timeline"}:
                continue
            result = COMPILER.compile_component(fixture["componentId"], fixture["props"], "pptx")
            self.assertEqual([], result["output"]["flattenedRegions"])
            self.assertFalse(any(item["op"] == "image" for item in result["output"]["operations"]))

    def test_pptx_boxes_stay_inside_requested_component_bounds(self) -> None:
        width, height = 10.0, 5.2
        for fixture in self.fixtures:
            result = COMPILER.compile_component(
                fixture["componentId"], fixture["props"], "pptx", width=width, height=height
            )
            for operation in result["output"]["operations"]:
                box = operation.get("box")
                if not isinstance(box, dict):
                    continue
                with self.subTest(fixture=fixture["id"], operation=operation["id"]):
                    self.assertGreaterEqual(box["x"], 0)
                    self.assertGreaterEqual(box["y"], 0)
                    self.assertLessEqual(box["x"] + box["w"], width + 1e-9)
                    self.assertLessEqual(box["y"] + box["h"], height + 1e-9)

    def test_unknown_edge_reference_is_rejected(self) -> None:
        with self.assertRaises(COMPILER.ComponentInputError):
            COMPILER.compile_component(
                "process-flow",
                {
                    "nodes": [{"id": "start", "label": "Start"}],
                    "edges": [{"from": "start", "to": "missing"}],
                },
                "html",
            )

    def test_org_cycle_is_rejected_by_pptx_layout(self) -> None:
        with self.assertRaises(COMPILER.ComponentInputError):
            COMPILER.compile_component(
                "org-chart",
                {
                    "people": [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}],
                    "reportingLines": [{"from": "a", "to": "b"}, {"from": "b", "to": "a"}],
                },
                "pptx",
            )

    def test_component_limits_are_enforced(self) -> None:
        nodes = [{"id": f"node-{index}", "label": str(index)} for index in range(13)]
        with self.assertRaises(COMPILER.ComponentInputError):
            COMPILER.compile_component("process-flow", {"nodes": nodes, "edges": []}, "pptx")

    def test_compilation_is_deterministic(self) -> None:
        fixture = copy.deepcopy(self.fixtures[0])
        first = COMPILER.compile_component(fixture["componentId"], fixture["props"], "pptx")
        second = COMPILER.compile_component(fixture["componentId"], fixture["props"], "pptx")
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
