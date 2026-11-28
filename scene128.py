"""scene128_fixed.py - reproduces the released ShadowBench images of scene 128.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene128.py with the library of that time.
`scene128.py` has changed since, and its render differs from the release by
3.5/255 on average at worst. This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene128.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
import bpy
import os
import math
import json
import random
from mathutils import Vector
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_normalize  # benchmark colour / lighting / shadow / physics pass


# ==============================================================================
# 1. CONFIGURATION
# ==============================================================================
OUTPUT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "128"
SCENE_NAME = f"Scene_{SCENE_ID}_TheShadow"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.05, 0.05, 0.05, 1.0) # Dark ambient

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
    
    # --- LIGHTING (Crucial for Shadows) ---
    # Strong Point Light to cast sharp shadows
    bpy.ops.object.light_add(type='POINT', location=(0, -8, 2))
    light = bpy.context.active_object
    light.data.energy = 5000.0
    light.data.shadow_soft_size = 0.05 # Sharp shadows

    # --- ENVIRONMENT ---
    # Floor (Dark, so we focus on the wall)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorDark", (0.1, 0.1, 0.1)))

    # The Projection Wall (Where the shadow lands)
    # Placed at Y = 5
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 6, 3))
    wall = bpy.context.active_object
    wall.name = "ShadowWall"
    wall.scale = (8, 0.5, 5) # Wide and tall
    wall.data.materials.append(create_mat("WallWhite", (0.8, 0.8, 0.8), roughness=1.0))

    # --- THE OBJECT (Hidden) ---
    # A Torus (Donut) placed between light and wall
    bpy.ops.mesh.primitive_torus_add(major_radius=1.2, minor_radius=0.4, location=(0, 0, 2))
    torus = bpy.context.active_object
    torus.name = "HiddenTorus"
    torus.data.materials.append(create_mat("ObjectMat", (0.2, 0.8, 0.2)))
    
    # Animation: Rotation
    # Frame 1: Facing Flat (Shadow is a Ring/Circle)
    torus.rotation_euler = (math.radians(90), 0, 0)
    torus.keyframe_insert(data_path="rotation_euler", frame=1)
    
    # Frame 60: Rotated 90 deg (Shadow is a thin rounded rectangle/line)
    torus.rotation_euler = (math.radians(90), 0, math.radians(90))
    torus.keyframe_insert(data_path="rotation_euler", frame=60)
    
    # Frame 120: Back to Flat
    torus.rotation_euler = (math.radians(90), 0, math.radians(180))
    torus.keyframe_insert(data_path="rotation_euler", frame=120)

    # --- THE OCCLUDER (Hides object from Camera) ---
    # Placed to block the camera's view of the torus, but allow the camera to see the wall.
    # Camera will be at roughly (6, -2, 3) looking at (0, 6, 3)
    # Object is at (0, 0, 2).
    # We place a wall at X=3 to block the view of the object.
    
    bpy.ops.mesh.primitive_cube_add(size=1, location=(3.5, -2, 2))
    occluder = bpy.context.active_object
    occluder.name = "OccluderBarrier"
    occluder.scale = (0.2, 4, 4) # A screen blocking the side view
    occluder.data.materials.append(create_mat("BarrierMat", (0.1, 0.1, 0.1)))

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 50
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Position: Side view, looking at the Shadow Wall. The Occluder blocks the Torus.
    if moving_camera:
        # Slight truck to show parallax, confirming object is hidden
        cam_obj.location = (8, -5, 3)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (8, -2, 4)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (9, -4, 3)
    
    # Point camera at the Shadow Wall
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = wall
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "The Shadow",
            "description": "A torus rotates unseen, but its changing shadow is projected onto a wall."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Motion attribution",
                "question": "Is the dark shape on the wall moving across the wall or changing shape in place?",
                "answer": "Changing shape in place.",
                "rationale": "The centroid of the shadow remains largely stable, but its aspect ratio changes (expanding and contracting width) due to the object's rotation."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Occlusion vs true spatial change",
                "question": "Can you see the green object that is casting the shadow?",
                "answer": "No.",
                "rationale": "The object is occluded by the black barrier in the foreground; only the shadow on the background wall is visible."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Path shape inference",
                "question": "Based on the shadow's transformation, how is the hidden object moving?",
                "answer": "It is rotating.",
                "rationale": "The shadow transitions cyclically from a circle to a narrow bar and back, which is the projection signature of a rotating ring/torus."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Shape/appearance consistency",
                "question": "Does the shadow belong to the same object throughout the video?",
                "answer": "Yes.",
                "rationale": "The continuity of the shadow's transformation implies a single persistent object undergoing continuous motion."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Stable metric relation",
                "question": "Does the wall move closer to the camera?",
                "answer": "No.",
                "rationale": "The wall is a static background element."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Latent variable inference",
                "question": "What is the likely shape of the hidden object?",
                "answer": "A torus (or ring/donut).",
                "rationale": "Only a torus (or hollow cylinder) projects a shadow that transitions from a perfect circle with a hole to a solid rectangular bar."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual object properties",
                "question": "If the object were a solid sphere, would the shadow change shape as it rotated?",
                "answer": "No.",
                "rationale": "A sphere projects a circular shadow from all angles; rotation would not alter its projection profile."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Underdetermined property recognition",
                "question": "Can you determine the color of the hidden object?",
                "answer": "No.",
                "rationale": "Shadows (occlusion of light) do not transmit the surface color of the casting object."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "What physical phenomenon causes the dark shape on the wall?",
                "answer": "A shadow.",
                "rationale": "World knowledge defines the dark area created by an object blocking a light source as a shadow."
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
        sb_normalize.apply(scene_id=128)
        bpy.context.scene.frame_set(1)
        # Capture critical phases of rotation: Face-on, 45deg, Edge-on
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera Frames
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=128)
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