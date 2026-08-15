# React and HTML component import

Use this guide for React, TSX, JSX, Vue, Svelte, Web Components, or HTML/CSS libraries.

## Inspect without installing first

Read package metadata, lockfiles, export maps, source files, Storybook/examples, tests, CSS, tokens, fonts, and license evidence. Run `scripts/inspect_component_library.py` before installing dependencies.

Identify:

- public exports versus internal helpers;
- props and defaults;
- controlled and uncontrolled state;
- context/provider dependencies;
- DOM structure and accessibility;
- CSS, theme, font, icon, and asset dependencies;
- browser APIs, async readiness, animation, and teardown;
- test or story fixtures that define expected behavior.

## Normalize semantics

Map renderer props to authoring props. For example:

```text
className / sx / style     → adapter-only hints
onMouseEnter               → interaction capability
children                   → typed slots
data / value / label       → semantic props
variant                    → registered variants
```

Do not expose arbitrary React nodes as the only content contract if PPTX must remain editable.

## Token mapping

Replace source-specific CSS variables and hardcoded values with Style Pack bindings where authorized. Keep source tokens in an adapter namespace only when the source implementation requires them.

## Dependency boundary

Choose deliberately:

- vendor the component under its license;
- depend on a versioned package;
- wrap the package behind an adapter;
- reimplement a principle without source reuse;
- reject the component.

Do not copy implementation code merely because wrapping looks inconvenient.

## Evidence

Capture public export identity, source revision, prop examples, default and stress fixtures, and rendered evidence. An attractive Storybook story does not prove PPTX support.
