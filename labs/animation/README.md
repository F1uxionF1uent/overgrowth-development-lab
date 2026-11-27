# Nila character laboratory

[Nila.blend](../../assets/characters/Nila.blend) is an editable original segmented humanoid with an armature and guard/step actions. [Preview](../../assets/characters/Nila-preview.png) and [measured report](../../assets/characters/Nila-provenance.json) cover Blender output. The production character needs continuous joint topology and a compatible native skeleton and animation conversion.

```bash
blender --background --threads 4 --python-exit-code 1 --python labs/animation/build_nila.py -- build/nila-review
```

Select the armature, change the active action, inspect the 1/12/26 guard markers and compare the silhouette. Use C06 for weight falloff, joints, mesh axis controls, and a small native export experiment. Each current part is controlled by one bone with unit influence to make mismatched axes and weights visible.
