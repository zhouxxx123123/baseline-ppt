# PPTX component import

Use the presentation artifact tooling to inspect the PPTX package visually and structurally.

## Candidate discovery

Look for repeated, meaningful groups such as:

- metric and score cards;
- quote, evidence, and case-study panels;
- process, timeline, and architecture nodes;
- people and organization cards;
- citation, footer, and page-number furniture;
- chart framing and annotation systems;
- reusable diagram shapes.

A full slide is normally a layout or example, not a component.

## Decompose

Record native shape types, grouping, text roles, theme bindings, chart/table semantics, image crops, connectors, reading order, and editability. Split accidental groups and merge only elements that form one reusable semantic unit.

## Normalize

Convert absolute geometry into internal component constraints. Replace theme-specific colors and fonts with Style Pack token bindings. Assign semantic props and roles.

For example:

```text
four grouped shapes + three text boxes
→ metric-card component
→ value/unit/label/trend props
→ surface/text/accent token bindings
```

## Preserve fidelity honestly

- Native charts and tables may map to semantic components.
- SmartArt may require a diagram model or grouped-shape adapter.
- Embedded screenshots remain flattened media.
- Unsupported fonts, effects, or linked assets require fallbacks.
- Masters and layouts belong in Style/Layout systems, not the Component Registry.

## Evidence

Keep the source PPTX identity, slide/shape locations, extracted component fixtures, visual comparison, and export verification. Do not alter the source deck during an audit-only import.
