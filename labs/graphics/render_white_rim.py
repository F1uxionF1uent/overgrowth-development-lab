"""Preview the exact arena mesh placement as an isolated Blender study."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
PALETTE = {
    "grass": (.25,.40,.23),
    "slate": (.115,.18,.21),
    "beacon-a": (.06,.58,.48),
    "beacon-b": (.78,.35,.085),
    "stone": (.23,.33,.37),
    "cloud": (.68,.74,.81),
}

def direction(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def material(name,color):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    node=mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value=(*color,1)
    node.inputs["Roughness"].default_value=.77
    return mat

def parse_obj(path):
    vertices,faces=[],[]
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("v "):
            x,y,z=map(float,line.split()[1:])
            vertices.append((x,-z,y))
        elif line.startswith("f "):
            faces.append([int(value.split("/",1)[0])-1 for value in line.split()[1:]])
    return vertices,faces

def render(output):
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    world=bpy.data.worlds.new("High crossing")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs[0].default_value=(.28,.45,.65,1)
    world.node_tree.nodes["Background"].inputs[1].default_value=.74
    scene.world=world
    materials={key:material(key,value) for key,value in PALETTE.items()}
    models={}
    spec=json.loads((ROOT/"design/levels/white-rim.json").read_text(encoding="utf-8"))
    for key,name,x,y,z,sx,sy,sz in spec["levels"]["floating_arena"]["objects"]:
        if name not in models:
            mesh=bpy.data.meshes.new(name)
            vertices,faces=parse_obj(ROOT/f"mod/Data/Models/f1ux-arena/{name}.obj")
            mesh.from_pydata(vertices,[],faces)
            mesh.update()
            if name=="island":
                mesh.materials.append(materials["slate"])
                mesh.materials.append(materials["grass"])
                for face in mesh.polygons:
                    face.material_index=int(face.normal.z>.5)
            else:
                mesh.materials.append(materials[name])
            models[name]=mesh
        obj=bpy.data.objects.new(f"{key} {name}",models[name])
        scene.collection.objects.link(obj)
        obj.location=(x,-z,y)
        obj.scale=(sx,sz,sy)
    bpy.ops.object.camera_add(location=(25,-28,23))
    camera=bpy.context.object
    direction(camera,(-2,8,-3))
    camera.data.lens=36
    scene.camera=camera
    lamp=bpy.data.lights.new("High morning","SUN")
    sun=bpy.data.objects.new("High morning",lamp)
    sun.rotation_euler=(.47,-.4,-.52)
    lamp.energy=2.25
    lamp.angle=.22
    scene.collection.objects.link(sun)
    scene.render.engine="CYCLES"
    scene.cycles.samples=36
    scene.cycles.use_denoising=False
    scene.render.resolution_x=1120
    scene.render.resolution_y=660
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG"
    scene.render.image_settings.quality=90
    scene.render.filepath=str(output)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    render(Path(sys.argv[sys.argv.index("--")+1]).resolve())
