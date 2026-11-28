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
SCENE_ID = "151"
SCENE_NAME = f"Scene_{SCENE_ID}_GravitySwap"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.05, 0.05, 0.05, 1.0)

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

    # Seeded per scene: an unseeded layout is redrawn on every run, so the
    # published frames cannot be regenerated, and the fixed-camera and
    # moving-camera passes each build their own arrangement - two "views of
    # the same event" that are not the same event.
    random.seed(151)
    
    # Enable Rigid Body World
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    
    # --- ANIMATING GRAVITY ---
    # We animate the 'gravity' vector of the scene
    bpy.context.scene.use_gravity = True
    
    # Frame 1-60: Normal Gravity (9.8 m/s^2 downward)
    bpy.context.scene.gravity = (0, 0, -9.81)
    bpy.context.scene.keyframe_insert(data_path="gravity", frame=1)
    bpy.context.scene.keyframe_insert(data_path="gravity", frame=60)
    
    # Frame 61: Gravity Swap (Reverse Gravity: 5.0 m/s^2 upward)
    bpy.context.scene.gravity = (0, 0, 5.0)
    bpy.context.scene.keyframe_insert(data_path="gravity", frame=61)
    bpy.context.scene.keyframe_insert(data_path="gravity", frame=120)

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE OBJECTS ---
    colors = [(0.8, 0.1, 0.1), (0.1, 0.8, 0.1), (0.1, 0.1, 0.8)]
    for i in range(3):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.6, location=(random.uniform(-2,2), random.uniform(-2,2), 5 + i))
        obj = bpy.context.active_object
        obj.name = f"Sphere_{i}"
        obj.data.materials.append(create_mat(f"Mat_{i}", colors[i]))
        bpy.ops.rigidbody.object_add()
        obj.rigid_body.mass = 1.0
        obj.rigid_body.restitution = 0.5
        # Add slight damping to make the drift more apparent
        obj.rigid_body.linear_damping = 0.05

    # Floor (Passive)
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorMat", (0.2, 0.2, 0.2)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (12, -12, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (8, -15, 12)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -18, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Gravity Swap"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the floor move during the sequence?",
                "answer": "No.",
                "rationale": "The floor is a passive rigid body with fixed coordinates; only the spheres and the gravity vector change."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Where are the spheres at the beginning of the video compared to the end?",
                "answer": "They start in the air, fall to the floor, and eventually drift back up into the air.",
                "rationale": "The spheres' Z-coordinate decreases during normal gravity and increases after the gravity swap."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "At what frame range does the direction of the spheres' motion suddenly reverse?",
                "answer": "Around the middle of the video (approx frame 60).",
                "rationale": "This marks the transition from downward gravitational pull to upward pull."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Do the spheres remain the same color throughout the gravity change?",
                "answer": "Yes.",
                "rationale": "The identity and visual properties of the objects are persistent."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Do the spheres expand or shrink when they start floating?",
                "answer": "No.",
                "rationale": "They are rigid bodies; their scale is invariant to the force of gravity."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What unseen force changed in the environment to cause the spheres to lift off the ground?",
                "answer": "Gravity.",
                "rationale": "Simultaneous upward acceleration of all unconstrained objects indicates a change in the global gravitational field."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the gravity had remained constant at -9.81, what would the spheres be doing at the end of the video?",
                "answer": "Sitting stationary on the floor.",
                "rationale": "Without the swap, the objects would remain in their settled state of equilibrium on the surface."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine if the spheres are filled with air or lead based on the second half of the video?",
                "answer": "No.",
                "rationale": "In a uniform gravity field (even reversed), all objects accelerate at the same rate regardless of mass ($a = F/m$ where $F=mg$, so $a=g$)."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the term for the state where objects appear to have no weight and float freely?",
                "answer": "Weightlessness (or zero-gravity/microgravity).",
                "rationale": "This describes the visual phenomenon of objects drifting without a dominant downward pull."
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
        sb_normalize.apply(scene_id=151)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=151)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()