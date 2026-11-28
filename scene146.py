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
SCENE_ID = "146"
SCENE_NAME = f"Scene_{SCENE_ID}_FrictionThreshold"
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

def create_mat(name, color, roughness=0.8):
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
    # High substeps for accurate friction simulation
    bpy.context.scene.rigidbody_world.substeps_per_frame = 40 

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(-5, -10, 15))

    # --- THE TILTING RAMP ---
    # A long board pivoted at one end or center. Let's pivot at center.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    ramp = bpy.context.active_object
    ramp.name = "TiltingRamp"
    ramp.scale = (10, 4, 0.2)
    ramp.data.materials.append(create_mat("WoodRamp", (0.6, 0.4, 0.2)))
    
    bpy.ops.rigidbody.object_add()
    ramp.rigid_body.type = 'PASSIVE'
    ramp.rigid_body.kinematic = True # Animated
    ramp.rigid_body.friction = 0.6 # The crucial parameter (mu)

    # Animation: Tilt from 0 to 45 degrees
    # At mu=0.6, sliding starts at arctan(0.6) ~= 31 degrees
    ramp.rotation_euler = (0, 0, 0)
    ramp.keyframe_insert(data_path="rotation_euler", frame=1)
    
    target_angle = math.radians(45)
    ramp.rotation_euler = (0, target_angle, 0) # Rotate around Y axis (tilting up X)
    ramp.keyframe_insert(data_path="rotation_euler", frame=120)

    # --- THE BLOCK ---
    # Placed on the ramp
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.6)) # Just above ramp surface
    block = bpy.context.active_object
    block.name = "SlidingBlock"
    block.data.materials.append(create_mat("BlockRed", (0.8, 0.1, 0.1)))
    
    bpy.ops.rigidbody.object_add()
    block.rigid_body.mass = 1.0
    block.rigid_body.friction = 0.6 # Match ramp for simplicity
    block.rigid_body.linear_damping = 0.1 # Slight air resistance
    block.rigid_body.angular_damping = 0.1

    # Floor (Safety net)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -5))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (0, -15, 2)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -15, 5) # Slight rise to see the angle better
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -18, 3)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = ramp
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Friction Threshold (Angle of Repose)"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the ramp rotating relative to the floor?",
                "answer": "Yes.",
                "rationale": "The ramp tilts upward over time, increasing its angle relative to the horizontal plane."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the block stay in the exact same spot on the ramp throughout the video?",
                "answer": "No.",
                "rationale": "Initially it stays put relative to the ramp, but eventually, it slides down."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "When does the block start to slide?",
                "answer": "When the ramp angle becomes steep enough.",
                "rationale": "Motion begins when the gravitational component parallel to the slope exceeds the maximum static friction force."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Is the sliding block the same object that was stationary earlier?",
                "answer": "Yes.",
                "rationale": "The object persists; only its state of motion changes."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the block melt or change shape when it starts sliding?",
                "answer": "No.",
                "rationale": "It remains a rigid cube throughout."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why didn't the block slide immediately when the ramp started tilting?",
                "answer": "Static friction held it in place.",
                "rationale": "Friction opposes motion until the applied force exceeds a specific threshold determined by the coefficient of friction."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the ramp had been made of ice (low friction), would the block have slid sooner or later?",
                "answer": "Sooner.",
                "rationale": "Lower friction means a smaller critical angle is needed to overcome resistance, so sliding would begin at a shallower tilt."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you see the friction force directly?",
                "answer": "No, it is inferred from the object's behavior.",
                "rationale": "Friction is a latent interaction force, not a visible object."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the physics term for the specific angle where sliding begins?",
                "answer": "The Angle of Repose.",
                "rationale": "This is the standard terminology for granular or block mechanics on an incline."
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
        sb_normalize.apply(scene_id=146)
        bpy.ops.ptcache.bake_all(bake=True)
        # Capture: Start (Flat), Mid (Holding), Slip Point, Sliding
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=146)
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