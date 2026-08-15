# Presenter and creative runtime contracts

Load this reference only when a formal talk, interactive presentation, or realtime creative page is requested.

## Presenter notes

Key notes by stable `slideId`, never by page number or array index:

```json
{
  "purpose": "Why this slide exists in the story",
  "talk": [
    "First cue-card point",
    "Second cue-card point",
    "Third cue-card point"
  ],
  "transition": "Why the next slide follows",
  "minutes": 1.5,
  "cue": [],
  "interaction": [],
  "fallback": []
}
```

Use 3–5 cue-card points by default. Write a script only when requested. Do not repeat slide text verbatim.

Keep total planned time at or below 90% of the session duration by default. Leave room for pauses, interaction, and recovery. Omit unknown stage directions instead of inventing them.

## Presenter runtime

Treat presenter view as an adapter over the deck model. It may provide:

- current and next preview;
- overview and direct navigation;
- per-slide and total timing;
- rehearsal and optional auto-advance;
- audience screen state and recovery;
- pointer/annotation tools;
- preflight status.

Keep persistent notes and audience state in the product's governed storage. Do not make a copied template script or localStorage the authoritative record.

### Presenter display contract

- Render audience and presenter content in separate routes, windows, or displays. Never place notes, transitions, private cues, or presenter diagnostics in the audience surface.
- Identify navigation messages by stable `slideId`. Array indexes may be included as ephemeral render hints but must not become persistent identity.
- On presenter startup or reconnect, request and recover the audience's current slide instead of assuming page one.
- Support two-way previous, next, and direct navigation while preventing feedback loops.
- Show the current slide, the next slide or an explicit end-of-deck state, cue-card notes, transition text, elapsed time, planned time, and page position.
- Keep timer pause, resume, and reset state local to the presenter unless rehearsal records are explicitly persisted.
- Provide keyboard navigation without capturing keystrokes from focused form fields or controls.
- Treat `BroadcastChannel`, `postMessage`, WebSocket, or similar mechanisms only as runtime transport. The structured deck model and governed notes storage remain authoritative.
- Provide a visible fallback when popup creation, second-screen connection, or synchronization fails.
- Validate that presenter-only content is absent from the rendered audience DOM. Client-side bundling is not a confidentiality boundary; use server-side authorization when notes require access control.

## Creative node

Use creative nodes selectively. A creative node must declare:

```json
{
  "id": "spatial-product-journey",
  "type": "creative",
  "renderer": "threejs-scroll-world",
  "rendererVersion": "1",
  "authoritativeState": "chapterProgress",
  "exactStateFields": ["chapterProgress", "activeChapter"],
  "smoothStateFields": ["cameraProgress", "pointerParallax"],
  "chapters": [
    {
      "slideId": "stable-semantic-slide-id",
      "start": 0,
      "end": 0.2,
      "captureState": {"chapterProgress": 0.1}
    }
  ],
  "semanticOverlays": [
    {
      "nodeId": "editable-data-table",
      "runtimeMode": "dom",
      "pptxMode": "native-table",
      "editability": "semantic"
    }
  ],
  "reducedMotion": "snap-to-authored-endpoints",
  "performanceTiers": ["high", "medium", "fallback"],
  "fallback": {"kind": "static-poster", "assetId": "journey-poster"},
  "captureState": {"chapterProgress": 0.5},
  "export": {
    "creativeLayerEditability": "flattened",
    "semanticLayerEditability": "semantic"
  },
  "runtime": {
    "persistentRenderer": true,
    "contextLossRecovery": true,
    "teardownRequired": true
  }
}
```

## Creative runtime invariants

- Use one authoritative, reproducible state for navigation, URLs, accessibility, capture, and interaction gating.
- Use smoothed state only for visual interpolation.
- Keep one persistent renderer when continuity is the concept; do not create one WebGL context per chapter.
- Author endpoint compositions before interpolation.
- Define performance budgets, progressive loading, reduced motion, no-WebGL fallback, context-loss recovery, and teardown.
- Expose a deterministic capture state for thumbnails and exports.
- Preserve semantic DOM content and reading order above or beside the creative renderer.
- Record the static export fallback in the structured model.
- Keep data tables, charts, organization diagrams, and editable text as semantic overlays; export them to native PPTX objects where the adapter supports it.
- Mark the creative layer as flattened or external in static exports instead of claiming it remains editable.

## Exclusion rule

Do not use a creative node when a standard diagram, chart, video, or sequence of ordinary slides communicates the idea with less runtime risk.
