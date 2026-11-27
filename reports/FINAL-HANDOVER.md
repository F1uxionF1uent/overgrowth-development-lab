# White Rim development lab

Private Git project for the original native Phoenix total conversion and Persian development course. [Repo](https://github.com/F1uxionF1uent/overgrowth-development-lab) · [Windows setup](../START-HERE.md) · [Mod package](../releases/White-Rim-v0.1.0.zip) · [Blender arena preview](../assets/preview/White-Rim-Blender.jpg)

The source engine is `245fe4828631c84c0023d29d1525f5716ccb6106`. [Pin](../upstream/pin.json) · [source analysis](../engineering/source-analysis/README.md) · [feature scope](../design/GDD.md).

| Deliverable | Entry point |
| --- | --- |
| Curriculum and answers | [12 modules, 101 lessons, 300 scheduled hours](../curriculum/README.md) |
| Research and provenance | [Source records](../research/source-catalog.md) · [observations](../research/access-evidence.jsonl) |
| Typed knowledge graph | [JSONL/CSV/GraphML](../knowledge/README.md) |
| Native mod and workbench | [Manifest](../mod/mod.xml) · [bindings](../engineering/api-catalog/EXTENSIONS.md) |
| Blender prototype | [Editable Nila](../assets/characters/Nila.blend) · [preview](../assets/characters/Nila-preview.png) |
| Visualizations | [Manim scene sources, reference diagrams](../visualizations/README.md) |
| Test and continuation | [Validation](VALIDATION.md) · [Hosted Actions](GITHUB-ACTIONS.md) · [Native smoke](NATIVE-SMOKE.md) · [Codex prompt](../workspace/CODEX-BOOTSTRAP.md) |

First lesson is [C01.01](../curriculum/modules/C01/C01.01.md). Start development with one original marker shape or one corrected asset reference, backed by the exact fixture and Windows view you intend to verify. Continue against [task and requirement IDs](../workspace/TASKS.json).

## Delivered scope

White Rim 0.1.0 is a native fly-camera drill and diagnostic sandbox, with two level XMLs, original graphics and four PCM cues. The optional touchpoint for a locally placed character reports a combat state flag. Nila's authoring rig ran in Blender. The playable native actor, integrated combat campaign and mode switching remain on the roadmap, with deterministic experiments under `experiments/`.

## Repository map

| Path | Role |
| --- | --- |
| upstream/ | Immutable public source reference and bootstrap |
| mod/ and releases/ | Package sources and verified private ZIP |
| curriculum/, labs/, assessments/ | Lesson inputs, reference runs, answers and capstones |
| engineering/, research/, knowledge/ | Pinned source evidence, research and graph |
| design/, assets/, visualizations/ | Working design, originals, scenes and previews |
| scripts/, tools/, tests/ | Reproducible generation, deployment and validation |
| workspace/, reports/ | Task state, evidence, resumption and runtime gate |

The next runtime gate is N1–N9 on a licensed installation. Manim needs a pre-existing or reviewed renderer. Broad corpus chapter/timestamp verification remains partial. Detailed reachability is preserved per entry.
