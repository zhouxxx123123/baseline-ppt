# Baseline — PPT

An original, open-source skill suite for building structured, editable, and quality-checked presentations.

Baseline — PPT separates presentation work into two cooperating skills:

- `build-workforceos-ppt` plans, authors, renders, exports, and validates decks through a structured slide model.
- `import-ppt-component-library` inspects, normalizes, registers, and validates reusable presentation components before a deck consumes them.

## Design principles

- Keep the structured slide model as the editable source of truth.
- Separate deck authoring from component ingestion.
- Support separate audience and presenter surfaces for formal HTML/React talks, with synchronized navigation, cue-card notes, timing, and next-slide preview.
- Preserve semantic IDs, provenance, licenses, and adapter capabilities.
- Treat HTML, PPTX, PDF, PNG, and video as explicit render/export adapters.
- Record missing validation evidence as `unknown`, never as a pass.
- Use external projects as references only unless their exact license and provenance permit reuse.

## Included component baseline

The component-library skill ships seven original semantic component blueprints with deterministic HTML and PPTX operation-plan compilers:

- metric card
- trend line
- comparison bars
- process flow
- architecture map
- organization chart
- timeline

The PPTX compiler returns editable native-operation plans. A consuming renderer remains responsible for resolving style tokens and creating the actual PowerPoint objects.

## Repository layout

```text
skills/
  build-workforceos-ppt/
  import-ppt-component-library/
```

Each directory is a standalone Codex skill with its own `SKILL.md`, references, assets, scripts, and license notice.

## Install

Copy both skill directories into your Codex skills directory:

```powershell
git clone https://github.com/zhouxxx123123/baseline-ppt.git
Copy-Item -Recurse -Force .\baseline-ppt\skills\build-workforceos-ppt "$env:USERPROFILE\.codex\skills\"
Copy-Item -Recurse -Force .\baseline-ppt\skills\import-ppt-component-library "$env:USERPROFILE\.codex\skills\"
```

Restart or reload Codex after installation. Invoke `$build-workforceos-ppt` for deck work and `$import-ppt-component-library` when importing or updating reusable components.

## Validate

The Python scripts use the standard library. From the repository root:

```powershell
python -m unittest discover -s skills/import-ppt-component-library/scripts -p "test_*.py"
python skills/import-ppt-component-library/scripts/validate_component_registry.py skills/import-ppt-component-library/assets/component-registry.example.json
python skills/import-ppt-component-library/scripts/validate_reference_source_catalog.py skills/import-ppt-component-library/assets/reference-source-catalog.json --strict
```

Renderer-dependent checks require the corresponding renderer runtime. A skipped browser, PPTX, PDF, or image check remains explicitly `unknown`. Run the component-registry validator with `--strict` only when the release is expected to contain complete renderer evidence; the bundled baseline intentionally does not claim that evidence.

## Third-party boundary

The external source catalog contains research links, license observations, and adoption decisions. It does not vendor third-party source code, templates, artwork, fonts, or packages. Reverify the exact revision and license before importing anything from an external project.

Kage and guizang are documented only as principle references. Their source code, templates, artwork, and distinctive expression are not included.

## License

The original code, contracts, schemas, fixtures, styles, and documentation in this repository are licensed under `AGPL-3.0-only`. Third-party and user-provided materials retain their own licenses. See [LICENSE](LICENSE).
