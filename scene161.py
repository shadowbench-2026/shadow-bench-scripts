import bpy
import os
import math
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import sb_normalize  # benchmark colour / lighting / shadow / physics pass


OUTPUT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_DIR = os.path.join(OUTPUT_ROOT, "Scene_161_SchemaPlaceholder")
FRAMES_DIR = os.path.join(SCENE_DIR, "frames_fixed")
FRAMES = [1, 3, 5, 7, 9, 11, 13, 15, 17, 20]


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    return mat


def build_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    blue = material("Primary_Blue", (0.03, 0.18, 0.85))
    orange = material("MeasuredBody_Orange", (0.9, 0.25, 0.03))
    gray = material("StaticReference_NeutralGray", (0.45, 0.45, 0.45))
    receiver = material("ShadowReceiver_LightDesaturated", (0.72, 0.75, 0.78))
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
    bpy.context.object.data.materials.append(receiver)
    bpy.ops.mesh.primitive_cube_add(size=1.5, location=(0, 0, 0.75))
    bpy.context.object.data.materials.append(orange)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(-3, 0, 0.35))
    primary = bpy.context.object
    primary.data.materials.append(blue)
    primary.keyframe_insert("location", frame=1)
    primary.location.x = 3
    primary.keyframe_insert("location", frame=20)
    bpy.ops.mesh.primitive_cube_add(size=0.25, location=(0, 2, 0.125))
    bpy.context.object.data.materials.append(gray)
    bpy.ops.object.camera_add(location=(0, -10, 6), rotation=(math.radians(67), 0, 0))
    bpy.context.scene.camera = bpy.context.object
    bpy.ops.object.light_add(type="AREA", location=(0, -4, 7))
    bpy.context.object.data.energy = 1000
    bpy.context.object.data.shape = "DISK"
    bpy.context.object.data.size = 5
    scene = bpy.context.scene
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.frame_start = 1
    scene.frame_end = 20


if __name__ == "__main__":
    os.makedirs(FRAMES_DIR, exist_ok=True)
    build_scene()
    sb_normalize.apply(scene_id=161)
    for frame in FRAMES:
        bpy.context.scene.frame_set(frame)
        bpy.context.scene.render.filepath = os.path.join(FRAMES_DIR, f"frame_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, "Scene_161_SchemaPlaceholder.blend"))
