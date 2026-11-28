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
SCENE_ID = "126"
SCENE_NAME = f"Scene_{SCENE_ID}_OccludedSupport"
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
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    sun = bpy.context.active_object
    sun.data.energy = 3.0

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # --- THE TABLE STRUCTURE ---
    # Table Top
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 3))
    table_top = bpy.context.active_object
    table_top.name = "TableTop"
    table_top.scale = (4, 2, 0.2) # Wide table
    table_top.data.materials.append(create_mat("Wood", (0.6, 0.4, 0.2)))

    # Visible Leg (Left)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=3, location=(-3.5, 0, 1.5))
    leg_left = bpy.context.active_object
    leg_left.name = "Leg_Visible"
    leg_left.data.materials.append(create_mat("WoodDark", (0.4, 0.2, 0.1)))

    # Hidden Leg (Right) - Physically exists, but we will hide it
    bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=3, location=(3.5, 0, 1.5))
    leg_right = bpy.context.active_object
    leg_right.name = "Leg_Hidden"
    leg_right.data.materials.append(create_mat("WoodDark", (0.4, 0.2, 0.1)))

    # --- THE OCCLUDER (Hides the Right Leg) ---
    # A box or screen placed specifically to block the view of the right leg from the camera
    bpy.ops.mesh.primitive_cube_add(size=1, location=(4, -2, 1.5))
    occluder = bpy.context.active_object
    occluder.name = "Occluder_Box"
    occluder.scale = (1.5, 0.1, 3) # Thin screen
    occluder.rotation_euler[2] = math.radians(20) # Slight angle
    occluder.data.materials.append(create_mat("ScreenMat", (0.1, 0.1, 0.3)))

    # --- THE HEAVY OBJECT ---
    # Placed on the right side (over the hidden leg) to prove stability
    bpy.ops.mesh.primitive_cube_add(size=0.8, location=(3, 0, 3.6))
    heavy_obj = bpy.context.active_object
    heavy_obj.name = "HeavyWeight"
    heavy_obj.data.materials.append(create_mat("Metal", (0.8, 0.8, 0.8), roughness=0.2))

    # --- ANIMATION ---
    # The weight is LOWERED onto the table rather than starting on it.
    #
    # The original left this scene completely static on the fixed camera -
    # one keyframe, so all ten rendered frames were identical and there was
    # no temporal evidence of anything. "Static to prove stability" only
    # proves stability if a load is seen to arrive and the table is seen not
    # to move. Dropping the weight through its own height and stopping it on
    # the tabletop is what makes the hidden leg's support visible.
    REST_Z = 3.6
    DROP_Z = REST_Z + 0.9
    FALL_END = 11
    heavy_obj.location.z = DROP_Z
    for f in range(1, FALL_END + 1):
        t = (f - 1) / 24.0
        z = DROP_Z - 0.5 * 9.81 * t * t
        heavy_obj.location.z = max(REST_Z, z)
        heavy_obj.keyframe_insert(data_path="location", frame=f)
    # Settle: a small compression of the joint, then still. The table itself
    # never moves - that is the point of the scene.
    for f, dz in ((FALL_END + 2, -0.035), (FALL_END + 5, 0.0)):
        heavy_obj.location.z = REST_Z + dz
        heavy_obj.keyframe_insert(data_path="location", frame=f)
    heavy_obj.location.z = REST_Z
    heavy_obj.keyframe_insert(data_path="location", frame=40)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 50
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Fixed View: Carefully positioned so the Occluder hides Leg_Right
    if moving_camera:
        # Reveal: Camera moves to the side to reveal the leg at the end
        cam_obj.location = (0, -15, 5)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        
        # Move right to look behind the screen
        cam_obj.location = (10, -10, 5) 
        cam_obj.rotation_euler = (math.radians(80), 0, math.radians(45))
        # We need a track constraint to keep it focused
        track = cam_obj.constraints.new(type='TRACK_TO')
        track.target = table_top
        track.track_axis = 'TRACK_NEGATIVE_Z'
        track.up_axis = 'UP_Y'
        
        # We need to bake the track into keyframes or just trust the constraint
        # For simplicity in this script, we assume constraint handles rotation
    else:
        # Static View: Seeing the occlusion
        cam_obj.location = (0, -15, 5)
        track = cam_obj.constraints.new(type='TRACK_TO')
        track.target = table_top
        track.track_axis = 'TRACK_NEGATIVE_Z'
        track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "Occluded Support",
            "description": "A table supports a heavy object on its right side, but the right leg is hidden by a screen."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Camera vs world motion attribution",
                "question": "If the camera moves to the right, does the screen hiding the leg move with it?",
                "answer": "No.",
                "rationale": "The screen is a static object in the world; it does not move with the camera."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Relative ordering",
                "question": "Is the blue screen in front of or behind the table leg?",
                "answer": "In front of.",
                "rationale": "The screen blocks the view of the leg, implying it is closer to the camera (interposition cue)."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Stability under perturbation",
                "question": "Is the table collapsing or tipping over during the video?",
                "answer": "No.",
                "rationale": "The table top remains horizontal and stationary throughout the sequence."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Identity through occlusion",
                "question": "If we removed the blue screen, would we see a table leg?",
                "answer": "Yes.",
                "rationale": "Inference from stability: without a leg there, the table would tip over due to the weight on that side."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Stable relative positioning",
                "question": "Is the heavy metal block moving relative to the table surface?",
                "answer": "No.",
                "rationale": "The block maintains a fixed position on top of the table."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Physical stability",
                "question": "Why doesn't the table tip over to the right?",
                "answer": "It is supported by a hidden leg.",
                "rationale": "The center of mass (with the heavy block) is shifted right. Stability implies a support structure exists under that side to counter the torque."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual object properties",
                "question": "If the hidden leg were missing, what would happen to the table?",
                "answer": "It would collapse (tip right).",
                "rationale": "Without the right-side support, the torque generated by the heavy block would cause angular acceleration (tipping)."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Underdetermined property recognition",
                "question": "Can you visually see the right table leg in the first frame?",
                "answer": "No.",
                "rationale": "The leg is completely occluded by the blue screen; visual confirmation is impossible, only logical inference."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "Do tables typically have legs on only one side?",
                "answer": "No.",
                "rationale": "Common structural design dictates symmetry or balanced support points for tables."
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
        sb_normalize.apply(scene_id=126)
        bpy.context.scene.frame_set(1)
        # Capture a few frames to show time passing (static scene)
        for f in [1, 5, 10, 14, 18, 23, 27, 31, 36, 40]: 
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera (The Reveal)
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=126)
        # We animate the camera from frame 1 to 60
        bpy.context.scene.frame_end = 60
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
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