# Overgrowth Development Lab

Vision: build an original native Phoenix total conversion, script-first, and develop it alongside a Persian engineering curriculum. The initial slice is a floating practice arena and a diagnostic workbench. Treat Git history, the working tree and `workspace/EXECUTION-STATE.json` as the current project record.

- Read `START-HERE.md`, `workspace/TASKS.json`, `workspace/BLOCKERS.md`, `workspace/DECISIONS.md`, `workspace/NEXT-ACTIONS.md` and `reports/VALIDATION.md` before selecting a continuation task.
- `upstream/pin.json` fixes the Wolfire source to 245fe4828631c84c0023d29d1525f5716ccb6106. Use `python scripts/bootstrap_upstream.py --apply` for the sparse reference. Upstream and the licensed installed binary can differ. Match native evidence with `engineering/source-analysis/anchors.json` and the API declarations in `engineering/api-catalog/`. Repeat the native smoke test on the installed Windows build.
- `mod/` is the private local mod package. `curriculum/`, `assessments/`, `labs/` and `visualizations/` tie learning to project evidence. `research/` owns source records. `knowledge/` holds reproducible graph exports. `design/`, `engineering/`, and `experiments/` hold design and implementation decisions.
- Author Persian Markdown and use English API spellings. Keep stable lesson and evidence IDs. Cite a pinned source line, upstream contract or measured run. Keep static, harness, and game runtime results distinct. Inspect link targets, example outcomes, and failures as well as happy paths.
- Run `python tools/validate.py` and `python -m unittest discover -s tests -v`. Use the native run sheet for in-game evidence and keep which build was used. Preserve source and commercial game data as reference-only. Use original assets and retain license provenance.
- Review any new dependency with the user before installing or integrating it. Preview deployment and preserve existing files. Keep work private and use the free local checks.

For the current milestone, task IDs and a paste-ready prompt, see [resume in Codex](workspace/CODEX-BOOTSTRAP.md).
