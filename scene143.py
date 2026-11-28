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
SCENE_ID = "143"
SCENE_NAME = f"Scene_{SCENE_ID}_TheAlmostCatch"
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

    # --- THE PLATFORM WITH HOLE ---
    # Created using two planes to leave a gap in the center
    bpy.ops.mesh.primitive_plane_add(size=5, location=(-5.5, 0, 0))
    p1 = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); p1.rigid_body.type = 'PASSIVE'
    
    bpy.ops.mesh.primitive_plane_add(size=5, location=(5.5, 0, 0))
    p2 = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); p2.rigid_body.type = 'PASSIVE'
    
    plat_mat = create_mat("PlatMat", (0.2, 0.2, 0.2))
    p1.data.materials.append(plat_mat)
    p2.data.materials.append(plat_mat)

    # --- THE TRAPDOOR ---
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-3, 0, 0.01))
    door = bpy.context.active_object
    door.name = "Trapdoor"
    door.scale = (2.5, 2, 1)
    door.data.materials.append(create_mat("DoorMat", (0.8, 0.4, 0.1)))
    bpy.ops.rigidbody.object_add(); door.rigid_body.type = 'PASSIVE'; door.rigid_body.collision_shape = 'MESH'

    # Animation: Trapdoor slides from -3 to 0 (closing the gap)
    door.location.x = -3
    door.keyframe_insert(data_path="location", frame=1)
    door.location.x = -3
    door.keyframe_insert(data_path="location", frame=35)
    door.location.x = 0 # Closed
    door.keyframe_insert(data_path="location", frame=45)

    # --- THE BALL ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(0, 0, 8))
    ball = bpy.context.active_object
    ball.name = "Ball"
    ball.data.materials.append(create_mat("BallGreen", (0.1, 0.7, 0.1)))
    bpy.ops.rigidbody.object_add()
    ball.rigid_body.restitution = 0.6
    
    # Timing: Ball falls and would hit Z=0 around frame 48
    # Door closes at frame 45. Near miss.

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (8, -12, 6)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-8, -12, 6)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (0, -15, 5)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = door
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Template Based)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Almost-Catch"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the trapdoor move along the X, Y, or Z axis?",
                "answer": "X axis.",
                "rationale": "The trapdoor slides horizontally across the platform to cover the center gap."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the ball directly above the gap at the start of its fall?",
                "answer": "Yes.",
                "rationale": "Both the ball and the center of the gap are at X=0, Y=0."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the ball fall through the hole or bounce off the surface?",
                "answer": "Bounces off the surface.",
                "rationale": "The trapdoor closes before the ball reaches the gap, providing a solid surface for collision."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the trapdoor change its shape after the ball hits it?",
                "answer": "No.",
                "rationale": "The trapdoor is a rigid body and maintains its form during the interaction."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Was the ball's speed increasing as it fell toward the platform?",
                "answer": "Yes.",
                "rationale": "Gravity causes constant acceleration for falling objects, increasing velocity over time."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why did the ball not fall through the platform?",
                "answer": "The trapdoor obstructed the path.",
                "rationale": "The horizontal movement of the trapdoor filled the void before the ball arrived."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the trapdoor had closed five frames later, what would have happened?",
                "answer": "The ball would have fallen through the hole.",
                "rationale": "At frame 48, the ball reaches Z=0. If the door closed at frame 50, the gap would still be open upon arrival."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine the exact weight of the ball from the bounce height?",
                "answer": "No.",
                "rationale": "Bounce height depends on both the coefficient of restitution and mass; without knowing one, the other is underdetermined."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What common mechanism is the sliding plate mimicking?",
                "answer": "A trapdoor (or a sliding shutter).",
                "rationale": "World knowledge identifies a sliding horizontal barrier over an opening as a trapdoor mechanism."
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
        sb_normalize.apply(scene_id=143)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=143)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()