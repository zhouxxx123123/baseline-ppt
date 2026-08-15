# Source and migration boundaries

The original skill implementation is `AGPL-3.0-only`. This does not relicense third-party references, templates, assets, fonts, screenshots, or deck content; preserve each item's own license and provenance.

This skill synthesizes principles from three researched systems without copying their implementations.

## MengTo Skills and Kage

Research identity:

- MengTo Skills: commit `22bacc4c4b5094001462d639df553a49a7642770`;
- Kage: commit `4399487d2fb42bce39c7b032fbbb50d230bf4f0b`.

Transfer these principles:

- specs and ledgers before implementation;
- one authoritative state with a separate smooth visual state;
- persistent renderer for a continuous world;
- performance budgets, reduced motion, fallbacks, and real-render evidence;
- thin skill orchestration with detailed references, scripts, and demos.

Do not copy Kage code or artwork. Its repository states that no license is granted for reuse or redistribution of the original code or art. Three.js keeps its own license.

## guizang-ppt-skill

Research identity: commit `c91369c449d34755d320a8b81d0734000d99d1ab`.

Transfer these principles:

- plan the narrative and speaker content before building slides;
- use stable slide IDs and notes keyed by identity;
- register layouts and image slots;
- start from a complete runtime contract instead of repeatedly rebuilding fragile behavior;
- validate both static structure and real rendered geometry.

Do not copy guizang templates, scripts, or expression into this skill. The researched repository declares AGPL-3.0. Conduct a separate license review before any direct source reuse.

## WorkforceOS PPT Generator

Treat the existing Generator as a migration and visual-reference source:

- recover useful React canvas, animation, page examples, and export experiments;
- extract hardcoded deck content into semantic nodes;
- convert hand-authored TSX pages into fixtures or creative-node examples when necessary;
- replace fixed sleep-based export with a render-ready contract;
- do not preserve competing page sources as the new architecture.

Protect the confirmed product direction:

- the PPT Structured Slide Model is the editable source of truth;
- React/HTML/CSS/templates/tokens render the model;
- generated TSX/HTML is not the only canonical deck state;
- the fresh runtime belongs outside the old Generator.

## Asset provenance

For every external asset, record source, creator/owner, license or permission, retrieval date when relevant, and modifications. Use `unknown` when evidence is unavailable and surface that state before public delivery.
