#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Create a deterministic, read-only inventory of a component-library source."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any, Iterable


TEXT_EXTENSIONS = {
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".vue",
    ".svelte",
    ".html",
    ".css",
    ".scss",
    ".json",
    ".md",
}
ASSET_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".svg",
    ".woff",
    ".woff2",
    ".ttf",
    ".otf",
}
INSPECT_EXTENSIONS = TEXT_EXTENSIONS | ASSET_EXTENSIONS | {".pptx", ".fig"}
SKIP_DIRS = {
    ".git",
    ".next",
    ".nuxt",
    "node_modules",
    "dist",
    "build",
    "coverage",
    "__pycache__",
}
EXPORT_PATTERNS = [
    re.compile(r"export\s+default\s+(?:function|class)\s+([A-Z][A-Za-z0-9_]*)"),
    re.compile(r"export\s+default\s+([A-Z][A-Za-z0-9_]*)\s*;?"),
    re.compile(r"export\s+(?:function|class|const|let|var)\s+([A-Z][A-Za-z0-9_]*)"),
]
PRIVATE_COMPONENT_PATTERNS = [
    re.compile(
        r"(?:const|let|var)\s+([A-Z][A-Za-z0-9_]*)\s*:\s*"
        r"(?:React\.)?(?:FC|FunctionComponent)\b"
    )
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def iter_files(source: Path, include_hidden: bool, max_files: int) -> Iterable[Path]:
    if source.is_file():
        yield source
        return
    count = 0
    for path in sorted(source.rglob("*"), key=lambda item: item.as_posix().lower()):
        if not path.is_file():
            continue
        relative = path.relative_to(source)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        if not include_hidden and any(part.startswith(".") for part in relative.parts):
            continue
        if path.suffix.lower() not in INSPECT_EXTENSIONS and path.name.lower() not in {
            "license",
            "license.txt",
            "license.md",
        }:
            continue
        count += 1
        if count > max_files:
            raise ValueError(f"Source exceeds --max-files={max_files}")
        yield path


def read_text(path: Path, limit: int = 2_000_000) -> str:
    if path.stat().st_size > limit:
        return ""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")


def inspect_pptx(path: Path) -> dict[str, Any]:
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
        slides = [name for name in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)]
        media = [name for name in names if name.startswith("ppt/media/") and not name.endswith("/")]
        themes = [name for name in names if name.startswith("ppt/theme/") and name.endswith(".xml")]
        return {"path": path.name, "slides": len(slides), "media": len(media), "themes": len(themes)}
    except (OSError, zipfile.BadZipFile) as exc:
        return {"path": path.name, "error": str(exc)}


def inspect(source: Path, include_hidden: bool, max_files: int) -> dict[str, Any]:
    if not source.exists():
        raise ValueError(f"Source does not exist: {source}")

    base = source if source.is_dir() else source.parent
    files = list(iter_files(source, include_hidden, max_files))
    inventory_files: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    asset_files: list[dict[str, Any]] = []
    pptx_files: list[dict[str, Any]] = []
    license_evidence: list[dict[str, Any]] = []
    package: dict[str, Any] | None = None
    warnings: list[str] = []

    for path in files:
        relative = path.relative_to(base).as_posix()
        identity = sha256(path)
        inventory_files.append(
            {
                "path": relative,
                "extension": path.suffix.lower(),
                "size": path.stat().st_size,
                "sha256": identity,
            }
        )

        lower_name = path.name.lower()
        if lower_name == "package.json":
            try:
                data = json.loads(read_text(path))
                package = {
                    "name": data.get("name"),
                    "version": data.get("version"),
                    "license": data.get("license"),
                    "type": data.get("type"),
                    "exports": data.get("exports"),
                    "dependencies": sorted((data.get("dependencies") or {}).keys()),
                    "peerDependencies": sorted((data.get("peerDependencies") or {}).keys()),
                    "devDependencies": sorted((data.get("devDependencies") or {}).keys()),
                }
                if data.get("license"):
                    license_evidence.append({"kind": "package-json", "value": data.get("license"), "path": relative})
            except (json.JSONDecodeError, OSError) as exc:
                warnings.append(f"Could not parse {relative}: {exc}")

        if lower_name.startswith("license"):
            license_evidence.append({"kind": "license-file", "path": relative, "sha256": identity})

        suffix = path.suffix.lower()
        if suffix in ASSET_EXTENSIONS:
            asset_files.append(
                {
                    "path": relative,
                    "kind": suffix.lstrip("."),
                    "size": path.stat().st_size,
                    "sha256": identity,
                }
            )
            continue
        if suffix in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
            text = read_text(path)
            names: set[str] = set()
            for pattern in EXPORT_PATTERNS:
                names.update(pattern.findall(text))
            private_names: set[str] = set()
            for pattern in PRIVATE_COMPONENT_PATTERNS:
                private_names.update(pattern.findall(text))
            for name in sorted(names):
                path_parts = {part.lower() for part in Path(relative).parts}
                kind_hint = "layout-or-slide" if "slides" in path_parts else "component"
                candidates.append(
                    {
                        "name": name,
                        "sourcePath": relative,
                        "sourceKind": suffix.lstrip("."),
                        "exportName": name,
                        "visibility": "exported",
                        "kindHint": kind_hint,
                        "status": "candidate",
                    }
                )
            for name in sorted(private_names - names):
                path_parts = {part.lower() for part in Path(relative).parts}
                kind_hint = "component-helper" if "slides" in path_parts else "component"
                candidates.append(
                    {
                        "name": name,
                        "sourcePath": relative,
                        "sourceKind": suffix.lstrip("."),
                        "visibility": "private",
                        "kindHint": kind_hint,
                        "status": "candidate-private",
                    }
                )
        elif suffix in {".vue", ".svelte"}:
            candidates.append(
                {
                    "name": path.stem,
                    "sourcePath": relative,
                    "sourceKind": suffix.lstrip("."),
                    "status": "candidate",
                }
            )
        elif suffix == ".pptx":
            pptx_files.append(inspect_pptx(path))
        elif suffix == ".fig":
            warnings.append(f"{relative}: binary Figma file requires Figma tooling for semantic inspection")

        if suffix == ".md":
            notice = read_text(path)
            match = re.search(r"(?im)^.*(?:all rights reserved|copyright|license).*$", notice)
            if match:
                notice_value = match.group(0).strip()[:240]
                license_evidence.append(
                    {
                        "kind": "text-notice",
                        "path": relative,
                        "value": notice_value,
                    }
                )
                if "all rights reserved" in notice_value.casefold():
                    warnings.append(
                        f"{relative}: All Rights Reserved notice requires explicit reuse authority"
                    )

    digest = hashlib.sha256()
    for item in inventory_files:
        digest.update(item["path"].encode("utf-8"))
        digest.update(item["sha256"].encode("ascii"))

    if not license_evidence:
        warnings.append("No license evidence found; ownership and reuse permission remain unknown")
    if package is not None and not package.get("license"):
        warnings.append("package.json has no license field; package reuse permission remains unverified")
    if not candidates and not pptx_files:
        warnings.append("No component export candidates or PPTX files were detected")

    return {
        "schemaVersion": "1.0",
        "source": {
            "path": str(source.resolve()),
            "kind": "directory" if source.is_dir() else "file",
            "identity": f"sha256:{digest.hexdigest()}",
        },
        "package": package,
        "licenseEvidence": license_evidence,
        "summary": {
            "files": len(inventory_files),
            "bytes": sum(item["size"] for item in inventory_files),
            "componentCandidates": len(candidates),
            "assetFiles": len(asset_files),
            "pptxFiles": len(pptx_files),
        },
        "componentCandidates": candidates,
        "assets": asset_files,
        "pptx": pptx_files,
        "files": inventory_files,
        "warnings": warnings,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Source file or directory")
    parser.add_argument("--output", type=Path, help="Optional output JSON path")
    parser.add_argument("--include-hidden", action="store_true")
    parser.add_argument("--max-files", type=int, default=5000)
    args = parser.parse_args()

    try:
        result = inspect(args.source, args.include_hidden, args.max_files)
    except ValueError as exc:
        print(json.dumps({"valid": False, "errors": [str(exc)]}, ensure_ascii=False, indent=2))
        return 1

    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
