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
SCENE_ID = "144"
SCENE_NAME = f"Scene_{SCENE_ID}_TheLateSave"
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
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 15))

    # --- THE FLOOR & PIT ---
    # Creating a floor with a gap (pit) at X > 5
    bpy.ops.mesh.primitive_plane_add(size=10, location=(-5, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorMat", (0.5, 0.5, 0.5)))

    # --- THE BARRIER (The Intervention) ---
    # Rises from Z=-1.5 to Z=0.5
    bpy.ops.mesh.primitive_cube_add(size=1, location=(4, 0, -1.5))
    barrier = bpy.context.active_object
    barrier.name = "SafetyBarrier"
    barrier.scale = (0.5, 4, 2)
    barrier.data.materials.append(create_mat("HazardMat", (0.8, 0.4, 0.0)))
    
    # Physics: Kinematic so it can move and still affect Rigid Bodies
    bpy.ops.rigidbody.object_add()
    barrier.rigid_body.type = 'PASSIVE'
    barrier.rigid_body.kinematic = True
    barrier.rigid_body.collision_shape = 'BOX'

    # Animation: Rises quickly just before the ball arrives
    barrier.location.z = -1.5
    barrier.keyframe_insert(data_path="location", frame=1)
    barrier.keyframe_insert(data_path="location", frame=40)
    barrier.location.z = 0.5 # Barrier is now up
    barrier.keyframe_insert(data_path="location", frame=50)

    # --- THE BALL ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(-8, 0, 0.5))
    ball = bpy.context.active_object
    ball.name = "Ball"
    ball.data.materials.append(create_mat("BallMat", (0.1, 0.5, 0.8)))
    
    bpy.ops.rigidbody.object_add()
    ball.rigid_body.mass = 2.0
    ball.rigid_body.restitution = 0.5
    
    # Initial Velocity via Kinematic Start
    ball.rigid_body.kinematic = True
    ball.keyframe_insert(data_path="rigid_body.kinematic", frame=1)
    ball.location = (-8, 0, 0.5)
    ball.keyframe_insert(data_path="location", frame=1)
    ball.location = (-6, 0, 0.5)
    ball.keyframe_insert(data_path="location", frame=10)
    
    ball.rigid_body.kinematic = False
    ball.keyframe_insert(data_path="rigid_body.kinematic", frame=11)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (12, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-12, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -18, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = barrier
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Template Based)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Late Save"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the barrier moving in the same direction as the ball?",
                "answer": "No, the barrier moves vertically (upward), while the ball moves horizontally.",
                "rationale": "The ball translates along the X-axis, whereas the barrier translates along the Z-axis."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the barrier emerge from the floor in front of or behind the ball's path?",
                "answer": "Directly in the ball's path.",
                "rationale": "The barrier's X-position (4.0) is on the line of the ball's trajectory (Y=0)."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "What event stops the ball from rolling off the floor edge?",
                "answer": "The barrier rising from below the floor.",
                "rationale": "The barrier's elevation change at frame 40-50 creates a collision point that prevents the ball from reaching the gap."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the ball maintain its blue color after hitting the barrier?",
                "answer": "Yes.",
                "rationale": "Visual properties of the object remain consistent throughout the interaction."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the barrier change its width as it rises?",
                "answer": "No.",
                "rationale": "The barrier is a rigid body with static scale dimensions."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why does the ball bounce backward after hitting the barrier?",
                "answer": "The barrier is solid and has a coefficient of restitution (bounciness).",
                "rationale": "Elastic collisions with rigid barriers result in a reversal of momentum."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the barrier had stayed below the floor (at Z=-1.5), what would have happened to the ball?",
                "answer": "The ball would have rolled off the edge and fallen into the pit.",
                "rationale": "Without the barrier, there is no surface to impede the ball's momentum before it reaches the end of the floor."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine who triggered the barrier to rise?",
                "answer": "No, the cause of the trigger is unobserved.",
                "rationale": "The video shows the effect (rising barrier) but not the external mechanism or agent responsible for the timing."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the common purpose of a barrier that behaves like this in a safety context?",
                "answer": "To prevent an accident or a fall.",
                "rationale": "Emergency barriers are designed to deploy rapidly to block hazardous paths."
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
        sb_normalize.apply(scene_id=144)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=144)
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