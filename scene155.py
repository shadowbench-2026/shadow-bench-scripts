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
SCENE_ID = "155"
SCENE_NAME = f"Scene_{SCENE_ID}_GhostModeIntangible"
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

def create_mat(name, color, alpha=1.0):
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
    if alpha < 1.0:
        mat.blend_method = 'BLEND'
        bsdf.inputs['Alpha'].default_value = alpha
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

    # --- THE TARGET (Solid Box) ---
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
    target_box = bpy.context.active_object
    target_box.name = "SolidTarget"
    target_box.data.materials.append(create_mat("BoxMat", (0.2, 0.5, 0.8)))
    bpy.ops.rigidbody.object_add(); target_box.rigid_body.type = 'PASSIVE'

    # --- THE GHOST (Falling Sphere) ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.7, location=(0, 0, 6))
    ghost = bpy.context.active_object
    ghost.name = "GhostSphere"
    ghost_mat = create_mat("GhostMat", (0.8, 0.8, 0.1), alpha=1.0)
    ghost.data.materials.append(ghost_mat)
    
    # Physics: Kinematic to allow manual passage through objects
    bpy.ops.rigidbody.object_add()
    ghost.rigid_body.kinematic = True
    
    # --- ANIMATION: INTANGIBILITY ---
    # Frame 1-30: Falls normally toward the box
    ghost.location.z = 6
    ghost.keyframe_insert(data_path="location", frame=1)
    ghost.location.z = 2.5
    ghost.keyframe_insert(data_path="location", frame=30)
    
    # Visual Cue: Becomes semi-transparent as it enters the box
    bsdf = ghost_mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Alpha'].default_value = 1.0
    bsdf.inputs['Alpha'].keyframe_insert(data_path="default_value", frame=25)
    bsdf.inputs['Alpha'].default_value = 0.5
    bsdf.inputs['Alpha'].keyframe_insert(data_path="default_value", frame=35)

    # Frame 31-60: Passes THROUGH the box
    ghost.location.z = -1
    ghost.keyframe_insert(data_path="location", frame=60)

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -2))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorMat", (0.3, 0.3, 0.3)))

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (10, -10, 5)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -12, 3)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (0, -15, 4)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = target_box
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Ghost Mode (Intangibility)"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the blue box moving or stationary?",
                "answer": "Stationary.",
                "rationale": "The box remains at its initial coordinates while the sphere moves through it."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "At frame 45, what is the spatial relationship between the sphere and the box?",
                "answer": "The sphere is inside the box.",
                "rationale": "The sphere's Z-coordinate is within the height range occupied by the box volume."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the sphere bounce when it hits the top of the box?",
                "answer": "No, it passes through it.",
                "rationale": "There is no momentum reversal or impact reaction upon contact."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the yellow sphere reappear below the box?",
                "answer": "Yes.",
                "rationale": "The object maintains its identity and persists through the occlusion of the box."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the sphere's volume decrease to fit through the box?",
                "answer": "No.",
                "rationale": "The scale of the sphere remains constant as it passes through the solid geometry."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What physical property is being violated in this scene?",
                "answer": "Impenetrability of matter.",
                "rationale": "Solid objects in classical physics cannot occupy the same space simultaneously."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the sphere were a normal solid physical object, what would happen at frame 30?",
                "answer": "It would collide with the box and bounce or rest on top.",
                "rationale": "Normal collision physics prevents interpenetration of rigid bodies."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Does the sphere become semi-transparent before, during, or after it enters the box?",
                "answer": "Before and during.",
                "rationale": "The transparency keyframes begin at frame 25, just before intersection starts at frame 30."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "In video games, what is the common term for a collision error where objects pass through each other?",
                "answer": "Clipping.",
                "rationale": "Clipping refers to the rendering and physics failure where geometry intersections are not resolved."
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
        sb_normalize.apply(scene_id=155)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=155)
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