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
SCENE_ID = "150"
SCENE_NAME = f"Scene_{SCENE_ID}_TheShortJump"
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

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE PLATFORMS (The Gap) ---
    # Start Platform
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-10, 0, 1))
    p1 = bpy.context.active_object
    p1.scale = (10, 5, 2)
    p1.data.materials.append(create_mat("Stone_Start", (0.3, 0.3, 0.3)))
    bpy.ops.rigidbody.object_add(); p1.rigid_body.type = 'PASSIVE'

    # Goal Platform (Gap of 6 units)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(11, 0, 1))
    p2 = bpy.context.active_object
    p2.scale = (10, 5, 2)
    p2.data.materials.append(create_mat("Stone_Goal", (0.3, 0.3, 0.3)))
    bpy.ops.rigidbody.object_add(); p2.rigid_body.type = 'PASSIVE'

    # --- THE CHARACTER (Cube) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-10, 0, 2.5))
    char = bpy.context.active_object
    char.name = "Jumper"
    char.data.materials.append(create_mat("CharacterMat", (0.8, 0.1, 0.1)))
    
    bpy.ops.rigidbody.object_add()
    char.rigid_body.mass = 2.0
    char.rigid_body.friction = 0.5
    
    # --- ANIMATION: THE FAILED JUMP ---
    # We use a kinematic launch to control the "jump" arc
    char.rigid_body.kinematic = True
    char.keyframe_insert(data_path="rigid_body.kinematic", frame=1)
    
    # Run up
    char.location = (-10, 0, 2.5)
    char.keyframe_insert(data_path="location", frame=1)
    char.location = (-5, 0, 2.5)
    char.keyframe_insert(data_path="location", frame=20)
    
    # Jump Point (The leap)
    # We give it some upward and forward velocity
    char.location = (-3, 0, 4.5) 
    char.keyframe_insert(data_path="location", frame=35)
    
    # Release to physics while mid-air
    char.rigid_body.kinematic = False
    char.keyframe_insert(data_path="rigid_body.kinematic", frame=36)
    
    # Velocity is insufficient. At frame 60-70, it will hit the side of P2 (X=6) 
    # and fall into the pit below (Z < 0).

    # Pit Floor
    bpy.ops.mesh.primitive_plane_add(size=100, location=(0, 0, -10))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (5, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -12, 5)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -20, 7)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = char
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Short Jump"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the character moving primarily along the X or Y axis?",
                "answer": "X axis.",
                "rationale": "The run-up and jump trajectory follow the line connecting the two platforms on the X-axis."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the character land on the top surface of the second platform?",
                "answer": "No.",
                "rationale": "The jump is too short; the character strikes the vertical side of the platform."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Describe the shape of the character's path while in the air.",
                "answer": "Parabolic.",
                "rationale": "Once in the air, gravity acts on the object to create a standard parabolic projectile arc."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the red cube transform into a different shape after falling into the pit?",
                "answer": "No.",
                "rationale": "It remains a rigid cube throughout the sequence."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Approximately how many units wide is the gap between the platforms?",
                "answer": "Six units.",
                "rationale": "The first platform ends at X=-5 and the second begins at X=1."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why did the character fail the jump?",
                "answer": "Insufficient horizontal velocity.",
                "rationale": "The jump lacked the momentum required to cover the distance of the gap before gravity pulled it below the landing height."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the character had been moving faster at the moment of takeoff, what would have happened?",
                "answer": "It likely would have successfully landed on the second platform.",
                "rationale": "Higher initial velocity results in a longer horizontal displacement for the same air time."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you see the character's face or expressions?",
                "answer": "No.",
                "rationale": "The 'character' is a simple featureless geometric cube."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What physical force pulls the character down during the jump?",
                "answer": "Gravity.",
                "rationale": "Gravity is the constant downward acceleration acting on all unconstrained objects."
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
        sb_normalize.apply(scene_id=150)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=150)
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