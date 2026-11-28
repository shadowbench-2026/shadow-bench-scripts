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
SCENE_ID = "129"
SCENE_NAME = f"Scene_{SCENE_ID}_Camouflage"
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

def create_mat(name, color, alpha=1.0, roughness=0.5, emission=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    if alpha < 1.0:
        mat.blend_method = 'BLEND'
        bsdf.inputs['Alpha'].default_value = alpha
    # To make the color match perfectly flat, we can reduce shading artifacts
    # by increasing roughness or using emission slightly if needed, 
    # but standard BSDF is usually fine for "visual camouflage".
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # Lighting: Even lighting to minimize shadows that would give away the object
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 10))
    sun = bpy.context.active_object
    sun.data.energy = 2.0
    sun.rotation_euler = (0, 0, 0) # Straight down to minimize side shadows

    # --- BACKGROUND ---
    # We create a split background: Left side Green, Right side Red.
    
    # Color Defs
    color_green = (0.2, 0.8, 0.2)
    color_red = (0.8, 0.2, 0.2)
    
    # Left Floor (Green)
    bpy.ops.mesh.primitive_plane_add(size=10, location=(-5, 0, 0))
    floor_left = bpy.context.active_object
    floor_left.name = "Floor_Green"
    floor_left.scale = (1, 2, 1) # Stretch Y
    floor_left.data.materials.append(create_mat("MatGreen", color_green, roughness=1.0))

    # Right Floor (Red)
    bpy.ops.mesh.primitive_plane_add(size=10, location=(5, 0, 0))
    floor_right = bpy.context.active_object
    floor_right.name = "Floor_Red"
    floor_right.scale = (1, 2, 1)
    floor_right.data.materials.append(create_mat("MatRed", color_red, roughness=1.0))

    # --- THE OBJECT (Chameleon) ---
    # A sphere moving from Left (Green) to Right (Red).
    # Crucially, the sphere is GREEN. 
    # This means it is INVISIBLE on the left (Camouflage) and VISIBLE on the right (Contrast).
    
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(-8, 0, 1.0))
    obj = bpy.context.active_object
    obj.name = "ChameleonObj"
    # We give it the EXACT same material as the green floor
    obj.data.materials.append(bpy.data.materials["MatGreen"]) 

    # --- ANIMATION ---
    # Move from x=-8 (Green zone) to x=8 (Red zone)
    
    # Frame 1: Deep inside Green zone (Invisible)
    obj.location.x = -8
    obj.keyframe_insert(data_path="location", frame=1)
    
    # Frame 60: Crossing the border (x=0) - Starts becoming visible against Red floor
    obj.location.x = 0
    obj.keyframe_insert(data_path="location", frame=60)
    
    # Frame 120: Deep inside Red zone (Highly Visible)
    obj.location.x = 8
    obj.keyframe_insert(data_path="location", frame=120)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Top-down view or high angle to emphasize the floor background
    if moving_camera:
        # Camera follows the object
        cam_obj.location = (-8, -15, 12)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (8, -15, 12)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        # Fixed wide shot showing both zones
        cam_obj.location = (0, -18, 15)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor_left # Roughly look at center (or empty object at 0,0,0)
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "Camouflage",
            "description": "A green object moves across a green background (invisible) onto a red background (visible)."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Motion attribution",
                "question": "Is the object moving relative to the green floor?",
                "answer": "Yes.",
                "rationale": "Although it may be hard to see due to color matching, the object is physically translating across the coordinate system."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Occlusion vs true spatial change",
                "question": "Is the object visible in the first half of the video?",
                "answer": "No (or barely).",
                "rationale": "The object's color matches the background perfectly, acting as visual camouflage (optical occlusion)."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Temporal continuation",
                "question": "Does the object suddenly appear in the middle of the video?",
                "answer": "Yes (Visually).",
                "rationale": "As the green object crosses onto the red floor, contrast is established, and it visually 'pops' into existence."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Identity through occlusion",
                "question": "Was the object present on the screen before it entered the red area?",
                "answer": "Yes.",
                "rationale": "Logical continuity dictates the object didn't teleport; it traversed the green area while camouflaged."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Non-interaction verification",
                "question": "Does the object change color when it enters the red zone?",
                "answer": "No.",
                "rationale": "The object remains green throughout; only the background color changes."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Latent variable inference",
                "question": "Why is the object hard to see initially?",
                "answer": "It matches the background color.",
                "rationale": "Lack of chromatic contrast eliminates the edges needed for visual segmentation."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual object properties",
                "question": "If the left floor were blue instead of green, would the object have been visible at the start?",
                "answer": "Yes.",
                "rationale": "A green object against a blue background would have high contrast and be clearly visible."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Underdetermined property recognition",
                "question": "Can you determine the exact shape of the object in the first frame?",
                "answer": "No.",
                "rationale": "Due to perfect camouflage, the boundaries of the object are indistinguishable from the floor."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "What is the biological term for blending into the environment?",
                "answer": "Camouflage (or Crypsis).",
                "rationale": "This mechanism of survival is widely known in biology as camouflage."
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
        sb_normalize.apply(scene_id=129)
        bpy.context.scene.frame_set(1)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=129)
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