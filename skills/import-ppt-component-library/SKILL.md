---
name: import-ppt-component-library
description: Inspect, normalize, adapt, register, and validate reusable presentation component libraries for structured PPT systems. Use when the user wants to import or update React/TSX, HTML/CSS, Figma, PPTX, chart, diagram, motion, or internal design-system components so they can be safely consumed by an editable slide model across HTML, PPTX, PDF, or image renderers.
---

# Import PPT Component Library

Turn an external or internal component source into a governed PPT Component Registry. Do not treat "renders in one environment" as proof that a component is reusable, editable, licensed, or portable.

## Non-negotiable contract

- Keep component ingestion separate from deck authoring. This skill produces a registry; `$build-workforceos-ppt` consumes approved registry entries.
- Preserve source identity, ownership, license evidence, component version, and import decisions.
- Normalize component meaning and props before binding renderer implementations.
- Declare HTML, PPTX, PDF, PNG, and other adapter capabilities independently.
- Never claim a rasterized component is semantically editable.
- Use Style Pack tokens instead of importing hardcoded brand values blindly.
- Route page-level structures to the Layout Registry; do not mislabel every slide or template as a component.
- Quarantine unknown-license code and assets. Do not copy or install external packages without user authorization.
- Validate representative fixtures in every claimed output adapter. Skipped checks remain `unknown`.
- License the original skill code, contracts, fixtures, and styles under `AGPL-3.0-only`; preserve every third-party source's own license. Read [LICENSE](LICENSE) for the notice and authoritative terms links.

## Route the request

Classify the operation:

- **Audit**: inventory a component source and report importability without changing a registry.
- **Import**: create a new registry or add approved components.
- **Update**: compare a new source version with registered components and plan compatible migrations.
- **Reconcile**: merge duplicates, split overloaded components, or align competing libraries.
- **Adapter completion**: add a missing HTML, PPTX, PDF, static, or creative adapter for an existing component.

Classify the source:

- React/TSX, Vue, Svelte, HTML/CSS, or Web Components;
- Figma component sets, variants, variables, and instances;
- PPTX masters, repeated shape groups, charts, diagrams, and page furniture;
- chart, diagram, icon, motion, or creative-runtime libraries;
- an existing Component Registry.

## Workflow

### 1. Establish scope and authority

Identify:

- source location and fixed version or file identity;
- target registry and owning product;
- desired output adapters;
- whether the task is audit-only or may create adapters and registry files;
- ownership, license, confidentiality, and redistribution constraints;
- required editability and supported Style Packs.

Read local canonical context and ADRs before changing a product registry. Do not infer permission to install dependencies, publish packages, or modify product runtimes from an audit request.

### 2. Inventory the source

For local code or file libraries, run:

```bash
python scripts/inspect_component_library.py path/to/source --output source-inventory.json
```

The inventory is evidence, not an approved registry. Review exports, files, package metadata, license evidence, hashes, dependencies, and candidate component names.
Omit `--output` for an audit that must remain filesystem-read-only; the inventory is then printed to stdout.

For source-specific inspection, read only the applicable guide:

- [references/react-html-import.md](references/react-html-import.md)
- [references/figma-import.md](references/figma-import.md)
- [references/pptx-import.md](references/pptx-import.md)

For online library discovery or broad capability expansion, read [references/external-source-catalog.md](references/external-source-catalog.md) and inspect [assets/reference-source-catalog.json](assets/reference-source-catalog.json). Treat it as a shortlist, not vendored code or permanent license proof. Reverify the exact repository revision and license before importing.

For `metric-card`, `trend-line`, `comparison-bars`, `process-flow`, `architecture-map`, `org-chart`, or `timeline`, read [references/core-component-pack.md](references/core-component-pack.md) first. These seven original semantic components are already registered and have deterministic HTML and PPTX operation-plan compilers. Do not search for or install an external implementation unless the bundled contract cannot meet the request.

Query the bundled catalog without loading it all into context:

```bash
python scripts/query_reference_source_catalog.py --blueprint process-flow
python scripts/query_reference_source_catalog.py --capability chart
```

Compile a bundled component without loading an external package:

```bash
python scripts/compile_core_component.py metric-card \
  --target html \
  --props '{"value":42,"unit":"%","label":"Automation coverage"}'
```

### 3. Classify objects correctly

Classify each candidate as one of:

- `primitive`: text, shape, icon, image, connector;
- `content-component`: metric card, quote, evidence panel, person card;
- `data-component`: chart, table, scorecard, data label;
- `diagram-component`: process node, timeline step, architecture group;
- `page-furniture`: header, footer, citation, page number, navigation;
- `creative-component`: versioned interactive or realtime runtime;
- `layout`: page-level slot and relationship contract;
- `asset`: image, icon, font, texture, or other source material;
- `not-importable`: application shell, business-specific screen, unlicensed source, or unstable implementation detail.

Send layouts to the Layout Registry and assets to the Asset Ledger. Keep only reusable expression units in the Component Registry.

### 4. Make a transfer decision

Read [references/source-boundaries.md](references/source-boundaries.md).

Assign one decision per candidate:

- `DIRECT_ASSET`: authorized source or component may be imported directly;
- `PRINCIPLE_ONLY`: learn the behavior or composition principle and reimplement;
- `ADAPTER_REQUIRED`: source implementation may remain, but product adapters and contracts are required;
- `DO_NOT_USE`: do not import or expose the candidate.

Record the evidence behind the decision. A license string in `package.json` is evidence, not a complete legal conclusion.

### 5. Normalize the component contract

Read [references/component-contract.md](references/component-contract.md).

Create one descriptor per approved component with:

- stable `id`, semantic version, category, and source identity;
- semantic types and roles;
- typed `propsSchema`, variants, slots, and defaults;
- Style Pack token bindings;
- layout and density constraints;
- accessibility and reading-order behavior;
- adapter declarations and editability boundaries;
- fallback, fixtures, validation expectations, and provenance.

Do not expose renderer-only props such as arbitrary CSS coordinates as the primary authoring Interface.

### 6. Define adapter mappings

Read [references/adapter-contract.md](references/adapter-contract.md).

For each output adapter, declare:

- `native`: implemented directly in that output model;
- `mapped`: translated to another native component or shape set;
- `rendered`: flattened to an image or other rendered artifact;
- `unsupported`: intentionally unavailable;
- `unknown`: not yet verified.

For `native` or `mapped`, identify the implementation and verify semantic editability. For `rendered`, declare `flattened` or `external` editability and provide a fallback.

### 7. Build the Component Registry

Use [assets/component-registry.example.json](assets/component-registry.example.json) as the original seven-component core registry and schema example.
Use [assets/core-component-fixtures.json](assets/core-component-fixtures.json) as its default and stress fixture matrix.
Use [assets/deck-with-component.example.json](assets/deck-with-component.example.json) to verify the handoff into `$build-workforceos-ppt`.
Use [assets/style-pack-with-component.example.json](assets/style-pack-with-component.example.json) with that deck fixture.

Keep the registry versioned and deterministic. Store component identity separately from a deck. A deck should reference `componentId`, `componentVersion`, and semantic props rather than embed copied component code.

Run:

```bash
python scripts/validate_component_registry.py path/to/component-registry.json
```

Use `--strict` before approving a production registry. The schema example intentionally records adapter evidence as `unknown`, so strict mode must reject it until real render and export evidence replaces those values.

### 8. Create representative fixtures

Read [references/validation.md](references/validation.md).

Create the smallest fixtures that exercise:

- default and material variants;
- minimum and maximum content;
- long Chinese and English text;
- missing optional assets;
- Style Pack token changes;
- HTML and PPTX implementations;
- static fallback and reduced motion when applicable.

Do not validate only a polished happy path.

### 9. Integrate with the PPT builder

After approval, provide:

- registry identity and version;
- imported, adapted, quarantined, and rejected component lists;
- adapter capability matrix;
- migration map from source exports to component IDs;
- validation results and remaining unknowns.

The consuming deck model should use:

```json
{
  "componentRegistryRef": {
    "id": "workforceos-ppt-components",
    "version": "1.1.0"
  },
  "componentId": "metric-card",
  "componentVersion": "1.0.0",
  "props": {
    "value": 42,
    "label": "Completed worklines"
  }
}
```

Do not make the source package, Figma file, or PPTX master the canonical deck state.

When consuming the bundled core registry, run `scripts/compile_core_component.py` for the selected target. Treat the HTML fragment or PPTX operation plan as an adapter input. Do not upgrade registry evidence from `unknown` until the consuming renderer has produced and inspected the live or exported artifact.

For a complete deck package, run:

```bash
python scripts/compile_deck_components.py path/to/deck.json \
  --target pptx --strict
```

This preserves `slideId`, `nodeId`, component identity, role, and semantic props in the compiled handoff. Resolve any reported non-core component through its own approved registry adapter.

## Delivery receipt

Report:

- source identity and inspection scope;
- registry path, ID, and version, or `N/A` for an audit that creates no registry;
- component counts by classification and transfer decision;
- adapter coverage and editability;
- license/ownership warnings;
- validation pass, fail, and unknown results;
- product files changed, if any;
- next required decision.

## License scope

Treat this skill's original files as `AGPL-3.0-only`. Do not infer that an imported package, user asset, font, template, screenshot, or external reference inherits that license. Preserve its provenance and license separately in the registry or Asset Ledger.

## Failure rules

- Do not install a source package merely to inspect it unless authorized.
- Do not infer props solely from a screenshot when source or design metadata is available.
- Do not wrap an entire application screen and call it a reusable PPT component.
- Do not use filenames or export order as persistent component identity.
- Do not silently replace product tokens with a third-party visual system.
- Do not claim HTML behavior proves PPTX support.
- Do not approve a registry containing `DO_NOT_USE` entries.

## Resource routing

- Read [references/component-contract.md](references/component-contract.md) for the registry and descriptor schema.
- Read [references/adapter-contract.md](references/adapter-contract.md) before declaring cross-renderer support.
- Read exactly one or more applicable source guides: [references/react-html-import.md](references/react-html-import.md), [references/figma-import.md](references/figma-import.md), or [references/pptx-import.md](references/pptx-import.md).
- Read [references/validation.md](references/validation.md) before approving fixtures or a registry version.
- Read [references/source-boundaries.md](references/source-boundaries.md) before importing third-party code, templates, fonts, icons, or artwork.
- Read [references/external-source-catalog.md](references/external-source-catalog.md) when choosing visual, chart, infographic, flow, hierarchy, or graph libraries from the web.
- Read [references/core-component-pack.md](references/core-component-pack.md) when using or extending the seven bundled core components.
