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
OUTPUT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "133"
SCENE_NAME = f"Scene_{SCENE_ID}_HiddenSlope"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0) # White void to hide horizon cues
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 20

def create_mat(name, color, roughness=0.5):
    mat = bpy.data.materials.new(name=name)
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
    
    # --- SETUP THE TRICK ---
    # We want a slope of 15 degrees.
    # To hide it, we tilt the CAMERA by 15 degrees too.
    slope_angle = math.radians(15)
    
    # Lighting (Parented to camera or static? Static implies world frame)
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    sun = bpy.context.active_object
    sun.data.energy = 3.0
    
    # --- THE FLOOR (Slope) ---
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor_Slope"
    # Rotate the floor to create the slope
    floor.rotation_euler = (0, -slope_angle, 0) # Tilted down towards +X
    
    floor.data.materials.append(create_mat("FloorMat", (0.8, 0.8, 0.8)))
    
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'
    floor.rigid_body.friction = 0.5

    # --- THE OBJECT (Ball) ---
    # Placed on the slope. It should roll down due to gravity.
    # We place it at high X (uphill) so it rolls down to low X? 
    # Wait, rotation is -slope_angle on Y. This tips the right side (+X) UP.
    # So balls roll from +X to -X.
    # Let's verify: +Y rotation tips +X up. -Y rotation tips +X down.
    # We used -slope_angle, so +X is DOWN. Ball will roll towards +X.
    
    start_pos_local = Vector((-10, 0, 1.0))
    # We need to rotate this start position to match the floor's tilt in world space
    start_pos_world = start_pos_local.copy()
    start_pos_world.rotate(floor.rotation_euler)
    
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=start_pos_world)
    ball = bpy.context.active_object
    ball.name = "RollingBall"
    ball.data.materials.append(create_mat("BallRed", (0.9, 0.1, 0.1)))
    
    bpy.ops.rigidbody.object_add()
    ball.rigid_body.type = 'ACTIVE'
    ball.rigid_body.mass = 1.0
    ball.rigid_body.friction = 0.5
    ball.rigid_body.linear_damping = 0.01 # Low damping to allow acceleration
    ball.rigid_body.angular_damping = 0.01

    # --- CAMERA (The Deception) ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 50
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # We position the camera relative to the floor's local coordinates
    # so the floor appears perfectly flat (horizontal) in the viewport.
    
    # Local position: Side view looking at the ball
    cam_local_pos = Vector((0, -20, 5)) 
    cam_local_pos.rotate(floor.rotation_euler)
    
    cam_obj.location = cam_local_pos
    
    # Rotation: Match floor tilt + standard camera orientation (90 deg x)
    # The camera needs to be rotated by slope_angle on Y as well to align the horizon.
    cam_obj.rotation_euler = (math.radians(90), 0, -math.radians(0)) 
    # Correcting rotation logic:
    # If floor is rotated -15 on Y.
    # Camera track constraint is easier.
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor # Track center
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y' 
    # NOTE: Track To aligns Z to target. We need to ensure the "Up" vector 
    # aligns with the FLOOR normal, not World Z, to complete the illusion.
    # However, Blender TrackTo usually uses World Z for Up. 
    # This might reveal the tilt if we aren't careful.
    
    # Better approach: Manual rotation to match floor.
    cam_obj.constraints.remove(track)
    cam_obj.rotation_euler = (math.radians(80), -slope_angle, 0) 
    # (80 deg X to look down slightly, -slope_angle on Y to match floor tilt)

    if moving_camera:
        # Pan parallel to the slope
        start_pos = Vector((-10, -20, 5))
        end_pos = Vector((10, -20, 5))
        
        start_pos.rotate(floor.rotation_euler)
        end_pos.rotate(floor.rotation_euler)
        
        cam_obj.location = start_pos
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = end_pos
        cam_obj.keyframe_insert(data_path="location", frame=120)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "Hidden Slope",
            "description": "A ball accelerates across a surface that appears flat due to camera alignment, implying an unseen slope or force."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Frame-of-reference flip",
                "question": "Does the floor appear horizontal in the video frame?",
                "answer": "Yes.",
                "rationale": "The camera is rotated to align with the floor plane, making the surface appear flat relative to the screen borders."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Spatial relations (multi-view)",
                "question": "Does the ball move towards the right or left of the screen?",
                "answer": "Right.",
                "rationale": "The ball accelerates along the +X axis (down the slope), which corresponds to the right side of the viewport."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Relative velocity comparison",
                "question": "Does the ball maintain a constant speed?",
                "answer": "No.",
                "rationale": "The ball accelerates (speeds up) continuously, indicating a constant force is acting on it."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Identity through occlusion",
                "question": "Is the ball being pushed by another visible object?",
                "answer": "No.",
                "rationale": "No other objects interact with the ball; it moves autonomously."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Stable metric relation",
                "question": "Does the ball sink into the floor?",
                "answer": "No.",
                "rationale": "The contact constraint is maintained; the ball stays on the surface."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Latent variable inference",
                "question": "Why is the ball accelerating if the floor looks flat?",
                "answer": "The floor is actually sloped (tilted).",
                "rationale": "Continuous acceleration without a visible propulsive source typically implies a component of gravity acting along the surface (a slope)."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual object properties",
                "question": "If the floor were truly perfectly flat and level, what would the ball do?",
                "answer": "It would remain stationary (or move at constant velocity if pushed).",
                "rationale": "On a level surface with no external forces, an object does not spontaneously accelerate."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Underdetermined property recognition",
                "question": "Can you visually confirm the angle of the slope from the horizon line in this video?",
                "answer": "No.",
                "rationale": "Because the camera is tilted to match the slope and there is no external horizon reference (white void), the visual angle is effectively hidden."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "What force pulls the ball 'down' the slope?",
                "answer": "Gravity.",
                "rationale": "Gravity provides the constant acceleration component along the inclined plane."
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
        # Physics baking needed for acceleration
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=133)
        bpy.ops.ptcache.bake_all(bake=True)

        # 1. Render Fixed
        bpy.context.scene.frame_set(1)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=133)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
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