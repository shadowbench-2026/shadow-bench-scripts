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
SCENE_ID = "125"
SCENE_NAME = f"Scene_{SCENE_ID}_TheVanish"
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
    bpy.ops.object.light_add(type='SUN', location=(-5, -10, 20))
    sun = bpy.context.active_object
    sun.data.energy = 3.0

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # --- THE PILLAR (Occluder) ---
    # A wide pillar in the center
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 2))
    pillar = bpy.context.active_object
    pillar.name = "Pillar"
    pillar.scale = (3, 3, 4) # Wide enough to hide the object easily
    pillar.data.materials.append(create_mat("PillarMat", (0.2, 0.2, 0.2)))

    # --- THE OBJECT (Yellow Sphere) ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.8, location=(-10, 0, 0.8))
    obj = bpy.context.active_object
    obj.name = "Object_Yellow"
    obj.data.materials.append(create_mat("YellowMat", (0.9, 0.8, 0.1)))

    # --- ANIMATION ---
    # The object moves into the pillar and stops/vanishes there.
    # It does NOT exit.
    
    # Frame 1: Start Left
    obj.location.x = -10
    obj.keyframe_insert(data_path="location", frame=1)
    
    # Frame 60: Center (Inside/Behind Pillar)
    obj.location.x = 0
    obj.keyframe_insert(data_path="location", frame=60)
    
    # Frame 120: Stay Center (or vanish effectively by staying hidden)
    # To simulate "Vanish" vs "Stopped", visually it is the same: it doesn't appear.
    # But for robustness, we keep it at x=0 so it physically exists but is hidden.
    obj.location.x = 0
    obj.keyframe_insert(data_path="location", frame=120)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        # Camera pans slightly to ensure the lack of exit isn't due to view angle
        cam_obj.location = (-2, -20, 10)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (2, -20, 10)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -22, 12)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = pillar
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "The Vanish",
            "description": "An object travels behind a pillar and never emerges."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Motion attribution",
                "question": "Is the object moving from the left of the screen to the right?",
                "answer": "Yes.",
                "rationale": "The initial trajectory observes the object entering from the left and translating toward the center (rightward)."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Occlusion vs true spatial change",
                "question": "At the end of the video, is the object in front of or behind the pillar?",
                "answer": "Behind.",
                "rationale": "The object entered the space posterior to the pillar (relative to camera) and did not emerge, implying it remains there."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Temporal continuation",
                "question": "Did the object exit the occlusion region?",
                "answer": "No.",
                "rationale": "By the final frame, the object has not reappeared on the right side of the pillar."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Object permanence",
                "question": "Does the yellow sphere still exist even though you cannot see it?",
                "answer": "Yes.",
                "rationale": "According to the principle of object permanence, objects do not cease to exist merely because they are occluded."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Height from floor",
                "question": "Did the object appear to sink into the floor?",
                "answer": "No.",
                "rationale": "The Z-axis position (height) remained constant during the visible portion of the trajectory."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Friction / damping inference",
                "question": "What is a physical explanation for why the object did not come out?",
                "answer": "It stopped (or hit a wall).",
                "rationale": "If the object didn't vanish magically, it must have decelerated to zero velocity (stopped) or collided with an unseen obstacle behind the pillar."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual continuation",
                "question": "If the object had maintained its initial speed, would it have appeared on the right side by the end of the video?",
                "answer": "Yes.",
                "rationale": "Given the speed at entry (covering ~10 units in 60 frames) and the pillar width (~3 units), constant velocity would necessitate an exit before frame 120."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Cannot be inferred judgments",
                "question": "Can you verify if the object changed color while it was behind the pillar?",
                "answer": "No.",
                "rationale": "There is no visual data available for the object during the occlusion phase; any claim about its color then is pure speculation."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "In the real world, do moving objects typically vanish into thin air?",
                "answer": "No.",
                "rationale": "Conservation of mass and energy prevents macroscopic objects from spontaneously disappearing."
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
        sb_normalize.apply(scene_id=125)
        bpy.context.scene.frame_set(1)
        # Capture critical moments: Start, Mid-approach, Occlusion Entry, Late (Missing Exit)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera Frames
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=125)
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