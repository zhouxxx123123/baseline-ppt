---
name: build-workforceos-ppt
description: Plan, create, revise, render, and validate editable presentation decks with a structured-slide-model workflow. Use when the user asks to make, redesign, extend, audit, migrate, or export a PPT/PPTX, pitch deck, report deck, HTML/React presentation, speaker notes, or creative interactive presentation, especially when source materials, screenshots, brand assets, or an existing deck must become a coherent and quality-checked deck.
---

# Build WorkforceOS PPT

Produce a presentation as a structured system, not a pile of screenshots. Separate intent, editable content, layout contracts, rendering, validation, and delivery.

## Non-negotiable contract

- Keep the structured slide model as the editable source of truth. Treat React, HTML, CSS, PPTX, PDF, PNG, and video as render or export adapters.
- Preserve stable semantic IDs for the deck, every slide, every editable node, every asset, and every speaker-note record.
- Write the deck plan and design grammar before rendering pages.
- Use registered layouts and style tokens. Do not scatter arbitrary layout thresholds or one-off styling through generated page code.
- Consume reusable components only through an approved, versioned Component Registry. Do not paste component implementation code into a deck package.
- Never describe an image-only slide as fully editable. Record which regions remain semantic and which are flattened.
- Validate the live renderer and exported artifact. Source inspection alone is insufficient.
- Keep skipped checks as `unknown`; never convert missing evidence into a pass.
- Use Kage and guizang only as principle references. Do not copy their code, templates, artwork, or proprietary expression. Read [references/source-boundaries.md](references/source-boundaries.md) before reusing external material.
- License this skill's original code, contracts, fixtures, and documentation under `AGPL-3.0-only`; preserve user-provided and third-party materials under their own licenses. Read [LICENSE](LICENSE).

## Route the request

Classify the task before authoring:

- **New deck**: create a new brief, plan, structured deck, previews, and delivery artifact.
- **Revise deck**: inspect the existing artifact, preserve supported semantics, diagnose weak pages, then update the model and exports.
- **Migrate prototype**: extract meaning from hardcoded HTML/React/TSX or image slides into the structured model; keep the old implementation as a fixture, not the new source of truth.
- **Audit only**: inspect structure, narrative, layout, rendering, accessibility, notes, and export quality without changing files unless asked.
- **Creative presentation**: keep ordinary pages in the standard renderer and isolate realtime/WebGL behavior inside explicit creative nodes with deterministic fallback.

Determine the delivery adapter:

- For PPTX, use the available presentation artifact tooling and keep the deck package beside the exported file when the task permits.
- For HTML/React, bind the renderer to the deck package and expose deterministic validation mode.
- For a WorkforceOS product repository, read its canonical context and ADRs before editing; local product decisions override this generic skill.

If the input includes a React/HTML/Figma/PPTX component library, or the user asks to create or update reusable slide components, invoke `$import-ppt-component-library` before authoring the deck. This skill consumes the resulting registry; it does not perform component ingestion itself.

If a requested chart, infographic, or relationship diagram is missing from the approved Component Registry, use `$import-ppt-component-library` to query its external source catalog and original component blueprints. Create or approve a registry entry before the deck consumes it; never reference the external source catalog directly from a deck.

For `metric-card`, `trend-line`, `comparison-bars`, `process-flow`, `architecture-map`, `org-chart`, and `timeline`, prefer the bundled WorkforceOS core registry from `$import-ppt-component-library`. Compile its semantic props through `scripts/compile_core_component.py` for HTML or PPTX. The PPTX result is an editable operation plan; the product renderer must resolve Style Pack tokens and create the native objects.

When a deck contains several bundled components, use `scripts/compile_deck_components.py path/to/deck.json --target <html|pptx> --strict` from `$import-ppt-component-library` to preserve slide and node identity across the adapter handoff.

## Workflow

### 1. Inspect inputs

Read all supplied source material before proposing a design. Inventory:

- goal and desired audience action;
- audience and presentation setting;
- output format, page count or duration;
- required claims, data, citations, screenshots, and brand assets;
- constraints such as aspect ratio, editability, language, deadline, accessibility, and confidentiality.

Inspect existing decks visually as well as structurally. For referenced web pages or current external facts, use primary sources and preserve citations.

Ask only for missing choices that materially change the result. Otherwise use these defaults:

- 16:9 canvas;
- one main message per slide;
- three representative previews before full generation: cover, normal content, and complex/asset-heavy page;
- speaker notes for formal talks;
- semantic text and media nodes rather than flattened page images;
- restrained motion with reduced-motion behavior.

### 2. Write the Deck Bible and plan

Read [references/deck-plan-contract.md](references/deck-plan-contract.md).

Create:

1. a concise Deck Bible defining the thesis, audience, voice, visual constants, evidence policy, motion grammar, and forbidden moves;
2. a Deck Plan defining the narrative arc and page sequence;
3. one Page Blueprint per slide defining purpose, audience-visible message, content shape, candidate layout, asset slots, presenter intent, and validation expectations.

Keep the plan independent of a specific renderer. Do not start with TSX or slide screenshots.

### 3. Select the style and layout system

Read [references/layout-style-contracts.md](references/layout-style-contracts.md).

- Select or define one Style Pack per deck unless the narrative explicitly requires a controlled chapter change.
- Match each blueprint to a registered layout using content shape, hierarchy, asset ratio, density, and output capability.
- Record `layoutId` and the selection reason.
- Extend the registry only when no existing layout can preserve the intended information structure.
- Prefer compositional variety across the deck without changing its visual grammar.

### 4. Author the structured slide model

Read [references/structured-slide-model.md](references/structured-slide-model.md).

Create a deck package, normally `deck.json`, with:

- deck identity, goal, audience, presentation mode, target duration, and `stylePackId`;
- a layout registry or a versioned reference to one;
- an optional versioned `componentRegistryRef` when reusable components are used;
- licensed assets with provenance;
- ordered slides with stable IDs, purpose, layout, editable content nodes, citations, and speaker notes;
- representative-slide and validation metadata.

Use [assets/deck-package.example.json](assets/deck-package.example.json) and [assets/style-pack.example.json](assets/style-pack.example.json) as original starting contracts, not mandatory visual designs.

Run:

```bash
python scripts/validate_deck_package.py path/to/deck.json \
  --style-pack path/to/style-pack.json \
  --component-registry path/to/component-registry.json \
  --target-adapter pptx \
  --strict
```

Fix structural errors before rendering.

### 5. Add presenter or creative behavior conditionally

Read [references/presenter-creative-contracts.md](references/presenter-creative-contracts.md) when either mode applies.

- For a formal talk, attach notes by stable `slideId`. Separate audience-visible content from `purpose`, `talk`, `transition`, cues, and timing.
- When presenter view is requested for HTML/React, provide a separate presenter surface with current and next previews, cue-card notes, elapsed and planned time, direct navigation, and audience-screen recovery. Never render presenter notes in the audience surface.
- Synchronize presenter and audience navigation by stable `slideId`; treat `BroadcastChannel`, `postMessage`, or similar mechanisms as runtime transport, never as the authoritative deck or notes store.
- Keep planned talk time at or below 90% of the available duration unless the user sets another budget.
- For a creative node, declare the authoritative state, temporary smooth state, renderer version, performance tiers, reduced-motion behavior, fallback, teardown, and deterministic capture state.
- Never make the whole deck depend on WebGL because one page benefits from it.

### 6. Render representative pages first

Render the cover, a normal content page, and the most complex or asset-heavy page. Verify:

- hierarchy and scan path;
- text density and minimum readable size;
- asset crops and evidence clarity;
- consistency with the Deck Bible;
- editability boundaries;
- responsive or export behavior.

When user confirmation is available, obtain direction approval before generating the remaining pages. When it is not, record the chosen direction and continue without inventing missing facts.

### 7. Render the whole deck

Generate all pages from the structured model through the selected adapter. Keep renderer-specific state out of the canonical content.

For HTML/React validation, expose a route or mode that:

- mounts every slide under `[data-slide-id]`;
- marks each slide with `[data-layout]`;
- disables nondeterministic animation;
- sets `data-deck-ready="true"` only after fonts, images, and renderers are ready.

When presenter view is included, expose it as a distinct route, query mode, or window; validate initial state synchronization, two-way navigation, timer controls, next-slide behavior on the final page, and the absence of rendered notes from the audience surface.

### 8. Run quality gates

Read [references/quality-gates.md](references/quality-gates.md).

Run the gates in order:

1. structured-model and identity validation;
2. live-render geometry and asset validation;
3. representative visual evidence review;
4. export-integrity checks.

For HTML/React output with Playwright available, run:

```bash
node scripts/validate_render.mjs path/to/validation.html
```

Treat exit code `2` as skipped/unknown, not pass. Block delivery on broken artifacts; ask before applying fixes that materially change expression or content.

### 9. Deliver with a receipt

Return the requested artifact and summarize:

- deck title, slide count, output formats, and source package location;
- style/layout system used;
- editability and flattening boundaries;
- validation results, warnings, and unknown checks;
- citations and asset provenance;
- any follow-up decision the user still needs to make.

## Failure rules

- Do not fabricate data, quotes, citations, customer claims, presenter context, or asset licenses.
- Do not shrink text repeatedly to hide a bad layout choice; change the content structure or layout.
- Do not create a new layout merely to imitate a reference screenshot.
- Do not use fixed sleep delays as a render-ready contract.
- Do not claim PPTX parity from a browser screenshot alone.
- Do not update, install, or copy an external reference repository without the user's approval.

## License scope

Treat the original skill implementation as `AGPL-3.0-only`. Do not apply that license automatically to deck content, user assets, research sources, external fonts, third-party components, or generated artifacts whose copyright belongs to someone else.

## Resource routing

- Read [references/deck-plan-contract.md](references/deck-plan-contract.md) for brief, narrative, and Page Blueprint fields.
- Read [references/structured-slide-model.md](references/structured-slide-model.md) before creating or migrating editable deck data.
- Read [references/layout-style-contracts.md](references/layout-style-contracts.md) when choosing or adding layouts and Style Packs.
- Read [references/presenter-creative-contracts.md](references/presenter-creative-contracts.md) only for speaker mode, animation, WebGL, or other creative runtime work.
- Read [references/quality-gates.md](references/quality-gates.md) before validation, preview approval, or export.
- Read [references/source-boundaries.md](references/source-boundaries.md) before using external templates, code, artwork, or research references.
- When a deck uses reusable components, first use `$import-ppt-component-library`, then read [references/structured-slide-model.md](references/structured-slide-model.md) for the deck-side reference contract.
- When a deck uses one of the seven bundled core components, also read `$import-ppt-component-library`'s [references/core-component-pack.md](../import-ppt-component-library/references/core-component-pack.md) for props, limits, compiler use, and evidence boundaries.
