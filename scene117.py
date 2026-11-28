import bpy
import math
from pathlib import Path  # used below; missing in the original
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import sb_normalize  # benchmark colour / lighting / shadow / physics pass



def material(name, color, roughness=0.55):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def add_rigid_body(obj, body_type="ACTIVE", mass=1.0):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.rigidbody.object_add()
    obj.rigid_body.type = body_type
    obj.rigid_body.mass = mass
    obj.select_set(False)


# Start from a clean scene.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 120
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 640
scene.render.resolution_y = 480
scene.render.resolution_percentage = 100

# Palette roles: blue primary, orange measured body, neutral structure,
# and a light desaturated receiver surface.
blue = material("PrimaryBlue", (0.08, 0.28, 0.80))
orange = material("MeasuredBodyOrange", (0.92, 0.34, 0.06))
neutral = material("NeutralStructure", (0.38, 0.40, 0.43))
receiver = material("ReceiverSurface", (0.58, 0.62, 0.64))

bpy.ops.mesh.primitive_plane_add(size=18, location=(0, 0, 0))
floor = bpy.context.object
floor.name = "GroundReceiver"
floor.data.materials.append(receiver)
add_rigid_body(floor, "PASSIVE")

bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0.65), scale=(2.2, 1.1, 0.65))
body = bpy.context.object
body.name = "MeasuredOrangeBody"
body.data.materials.append(orange)
add_rigid_body(body, "PASSIVE")

bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=(-4.5, 0, 1.25), radius=0.62)
primary = bpy.context.object
primary.name = "PrimaryBlueSphere"
primary.data.materials.append(blue)
add_rigid_body(primary, "ACTIVE", mass=1.0)
primary.location.x = -4.5
primary.keyframe_insert(data_path="location", frame=1)
primary.location.x = 4.5
primary.keyframe_insert(data_path="location", frame=120)

for x in (-2.8, 2.8):
    bpy.ops.mesh.primitive_cube_add(location=(x, 0, 1.4), scale=(0.12, 1.2, 1.4))
    rail = bpy.context.object
    rail.name = "NeutralGuideRail"
    rail.data.materials.append(neutral)
    add_rigid_body(rail, "PASSIVE")

bpy.ops.object.light_add(type="AREA", location=(2, -4, 7))
light = bpy.context.object
light.data.energy = 1300
light.data.shape = "DISK"
light.data.size = 5

bpy.ops.object.camera_add(location=(10, -11, 7), rotation=(math.radians(67), 0, math.radians(40)))
camera = bpy.context.object
scene.camera = camera
direction = body.location - camera.location
camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

CHECKPOINT_QUESTIONS = [
    {"id": "C1", "question": "Is the blue sphere moving relative to the orange body?"},
    {"id": "C2", "question": "Where is the blue sphere relative to the orange body at the start?"},
    {"id": "C3", "question": "Does the sphere travel primarily from left to right?"},
    {"id": "C4", "question": "Does the sphere remain the same object after contact?"},
    {"id": "C5", "question": "Does the orange body's size remain constant?"},
    {"id": "C6", "question": "Which force causes the sphere to fall toward the receiver surface?"},
    {"id": "C7", "question": "What would happen if the receiver surface were removed?"},
]

# Standalone execution: this file previously only built the scene and never
# rendered or saved it, leaving Scene 117 absent from the dataset.
if __name__ == "__main__":
    scene_id = 117
    scene_name = "Scene_117_TheLeak"
    scene_dir = Path(__file__).resolve().parent.parent / "dataset" / scene_name
    images_dir = scene_dir / "frames_fixed"
    images_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.frame_start = 1
    scene.frame_end = 120
    sb_normalize.apply(scene_id=117)
    for frame in [1, 14, 27, 40, 53, 66, 79, 92, 105, 120]:
        scene.frame_set(frame)
        scene.render.filepath = str(images_dir / f"frame_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(scene_dir / f"{scene_name}.blend"))
