# Quality gates

Validate progressively. A later visual pass does not excuse an earlier structural failure.

## Gate 1: model and contracts

Check:

- required deck fields and stable semantic IDs;
- unique slide, node, asset, and note identities;
- layout IDs exist and accept the slide's node types/roles;
- asset references resolve and provenance is recorded;
- formal presentation notes align with slide IDs;
- planned time fits the declared budget;
- creative nodes declare fallback and lifecycle contracts.

Run `scripts/validate_deck_package.py`.

## Gate 2: live-render geometry

Render every slide in deterministic validation mode. At each required viewport or canvas, check:

- non-zero slide geometry;
- horizontal and vertical DOM overflow;
- visible content outside the slide bounds;
- broken or incomplete images;
- font readiness and minimum readable size;
- title, navigation, citation, and export safe zones;
- fallback rendering for unsupported creative features.

Run `scripts/validate_render.mjs` when Playwright is available. A skipped run remains unknown.

## Gate 3: visual evidence

Capture evidence from the live renderer, not a design mockup. At minimum, review:

- cover;
- representative normal content page;
- most complex, data-heavy, or asset-heavy page;
- one mobile/responsive state for HTML output;
- one fallback/reduced-motion state when applicable.

Use an evidence matrix:

| slide | viewport/output | structure | render | visual review | export | notes |
| --- | --- | --- | --- | --- | --- | --- |
| opening-thesis | 1600×900 HTML | pass | pass | pass | unknown | pending export |

Allowed states are `pass`, `fail`, and `unknown`. Never infer pass from missing evidence.

## Gate 4: export integrity

Open the delivered artifact and verify:

- expected page count, order, size, and orientation;
- no missing fonts, images, charts, or creative fallbacks;
- no clipped text, blank pages, accidental animation state, or corrupt files;
- requested notes, links, alt text, and citations are present where supported;
- editability claims match the actual object structure;
- file size and resolution are appropriate for the delivery channel.

Browser correctness does not prove PPTX correctness. Validate every requested output adapter separately.

## Automatic fixes

Apply only expression-preserving fixes automatically, such as waiting for fonts, correcting export scale, or resolving a small geometry rounding error.

Ask before:

- major relayout;
- large type reduction;
- content removal or rewriting;
- image replacement or meaningful crop change;
- flattening editable content;
- changing the selected visual direction.

## Delivery severity

- **Block**: broken artifact, missing required content, unresolved overflow, corrupt export, false editability claim, unknown asset license for public delivery.
- **Warn**: optional source unavailable, non-critical fallback used, target adapter not tested.
- **Record unknown**: skipped viewport, unavailable browser/runtime, or output format not generated.
