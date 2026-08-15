# Core component pack

Use the bundled core pack before searching for a third-party source. The seven components are independently implemented from semantic requirements, licensed `AGPL-3.0-only`, and do not embed third-party code, templates, icons, fonts, or artwork. External references retain their own licenses.

Canonical resources:

- Registry: `assets/component-registry.example.json`
- Fixtures: `assets/core-component-fixtures.json`
- Compiler: `scripts/compile_core_component.py`
- HTML stylesheet: `assets/core-component-styles.css`
- Deck handoff: `assets/deck-with-component.example.json`
- Style Pack fixture: `assets/style-pack-with-component.example.json`

Validate the registry for one target while keeping untested evidence visible:

```bash
python scripts/validate_component_registry.py \
  assets/component-registry.example.json --target-adapter pptx
```

## Runtime contract

Compile one semantic component into an HTML fragment:

```bash
python scripts/compile_core_component.py metric-card \
  --target html \
  --props '{"value":42,"unit":"%","label":"Automation coverage"}'
```

Compile one component into an editable PPTX operation plan:

```bash
python scripts/compile_core_component.py process-flow \
  --target pptx \
  --width 10 --height 5.2 \
  --props-file path/to/process-props.json
```

Compile every bundled component reference in a structured deck package:

```bash
python scripts/compile_deck_components.py path/to/deck.json \
  --target pptx --strict
```

The PPTX result is a renderer-neutral operation plan. Resolve its token references through the selected Style Pack, then map `text`, `shape`, `line`, `connector`, and `chart` operations to the target PPTX library. Preserve operation IDs as object names when the library supports them.

Do not call a PPTX operation plan an exported or visually verified PPTX. Keep `render`, `geometry`, and `export` evidence `unknown` until the consuming renderer creates and inspects the artifact.

## Components

| Component | Required semantic props | PPTX mapping | Guardrail |
|---|---|---|---|
| `metric-card` | `value`, `label` | Text boxes and card shape | Keep value numeric in deck data |
| `trend-line` | `categories`, `series` | Native editable line chart | Up to 24 categories and 8 series |
| `comparison-bars` | `categories`, `series` | Native editable bar/column chart | Up to 24 categories and 8 series |
| `process-flow` | `nodes`, `edges` | Shapes and connectors | Up to 12 nodes and 18 edges |
| `architecture-map` | `layers`, `systems`, `interfaces` | Layer groups, system cards, connectors | Up to 8 layers, 24 systems, 36 interfaces |
| `org-chart` | `people`, `reportingLines` | Person cards and connectors | Up to 31 people; reject cycles |
| `timeline` | `events` | Axis, milestone shapes, text | Up to 12 events |

## Selection rules

- Use `metric-card` for one salient value; use a repeated layout for KPI strips.
- Use `trend-line` when ordered change matters; do not use it for unrelated categories.
- Use `comparison-bars` for category or cohort comparison.
- Use `process-flow` for bounded sequence or branching. Use another graph component for dense dependency networks.
- Use `architecture-map` for explicit layers, systems, and interfaces. Split the slide when it exceeds its limits.
- Use `org-chart` only for reporting or ownership hierarchy, not generic dependency relationships.
- Use `timeline` for dated or staged milestones. Use `roadmap` when work lanes and durations are the primary semantics.

## Evidence boundary

The bundled tests prove schema resolution, semantic input validation, deterministic HTML serialization, deterministic PPTX operation-plan generation, and deck-to-component identity preservation. They do not prove browser geometry, PowerPoint object fidelity, exported-chart editability, font availability, or visual parity. Update the registry evidence only after those checks run in the consuming product renderer.
