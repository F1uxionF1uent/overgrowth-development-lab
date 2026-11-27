# Windows runtime smoke sheet

Record executable path, Steam build ID or channel, wheel/driver version where relevant, build string from log, project commit, engine reference SHA, resolution, and user-data location. Run with a disposable write root or backup first.

| Check | Procedure | Acceptance |
| --- | --- | --- |
| N1 Discovery | Open Mods and locate White Rim; activate and restart | Package ID, two level entries, restart state and any support notice recorded |
| N2 Load | Open Floating Arena; enter editor/fly if needed | No missing XML, OBJ, image, sky or shader error; init log names floating_arena |
| N3 Geometry | Use editor navigation and inspect from several angles | Grass cap, stone underside, distant rocks, cloud layer and both pads visible, floor collider checked separately |
| N4 Negative gate | F7 to start, F7 near B before A | Gate A is still required |
| N5 Victory | Fly within 2.75 horizontal units of A, between pad y−0.5 and y+8; press F7. Do the same at B | Log records seek gate B then won |
| N6 Defeat/reset | Restart drill, leave radius 14 or y below −5, then F8 and return | Lost appears, then ready and a new run starts |
| N7 Probe and mute | Open Phoenix Workbench and toggle F10. In the Arena toggle F9 at a gate | Camera, first extant object, scene counts and sampler timing; optional character data only with a locally placed actor. F9 changes audio while the drill text remains |
| N8 Engine parity | Locate `aslevel_docs.h`, `aschar_docs.h` after a character is present, and `logfile.txt` | Record file hashes and diff declarations against the native reference |
| N9 Baseline | Run the controlled GTX 1650 route | Save raw frame-time samples and indicate whether p95 meets budget |

**Status**. The licensed Windows game run is pending. Python package validation and a pinned AngelScript/TinyXML fixture pass on the Work host. Game menu, visual rendering, flight input, collision, navmesh and installed binary docs are open observations.
