# Component Registry contract

Use a Component Registry to describe reusable presentation expression units independently from decks and renderer implementations.

## Registry

Require:

```json
{
  "schemaVersion": "1.0",
  "library": {
    "id": "workforceos-ppt-components",
    "name": "WorkforceOS PPT Components",
    "version": "1.0.0",
    "source": "internal",
    "ownership": "company-owned",
    "license": "AGPL-3.0-only"
  },
  "components": []
}
```

Version the registry separately from each component. Updating one component does not require changing every component version. A registry snapshot may contain multiple versions of one component ID; the unique key is `(id, version)`.

## Component descriptor

Require:

- `id`: stable lowercase semantic slug;
- `version`: semantic or product-defined version;
- `name`: human-facing name;
- `category`: primitive, content, data, diagram, furniture, or creative;
- `source`: kind, location, license, ownership, immutable identity, and license evidence;
- `semanticTypes`: model node types it can render;
- `semanticRoles`: roles it can fulfill in a layout;
- `propsSchema`: author-facing typed props;
- `variants`: intentional semantic or visual variants;
- `tokenBindings`: Style Pack token references;
- `layoutConstraints`: size, density, slot, ratio, and content constraints;
- `adapters`: per-output implementation status and editability;
- `fallback`: deterministic behavior when an adapter is unavailable;
- `validation`: fixtures and required checks;
- `provenance`: derivation and transfer decision.

## Props schema

Use semantic props:

```json
{
  "value": {"type": "number", "required": true},
  "unit": {"type": "string"},
  "label": {"type": "string", "required": true},
  "trend": {
    "type": "enum",
    "values": ["up", "down", "neutral"],
    "default": "neutral"
  }
}
```

Avoid primary props such as `left`, `top`, arbitrary CSS strings, internal DOM refs, or renderer event objects. Put optional renderer hints behind a discardable adapter namespace.

## Slots

Use slots when a component owns a repeatable internal composition:

```json
{
  "slots": {
    "icon": {"accepts": ["media", "shape"], "required": false},
    "value": {"accepts": ["metric"], "required": true},
    "caption": {"accepts": ["text", "citation"], "required": false}
  }
}
```

Slots are not page layouts. A component should not own arbitrary page positioning.

## Component versus layout boundary

Treat an object as a component only when it can appear in multiple page layouts, owns a bounded internal composition, accepts semantic props, and does not own slide identity, navigation, page numbering, or the whole 16:9 canvas.

Treat it as a layout or fixture when it owns page-level safe zones, title placement, global navigation, or a complete business-specific slide. Private helpers inside a full slide may still become components after independent normalization.

## Component identity in a deck

Reference components by identity and props:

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

The deck stores meaning and chosen component identity, not copied JSX or PowerPoint XML.

## Versioning rules

- Patch: behavior and rendering fixes without contract changes.
- Minor: backward-compatible props, variants, or adapters.
- Major: incompatible semantic roles, required props, or behavior.
- Preserve old component and adapter versions until registered deck migrations exist.
- Record source-version and component-version mappings explicitly.
