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
SCENE_ID = "167"
SCENE_NAME = f"Scene_{SCENE_ID}_VelcroAdhesion"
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

def create_mat(name, color, roughness=0.9):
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

    # Floor (Passive)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # --- OBJECT A (Moving Left to Right) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-5, 0, 0.5))
    obj_a = bpy.context.active_object
    obj_a.name = "VelcroBox_A"
    obj_a.data.materials.append(create_mat("VelcroBlack", (0.1, 0.1, 0.1)))
    bpy.ops.rigidbody.object_add()
    obj_a.rigid_body.kinematic = True
    
    # --- OBJECT B (Stationary mid-field) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
    obj_b = bpy.context.active_object
    obj_b.name = "VelcroBox_B"
    obj_b.data.materials.append(create_mat("VelcroGrey", (0.3, 0.3, 0.3)))
    bpy.ops.rigidbody.object_add()
    obj_b.rigid_body.kinematic = True

    # --- ANIMATION: CONTACT AND COUPLING ---
    # Frame 1-40: A moves toward B
    obj_a.location = (-5, 0, 0.5); obj_a.keyframe_insert(data_path="location", frame=1)
    obj_a.location = (-1, 0, 0.5); obj_a.keyframe_insert(data_path="location", frame=40)
    
    # Frame 41-100: Both move together (Stuck)
    obj_a.location = (4, 0, 0.5); obj_a.keyframe_insert(data_path="location", frame=100)
    obj_b.location = (0, 0, 0.5); obj_b.keyframe_insert(data_path="location", frame=40)
    obj_b.location = (5, 0, 0.5); obj_b.keyframe_insert(data_path="location", frame=100)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (10, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-5, -8, 5)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (0, -15, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = obj_b
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Velcro: Two objects sticking on contact"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Which object is initially stationary?",
                "answer": "The grey box (Object B).",
                "rationale": "Object B remains at X=0 until the black box makes contact with it."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the black box pass through the grey box?",
                "answer": "No, they move together as a single unit after touching.",
                "rationale": "The objects maintain a fixed relative distance after frame 40."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "What event triggers the movement of the grey box?",
                "answer": "Contact with the black box.",
                "rationale": "The grey box's velocity changes from zero to positive at the moment of impact."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Do the boxes merge into a single shape or remain distinct?",
                "answer": "They remain distinct boxes but are physically coupled.",
                "rationale": "Two separate mesh outlines are visible, though their trajectories are locked."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the combined length of the two objects change after they stick together?",
                "answer": "No.",
                "rationale": "Both boxes are rigid bodies and do not compress upon contact."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What material property explains why the stationary box moves with the first box instead of being pushed away?",
                "answer": "Adhesion or mechanical interlocking (Velcro effect).",
                "rationale": "In a standard collision, the stationary object would be pushed; here it is 'pulled' along, implying a connection."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the boxes were made of ice, would the grey box follow the black box after impact?",
                "answer": "No, it would likely be pushed away or stay behind due to low friction.",
                "rationale": "Ice lacks the adhesive properties required to couple the objects mid-motion."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is there a visible latch or hook connecting the two boxes?",
                "answer": "No, the connection is inferred from the motion.",
                "rationale": "The visual representation uses simple cubes; the 'Velcro' property is latent."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the common brand name for hook-and-loop fasteners that behave like this?",
                "answer": "Velcro.",
                "rationale": "Velcro is the widely recognized term for this specific type of adhesion."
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
        sb_normalize.apply(scene_id=167)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=167)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()