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
SCENE_ID = "179"
SCENE_NAME = f"Scene_{SCENE_ID}_BrittleFractureChalk"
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
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("Floor", (0.2, 0.2, 0.2)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # --- THE CHALK (Two halves starting together) ---
    chalk_mat = create_mat("ChalkWhite", (0.9, 0.9, 0.9), roughness=1.0)
    
    # Half 1
    bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=2, location=(0, 0, 5))
    c1 = bpy.context.active_object
    c1.name = "Chalk_Left"
    c1.scale = (1, 1, 0.5) # Make it half length
    c1.location.x = -0.5
    c1.rotation_euler[1] = math.radians(90)
    c1.data.materials.append(chalk_mat)
    
    # Half 2
    bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=2, location=(0, 0, 5))
    c2 = bpy.context.active_object
    c2.name = "Chalk_Right"
    c2.scale = (1, 1, 0.5)
    c2.location.x = 0.5
    c2.rotation_euler[1] = math.radians(90)
    c2.data.materials.append(chalk_mat)

    # Physics: Static until frame 30 (the "snap")
    for c in [c1, c2]:
        bpy.ops.object.select_all(action='DESELECT')
        c.select_set(True)
        bpy.context.view_layer.objects.active = c
        bpy.ops.rigidbody.object_add()
        c.rigid_body.kinematic = True
        c.keyframe_insert(data_path="rigid_body.kinematic", frame=1)
        c.keyframe_insert(data_path="rigid_body.kinematic", frame=29)
        c.rigid_body.kinematic = False
        c.keyframe_insert(data_path="rigid_body.kinematic", frame=30)

    # --- THE IMPACTOR (Invisible force at center) ---
    # We simulate the snap by giving the two halves opposite rotations at frame 30
    c1.rotation_euler[1] = math.radians(90); c1.keyframe_insert(data_path="rotation_euler", frame=29)
    c1.rotation_euler[1] = math.radians(110); c1.keyframe_insert(data_path="rotation_euler", frame=30)
    
    c2.rotation_euler[1] = math.radians(90); c2.keyframe_insert(data_path="rotation_euler", frame=29)
    c2.rotation_euler[1] = math.radians(70); c2.keyframe_insert(data_path="rotation_euler", frame=30)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_obj.location = (0, -6, 5)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = c1
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Brittle Fracture: Chalk Snap"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the chalk cylinder held horizontally or vertically before it breaks?",
                "answer": "Horizontally.",
                "rationale": "The cylinder is oriented along the X-axis (90 degrees rotation on Y)."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Where does the break occur in the cylinder?",
                "answer": "In the middle.",
                "rationale": "The fracture point is at the center (X=0) where the two kinematic halves meet."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the chalk bend significantly before it snaps?",
                "answer": "No, it breaks suddenly.",
                "rationale": "Brittle materials fail through crack propagation without significant plastic deformation."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "How many major pieces exist after the fracture?",
                "answer": "Two.",
                "rationale": "The cylinder splits into a left half and a right half."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Do the pieces fall to the floor after breaking?",
                "answer": "Yes.",
                "rationale": "Gravity acts on the rigid bodies once the kinematic constraint is toggled off."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What property of the chalk is demonstrated by the clean, sharp break?",
                "answer": "Brittleness.",
                "rationale": "Brittleness is characterized by failure under stress without prior permanent deformation."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the object were made of hot taffy instead of chalk, how would the break look?",
                "answer": "It would stretch and thin out in the middle before eventually separating.",
                "rationale": "Taffy is a ductile/viscous material that undergoes large plastic deformation."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you see the internal microscopic structure of the chalk?",
                "answer": "No.",
                "rationale": "The simulation represents the macroscopic result of the fracture."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Why does chalk produce dust when it breaks or rubs against a surface?",
                "answer": "Because it is composed of loosely bound microscopic particles (calcium carbonate).",
                "rationale": "The crumbly nature of chalk leads to the release of fine particles during fracture or abrasion."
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
        sb_normalize.apply(scene_id=179)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 9, 16, 24, 32, 39, 47, 55, 62, 70]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        # Render the same 10 samples with the animated camera.
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=179)
        for f in [1, 9, 16, 24, 32, 39, 47, 55, 62, 70]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()
