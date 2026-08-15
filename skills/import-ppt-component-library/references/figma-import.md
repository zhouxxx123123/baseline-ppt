# Figma component import

Use the available Figma skills and tools to inspect the actual component library. Do not infer a component contract from screenshots when design metadata is available.

## Inspect

Capture:

- file and node identity;
- component sets and variants;
- component properties;
- variables, modes, and collections;
- text styles, effects, grids, and auto layout;
- nested instances and exposed properties;
- min/max resizing behavior;
- prototype interactions and motion;
- library publication and ownership status.

## Normalize

Map:

- component properties → typed props;
- variants → registered semantic variants;
- auto-layout children → slots and constraints;
- variables → Style Pack token bindings;
- instance swap properties → component or asset references;
- prototype interactions → adapter capabilities;
- fixed graphics → licensed assets or shapes.

Do not use Figma node IDs as permanent cross-library component IDs. Store them as source identities and assign stable product IDs.

## Adapter decisions

Figma describes design intent, not the HTML or PPTX implementation. Create and verify separate renderer adapters. Mark unsupported effects, masks, blend modes, variable fonts, and prototype behavior explicitly.

## Evidence

Preserve representative component screenshots, property/variant inventory, token mapping, and source file/node links. Approval applies to a fixed source version, not all future Figma changes.
