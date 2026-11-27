# Validation record

The reproducible entry point is `python scripts/run_ci.py --native` after the upstream bootstrap with an existing C++ compiler. `python scripts/run_ci.py` checks the complete repository, the course, graph, catalog, original mod and release ZIP, and the automated Python suite.

| Area | Stage |
| --- | --- |
| Upstream | Pin verified by git clone and checked source paths |
| Course | 101 hand-authored case expectations and 12 capstones |
| Native code | AngelScript 2.32.0 and TinyXML harness, host API supplied by fixtures |
| Art | Blender asset and original source art, separate from render in Phoenix |
| Manim | 32 named Python scenes and their lesson references |
| Game in Windows | Requires N1–N9 on the installed, licensed build |
| GitHub Actions | Manual workflow with local parity |

On Windows measure discovery, source API dumps, camera, rendering, collision and frame time as specified in [NATIVE-SMOKE.md](NATIVE-SMOKE.md). See [final handover](FINAL-HANDOVER.md).
