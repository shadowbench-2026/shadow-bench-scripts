import bpy
import os
import math
import json
import random
from mathutils import Vector
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import sb_normalize  # benchmark colour / lighting / shadow / physics pass


# ==============================================================================
# 1. CONFIGURATION
# ==============================================================================
# Output belongs beside the scripts folder, not inside it: a single
# dirname() here put 327 MB of rendered frames into "scripts final".
OUTPUT_ROOT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "141"
SCENE_NAME = f"Scene_{SCENE_ID}_TheNearMiss"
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
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 20 # High precision for near miss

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
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    sun = bpy.context.active_object
    sun.data.energy = 3.0

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # --- THE FRAGILE TOWER ---
    # Stack of light cubes at (0,0)
    block_size = 1.0
    for i in range(5):
        bpy.ops.mesh.primitive_cube_add(size=block_size, location=(0, 0, block_size/2 + i*block_size))
        block = bpy.context.active_object
        block.name = f"TowerBlock_{i}"
        block.data.materials.append(create_mat(f"BlockMat_{i}", (0.2, 0.2 + i*0.15, 0.8)))
        bpy.ops.rigidbody.object_add()
        block.rigid_body.mass = 0.1 # Light and easy to topple
        block.rigid_body.friction = 0.5

    # --- THE HEAVY BALL (The Threat) ---
    # Trajectory: Starts at (-10, -1.2) moving to (10, -1.2).
    # Tower is at (0,0). Ball radius is 1.0. 
    # Center distance Y = 1.2. Radius sum = 1.0 + 0.5 = 1.5? No, cube half-width is 0.5.
    # Gap check: Cube edge is at Y=-0.5. Ball edge is at Y=-0.2 (center -1.2 + 1.0).
    # Distance between edges = |-0.5 - (-0.2)| = 0.3 gap. Safe pass.
    
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(-10, -1.3, 1.0))
    ball = bpy.context.active_object
    ball.name = "HeavyBall"
    ball.data.materials.append(create_mat("BallRed", (0.9, 0.1, 0.1)))
    bpy.ops.rigidbody.object_add()
    ball.rigid_body.mass = 50.0 # Heavy
    ball.rigid_body.friction = 0.1
    ball.rigid_body.restitution = 0.5
    
    # Initial Velocity
    # We use a driver/keyframes to launch it
    ball.rigid_body.kinematic = True
    ball.keyframe_insert(data_path="rigid_body.kinematic", frame=1)
    ball.location = (-10, -1.3, 1.0)
    ball.keyframe_insert(data_path="location", frame=1)
    
    ball.location = (-8, -1.3, 1.0) # Launch velocity
    ball.keyframe_insert(data_path="location", frame=5)
    
    ball.rigid_body.kinematic = False
    ball.keyframe_insert(data_path="rigid_body.kinematic", frame=6)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Low angle to emphasize the danger and the gap
    if moving_camera:
        cam_obj.location = (5, -10, 3)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-5, -10, 3)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (0, -12, 4)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor # Track center (tower base)
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "The Near Miss",
            "description": "A heavy red ball rolls rapidly past a tall, fragile tower of blue blocks, missing it by a very small margin."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Motion attribution",
                "question": "Which object is moving across the scene?",
                "answer": "The red ball.",
                "rationale": "The red ball translates across the floor while the tower blocks remain stationary."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Spatial relations (multi-view)",
                "question": "Does the ball pass in front of or behind the tower relative to the initial camera view?",
                "answer": "In front of (closer to camera).",
                "rationale": "The ball's Y-coordinate (-1.3) is smaller than the tower's (0), placing it closer to the camera at Y ~ -12."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Path consistency",
                "question": "Does the ball change direction as it passes the tower?",
                "answer": "No.",
                "rationale": "The ball continues in a straight line, indicating no collision occurred to alter its momentum."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Shape/appearance consistency",
                "question": "Does the tower collapse during the video?",
                "answer": "No.",
                "rationale": "The blocks remain stacked vertically throughout the sequence."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Distance constancy",
                "question": "Did the ball touch the tower?",
                "answer": "No.",
                "rationale": "A visible gap was maintained between the ball and the tower base throughout the pass."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Stability under perturbation",
                "question": "Is the tower stable on its own?",
                "answer": "Yes.",
                "rationale": "The tower stands upright without external support or disturbance."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual continuation",
                "question": "If the ball had been rolled slightly closer (Y=0), what would have happened?",
                "answer": "The tower would have fallen.",
                "rationale": "Given the ball's size and speed, a direct hit on the base would transfer significant kinetic energy, toppling the unstable stack."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Underdetermined property recognition",
                "question": "Can you determine the exact weight of the blocks from this video?",
                "answer": "No.",
                "rationale": "Since the blocks do not move or interact dynamically, their mass/inertia is not revealed."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "What physics principle explains why the tower would fall if hit?",
                "answer": "Transfer of momentum (or destabilization of center of gravity).",
                "rationale": "A collision would impart force to the base blocks, overcoming static friction and gravity, causing collapse."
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
        # Physics baking needed for ball motion
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=141)
        bpy.ops.ptcache.bake_all(bake=True)

        # 1. Render Fixed
        bpy.context.scene.frame_set(1)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=141)
        # Re-bake generally safe here
        bpy.ops.ptcache.bake_all(bake=True) 
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # 3. Save
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
        
    except Exception as e:
        import traceback
        traceback.print_exc()