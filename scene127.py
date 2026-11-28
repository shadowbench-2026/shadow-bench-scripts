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
SCENE_ID = "127"
SCENE_NAME = f"Scene_{SCENE_ID}_HiddenObstacle"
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

def create_mat(name, color, alpha=1.0, roughness=0.5):
    mat = bpy.data.materials.new(name=name)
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
    bpy.ops.object.light_add(type='SUN', location=(5, 5, 20))
    sun = bpy.context.active_object
    sun.data.energy = 3.0

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorGray", (0.6, 0.6, 0.6)))

    # --- THE OBJECT (Rolling Ball) ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.7, location=(-10, 0, 0.7))
    ball = bpy.context.active_object
    ball.name = "Ball"
    ball.data.materials.append(create_mat("BallRed", (0.9, 0.1, 0.1), roughness=0.2))

    # --- THE INVISIBLE WALL ---
    # Place a wall in the center that is set to not render.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 2))
    invisible_wall = bpy.context.active_object
    invisible_wall.name = "InvisibleWall"
    invisible_wall.scale = (1, 5, 4) # A tall, wide wall perpendicular to the ball's path
    
    # CRITICAL STEP: Make it invisible
    invisible_wall.hide_render = True # Will not appear in final render
    # invisible_wall.hide_viewport = True # Optional: hide in viewport too
    
    # Note on Physics: For a purely visual benchmark of *inferred* physics, 
    # keyframed animation is often cleaner and more controllable than relying 
    # on the physics engine, especially for perfectly "elastic" unseen collisions.

    # --- ANIMATION (Keyframed Bounce) ---
    # Path: Straight from (-10,0) to (0,0), then bounce to (-8, 6)
    
    # Frame 1: Start
    ball.location = (-10, 0, 0.7)
    ball.keyframe_insert(data_path="location", frame=1)
    
    # Frame 50: Impact point (just before hitting the invisible center)
    ball.location = (-0.8, 0, 0.7) # Stop just short of x=0 center
    ball.keyframe_insert(data_path="location", frame=50)
    
    # Frame 100: End point after "bounce"
    ball.location = (-8, 8, 0.7) # Bounces back and to the side
    ball.keyframe_insert(data_path="location", frame=100)

    # To make it look like it's rolling, add some rotation (optional but nice)
    ball.rotation_euler = (0, 0, 0)
    ball.keyframe_insert(data_path="rotation_euler", frame=1)
    ball.rotation_euler = (0, math.radians(360*2), 0) # Rolling forward
    ball.keyframe_insert(data_path="rotation_euler", frame=50)
    ball.rotation_euler = (math.radians(-360*2), math.radians(360*2), 0) # Rolling back/sideways
    ball.keyframe_insert(data_path="rotation_euler", frame=100)


    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # High angle view to clearly see the trajectory change on the floor plane
    if moving_camera:
        # Trucking shot tracking the ball's general direction
        cam_obj.location = (-15, -15, 15)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-5, -10, 15)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        # Fixed high angle view
        cam_obj.location = (-5, -20, 18)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor # Track center of floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Template Based)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "Hidden Obstacle",
            "description": "A ball rolling on a flat floor abruptly changes direction in the middle of its path as if hitting an invisible wall."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Motion attribution",
                "question": "Is the ball moving in a straight line throughout the entire video?",
                "answer": "No.",
                "rationale": "The ball's trajectory has a distinct 'knee' or bend in the middle where its velocity vector changes abruptly."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Relative ordering",
                "question": "Does the ball change direction before or after passing the center of the floor?",
                "answer": "Before (or exactly at).",
                "rationale": "The turn occurs near the coordinate origin (0,0) but the ball never crosses to the positive X side of the floor."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Path shape inference",
                "question": "Describe the shape of the ball's path.",
                "answer": "It is composed of two straight line segments joined at an angle.",
                "rationale": "The ball travels straight, turns sharply, and travels straight again in a new direction."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Shape/appearance consistency",
                "question": "Does the ball change its color or shape when it changes direction?",
                "answer": "No.",
                "rationale": "The red sphere maintains its visual properties before, during, and after the turning event."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Distance constancy",
                "question": "Does the floor surface appear to buckle or change where the ball turns?",
                "answer": "No.",
                "rationale": "The floor plane remains flat and uniform throughout the sequence."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Latent variable inference",
                "question": "What is the most likely physical cause for the ball's sudden change in direction?",
                "answer": "It collided with an invisible obstacle.",
                "rationale": "An abrupt change in velocity vector for an object on a flat surface strongly implies an impulsive force, such as a collision with an unseen object."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual continuation",
                "question": "If there were no invisible obstacle, where would the ball have gone?",
                "answer": "It would have continued straight forward.",
                "rationale": "According to Newton's first law, an object in motion stays in motion in a straight line unless acted upon by a force."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Cannot be inferred judgments",
                "question": "Can you physically see the object that the ball hit?",
                "answer": "No.",
                "rationale": "There is no visual evidence of an obstacle at the point of impact; its existence is entirely inferred from the ball's behavior."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "Is it normal for balls to suddenly turn 90 degrees on a flat floor for no reason?",
                "answer": "No.",
                "rationale": "This behavior violates our commonsense intuitive physics derived from everyday experience with inertia and friction."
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
        # 1. Render Fixed Camera Frames
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=127)
        bpy.context.scene.frame_set(1)
        # Capture: Start, Pre-impact, Post-impact, End
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]: 
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera Frames
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=127)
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