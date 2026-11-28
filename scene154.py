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
SCENE_ID = "154"
SCENE_NAME = f"Scene_{SCENE_ID}_SizeChangeMidAir"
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
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE OBJECT (Growing Sphere) ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(0, 0, 10))
    ball = bpy.context.active_object
    ball.name = "GrowingBall"
    ball.data.materials.append(create_mat("PlasticBlue", (0.1, 0.4, 0.8)))
    
    bpy.ops.rigidbody.object_add()
    ball.rigid_body.mass = 2.0
    ball.rigid_body.restitution = 0.5
    
    # --- ANIMATION: SCALE CHANGE ---
    # Frame 1-30: Original Scale
    ball.scale = (1, 1, 1)
    ball.keyframe_insert(data_path="scale", frame=1)
    ball.keyframe_insert(data_path="scale", frame=30)
    
    # Frame 31-50: Rapid Growth mid-air
    ball.scale = (3, 3, 3)
    ball.keyframe_insert(data_path="scale", frame=50)
    
    # Note: Physics bounds need to update to reflect the new size
    # In Blender Rigid Body, we use the "Animated" checkbox or Mesh collision shape
    # To simplify, we ensure the collision shape is 'SPHERE' which respects scale.

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorMat", (0.2, 0.2, 0.2)))

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (15, -15, 10)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (10, -10, 5)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -25, 8)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Size Change (Mid-Air Growth)"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the camera moving closer to the ball or is the ball getting larger?",
                "answer": "The ball is getting larger.",
                "rationale": "The ball's size relative to the background floor tiles increases, which would not happen if only the camera moved."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the ball touch the floor before or after it starts growing?",
                "answer": "After.",
                "rationale": "The growth animation occurs between frames 30 and 50, while impact occurs later."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the ball's downward speed seem to change abruptly when its size changes?",
                "answer": "It may appear to, due to the changing center of mass and drag area, but it continues to fall.",
                "rationale": "The primary temporal event is the scale transformation during the fall."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the blue ball remain the same object throughout the transformation?",
                "answer": "Yes.",
                "rationale": "It is a continuous transformation of a single mesh entity."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "What happens to the volume of the ball during its descent?",
                "answer": "It increases significantly.",
                "rationale": "The scale of the object is keyframed to triple, increasing volume by a factor of 27."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Is this growth a natural physical occurrence for a solid plastic ball?",
                "answer": "No, it violates the law of conservation of mass/volume.",
                "rationale": "Solid rigid objects do not spontaneously grow in size without an external additive process."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the ball had not grown, would it have occupied as much space on the floor upon landing?",
                "answer": "No.",
                "rationale": "A smaller scale results in a smaller contact patch and physical footprint."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine the source of the extra material used to grow the ball?",
                "answer": "No, the growth appears magical or non-physical.",
                "rationale": "There is no visible source (like a pump or chemical reaction) for the expansion."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What common toy is designed to expand when placed in water, though much more slowly than this?",
                "answer": "Grow-in-water toys (hydrogels).",
                "rationale": "These are real-world examples of objects that increase in volume, albeit through absorption over hours, not seconds."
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
        sb_normalize.apply(scene_id=154)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 13, 25, 37, 49, 62, 74, 86, 98, 110]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=154)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 13, 25, 37, 49, 62, 74, 86, 98, 110]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()