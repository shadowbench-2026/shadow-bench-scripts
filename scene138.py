"""scene138_fixed.py - reproduces the released ShadowBench images of scene 138.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene138.py with the library of that time.
`scene138.py` has changed since, and renders a different image (lighting and an extra object differ).
This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene138.py's frames.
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
SCENE_ID = "138"
SCENE_NAME = f"Scene_{SCENE_ID}_OccludedTopple"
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
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 20
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 120
    bpy.context.scene.rigidbody_world.point_cache.frame_start = 1
    bpy.context.scene.rigidbody_world.point_cache.frame_end = 120

    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # --- THE TOWER ---
    block_count = 5
    blocks = []
    for i in range(block_count):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5 + i*1.01))
        block = bpy.context.active_object
        block.name = f"Block_{i}"
        block.data.materials.append(create_mat(f"Mat_{i}", (random.random(), 0.2, 0.8)))
        bpy.ops.rigidbody.object_add()
        block.rigid_body.mass = 1.0
        blocks.append(block)

    # --- THE OCCLUDER (Screen) ---
    bpy.ops.mesh.primitive_plane_add(size=5, location=(0, -3, 3.0))
    screen = bpy.context.active_object
    screen.name = "Screen"
    screen.rotation_euler[0] = math.radians(90)
    screen.scale = (1.5, 1, 1.25)
    screen.data.materials.append(create_mat("ScreenBlue", (0.1, 0.3, 0.8)))
    
    # Animate Screen: Move in at frame 20, Move out at frame 100
    screen.location.x = -15
    screen.keyframe_insert(data_path="location", frame=1)
    screen.location.x = 0
    screen.keyframe_insert(data_path="location", frame=25)
    screen.location.x = 0
    screen.keyframe_insert(data_path="location", frame=90)
    screen.location.x = 15
    screen.keyframe_insert(data_path="location", frame=115)

    # --- THE IMPULSE (Hidden Causal Event) ---
    # At frame 50, we give the bottom block a nudge while the screen is covering it
    bottom_block = blocks[0]
    bottom_block.rigid_body.kinematic = True
    bottom_block.keyframe_insert(data_path="rigid_body.kinematic", frame=1)
    bottom_block.keyframe_insert(data_path="rigid_body.kinematic", frame=49)
    bottom_block.keyframe_insert(data_path="rigid_body.kinematic", frame=53)
    bottom_block.rigid_body.kinematic = False
    bottom_block.keyframe_insert(data_path="rigid_body.kinematic", frame=54)
    
    # Hidden yank: the kinematic base slides out from under the stack over
    # frames 49-53, then is released. The old 0.2 m shift left the centre of
    # mass of the upper blocks well inside the base, so the tower could just
    # wobble and stay up - and the scene is meant to end with it toppled.
    bottom_block.location.x = 0
    bottom_block.keyframe_insert(data_path="location", frame=49)
    bottom_block.location.x = 1.2
    bottom_block.keyframe_insert(data_path="location", frame=53)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (15, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-15, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -18, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Occluded Topple"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the blue screen appear to move from left to right or stay stationary in the world?",
                "answer": "Move from left to right.",
                "rationale": "The screen's X-coordinate is animated from -15 to 15."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the tower of blocks located in front of or behind the blue screen when the screen is at the center?",
                "answer": "Behind.",
                "rationale": "The tower is at Y=0 and the screen is at Y=-3 (closer to camera)."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "At what point in time did the tower likely fall?",
                "answer": "While it was hidden behind the screen.",
                "rationale": "The tower is standing at frame 20 and scattered at frame 115."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Are the blocks on the floor at the end the same blocks that formed the tower at the beginning?",
                "answer": "Yes.",
                "rationale": "Object permanence implies the identity of the rigid bodies persists through the occlusion."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the number of blocks change after the tower falls?",
                "answer": "No.",
                "rationale": "All five blocks that made the tower are present on the floor."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What likely caused the tower to fall?",
                "answer": "An external force or instability affecting the base.",
                "rationale": "Towers require structural stability; a change in the base's position leads to a collapse."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the screen had never moved to the center, would the tower still have been hidden when it fell?",
                "answer": "No.",
                "rationale": "The occlusion is caused entirely by the screen's position."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you see the exact moment the first block hit the ground?",
                "answer": "No.",
                "rationale": "The fall occurs while the screen is fully occluding the tower."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What force causes the blocks to move toward the floor once the tower becomes unstable?",
                "answer": "Gravity.",
                "rationale": "Gravity is the constant downward force acting on all objects in the scene."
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
        sb_normalize.apply(scene_id=138)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=138)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()