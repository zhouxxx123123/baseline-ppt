# Component source boundaries

Treat every imported component as a provenance and integration decision.

The original skill implementation is `AGPL-3.0-only`. This does not relicense imported third-party code, templates, fonts, icons, screenshots, or data; preserve their separate terms and exclude them when redistribution is not authorized.

## Transfer decisions

- `DIRECT_ASSET`: the user or product has authority to reuse the component or asset under the target conditions.
- `PRINCIPLE_ONLY`: reuse concepts or behavior, then write an independent implementation.
- `ADAPTER_REQUIRED`: preserve an authorized source implementation behind a product adapter.
- `DO_NOT_USE`: exclude unlicensed, incompatible, unstable, or non-reusable material.

Classification and transfer decision answer different questions. A whole application shell may be `not-importable` as an artifact while still receiving `PRINCIPLE_ONLY` permission for learning a generic interaction or composition principle. Never register the source artifact in that case.

## Evidence to collect

- repository/file/Figma/PPTX identity and version;
- copyright or ownership statement;
- license file and package metadata;
- asset and font licenses;
- dependency licenses;
- user-provided permission or company ownership;
- modifications and generated adapters.

Do not infer a permissive license from public visibility. “Available on GitHub” does not mean unrestricted reuse.

## Isolation

Keep third-party source snapshots outside product runtime directories during audit. Do not copy code, templates, fonts, icons, or artwork into the registry until the transfer decision permits it.

## Expression versus principle

Principles such as stable IDs, semantic props, token binding, adapter separation, and validation gates may be independently implemented. Do not preserve distinctive source structure, names, copy, artwork, or code merely to achieve visual similarity.

## Delivery language

Use:

- “independently implemented from documented behavior” when appropriate;
- “wrapped dependency under license X” when source code remains a dependency;
- “rendered/flattened” when editability is not preserved;
- “unknown” when evidence is incomplete.

Do not call an adapted or wrapped third-party component purely original.
