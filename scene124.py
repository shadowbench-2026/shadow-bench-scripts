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
SCENE_ID = "124"
SCENE_NAME = f"Scene_{SCENE_ID}_TheTeleport"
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
    sun.data.energy = 4.0

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorGray", (0.7, 0.7, 0.7)))

    # --- THE TUNNEL (Occluder) ---
    # Hollow tunnel logic
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1))
    tunnel = bpy.context.active_object
    tunnel.name = "Tunnel"
    tunnel.scale = (4, 2, 2)
    
    # Create cutter
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1))
    cutter = bpy.context.active_object
    cutter.name = "Cutter"
    cutter.scale = (5, 1.5, 1.5)
    
    # Boolean
    bpy.context.view_layer.objects.active = tunnel
    mod = tunnel.modifiers.new(name="MakeHollow", type='BOOLEAN')
    mod.object = cutter
    mod.operation = 'DIFFERENCE'
    bpy.ops.object.modifier_apply(modifier="MakeHollow")
    bpy.data.objects.remove(cutter, do_unlink=True)
    
    tunnel.data.materials.append(create_mat("TunnelMat", (0.2, 0.2, 0.2)))

    # --- OBJECT A: The Entering Object (Red Cube) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-8, 0, 0.5))
    obj_a = bpy.context.active_object
    obj_a.name = "Object_A_Cube"
    obj_a.scale = (0.7, 0.7, 0.7)
    obj_a.data.materials.append(create_mat("RedMat", (0.9, 0.1, 0.1)))

    # --- OBJECT B: The Exiting Object (Blue Sphere) ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.7, location=(0, 0, 0.7))
    obj_b = bpy.context.active_object
    obj_b.name = "Object_B_Sphere"
    obj_b.data.materials.append(create_mat("BlueMat", (0.1, 0.1, 0.9)))

    # --- ANIMATION ---
    # Sequence:
    # Frame 1-50: Red Cube moves Left -> Center (Into Tunnel)
    # Frame 50-100: Red Cube stays hidden inside
    # Frame 1-50: Blue Sphere waits hidden inside (or starts moving just as Cube arrives)
    # Frame 50-100: Blue Sphere moves Center -> Right (Exits Tunnel)

    # 1. Animate Red Cube (Entry)
    obj_a.location.x = -8
    obj_a.keyframe_insert(data_path="location", frame=1)
    
    obj_a.location.x = 0 # Center (Hidden)
    obj_a.keyframe_insert(data_path="location", frame=50)
    
    obj_a.location.x = 0 # Stays hidden
    obj_a.keyframe_insert(data_path="location", frame=100)

    # 2. Animate Blue Sphere (Exit)
    obj_b.location.x = 0 # Starts Center (Hidden)
    obj_b.keyframe_insert(data_path="location", frame=1)
    obj_b.keyframe_insert(data_path="location", frame=49) # Hold until swap
    
    obj_b.location.x = 8 # Exits
    obj_b.keyframe_insert(data_path="location", frame=100)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (0, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (2, -14, 9)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (0, -16, 10)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = tunnel
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Template Based)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "The Teleport (Identity Swap)",
            "description": "A red cube enters a tunnel, but a blue sphere exits, violating object identity persistence."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "World-frame direction inference",
                "question": "Does the object travel from West to East or East to West (assuming Left is West)?",
                "answer": "West to East.",
                "rationale": "The motion originates on the left side (West) and proceeds towards the right side (East)."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Occlusion vs true spatial change",
                "question": "Is the red cube visible when the blue sphere exits the tunnel?",
                "answer": "No.",
                "rationale": "The red cube remains occluded inside the tunnel while the blue sphere exits."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Temporal continuation",
                "question": "Did the object stop moving immediately after entering the tunnel?",
                "answer": "No (Apparent motion continues).",
                "rationale": "Visually, *an* object continues the trajectory out the other side, creating a sensation of continuous flow, even if the identity changed."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Shape/appearance consistency",
                "question": "Is the object that exits the tunnel the same shape and color as the one that entered?",
                "answer": "No.",
                "rationale": "A Red Cube entered, but a Blue Sphere exited. The visual properties (shape, color) are completely different."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Non-interaction verification",
                "question": "Did the tunnel structure change shape or size during the event?",
                "answer": "No.",
                "rationale": "The tunnel is a static rigid body and maintained its metric dimensions throughout."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Latent variable inference",
                "question": "Is it physically possible for a rigid red cube to spontaneously transform into a blue sphere?",
                "answer": "No.",
                "rationale": "In standard Newtonian physics, rigid bodies preserve their geometry and material properties; spontaneous transmutation is impossible."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual object properties",
                "question": "If the tunnel were made of glass (transparent), what would we have seen?",
                "answer": "We would see the red cube stop and the blue sphere start moving.",
                "rationale": "Transparency would reveal the 'trick': the swap mechanism inside the tunnel would be exposed."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Underdetermined property recognition",
                "question": "Is it possible that the red cube is still inside the tunnel?",
                "answer": "Yes.",
                "rationale": "Since the red cube never exited and was last seen entering the occlusion, it is epistemically valid to infer it remains hidden inside."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "What kind of mechanism is implied by this event (Magic or Trick)?",
                "answer": "A trick (or substitution).",
                "rationale": "The violation of object permanence suggests a substitution occurred within the concealed region."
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
        sb_normalize.apply(scene_id=124)
        bpy.context.scene.frame_set(1)
        # Capture: Start, Entry, Swap (Hidden), Exit
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=124)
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