"""
Scene 192 - Non-Euclidean                  Group 10: "The Impossible"
===============================================================================
Blueprint slot 192 is "Non-Euclidean: Box is bigger on the inside". This file
previously built a scene called ImpossibleShadow - a decoy cube that casts no
shadow beside an invisible sphere that does. That is the wrong scene for this
slot, and worse, it duplicates slot 190 (Shadowless), so the benchmark had two
scenes testing the same violation and none testing this one.

A long rod is lowered into a small open box and keeps going in. It disappears
entirely, even though the rod is several times longer than the box is deep.
An identical rod lies on the floor alongside, unmoved, so the length that
vanished can be compared directly against the box that swallowed it - without
that reference the shot would just be a rod going out of view.

The shadows carry the same evidence: the standing rod's shadow shortens frame
by frame while the reference rod's shadow stays exactly as long as it was.

Run: blender --background --python scene192.py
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
SCENE_ID = "192"
SCENE_NAME = f"Scene_{SCENE_ID}_NonEuclideanBox"
SCENE_DIR = os.path.join(OUTPUT_ROOT, SCENE_NAME)
IMAGES_DIR_FIXED = os.path.join(SCENE_DIR, "frames_fixed")
IMAGES_DIR_MOVING = os.path.join(SCENE_DIR, "frames_moving")

for d in [IMAGES_DIR_FIXED, IMAGES_DIR_MOVING]:
    os.makedirs(d, exist_ok=True)


def log(msg):
    print(f"[{SCENE_NAME}] {msg}")


# --- geometry -----------------------------------------------------------
BOX_W = 1.7              # outside width and depth of the box
BOX_H = 1.5              # outside height
WALL = 0.09
BOX_X = 0.0
RIM_Z = BOX_H            # the rod enters at the rim

ROD_LEN = 6.2            # more than four times the box's depth
ROD_R = 0.17
ROD_X = 0.0

REF_X = 1.0              # the untouched reference rod, lying flat

# --- timing -------------------------------------------------------------
HOLD = 10                # the rod stands complete, next to its twin
SINK_END = 96            # by here it has gone in entirely
END_FRAME = 120
MIN_LEN = 0.02


def rod_length(f):
    """Visible length of the standing rod at frame f.

    Its lower end stays at the rim throughout - it is not sliding down past
    the box, it is going INTO it. What shortens is the part still outside.
    """
    if f <= HOLD:
        return ROD_LEN
    if f >= SINK_END:
        return MIN_LEN
    u = (f - HOLD) / float(SINK_END - HOLD)
    return max(MIN_LEN, ROD_LEN * (1.0 - u))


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


def _slab(name, size, location, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    obj.data.materials.append(mat)
    return obj


# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()

    # --- the ground ---
    bpy.ops.mesh.primitive_plane_add(size=44, location=(-4, -3, 0))
    floor = bpy.context.active_object
    floor.name = "GroundPlane"
    floor.data.materials.append(create_mat("FloorGrey", (0.5, 0.5, 0.5), 0.9))

    # --- the box: four walls and a base, open at the top so the rod can be
    #     seen entering. Built from slabs rather than a boolean so the wall
    #     thickness is visible at the rim - that thickness is what tells you
    #     how shallow the box really is.
    shell = create_mat("BoxShell", (0.9, 0.28, 0.04), 0.45)
    half = BOX_W / 2.0
    _slab("BoxBase", (BOX_W, BOX_W, WALL), (BOX_X, 0.0, WALL / 2.0), shell)
    _slab("BoxWallL", (WALL, BOX_W, BOX_H),
          (BOX_X - half + WALL / 2.0, 0.0, BOX_H / 2.0), shell)
    _slab("BoxWallR", (WALL, BOX_W, BOX_H),
          (BOX_X + half - WALL / 2.0, 0.0, BOX_H / 2.0), shell)
    _slab("BoxWallB", (BOX_W, WALL, BOX_H),
          (BOX_X, half - WALL / 2.0, BOX_H / 2.0), shell)
    _slab("BoxWallF", (BOX_W, WALL, BOX_H),
          (BOX_X, -half + WALL / 2.0, BOX_H / 2.0), shell)

    # --- the reference rod, lying flat and never touched ---
    bpy.ops.mesh.primitive_cylinder_add(radius=ROD_R, depth=ROD_LEN,
                                        vertices=20,
                                        location=(REF_X, -2.8, ROD_R))
    ref = bpy.context.active_object
    ref.name = "ReferenceRod"
    # Along X, ACROSS the view. Laid along Y it pointed into the screen and
    # foreshortened to a stub - useless as the length comparison it exists
    # to provide.
    ref.rotation_euler[1] = math.radians(90)
    ref.data.materials.append(create_mat("RefRod", (0.88, 0.52, 0.05), 0.4))

    # --- the rod that goes in ---
    bpy.ops.mesh.primitive_cylinder_add(radius=ROD_R, depth=ROD_LEN,
                                        vertices=20,
                                        location=(ROD_X, 0.0,
                                                  RIM_Z + ROD_LEN / 2.0))
    rod = bpy.context.active_object
    rod.name = "SinkingRod"
    rod.data.materials.append(create_mat("RodPrimary", (0.1, 0.3, 0.85), 0.3))

    # --- animation ---
    # The rod's BOTTOM is pinned at the rim and its length shrinks. That is
    # what "going into the box" looks like from outside: the part still in
    # the world gets shorter while nothing emerges anywhere else.
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    except AttributeError:
        pass

    for f in range(1, END_FRAME + 1):
        length = rod_length(f)
        rod.scale = (1.0, 1.0, length / ROD_LEN)
        rod.location = (ROD_X, 0.0, RIM_Z + length / 2.0)
        rod.keyframe_insert(data_path="scale", frame=f)
        rod.keyframe_insert(data_path="location", frame=f)

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = END_FRAME

    # --- camera ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_obj.location = (-1, -16, 3.5)
    sb_normalize.frame_on(cam_obj, [
        (ROD_X, 0.0, RIM_Z + ROD_LEN), (ROD_X, 0.0, 0.0),
        (REF_X - ROD_LEN / 2.0, -2.8, ROD_R),
        (REF_X + ROD_LEN / 2.0, -2.8, ROD_R),
    ], margin=1.24, lens=34)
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
                      "title": "Non-Euclidean: The Box Is Bigger Inside",
                      "blueprint_slot": "192 Non-Euclidean"},
        "questions": [
            {"id": "C8",
             "category": "C8. Epistemic Judgment & Uncertainty",
             "question": "Could the box physically contain the whole rod?",
             "answer": "No.",
             "rationale": f"The box is {BOX_H:.1f} m deep on the outside while "
                          f"the rod is {ROD_LEN:.1f} m long - over four times "
                          "longer. The reference rod lying alongside gives "
                          "that length directly."},
            {"id": "C2",
             "category": "C2. Spatial & Geometric Reasoning",
             "question": "How does the standing rod's shadow change as it "
                          "enters the box?",
             "answer": "It shortens steadily, while the reference rod's "
                       "shadow stays the same length.",
             "rationale": "Only the part still outside the box casts a "
                          "shadow, so the shadow tracks the vanishing length."},
        ],
    }
    with open(os.path.join(SCENE_DIR, f"scene_{SCENE_ID}_qa.json"), 'w') as fh:
        json.dump(vqa, fh, indent=4)


# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        FRAMES = [1, 10, 24, 38, 52, 66, 80, 92, 104, 118]

        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=192)
        for f in FRAMES:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(
                IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=192)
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
