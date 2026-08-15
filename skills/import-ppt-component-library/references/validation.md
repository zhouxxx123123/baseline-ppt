# Component library validation

Validate the contract, each claimed adapter, and registry integration.

## Gate 1: registry structure

Check:

- library and component IDs and versions;
- unique identities;
- source, ownership, license, and fixed identity;
- semantic roles and typed props;
- variants, token bindings, and layout constraints;
- adapter status and editability consistency;
- fallback and provenance;
- representative fixtures.

Run `scripts/validate_component_registry.py`. `--strict` treats every unknown evidence state as a release blocker.

## Gate 2: fixture matrix

Test:

- default content;
- minimum and maximum content;
- long Chinese and English strings;
- zero, negative, large, and missing values where meaningful;
- every material variant;
- missing optional media;
- light, dark, and brand token packs;
- reduced motion and static fallback.

## Gate 3: adapter evidence

For each claimed adapter, record `pass`, `fail`, or `unknown` for:

- render success;
- geometry and overflow;
- minimum type size;
- semantic editability;
- token mapping;
- accessibility where supported;
- deterministic export;
- asset readiness;
- fallback behavior.

HTML evidence does not prove PPTX support. Open the PPTX and inspect native object structure.

## Gate 4: registry integration

Create one minimal deck fixture that references the component by ID, version, role, and semantic props. Validate it with an explicit `--target-adapter`. Verify that the deck validator resolves the same approved registry and rejects missing versions, missing required props, unsupported adapters, unsupported roles, and layouts or Style Packs that do not support the target.

## Approval

Approve a registry version only when:

- no `DO_NOT_USE` component is present;
- license and ownership are acceptable or explicitly waived by the owner;
- all production claims have evidence;
- remaining unknowns are documented and not represented as support;
- migrations exist for incompatible updates.
