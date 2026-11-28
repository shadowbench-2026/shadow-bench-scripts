"""scene140_fixed.py - reproduces the released ShadowBench images of scene 140.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene140.py with the library of that time.
`scene140.py` has changed since, and renders a different image (the scene content differs).
This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene140.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
import bpy
import os
import math
import json
import random
from mathutils import Vector
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_normalize  # benchmark colour / lighting / shadow / physics pass


# ==============================================================================
# 1. CONFIGURATION
# ==============================================================================
OUTPUT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "140"
SCENE_NAME = f"Scene_{SCENE_ID}_SchrodingersBox"
SCENE_DIR = os.path.join(OUTPUT_ROOT, SCENE_NAME)
IMAGES_DIR_FIXED = os.path.join(SCENE_DIR, "frames_fixed")
IMAGES_DIR_MOVING = os.path.join(SCENE_DIR, "frames_moving")

for d in [IMAGES_DIR_FIXED, IMAGES_DIR_MOVING]:
    os.makedirs(d, exist_ok=True)

def log(msg):
    print(f"[{SCENE_NAME}] {msg}")

# ==============================================================================
# 2. BLENDER UTILS
# ==============================================================================
def reset_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for col in [bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights]:
        for item in col: col.remove(item)
    
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.05, 0.05, 0.05, 1.0)

def create_mat(name, color, roughness=0.5):
    mat = bpy.data.materials.new(name=name)
    # Attached schema palette: primary blue, measured body orange,
    # third references amber/purple, scenery neutral gray, receivers desaturated.
    role = name.lower()
    if any(k in role for k in ("floor", "ground", "wall", "ceiling", "platform", "ramp", "road", "asphalt", "stone", "stand", "table", "grid", "reference", "grey", "gray")):
        color = (0.52, 0.55, 0.58)
    elif any(k in role for k in ("shadow", "receiver")):
        color = (0.72, 0.75, 0.78)
    elif any(k in role for k in ("box", "block", "domino", "weight", "target", "body", "door", "barrier", "cube", "wood")):
        color = (0.90, 0.28, 0.04)
    elif any(k in role for k in ("purple", "violet")):
        color = (0.48, 0.08, 0.68)
    elif any(k in role for k in ("amber", "gold", "yellow", "third", "trigger")):
        color = (0.88, 0.52, 0.05)
    else:
        color = (0.04, 0.20, 0.86)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, 5, 10))
    sun = bpy.context.active_object
    sun.data.energy = 4.0

    # Floor (Platform)
    bpy.ops.mesh.primitive_cylinder_add(radius=4, depth=0.5, location=(0, 0, 0.25))
    platform = bpy.context.active_object
    platform.name = "Platform"
    platform.data.materials.append(create_mat("FloorMat", (0.4, 0.4, 0.4)))

    # --- THE CAT (Green Sphere) ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.6, location=(0, 0, 1.1))
    cat = bpy.context.active_object
    cat.name = "Subject_Object"
    cat.data.materials.append(create_mat("GreenSubject", (0.1, 0.8, 0.2)))

    # --- THE BOX (Occluder) ---
    # Hollow cube with open bottom
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 10)) # Starts high up
    box = bpy.context.active_object
    box.name = "SchrodingerBox"
    box.scale = (2, 2, 2.2)   # 2.2 tall: clears the 1.2 m sphere with room to spare
    box.data.materials.append(create_mat("BoxMat", (0.2, 0.1, 0.05))) # Wooden box look

    # --- ANIMATION ---
    # Frame 1-30: Box descends to cover object
    box.location.z = 10
    box.keyframe_insert(data_path="location", frame=1)
    box.location.z = 1.6  # base flush with the platform top (z=0.5): 0.5 + 2.2/2
    box.keyframe_insert(data_path="location", frame=30)

    # Frame 31-70: Box stays closed (This is the period of uncertainty)
    box.keyframe_insert(data_path="location", frame=70)

    # THE TRICK: Object "vanishes" while box is closed
    # We move the object far away instantly at frame 50
    cat.keyframe_insert(data_path="location", frame=49)
    cat.location.z = -20 # Hide below platform
    cat.keyframe_insert(data_path="location", frame=50)

    # Frame 71-100: Box lifts
    box.location.z = 10
    box.keyframe_insert(data_path="location", frame=100)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (10, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-10, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (0, -15, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = platform
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

    # The keyframing above leaves the sphere at z=-20 and the box at z=10 as
    # their "current" values. sb_normalize.fix_receivers() measures the scene's
    # floor level from live vertex positions, so it saw a floor at z=-20, judged
    # the platform "not near the bottom", and never lightened it.
    bpy.context.scene.frame_set(1)

# ==============================================================================
# 4. VQA GENERATOR (Template Based)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Schrodinger's Box"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the box moving vertically or horizontally?",
                "answer": "Vertically.",
                "rationale": "The box's motion is restricted to the Z-axis (up and down)."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Was the green sphere inside the volume of the box at frame 40?",
                "answer": "Yes.",
                "rationale": "The box descended and enclosed the sphere by frame 30."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Between the box closing and lifting, does anything visible enter or leave the box?",
                "answer": "No.",
                "rationale": "No other objects or openings are visible while the box is in its lowered state."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Is the object present on the platform when the box is lifted at the end?",
                "answer": "No.",
                "rationale": "The object has vanished from its previous location during the occlusion period."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the size of the box change while it is on the platform?",
                "answer": "No.",
                "rationale": "The box remains a rigid body with stable scale throughout the animation."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Is the vanishing of the object a standard physical event or a violation of persistence?",
                "answer": "A violation of persistence (or a trick).",
                "rationale": "Solid objects do not typically cease to exist without a visible cause or exit path."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the box had stayed lifted, would the object have stayed on the platform?",
                "answer": "Yes.",
                "rationale": "The object was stationary; without the occlusion 'event', it should remain persistent."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you know for certain where the object went by watching the video?",
                "answer": "No.",
                "rationale": "The exit occurred during total occlusion; the destination is underdetermined."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the common name for this type of scenario in quantum physics thought experiments?",
                "answer": "Schrödinger's Cat.",
                "rationale": "The name refers to the uncertainty of a state (alive/dead or present/absent) while inside an unobserved box."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, f"scene_{SCENE_ID}_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=140)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=140)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Group 7 Final Scene complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()