# Native extension contracts

Use [anchor IDs](../source-analysis/anchors.json) for exact pinned references and [registration samples](registrations.csv.gz) for declarations. Runtime evidence has a build-specific scope.

| Capability | Pinned source | Current evidence |
| --- | --- | --- |
| Discover package and manifest levels | `OG-MOD-DISCOVER`, `OG-MOD`, `OG-MOD-LEVEL` | Static and TinyXML fixture |
| Add one level-local script | `OG-LEVEL-XML`, `OG-SCRIPT-PATH`, `OG-HOOK` | Fixtured native AngelScript execution |
| Extend all levels from an active mod | `LevelHookFile` in `OG-MOD-HOOK` and `OG-MOD-ACTIVE` | Pinned contract |
| Lifecycle and events | `Init(string level_name)`, `Update(int is_paused)`, `ReceiveMessage(string message)` | Real script dispatched from C++ fixture |
| HUD/UI | `DrawGUI()` family in `OG-LEVEL-DRAW`; IMUI in `OG-IMUI`; keyed `DebugText` in `OG-AS-DEBUG` | Debug text fixture and registration |
| Camera view | `camera.GetPos()` and `GetFacing()`, `OG-AS-CAMERA` | Read-only polling in fixture |
| Input | `GetInputPressedFiltered` and mode flags, `OG-AS-INPUT` | Presses mocked. Platform mapping needs live test |
| Scene inspection | `GetObjectIDs()`, `ObjectExists(int)`, `ReadObjectFromID(int)`, `Object::GetTranslation()` | Fixture covers lookup and probe text |
| Character inspection | `GetNumCharacters()`, `ReadCharacter(int)`, `ReadCharacterID(int)`, candidate `GetIntVar("knocked_out")` | Optional fixture and registration; skip if empty |
| Timing | `time_step`, `ui_time`, `GetPerformanceCounter()`, `GetPerformanceFrequency()` | Fixture timing path |
| Scene and render | Native EnvObject, light and GLSL, `OG-ENV-LOAD`, `OG-SCENE-DRAW` | Original pipeline output and static contracts |
| Full orthographic override | Camera binding evidence supports view controls; projection ownership spans engine and render | Offline profile only, needs focused experiment |
| Custom humanoid rig | `OG-ACTOR`, `OG-CHAR`, `OG-ANIM-LOAD` | Blender asset with native conversion pending |
| Campaign and tactical mode | `OG-CAMPAIGN`, `OG-AS-INPUT`, `OG-IMUI` | Offline design fixtures |

The deprecated mod design draft mentions generic Hook entries. The inspected parser reads `LevelHookFile` from the manifest. For per-character control, the inspected level loader recognizes PCScript/NPCScript metadata and resolve logic. For native player-scale use, capture both generated docs from the local installation before changing API usage.
