# Layout and Style Pack contracts

Constrain generation with registered capabilities while preserving room for different visual systems.

## Layout registry

Define each layout with:

```json
{
  "id": "comparison-balanced",
  "contentShapes": ["comparison"],
  "requiredRoles": ["title", "left", "right"],
  "optionalRoles": ["caption", "citation"],
  "allowedNodeTypes": ["text", "media", "metric", "citation"],
  "allowedComponents": ["metric-card"],
  "componentConstraints": {
    "metric-card": {"min": 0, "max": 4}
  },
  "assetSlots": [
    {"role": "left", "ratios": ["4:3", "1:1"]},
    {"role": "right", "ratios": ["4:3", "1:1"]}
  ],
  "density": "medium",
  "invariants": ["equal-column-weight", "title-safe-zone"],
  "capabilities": ["html", "pptx", "pdf"],
  "rendererVersion": "1"
}
```

The registry is a contract, not a screenshot catalog. Register relationships and constraints that validators can inspect.

`allowedComponents` is optional. When present, it limits which Component Registry identities may occupy the layout. `componentConstraints` may add count or slot constraints without moving component implementation details into the layout.

## Style Pack

Define:

- typography roles and fallback fonts;
- color tokens with contrast expectations;
- spacing and grid tokens;
- corner, stroke, shadow, and surface language;
- image treatment and crop rules;
- data visualization palette;
- motion grammar and reduced-motion behavior;
- supported layout IDs and output adapters;
- brand assets and their provenance.

Use tokens instead of hardcoded values in generated pages. Allow intentional per-slide overrides only as explicit model fields.

## Layout selection

Score candidates against:

1. information relationship and reading order;
2. required roles and node types;
3. content volume and density;
4. asset availability and aspect ratio;
5. audience distance and minimum type size;
6. target renderer and export capability;
7. deck rhythm and recent layout repetition.

Choose the highest-fitting layout and record the reason. If no candidate preserves the information, revise the content structure before registering a new layout.

## Extension rules

Add a layout only when:

- the information relationship is not expressible by existing layouts;
- the layout has clear required/optional roles;
- HTML/PPTX/PDF capability is declared rather than assumed;
- geometry and overflow rules are testable;
- at least one representative example proves the layout.

Do not add a layout for a color change, a different illustration, or a reference screenshot's decorative arrangement.

## Rhythm rules

- Avoid repeating the same composition for more than two consecutive information-heavy slides unless repetition is the rhetorical device.
- Alternate density deliberately: thesis/space → evidence/density → synthesis/space.
- Keep chapter transitions visually distinct but token-compatible.
- Use full-bleed imagery only when the image carries the message.
- Keep navigation, citations, and page furniture in stable safe zones.
