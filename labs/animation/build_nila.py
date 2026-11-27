"""Run with Blender --background --python ... -- <output directory>."""
import json
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

BONES = {
    "root": (None, (0,0,0), (0,0,.23)),
    "pelvis": ("root",(0,0,.96),(0,0,1.14)),
    "spine": ("pelvis",(0,0,1.14),(0,0,1.52)),
    "head": ("spine",(0,0,1.52),(0,0,1.84)),
}
PARTS = [
    ("hip","pelvis",(0,0,1.03),(.18,.115,.15),"slate"),
    ("coat","spine",(0,0,1.34),(.245,.13,.25),"slate"),
    ("shoulder plate","spine",(0,.035,1.49),(.26,.115,.095),"teal"),
    ("collar","spine",(0,0,1.55),(.115,.105,.07),"collar"),
    ("head","head",(0,-.015,1.72),(.112,.101,.142),"skin"),
    ("flight hood","head",(0,.05,1.76),(.119,.09,.141),"slate"),
    ("field strap","spine",(-.138,-.112,1.37),(.028,.028,.18),"teal"),
    ("route badge","spine",(.082,-.122,1.41),(.046,.022,.05),"brass"),
    ("visor","head",(0,-.115,1.748),(.106,.022,.032),"ink"),
]
for suffix, sign in ((".L",1),(".R",-1)):
    BONES.update({
        "arm"+suffix:("spine",(sign*.21,0,1.49),(sign*.34,0,1.23)),
        "fore"+suffix:("arm"+suffix,(sign*.34,0,1.23),(sign*.37,-.01,1.00)),
        "hand"+suffix:("fore"+suffix,(sign*.37,-.01,1.00),(sign*.39,-.03,.89)),
        "thigh"+suffix:("pelvis",(sign*.1,0,.97),(sign*.11,.02,.54)),
        "shin"+suffix:("thigh"+suffix,(sign*.11,.02,.54),(sign*.13,.01,.14)),
        "foot"+suffix:("shin"+suffix,(sign*.13,.01,.14),(sign*.13,-.13,.08)),
    })
    for desc, bone, xyz, scale, style in (
        ("sleeve","arm",(.27,0,1.36),(.09,.088,.17),"slate"),
        ("cuff","fore",(.354,-.006,1.12),(.068,.074,.135),"collar"),
        ("glove","hand",(.378,-.023,.95),(.057,.073,.095),"ink"),
        ("leg","thigh",(.105,.01,.76),(.105,.102,.235),"slate"),
        ("shin pad","shin",(.122,.012,.34),(.084,.084,.217),"teal"),
        ("boot","foot",(.133,-.058,.101),(.091,.157,.091),"ink"),
    ):
        PARTS.append((desc+suffix,bone+suffix,(sign*xyz[0],*xyz[1:]),scale,style))

COLORS = {"slate":(.105,.22,.31), "teal":(.08,.46,.45), "skin":(.53,.30,.195),
          "collar":(.19,.32,.38), "ink":(.032,.055,.07), "brass":(.61,.40,.16)}

def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z","Y").to_euler()

def material(name, rgb):
    value = bpy.data.materials.new(name)
    value.diffuse_color = (*rgb,1)
    value.use_nodes = True
    node = value.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*rgb,1)
    node.inputs["Roughness"].default_value = .67
    return value

def armature():
    data = bpy.data.armatures.new("White Rim — Nila rest skeleton")
    rig = bpy.data.objects.new("Nila_Rig",data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    rig.show_in_front = True
    bpy.ops.object.mode_set(mode="EDIT")
    for name,(parent,head,tail) in BONES.items():
        bone = data.edit_bones.new(name)
        bone.head,bone.tail = head,tail
        if parent:
            bone.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.select_set(False)
    return rig

def torso_parts(rig):
    materials = {key:material(key,rgb) for key,rgb in COLORS.items()}
    objs = []
    for label,bone,position,dim,surface in PARTS:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=position)
        item = bpy.context.object
        item.name = "Nila_" + label
        item.scale = dim
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        item.data.materials.append(materials[surface])
        group = item.vertex_groups.new(name=bone)
        group.add(list(range(len(item.data.vertices))),1.0,"REPLACE")
        deformer = item.modifiers.new("White Rim skin", "ARMATURE")
        deformer.object = rig
        item.parent = rig
        item.select_set(False)
        objs.append(item)
    return objs

def clip(rig, name, sequence):
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = action
    controlled = sorted({bone for _,values in sequence for bone in values})
    for frame,offset in sequence:
        for bone in controlled:
            pose = rig.pose.bones[bone]
            pose.rotation_mode = "XYZ"
            pose.rotation_euler = tuple(radians(a) for a in offset.get(bone,(0,0,0)))
            pose.keyframe_insert("rotation_euler",frame=frame,group=bone)
    return action

def setup_preview(scene):
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.008))
    bpy.context.object.name = "Preview stage"
    bpy.context.object.data.materials.append(material("Mist backdrop",(.086,.13,.155)))
    bpy.ops.object.camera_add(location=(2.2,-4.15,2.05))
    camera = bpy.context.object
    aim(camera,(0,0, .95))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.32
    scene.camera = camera
    for name,pos,power,color,size in (
        ("Key",(2,-3,4),400,(.94,.8,.65),4),
        ("Fill",(-2,-1,2),165,(.53,.74,1),3),
        ("Rim",(0,2,3),350,(.42,.83,.95),3),
    ):
        data = bpy.data.lights.new(name,"AREA")
        obj = bpy.data.objects.new(name,data)
        bpy.context.collection.objects.link(obj)
        obj.location = pos
        aim(obj,(0,0,1))
        data.energy,data.color,data.shape,data.size = power,color,"DISK",size
    scene.world = bpy.data.worlds.new("White Rim ambient")
    scene.world.color = (.13,.13,.13)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 760
    scene.render.resolution_y = 760
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

def build(output):
    output.mkdir(parents=True,exist_ok=True)
    model, image, evidence = [output/name for name in ("Nila.blend","Nila-preview.png","Nila-provenance.json")]
    if any(path.exists() for path in (model,image,evidence)):
        raise SystemExit("Preserve existing asset by choosing an empty output directory.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rig = armature()
    meshes = torso_parts(rig)
    neutral, gesture = {}, {"arm.L":(-18,0,-17),"fore.L":(-62,0,-17),"arm.R":(-12,0,9),"fore.R":(-48,0,10)}
    guard = clip(rig,"Nila_Guard",[(1,neutral),(12,gesture),(26,neutral)])
    step = clip(rig,"Nila_Step",[(1,neutral),(10,{"thigh.L":(-24,0,0),"shin.L":(19,0,0),"arm.R":(19,0,0)}),
                                 (20,neutral)])
    # Reassign the guard action and its armature slot for the preview pose.
    rig.animation_data.action = guard
    if hasattr(guard,"slots") and guard.slots:
        rig.animation_data.action_slot = guard.slots[0]
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.frame_set(12)
    setup_preview(scene)
    for name,frame in (("rest",1),("guard",12),("recover",26)):
        scene.timeline_markers.new(name,frame=frame)
    totals = [sum(group.weight for group in vertex.groups) for obj in meshes for vertex in obj.data.vertices]
    if not totals or any(abs(value - 1.0) > 1e-6 for value in totals):
        raise RuntimeError("Skin group weights did not sum to one")
    scene.render.filepath = "//Nila-preview.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(model),compress=True)
    scene.render.filepath = str(image)
    bpy.ops.render.render(write_still=True)
    evidence.write_text(json.dumps({
        "asset":"Nila","authorship":"original project asset","blender":bpy.app.version_string,
        "format":"Blender editable source","up":"Z","forward":"-Y","bones":len(rig.data.bones),
        "meshes":len(meshes),"weighted_vertices":len(totals),"max_weight_error":max(abs(w-1) for w in totals),
        "clips":{action.name:[int(f) for f in action.frame_range] for action in (guard,step)},
        "native_import":"pending"
    },indent=2)+"\n",encoding="utf-8")

if __name__ == "__main__":
    build(Path(sys.argv[sys.argv.index("--")+1]).resolve())
