# External source catalog

Use `assets/reference-source-catalog.json` to shortlist external design and visualization sources. It stores links and import policy only; no third-party source code is bundled with this skill.

Validate catalog integrity with:

```bash
python scripts/validate_reference_source_catalog.py assets/reference-source-catalog.json --strict
```

## Selection order

1. Start from the required semantic component, not from a visually impressive demo.
2. Prefer sources with a clear repository-level MIT, Apache-2.0, BSD, or ISC license.
3. Use `ADAPTER_REQUIRED` for chart and graph engines that should remain versioned dependencies.
4. Use `PRINCIPLE_ONLY` for distinctive visual expression, motion, or libraries with custom or mixed licensing.
5. Reject whole-repository import when licensing differs by directory.
6. Reverify the exact revision, license file, notices, dependencies, fonts, icons, and example assets before copying or installing anything.

## PPT conversion rules

- Statistical charts: keep data, series, encodings, annotations, and sources semantic. Prefer native PPTX charts when compatible; otherwise use native shapes or a rendered chart with semantic text overlays.
- Process and hierarchy diagrams: keep nodes, edges, groups, ports, reading order, and layout intent semantic. Map simple graphs to PowerPoint shapes and connectors.
- Dense networks: use a graph engine for HTML and a deterministic poster for PPTX, plus semantic title, legend, and callouts.
- Motion and creative effects: treat animation as an HTML capability. Provide reduced motion and a deterministic static PPTX fallback.
- UI components: extract bounded content patterns such as cards, badges, metrics, tables, and evidence panels. Do not import app navigation or forms as slide components by default.

## License risk routing

- `low`: permissive license is visible at repository level; attribution and notice obligations still apply.
- `medium`: custom terms, Commons Clause, directory-specific license, or optional commercial layer. Default to `PRINCIPLE_ONLY` until exact use is reviewed.
- `high`: unclear, conflicting, or incompatible scope. Use `DO_NOT_USE` until resolved.

The catalog review date is evidence of when links were checked, not a guarantee that the repository has not changed.
