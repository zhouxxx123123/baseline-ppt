#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Verify AGPL scope and SPDX metadata for the original PPT skill suite."""

from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUILD_ROOT = ROOT.parent / "build-workforceos-ppt"
LICENSE_ID = "AGPL-3.0-only"


class LicenseMetadataTests(unittest.TestCase):
    def test_both_skills_have_agpl_only_notices(self) -> None:
        for skill_root in (ROOT, BUILD_ROOT):
            notice = (skill_root / "LICENSE").read_text(encoding="utf-8")
            self.assertIn(f"SPDX-License-Identifier: {LICENSE_ID}", notice)
            self.assertIn("version 3 only", notice)
            self.assertIn("Third-party", notice)

    def test_registry_and_core_assets_declare_agpl(self) -> None:
        registry = json.loads((ROOT / "assets" / "component-registry.example.json").read_text(encoding="utf-8"))
        self.assertEqual(LICENSE_ID, registry["library"]["license"])
        for component in registry["components"]:
            self.assertEqual(LICENSE_ID, component["source"]["license"])
            self.assertIn(LICENSE_ID, component["source"]["licenseEvidence"])
        for name in (
            "core-component-fixtures.json",
            "deck-with-component.example.json",
            "style-pack-with-component.example.json",
        ):
            asset = json.loads((ROOT / "assets" / name).read_text(encoding="utf-8"))
            self.assertEqual(LICENSE_ID, asset["license"])
        for name in ("deck-package.example.json", "style-pack.example.json"):
            asset = json.loads((BUILD_ROOT / "assets" / name).read_text(encoding="utf-8"))
            self.assertEqual(LICENSE_ID, asset["license"])

    def test_original_executable_sources_have_spdx_headers(self) -> None:
        sources = list((ROOT / "scripts").glob("*.py"))
        sources.extend((BUILD_ROOT / "scripts").glob("*.py"))
        sources.extend((BUILD_ROOT / "scripts").glob("*.mjs"))
        sources.append(ROOT / "assets" / "core-component-styles.css")
        for source in sources:
            with self.subTest(source=source.name):
                head = "\n".join(source.read_text(encoding="utf-8").splitlines()[:4])
                self.assertIn(f"SPDX-License-Identifier: {LICENSE_ID}", head)

    def test_external_catalog_preserves_source_licenses(self) -> None:
        catalog = json.loads((ROOT / "assets" / "reference-source-catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(LICENSE_ID, catalog["catalogLicense"])
        source_licenses = {source["id"]: source["license"] for source in catalog["sources"]}
        self.assertEqual("MIT", source_licenses["shadcn-ui"])
        self.assertEqual("Apache-2.0", source_licenses["apache-echarts"])
        self.assertTrue(source_licenses["coss-origin"].startswith("mixed:"))


if __name__ == "__main__":
    unittest.main()
