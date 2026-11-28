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
SCENE_ID = "123"
SCENE_NAME = f"Scene_{SCENE_ID}_HiddenCollision"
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
    bpy.ops.object.light_add(type='SUN', location=(0, -10, 20))
    sun = bpy.context.active_object
    sun.data.energy = 3.0

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # --- THE OCCLUDER (The Wall) ---
    # A wide wall in the center (X=0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.5))
    wall = bpy.context.active_object
    wall.name = "OccluderWall"
    wall.scale = (4, 1, 3) # Wide enough to hide the collision point
    wall.data.materials.append(create_mat("WallMat", (0.2, 0.2, 0.2)))

    # --- THE OBJECTS ---
    # Object A: Red Sphere (Starts Left)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(-8, 0, 0.5))
    ball_a = bpy.context.active_object
    ball_a.name = "Ball_A_Red"
    ball_a.data.materials.append(create_mat("RedMat", (0.9, 0.1, 0.1)))

    # Object B: Blue Sphere (Starts Right)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(8, 0, 0.5))
    ball_b = bpy.context.active_object
    ball_b.name = "Ball_B_Blue"
    ball_b.data.materials.append(create_mat("BlueMat", (0.1, 0.1, 0.9)))

    # --- ANIMATION (Simulated Elastic Collision) ---
    # Timeline: 
    # Frame 1: Start
    # Frame 50: Hidden Collision (at X=0)
    # Frame 100: Return to start

    # Animate Ball A (Left -> Center -> Left)
    ball_a.location = (-8, 0, 0.5)
    ball_a.keyframe_insert(data_path="location", frame=1)

    ball_a.location = (-0.6, 0, 0.5) # Almost center (radius + padding)
    ball_a.keyframe_insert(data_path="location", frame=50)
    
    ball_a.location = (-8, 0, 0.5) # Bounce back
    ball_a.keyframe_insert(data_path="location", frame=100)

    # Animate Ball B (Right -> Center -> Right)
    ball_b.location = (8, 0, 0.5)
    ball_b.keyframe_insert(data_path="location", frame=1)

    ball_b.location = (0.6, 0, 0.5)
    ball_b.keyframe_insert(data_path="location", frame=50)

    ball_b.location = (8, 0, 0.5)
    ball_b.keyframe_insert(data_path="location", frame=100)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Position: High angle, seeing over the wall slightly but not behind it
    if moving_camera:
        # Trucking shot (Left to Right)
        cam_obj.location = (-5, -15, 10)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -15, 10)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (0, -18, 12)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = wall
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Template Based)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID, 
            "title": "Hidden Collision", 
            "description": "Two objects enter an occluded region from opposite sides and rebound, implying a hidden collision."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Camera vs world motion attribution",
                "question": "If the camera moves to the right, do the balls appear to shift left relative to the frame?",
                "answer": "Yes.",
                "rationale": "Static or world-moving objects shift opposite to camera translation in the viewport reference frame."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Left/right/front/behind consistency",
                "question": "Does the red ball stay on the left side of the wall throughout the entire visible sequence?",
                "answer": "Yes.",
                "rationale": "The red ball enters from the left, collides behind the center wall, and returns to the left. It never crosses to the right side."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Path shape inference (straight vs curved)",
                "question": "What event caused the balls to reverse their direction while they were hidden?",
                "answer": "A collision.",
                "rationale": "The sudden reversal of velocity vectors for two objects on a collision course implies an impact occurred inside the occluded region."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Identity through occlusion",
                "question": "Is the red ball that exits the occlusion the same physical object that entered it?",
                "answer": "Yes.",
                "rationale": "Based on spatiotemporal continuity and the physics of collision, the object returning is the same one that entered."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Distance constancy",
                "question": "Does the width of the wall change during the collision event?",
                "answer": "No.",
                "rationale": "The wall is a rigid static occluder with invariant dimensions."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Relative mass inference",
                "question": "Based on the symmetry of the bounce, do the balls likely have similar masses?",
                "answer": "Yes.",
                "rationale": "Both balls rebound with seemingly equal speed and distance, suggesting a symmetric elastic collision between objects of similar mass."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual continuation",
                "question": "If the wall were removed, would we see the balls pass through each other or bounce?",
                "answer": "Bounce.",
                "rationale": "The wall is merely an occluder, not the cause of the bounce. The physical interaction (collision) is between the balls themselves."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Cannot be inferred judgments",
                "question": "Can you visually confirm the exact moment of contact?",
                "answer": "No.",
                "rationale": "The point of contact occurs precisely when both objects are fully occluded by the wall; thus, visual confirmation is impossible, only inference."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "Why didn't the balls pass through each other?",
                "answer": "Solid objects cannot occupy the same space.",
                "rationale": "Commonsense physics dictates that solid matter is impenetrable (Pauli exclusion principle at a macro scale)."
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
        sb_normalize.apply(scene_id=123)
        bpy.context.scene.frame_set(1)
        # Capture: Start, Entry, "Impact" (Hidden), Exit
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera Frames
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=123)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # 3. Save Source and Data
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
        
    except Exception as e:
        import traceback
        traceback.print_exc()