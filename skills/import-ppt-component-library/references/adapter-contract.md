# Component adapter contract

Declare each output independently. A component may be native in HTML, mapped in PPTX, and rendered in PNG.

## Status vocabulary

- `native`: implemented directly with the output model and preserves declared semantics.
- `mapped`: translated to a different native implementation with known limitations.
- `rendered`: converted to a static artifact.
- `unsupported`: deliberately unavailable.
- `unknown`: not yet inspected or tested.

## Editability vocabulary

- `semantic`: content and meaningful subparts remain editable.
- `grouped`: editable as a group with limited internal structure.
- `flattened`: rendered pixels or paths without semantic editing.
- `external`: an external runtime owns behavior; the deck holds a contract.
- `none`: no editable result.
- `unknown`: not verified.

## Adapter descriptor

```json
{
  "html": {
    "status": "native",
    "implementation": "@workforceos/ppt-components/MetricCard",
    "editability": "semantic",
    "rendererVersion": "1",
    "propMapping": "identity",
    "tokenMapping": "style-pack",
    "evidence": {
      "render": "pass",
      "geometry": "pass",
      "editability": "pass",
      "tokens": "pass",
      "accessibility": "unknown",
      "export": "pass",
      "assets": "pass"
    }
  },
  "pptx": {
    "status": "mapped",
    "implementation": "pptx.metric-card",
    "editability": "semantic",
    "rendererVersion": "1",
    "propMapping": "identity",
    "tokenMapping": "style-pack",
    "limitations": ["no-hover-state"]
  },
  "pdf": {
    "status": "rendered",
    "implementation": "html-print",
    "editability": "flattened",
    "rendererVersion": "1"
  }
}
```

## Mapping requirements

For `native` and `mapped` adapters, define:

- implementation identity and version;
- prop mapping;
- token mapping;
- text and data editability;
- accessibility behavior where supported;
- unsupported variants;
- deterministic readiness or capture behavior;
- teardown for interactive runtimes.

Record `pass`, `fail`, `unknown`, or `not-applicable` evidence for render, geometry, editability, tokens, accessibility, export, and assets. A claimed implementation without evidence is structurally describable but not production-approved.

For `rendered` adapters, define:

- render source and capture state;
- resolution and background behavior;
- flattened editability declaration;
- alt text or semantic replacement;
- fallback asset provenance.

## PPTX mapping

Prefer native PowerPoint objects:

- text → text boxes;
- card surfaces → shapes;
- tables → native tables when feature-compatible;
- simple charts → native charts;
- diagrams → shapes and connectors;
- icons → licensed SVG or editable geometry;
- complex creative layers → deterministic poster plus semantic overlays.

Do not claim native editability when the adapter embeds a browser screenshot.

## Compatibility

Record the minimum supported:

- registry version;
- component version;
- Style Pack version;
- renderer version;
- output adapter version.

Reject silent fallback when it changes meaning, removes data, or misstates editability.

Enforce status/editability pairs: native or mapped must be semantic/grouped; rendered must be flattened/external; unsupported must be none; unknown must be unknown.
