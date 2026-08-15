#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Unit tests for the external source catalog validator."""

from __future__ import annotations

import copy
import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = ROOT / "scripts" / "validate_reference_source_catalog.py"
CATALOG_PATH = ROOT / "assets" / "reference-source-catalog.json"

SPEC = importlib.util.spec_from_file_location("validate_reference_source_catalog", VALIDATOR_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load {VALIDATOR_PATH}")
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


class SourceCatalogValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

    def test_catalog_is_valid(self) -> None:
        result = VALIDATOR.validate_catalog(copy.deepcopy(self.catalog))
        self.assertTrue(result["valid"], result)
        self.assertEqual([], result["warnings"])

    def test_catalog_license_is_required(self) -> None:
        broken = copy.deepcopy(self.catalog)
        del broken["catalogLicense"]
        result = VALIDATOR.validate_catalog(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("catalogLicense" in item for item in result["errors"]))

    def test_unknown_source_mapping_is_rejected(self) -> None:
        broken = copy.deepcopy(self.catalog)
        broken["blueprints"][0]["sourceSuggestions"].append("missing-library")
        result = VALIDATOR.validate_catalog(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("unknown IDs" in item for item in result["errors"]))

    def test_do_not_use_source_cannot_feed_blueprint(self) -> None:
        broken = copy.deepcopy(self.catalog)
        broken["blueprints"][0]["sourceSuggestions"].append("coss-origin")
        result = VALIDATOR.validate_catalog(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("DO_NOT_USE" in item for item in result["errors"]))

    def test_conditional_source_cannot_default_to_direct_import(self) -> None:
        broken = copy.deepcopy(self.catalog)
        broken["sources"][4]["defaultTransferDecision"] = "DIRECT_ASSET"
        result = VALIDATOR.validate_catalog(broken)
        self.assertFalse(result["valid"])
        self.assertTrue(any("conditional sources" in item for item in result["errors"]))


if __name__ == "__main__":
    unittest.main()
