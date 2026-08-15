#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Unit tests for reference source catalog queries."""

from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
QUERY_PATH = ROOT / "scripts" / "query_reference_source_catalog.py"
CATALOG_PATH = ROOT / "assets" / "reference-source-catalog.json"

SPEC = importlib.util.spec_from_file_location("query_reference_source_catalog", QUERY_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load {QUERY_PATH}")
QUERY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(QUERY)


class CatalogQueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

    def test_process_flow_resolves_sources(self) -> None:
        result = QUERY.query(self.catalog, blueprint_id="process-flow")
        self.assertEqual(1, result["count"]["blueprints"])
        self.assertEqual({"mermaid", "xyflow", "antv-g6"}, {item["id"] for item in result["sources"]})

    def test_chart_capability_returns_data_sources(self) -> None:
        result = QUERY.query(self.catalog, capability="chart")
        self.assertGreaterEqual(result["count"]["sources"], 5)
        self.assertIn("trend-line", {item["id"] for item in result["blueprints"]})

    def test_unknown_blueprint_returns_empty_result(self) -> None:
        result = QUERY.query(self.catalog, blueprint_id="not-a-component")
        self.assertEqual({"blueprints": 0, "sources": 0}, result["count"])


if __name__ == "__main__":
    unittest.main()
