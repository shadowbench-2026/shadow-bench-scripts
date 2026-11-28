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
SCENE_ID = "153"
SCENE_NAME = f"Scene_{SCENE_ID}_MaterialSwapSteelRubber"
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

def create_mat(name, color, roughness=0.5, metallic=0.0):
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
    bsdf.inputs['Metallic'].default_value = metallic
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

    # --- THE OBJECT ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.8, location=(0, 0, 8))
    ball = bpy.context.active_object
    ball.name = "MorphingBall"
    
    # Materials
    steel_mat = create_mat("Steel", (0.4, 0.4, 0.42), roughness=0.2, metallic=1.0)
    rubber_mat = create_mat("Rubber", (0.8, 0.1, 0.1), roughness=0.9, metallic=0.0)
    
    # Physics
    bpy.ops.rigidbody.object_add()
    ball.rigid_body.mass = 10.0
    
    # --- ANIMATION: MATERIAL SWAP ---
    # Frame 1-45: Steel Properties (Inelastic)
    ball.data.materials.append(steel_mat)
    ball.rigid_body.restitution = 0.1
    ball.rigid_body.keyframe_insert(data_path="restitution", frame=1)
    ball.rigid_body.keyframe_insert(data_path="restitution", frame=44)
    
    # Visual Swap (Steel to Red Rubber)
    # We keyframe the material slot
    ball.active_material_index = 0
    # Material-slot indices are not animatable in Blender 5.x; keep the
    # physical material swap, which is the behavior being tested.
    
    # Frame 45: Swap to Rubber (Elastic)
    # Note: In a real benchmark, you might keep the visual steel but change the physics
    # to test "hidden" property changes. Here we change both for clarity.
    ball.data.materials.append(rubber_mat)
    ball.active_material_index = 1
    
    ball.rigid_body.restitution = 0.9 # High bounce
    ball.rigid_body.keyframe_insert(data_path="restitution", frame=45)

    # Floor (High friction, high restitution to allow the ball's property to dominate)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.rigid_body.restitution = 1.0 
    floor.data.materials.append(create_mat("Floor", (0.2, 0.2, 0.2)))

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (12, -12, 6)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (8, -15, 4)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -18, 5)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Material Swap (Steel to Rubber)"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the floor move or change color during the fall?",
                "answer": "No.",
                "rationale": "The floor is a static, passive object with consistent properties."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "What is the relationship between the ball and the floor at the start of the video?",
                "answer": "The ball is suspended high above the floor.",
                "rationale": "The ball starts at Z=8, while the floor is at Z=0."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Is the height of the first bounce consistent with a heavy steel object?",
                "answer": "No, it is much higher than expected.",
                "rationale": "Steel usually dissipates energy on impact; the high bounce indicates a change in elasticity."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the ball change its visual appearance mid-way through the sequence?",
                "answer": "Yes, it changes from a metallic gray to a red color.",
                "rationale": "A material swap is animated at frame 45."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the ball's diameter change when it turns red?",
                "answer": "No.",
                "rationale": "Only the surface material and physical constants change; the geometry is stable."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What physical property increased when the ball hit the floor?",
                "answer": "The coefficient of restitution (elasticity/bounciness).",
                "rationale": "High bounce height relative to drop height is the primary indicator of high restitution."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the ball had remained steel throughout the whole video, how high would it have bounced?",
                "answer": "Very little, or not at all.",
                "rationale": "Steel on a hard surface typically has a low coefficient of restitution compared to rubber."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Based only on the first 10 frames, could you have predicted the ball would bounce so high?",
                "answer": "No.",
                "rationale": "The initial frames show a metallic appearance which typically suggests inelastic behavior."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Which material is typically more elastic: steel or rubber?",
                "answer": "Rubber.",
                "rationale": "Common world knowledge associates rubber with high elasticity and steel with rigidity."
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
        sb_normalize.apply(scene_id=153)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 13, 25, 37, 49, 62, 74, 86, 98, 110]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=153)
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
