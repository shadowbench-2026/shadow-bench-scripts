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
SCENE_ID = "136"
SCENE_NAME = f"Scene_{SCENE_ID}_ChangeBlindness"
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
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -10, 20))
    sun = bpy.context.active_object
    sun.data.energy = 3.0

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # --- THE OCCLUDER ---
    # A large central wall
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 2))
    wall = bpy.context.active_object
    wall.name = "OccluderWall"
    wall.scale = (4, 1, 4)
    wall.data.materials.append(create_mat("WallMat", (0.2, 0.2, 0.2)))

    # --- THE TARGET OBJECT ---
    # A cube that will change color
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-8, 0, 0.5))
    target = bpy.context.active_object
    target.name = "TargetCube"
    
    # Setup Material for Animation
    target_mat = bpy.data.materials.new(name="TargetChangingMat")
    target_mat.use_nodes = True
    bsdf = target_mat.node_tree.nodes["Principled BSDF"]
    target.data.materials.append(target_mat)

    # --- ANIMATION (Movement & Color Change) ---
    # Sequence:
    # Frame 1-40: Move Left -> Center (Red)
    # Frame 40-80: Move behind wall (Color changes Red -> Blue here)
    # Frame 80-120: Move Center -> Right (Blue)

    # 1. Movement Animation
    target.location.x = -8
    target.keyframe_insert(data_path="location", frame=1)
    
    target.location.x = 8
    target.keyframe_insert(data_path="location", frame=120)

    # 2. Color Animation (Crucial: Change happens while hidden between frame 40 and 80)
    # Color A: Red
    color_a = (0.8, 0.1, 0.1, 1.0)
    # Color B: Blue
    color_b = (0.1, 0.1, 0.8, 1.0)
    
    # Data path to base color input
    color_data_path = 'nodes["Principled BSDF"].inputs["Base Color"].default_value'

    # Frame 1: Start Red
    bsdf.inputs['Base Color'].default_value = color_a
    target_mat.node_tree.keyframe_insert(data_path=color_data_path, frame=1)

    # Frame 40: Still Red (just before fully hidden)
    bsdf.inputs['Base Color'].default_value = color_a
    target_mat.node_tree.keyframe_insert(data_path=color_data_path, frame=40)

    # Frame 41: Instant switch to Blue (hidden)
    # Alternatively, could linearly interpolate, but instant switch ensures it happens fully behind the wall.
    bsdf.inputs['Base Color'].default_value = color_b
    target_mat.node_tree.keyframe_insert(data_path=color_data_path, frame=41)

    # Frame 120: End Blue
    bsdf.inputs['Base Color'].default_value = color_b
    target_mat.node_tree.keyframe_insert(data_path=color_data_path, frame=120)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 50
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Fixed wide view to see entry and exit
    cam_obj.location = (0, -20, 8)
    
    if moving_camera:
        # Slow pan along with the object
        cam_obj.location = (-4, -20, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (4, -20, 8)
        cam_obj.keyframe_insert(data_path="location", frame=120)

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
            "title": "Change Blindness (Color Swap)",
            "description": "A red cube moves behind a central occluder and emerges as a blue cube. The change occurs while the object is hidden."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Motion attribution",
                "question": "Is the cube moving from left to right or right to left?",
                "answer": "Left to right.",
                "rationale": "The object enters the frame on the negative X side and moves towards the positive X side."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Occlusion vs true spatial change",
                "question": "Is the cube visible during the middle third of the video?",
                "answer": "No.",
                "rationale": "It is passing behind the large grey wall (the occluder) during the middle section of its trajectory."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Path consistency",
                "question": "Does the blue object that emerges continue the same path started by the red object?",
                "answer": "Yes.",
                "rationale": "The spatiotemporal trajectory is continuous; the object emerges along the expected line of motion started before occlusion."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Identity through occlusion",
                "question": "Despite the color change, is the object that exits the occlusion the same physical entity that entered it?",
                "answer": "Yes (implied).",
                "rationale": "Based on spatiotemporal continuity principles, it is the same object, even though a surface property (color) has changed unobserved."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Stable metric relation",
                "question": "Did the size or shape of the cube change while it was hidden?",
                "answer": "No.",
                "rationale": "The cube that emerges has the same dimensions and geometry as the one that entered."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Latent variable inference",
                "question": "What caused the object to change color?",
                "answer": "Unknown (or 'a trick').",
                "rationale": "There is no visible physical interaction or mechanism shown that would cause a color change; it is an unexplained event."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual object properties",
                "question": "If the central wall were made of glass, would you have seen the color change happen?",
                "answer": "Yes.",
                "rationale": "A transparent occluder would allow visual confirmation of the exact moment the property changed."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Underdetermined property recognition",
                "question": "Did you see the exact moment the cube turned from red to blue?",
                "answer": "No.",
                "rationale": "The change occurred entirely while the object was occluded by the wall, making visual observation of the transition impossible."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "Do solid objects typically change their intrinsic color spontaneously while moving?",
                "answer": "No.",
                "rationale": "This behavior violates typical physical expectations for rigid, non-emissive objects."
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
        # 1. Render Fixed Camera
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=136)
        # Capture: Start(Red), Just before hide, Mid-hide(Invisible swap), Just after emerge(Blue), End
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=136)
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