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
SCENE_ID = "159"
SCENE_NAME = f"Scene_{SCENE_ID}_TimeFreezeAnomaly"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.9, 0.9, 0.9, 1.0)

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
    random.seed(159)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    
    # --- THE TIME FREEZE MECHANIC ---
    # We animate the Rigid Body World speed
    rb_world = bpy.context.scene.rigidbody_world
    rb_world.time_scale = 1.0
    rb_world.keyframe_insert(data_path="time_scale", frame=1)
    rb_world.keyframe_insert(data_path="time_scale", frame=40)
    rb_world.time_scale = 0.0 # FREEZE
    rb_world.keyframe_insert(data_path="time_scale", frame=41)

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorMat", (0.2, 0.2, 0.2)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # --- FROZEN OBJECTS ---
    for i in range(4):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(random.uniform(-3, 3), random.uniform(2, 5), 8))
        cube = bpy.context.active_object
        cube.name = f"FrozenCube_{i}"
        cube.data.materials.append(create_mat(f"Mat_{i}", (0.1, 0.4, 0.8)))
        bpy.ops.rigidbody.object_add()

    # --- THE IMMUNE OBJECT (The Anomaly) ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.6, location=(0, -2, 8))
    immune_obj = bpy.context.active_object
    immune_obj.name = "ImmuneSphere"
    immune_obj.data.materials.append(create_mat("GoldMat", (1.0, 0.8, 0.1), roughness=0.1))
    
    # Kinematic so it ignores the RB World time_scale freeze
    bpy.ops.rigidbody.object_add()
    immune_obj.rigid_body.kinematic = True
    
    # Constant fall animation
    immune_obj.location.z = 8
    immune_obj.keyframe_insert(data_path="location", frame=1)
    immune_obj.location.z = 0.6
    immune_obj.keyframe_insert(data_path="location", frame=80)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (12, -12, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (8, -10, 6)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (0, -15, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Time Freeze: Everything stops except one object"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the gold sphere stop moving at the same time as the blue cubes?",
                "answer": "No.",
                "rationale": "The gold sphere continues its downward trajectory while the cubes freeze in mid-air."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Are the blue cubes touching the floor when they stop moving?",
                "answer": "No, they are suspended in mid-air.",
                "rationale": "The freeze occurs at frame 40, before the cubes complete their fall."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "What happens to the physics of the environment after frame 40?",
                "answer": "General physics appears to freeze or stop.",
                "rationale": "Gravity stops affecting all rigid bodies except the animated sphere."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the gold sphere change into a cube after the time freeze?",
                "answer": "No.",
                "rationale": "Object identity and geometry are persistent."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the number of blue cubes change after they freeze?",
                "answer": "No.",
                "rationale": "There are four cubes before and after the freeze."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What is the physical anomaly presented in this scene?",
                "answer": "Selective time suspension.",
                "rationale": "A global force (gravity/time) is suspended for most objects but ignored by one."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the gold sphere were also a standard rigid body, where would it be at frame 60?",
                "answer": "Frozen in mid-air like the cubes.",
                "rationale": "Standard rigid bodies are subject to the global time_scale of the physics world."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is there a visible reason, such as a string, holding the blue cubes in the air?",
                "answer": "No.",
                "rationale": "The freeze is a latent environmental change, not a mechanical support."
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
        sb_normalize.apply(scene_id=159)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 11, 21, 31, 41, 50, 60, 70, 80, 90]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=159)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 11, 21, 31, 41, 50, 60, 70, 80, 90]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()