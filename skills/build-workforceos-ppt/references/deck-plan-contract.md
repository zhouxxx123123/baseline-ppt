# Deck plan contract

Use this contract to turn ambiguous source material into a renderer-independent presentation plan.

## Deck Bible

Record:

- `thesis`: the one sentence the audience should remember;
- `audience`: knowledge level, stakes, objections, and desired action;
- `voice`: tone, pace, and language rules;
- `visualConstants`: palette logic, typography roles, shape language, image treatment, density, and whitespace;
- `evidencePolicy`: which claims require citations and what sources are acceptable;
- `motionGrammar`: allowed transition families, duration range, reduced-motion behavior;
- `forbiddenMoves`: visual or rhetorical choices that would break coherence;
- `deliveryConstraints`: format, aspect ratio, duration, editability, and platform.

Write measurable values where possible. Prefer “title 48–64 px, body at least 24 px in a 1920×1080 browser renderer” over “large, readable type.” Adapt values to the actual output adapter.

## Task classification

Classify the deck before selecting layouts:

- `pitch`: persuade and request a decision;
- `report`: communicate status, findings, and implications;
- `proposal`: compare a current state with a recommended intervention;
- `teaching`: build understanding and retention;
- `demo`: guide attention through a product or workflow;
- `story`: create emotional or narrative progression;
- `workshop`: support facilitation and participant action.

Use a hybrid only when the deck has explicit chapter boundaries.

## Narrative planning

Default to this flexible arc:

1. **Opening**: establish the thesis, tension, or high-value question.
2. **Context**: give only the background required to understand the decision.
3. **Development**: present evidence, mechanism, alternatives, or journey.
4. **Shift**: expose the implication, tradeoff, or change in understanding.
5. **Resolution**: state the recommendation, action, or memorable takeaway.

Do not force every deck into the same arc. A report may use status → evidence → risks → decisions; a demo may use problem → workflow → proof → adoption.

## Page Blueprint

Create one record per slide:

```json
{
  "id": "semantic-slide-id",
  "chapter": "development",
  "purpose": "What this page must accomplish in the narrative",
  "message": "The one audience-visible conclusion",
  "contentShape": "comparison",
  "evidence": ["source-or-claim-id"],
  "candidateLayoutIds": ["comparison-balanced"],
  "selectedLayoutId": "comparison-balanced",
  "selectionReason": "Two alternatives have equal evidence weight",
  "assetSlots": [
    {"role": "left-proof", "ratio": "4:3", "required": true}
  ],
  "speakerIntent": "Explain the tradeoff, then ask for a decision",
  "validationExpectations": ["no-overflow", "citation-visible"]
}
```

## Content-shape vocabulary

Use stable shapes to improve layout matching:

- `thesis`, `section`, `process`, `timeline`, `comparison`, `matrix`;
- `metrics`, `chart`, `table`, `evidence`, `gallery`, `map`;
- `architecture`, `organization`, `case-study`, `quote`, `demo`, `closing`.

Add a new shape only when it changes the information relationship, not merely the appearance.

## Planning checks

- Every slide has one purpose and one main message.
- Adjacent slides have an explicit narrative relationship.
- Claims and assets have sources or are marked pending.
- Page count fits duration and audience attention.
- Repeated layout rhythm is intentional, not accidental.
- Complex pages are identified before full generation.
- Formal talks distinguish slide content from spoken content.
