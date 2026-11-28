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
SCENE_ID = "170"
SCENE_NAME = f"Scene_{SCENE_ID}_AerodynamicsFeatherRock"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.8, 0.9, 1.0, 1.0) # Sky Blue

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
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # Floor (Passive)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("Ground", (0.3, 0.2, 0.1)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # --- THE ROCK (Low Drag, High Mass) ---
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.6, location=(-2, 0, 15))
    rock = bpy.context.active_object
    rock.name = "Rock"
    rock.data.materials.append(create_mat("RockMat", (0.4, 0.4, 0.4)))
    bpy.ops.rigidbody.object_add()
    rock.rigid_body.mass = 10.0
    rock.rigid_body.linear_damping = 0.05 # Minimal air resistance

    # --- THE FEATHER (High Drag, Low Mass) ---
    # Represented by a thin plane for high surface area
    bpy.ops.mesh.primitive_plane_add(size=1.5, location=(2, 0, 15))
    feather = bpy.context.active_object
    feather.name = "Feather"
    feather.scale = (1, 0.3, 1)
    feather.data.materials.append(create_mat("FeatherMat", (0.9, 0.9, 0.9)))
    
    bpy.ops.rigidbody.object_add()
    feather.rigid_body.mass = 0.01
    # We simulate "fluttering" using high linear and angular damping
    feather.rigid_body.linear_damping = 0.9 
    feather.rigid_body.angular_damping = 0.8

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (15, -15, 10)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -10, 5)
        cam_obj.keyframe_insert(data_path="location", frame=150)
    else:
        cam_obj.location = (0, -25, 10)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Aerodynamics: Feather vs. Rock Drop"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Which object hits the ground first?",
                "answer": "The rock.",
                "rationale": "The rock is less affected by air resistance and reaches the ground much faster than the feather."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "At frame 50, which object is closer to the floor?",
                "answer": "The rock.",
                "rationale": "The rock's downward acceleration is nearly unimpeded, while the feather is slowed by drag."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the feather fall in a straight line?",
                "answer": "No, it flutters or drifts.",
                "rationale": "High angular and linear damping simulate the irregular path caused by air resistance on a light object."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Is the rock translucent or opaque?",
                "answer": "Opaque.",
                "rationale": "The rock material is a solid grey with no transparency."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Do both objects start at the same height?",
                "answer": "Yes.",
                "rationale": "Both are initialized at Z=15."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What invisible force is primarily acting on the feather but not as much on the rock?",
                "answer": "Air resistance (Drag).",
                "rationale": "The disparity in fall time despite equal gravity indicates a strong drag force on the feather."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If this experiment were conducted in a vacuum, how would the fall times compare?",
                "answer": "Both objects would hit the ground at the same time.",
                "rationale": "In a vacuum, there is no air resistance, so all objects fall at the same rate regardless of mass or shape."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is there a wind source blowing the feather upwards?",
                "answer": "No.",
                "rationale": "The slow descent is caused by passive air resistance, not an active upward gust."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What famous astronaut performed this experiment with a hammer and a feather on the Moon?",
                "answer": "David Scott (Apollo 15).",
                "rationale": "This is a historical demonstration of Galileo's principle of falling bodies in a vacuum."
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
        sb_normalize.apply(scene_id=170)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 16, 32, 47, 63, 78, 94, 109, 125, 140]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=170)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 16, 32, 47, 63, 78, 94, 109, 125, 140]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()