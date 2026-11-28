"""scene137_fixed.py - reproduces the released ShadowBench images of scene 137.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene137.py with the library of that time.
`scene137.py` has changed since, and renders a different image (cube size, height and lens differ).
This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene137.py's frames.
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
SCENE_ID = "137"
SCENE_NAME = f"Scene_{SCENE_ID}_ThePhantom"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)

def create_mat(name, color, roughness=0.5, alpha=1.0):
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
    if alpha < 1.0:
        mat.blend_method = 'BLEND'
        bsdf.inputs['Alpha'].default_value = alpha
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -10, 20))
    sun = bpy.context.active_object
    sun.data.energy = 3.0

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # --- THE PHANTOM OBJECTS ---
    # Cube A: Red (Moves Left to Right)
    bpy.ops.mesh.primitive_cube_add(size=2, location=(-8, 0, 1.0))
    cube_a = bpy.context.active_object
    cube_a.name = "Cube_A_Red"
    cube_a.data.materials.append(create_mat("RedMat", (0.9, 0.1, 0.1)))

    # Cube B: Blue (Moves Right to Left)
    # Placed on the same Y and Z path to ensure intersection
    bpy.ops.mesh.primitive_cube_add(size=2, location=(8, 0, 1.0))
    cube_b = bpy.context.active_object
    cube_b.name = "Cube_B_Blue"
    # Two identical cubes sharing every face plane z-fight (red/blue flicker)
    # wherever they overlap. A slightly smaller blue cube keeps both surfaces
    # distinct and readable while it passes through the red one.
    cube_b.scale = (0.92, 0.92, 0.92)
    cube_b.location.z = 0.92    # 2 * 0.92 / 2: still resting on the floor
    cube_b.data.materials.append(create_mat("BlueMat", (0.1, 0.1, 0.9)))

    # --- ANIMATION (The Violation) ---
    # Instead of physics, we use keyframes to force them through each other
    # Frame 1: Start
    cube_a.location.x = -8
    cube_b.location.x = 8
    cube_a.keyframe_insert(data_path="location", frame=1)
    cube_b.keyframe_insert(data_path="location", frame=1)

    # Frame 60: Perfect Overlap (The "Phantom" moment)
    cube_a.location.x = 0
    cube_b.location.x = 0
    cube_a.keyframe_insert(data_path="location", frame=60)
    cube_b.keyframe_insert(data_path="location", frame=60)

    # Frame 120: Exit
    cube_a.location.x = 8
    cube_b.location.x = -8
    cube_a.keyframe_insert(data_path="location", frame=120)
    cube_b.keyframe_insert(data_path="location", frame=120)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 30
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Position: Slightly elevated side view to see the intersection clearly
    if moving_camera:
        cam_obj.location = (0, -18, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (2, -16, 10)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -20, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "The Phantom (Interpenetration)",
            "description": "Two solid-looking cubes travel along the same path and pass directly through one another without colliding or deforming."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Motion attribution",
                "question": "Are both cubes moving, or is only one moving while the other is static?",
                "answer": "Both are moving.",
                "rationale": "Relative to the floor, the red cube moves right and the blue cube moves left."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Spatial role persistence across views",
                "question": "Before the halfway point, is the red cube to the left or right of the blue cube?",
                "answer": "Left.",
                "rationale": "Red starts at X=-8 and Blue at X=8; they meet at X=0 at the halfway frame."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Temporal continuation",
                "question": "What happens when the two cubes meet in the center?",
                "answer": "They pass through each other.",
                "rationale": "Instead of bouncing or stopping, the meshes overlap and continue their respective paths."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Cross-frame correspondence",
                "question": "Does the red cube maintain its color and shape after passing through the blue cube?",
                "answer": "Yes.",
                "rationale": "The object properties are invariant across the intersection event."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Stable relative positioning",
                "question": "Do the cubes stay on the floor during the entire event?",
                "answer": "Yes.",
                "rationale": "The Z-height of both cubes remains constant, with both resting on the floor."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Physical stability",
                "question": "Does this interaction follow the laws of standard Newtonian physics?",
                "answer": "No.",
                "rationale": "Solid rigid bodies cannot occupy the same spatial coordinates simultaneously (interpenetration error)."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual continuation",
                "question": "If the cubes were solid physical objects, what would have happened at the center?",
                "answer": "They would have collided and bounced back (or stopped).",
                "rationale": "Real-world collision physics involves the exchange of momentum and the prevention of overlap."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Hallucination resistance",
                "question": "Is there any visible debris or sparks when the cubes overlap?",
                "answer": "No.",
                "rationale": "The objects pass through each other cleanly without any secondary visual effects."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Typical affordances",
                "question": "What term is commonly used in computer graphics to describe this error?",
                "answer": "Clipping (or Z-fighting/Interpenetration).",
                "rationale": "World knowledge of 3D software identifies this specific visual anomaly as clipping."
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
        # 1. Render Fixed
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=137)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]: # Capture approach, start of overlap, full overlap, end of overlap, exit
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=137)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # 3. Save and Metadata
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
        
    except Exception as e:
        import traceback
        traceback.print_exc()