# Structured slide model

Use the model as the durable editable record. Renderers may cache derived geometry or code, but those artifacts do not replace semantic content.

## Top-level package

```json
{
  "schemaVersion": "1.0",
  "deck": {
    "id": "semantic-deck-id",
    "title": "Deck title",
    "goal": "Audience outcome",
    "audience": ["Primary audience"],
    "taskType": "proposal",
    "presentationMode": "formal",
    "targetMinutes": 20,
    "stylePackId": "workforceos-dark"
  },
  "componentRegistryRef": {
    "id": "workforceos-ppt-components",
    "version": "1.0.0"
  },
  "layoutRegistry": [],
  "assets": [],
  "slides": [],
  "validation": {}
}
```

## Slide contract

Each slide requires:

- `id`: stable lowercase semantic slug; never use current page number as identity;
- `title`: editor-facing title;
- `purpose`: narrative job;
- `layoutId`: registered layout identity;
- `content`: ordered editable nodes;
- `speakerNotes`: optional unless the deck is a formal talk;
- `citations`: source IDs used by the slide;
- `rendererHints`: optional non-canonical hints that may be discarded safely.

Slide order lives in the `slides` array. Reordering must not change IDs.

## Node contract

Every node requires `id` and `type`. Prefer these semantic node types:

- `text`: title, body, label, quote, caption;
- `media`: image, video poster, screenshot, icon;
- `metric`: value, unit, direction, explanation;
- `table`: columns, rows, highlights;
- `chart`: series, encodings, source, annotations;
- `diagram`: nodes, edges, grouping, reading order;
- `code`: language, code, highlighted lines;
- `citation`: source identity and display form;
- `group`: semantic grouping, not arbitrary absolute-position wrapper;
- `shape`: supporting visual geometry;
- `creative`: versioned runtime node with a standard fallback.

Use semantic roles such as `title`, `subtitle`, `body`, `evidence`, `label`, `caption`, and `callout`. Layouts bind roles to slots.

## Component reference contract

When a reusable component has passed `$import-ppt-component-library`, reference it from a semantic node:

```json
{
  "id": "revenue-metric",
  "type": "metric",
  "componentId": "metric-card",
  "componentVersion": "1.0.0",
  "role": "evidence",
  "props": {
    "value": 18,
    "unit": "%",
    "label": "Repeated location checks"
  }
}
```

- Declare the matching top-level `componentRegistryRef`.
- Keep `type`, `role`, and `props` semantic; the renderer resolves the adapter.
- Do not embed JSX, CSS, PowerPoint XML, or arbitrary coordinates in the node.
- A component reference is valid only when the registry itself passes validation and declares that semantic type, role, component version, required props, and target adapter.
- A renderer may fall back according to the component descriptor, but must preserve the declared editability boundary.

## Asset contract

Record assets once and reference them by `assetId`:

```json
{
  "id": "product-dashboard",
  "kind": "image",
  "path": "images/product-dashboard.png",
  "source": "user-provided",
  "license": "user-owned",
  "alt": "Product dashboard showing campaign progress",
  "width": 1920,
  "height": 1080
}
```

Do not infer ownership. Use `license: "unknown"` until verified and surface it at delivery.

## Editability boundary

Mark flattening explicitly:

- `semantic`: text/data/media remain independently editable;
- `grouped`: a logical group is editable as a unit and may expose children;
- `flattened`: rasterized or otherwise no longer locally editable;
- `external`: rendered by another runtime and represented by a stable node contract.

A screenshot of a chart is not an editable chart. A poster fallback for a creative node is not the creative source.

## Versioning

- Version the schema, layout registry, Component Registry, Style Pack, renderer, and creative node independently.
- Store migrations as explicit transformations.
- Preserve unknown fields when possible during round trips.
- Keep generated HTML/TSX and export files reproducible from a fixed model plus versioned adapters.
