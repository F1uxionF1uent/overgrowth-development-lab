# Technical Design Document

## Native package and boundaries

Package identity `f1ux-white-rim-lab`, version `0.1.0`. Source pin in [upstream/pin.json](../upstream/pin.json). Both levels use one level-local AngelScript file, separate native contexts at load and original assets under the `f1ux-arena` namespace. The script's rules are pure except for adapter calls to objects, input, timers and debug text. Keyed probes are rate limited to four samples per UI second. Object / character references are looked up for a short scope.

| Contract | Input | Output | Verification |
| --- | --- | --- | --- |
| Course | Key edge, camera position and two beacon object IDs | Ready, Gate A, Gate B, Won or Lost | C++ AngelScript harness |
| Diagnostics | Object snapshot, camera, clocks and an optional character | Seven keyed diagnostics at most | Harness and pinned bindings |
| Mod deploy | Manifest plus namespaced data | One child directory in user write root | Safe preview, hashes and copy |
| Character pipeline | Blender file plus rig/weight report | Stable source asset and export proof | Blender headless, native import pending |
| Mode adapters | Semantic action, mode and generation | Exactly one input receiver | Isolated lab fixtures |
| Evidence | Git tree, source line, test output, installed build | Traceable report | Local verifier and Windows sheet |

The native renderer and installed core own built-in shader, font, default material and editor controls. Engine modifications must demonstrate a need outside the established XML and script context. [Engine details](../engineering/architecture/PHOENIX.md).
