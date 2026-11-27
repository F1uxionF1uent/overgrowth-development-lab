# Asset and path pipeline

For a White Rim instance, Level XML actor `type_file` resolves to `Data/Objects/f1ux-arena/*.xml`, then `Model`, `ColorMap`, `NormalMap` and `ShaderName`. The project generator supplies mesh and maps. The flat normal map is tangent-space and uses the inspected envobject #TANGENT variant. The runtime resolves its own envobject/post shaders and default material. Read `OG-RESOLVE`, `OG-OBJECT`, `OG-ENV-LOAD` and `OG-LEVEL-DATA` in [anchors](../source-analysis/anchors.json).

```mermaid
flowchart TD
  L["Level XML"] --> O["EnvObject XML"]
  L --> S["Level script"]
  L --> D["Sky texture"]
  O --> M["OBJ and maps"]
  O --> P["Engine shader and material"]
```

Original art starts with metrics and silhouette. For animation create a bind-pose control, export axis and scale probes, then verify how the target loader consumes skeleton/cache and anim records. [Character design](../../design/characters/NILA.md) and [Blender experiment](../../labs/animation/README.md) hold the current reusable artifact. Commercial core assets stay in the installed game.
