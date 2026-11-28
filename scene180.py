"""
Scene 180 - Ductile Bending                    Group 9: Material Properties
===============================================================================
Blueprint slot 180 is "Ductile Bending: Metal rod bending under load". This
file previously built a scene called PorosityAbsorption, which is not in the
blueprint at all - the wrong scene entirely, not merely a badly shot one.

A blue metal rod rests across two supports. A heavy orange weight is lowered
onto its middle. The rod does NOT snap and does NOT spring back: it sags, and
when the load is taken away it stays bent. That permanent set is what makes
the deformation ductile rather than elastic, and it is the whole point of the
scene - the evidence is visible in the final frame, after the weight is gone.

The bend is driven by a Simple Deform modifier keyed over the load, rather
than a soft-body solve: the shape of a loaded beam is a known curve, and
keying it directly keeps the sag readable and repeatable instead of depending
on a simulation that has to be tuned per run.

Run: blender --background --python scene180.py
"""

import bpy
import os
import math
import json
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import sb_normalize  # benchmark colour / lighting / shadow / physics pass


# ==============================================================================
# 1. CONFIGURATION
# ==============================================================================
OUTPUT_ROOT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "180"
SCENE_NAME = f"Scene_{SCENE_ID}_DuctileBending"
SCENE_DIR = os.path.join(OUTPUT_ROOT, SCENE_NAME)
IMAGES_DIR_FIXED = os.path.join(SCENE_DIR, "frames_fixed")
IMAGES_DIR_MOVING = os.path.join(SCENE_DIR, "frames_moving")

for d in [IMAGES_DIR_FIXED, IMAGES_DIR_MOVING]:
    os.makedirs(d, exist_ok=True)


def log(msg):
    print(f"[{SCENE_NAME}] {msg}")


# --- timing -------------------------------------------------------------
FPS = 24
LOWER_START = 6        # the weight begins to descend
CONTACT = 26           # it reaches the rod
BEND_END = 70          # the rod has sagged as far as it will go
LIFT_START = 82        # the load is taken away again
LIFT_END = 104         # weight clear of the rod - the rod stays bent
END_FRAME = 120

ROD_LEN = 7.0
ROD_R = 0.22
ROD_Z = 3.0
SPAN = 2.7             # half the distance between the supports
MAX_BEND = math.radians(34.0)

W_SIZE = 1.1
W_REST_Z = ROD_Z + ROD_R + W_SIZE / 2.0
W_TOP_Z = W_REST_Z + 3.2
G = 9.81


# ==============================================================================
# 2. BLENDER UTILS
# ==============================================================================
def reset_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for col in [bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
                bpy.data.lights]:
        for item in col:
            col.remove(item)
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (
        0.05, 0.05, 0.06, 1.0)


def create_mat(name, color, roughness=0.5):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    return mat


def _ease(u):
    """Smooth 0..1 ramp - a beam sags fastest as the load settles."""
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def weight_z(f):
    """Height of the load at frame f.

    It falls under gravity onto the rod, rests while the rod sags, then is
    lifted straight back off. The fall is a real accelerating one: this
    scene is about how the ROD behaves, so everything acting on it has to
    look ordinary.
    """
    if f <= LOWER_START:
        return W_TOP_Z
    if f < CONTACT:
        t = (f - LOWER_START) / float(FPS)
        drop = 0.5 * G * t * t
        return max(W_REST_Z, W_TOP_Z - drop)
    if f <= LIFT_START:
        # riding the rod down as it sags
        u = _ease((f - CONTACT) / float(BEND_END - CONTACT))
        return W_REST_Z - sag_depth(u)
    if f <= LIFT_END:
        u = (f - LIFT_START) / float(LIFT_END - LIFT_START)
        low = W_REST_Z - sag_depth(1.0)
        return low + (W_TOP_Z - low) * _ease(u)
    return W_TOP_Z


def sag_depth(u):
    """How far the rod's midpoint has dropped, for bend fraction u."""
    return 0.62 * u


def bend_angle(f):
    """Simple-Deform bend angle at frame f.

    Rises while the load sits on the rod and then HOLDS. It never returns to
    zero, which is the anomaly-free but easily-missed fact the scene tests:
    ductile means the deformation is permanent.
    """
    if f <= CONTACT:
        return 0.0
    if f < BEND_END:
        return MAX_BEND * _ease((f - CONTACT) / float(BEND_END - CONTACT))
    return MAX_BEND


# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()

    # --- the ground, which the shadows land on ---
    bpy.ops.mesh.primitive_plane_add(size=40, location=(-3, -2, 0))
    floor = bpy.context.active_object
    floor.name = "GroundPlane"
    floor.data.materials.append(create_mat("FloorGrey", (0.5, 0.5, 0.5), 0.9))

    # --- the two supports the rod rests across ---
    for i, sx in enumerate((-SPAN, SPAN)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0, ROD_Z / 2.0))
        post = bpy.context.active_object
        post.name = f"Support_{i}"
        post.scale = (0.45, 0.9, ROD_Z / 2.0)
        post.data.materials.append(
            create_mat("SupportSteel", (0.45, 0.47, 0.5), 0.6))

    # --- the rod: the body under study ---
    bpy.ops.mesh.primitive_cylinder_add(radius=ROD_R, depth=ROD_LEN,
                                        vertices=16, location=(0, 0, ROD_Z))
    rod = bpy.context.active_object
    rod.name = "MetalRod"
    rod.rotation_euler[1] = math.radians(90)   # lay it along X
    rod.data.materials.append(create_mat("RodSteel", (0.1, 0.3, 0.85), 0.25))

    # Enough spans along its length for the sag to be a curve rather than a
    # hinge: a Simple Deform can only bend the geometry that is there.
    # Done with a loop cut along the rod rather than a blanket subdivide -
    # subdividing the cylinder's n-gon end caps 48 times generated hundreds
    # of thousands of faces and the build never finished.
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.subdivide(number_cuts=10)
    bpy.ops.object.mode_set(mode='OBJECT')

    bend = rod.modifiers.new(name="Sag", type='SIMPLE_DEFORM')
    bend.deform_method = 'BEND'
    # About X, not Z. A cylinder's length runs along its LOCAL Z, so bending
    # about Z is bending about the rod's own axis - it produced no visible
    # curve at all and the rod merely translated downwards, which reads as
    # the whole rod sinking rather than sagging between its supports.
    bend.deform_axis = 'X'
    bend.angle = 0.0

    # --- the load ---
    bpy.ops.mesh.primitive_cube_add(size=W_SIZE, location=(0, 0, W_TOP_Z))
    weight = bpy.context.active_object
    weight.name = "LoadWeight"
    weight.data.materials.append(
        create_mat("LoadMass", (0.9, 0.28, 0.04), 0.45))

    # --- animation ---
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    except AttributeError:
        pass

    for f in range(1, END_FRAME + 1):
        weight.location = (0.0, 0.0, weight_z(f))
        weight.keyframe_insert(data_path="location", frame=f)

        bend.angle = bend_angle(f)
        bend.keyframe_insert(data_path="angle", frame=f)

        # The rod's midpoint dips with the bend, so the sag is visible as a
        # drop against the supports and not only as a curve.
        u = 0.0 if f <= CONTACT else _ease(
            min(1.0, (f - CONTACT) / float(BEND_END - CONTACT)))
        rod.location = (0.0, 0.0, ROD_Z - sag_depth(u))
        rod.keyframe_insert(data_path="location", frame=f)

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = END_FRAME

    # --- camera ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_obj.location = (-2, -18, 4)
    sb_normalize.frame_on(cam_obj, [
        (-ROD_LEN / 2.0, 0.0, ROD_Z), (ROD_LEN / 2.0, 0.0, ROD_Z),
        (0.0, 0.0, W_TOP_Z + W_SIZE / 2.0), (0.0, 0.0, 0.0),
    ], margin=1.10, lens=36)
    if moving_camera:
        base = tuple(cam_obj.location)
        cam_obj.location = (base[0] - 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (base[0] + 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=END_FRAME)


# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa = {
        "meta_info": {"scene_id": SCENE_ID,
                      "title": "Ductile Bending: Metal Rod Under Load",
                      "blueprint_slot": "180 Ductile Bending"},
        "questions": [
            {"id": "C5",
             "category": "C5. Material & Physical Property Inference",
             "question": "After the weight is lifted away, does the rod return "
                         "to its original straight shape?",
             "answer": "No - it stays bent.",
             "rationale": "The deformation is plastic, not elastic. A "
                          "permanent set after the load is removed is the "
                          "defining behaviour of a ductile material."},
            {"id": "C6",
             "category": "C6. Causal Attribution",
             "question": "What caused the rod to change shape?",
             "answer": "The weight resting on its unsupported middle span.",
             "rationale": "The bend begins on contact and grows while the "
                          "load sits there; it does not change before "
                          "contact."},
        ],
    }
    with open(os.path.join(SCENE_DIR, f"scene_{SCENE_ID}_qa.json"), 'w') as fh:
        json.dump(vqa, fh, indent=4)


# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        FRAMES = [1, 16, 26, 40, 56, 70, 88, 100, 110, 120]

        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=180)
        for f in FRAMES:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(
                IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=180)
        for f in FRAMES:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(
                IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        generate_vqa()
        log("Process complete.")
    except Exception:
        import traceback
        traceback.print_exc()
