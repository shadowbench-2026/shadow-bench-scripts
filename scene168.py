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
SCENE_ID = "168"
SCENE_NAME = f"Scene_{SCENE_ID}_SlipperyIceZeroFriction"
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

def create_mat(name, color, roughness=0.1, transmission=0.0):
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
    if transmission > 0:
        bsdf.inputs['Transmission Weight'].default_value = transmission
        mat.blend_method = 'BLEND'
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

    # --- THE ICE FLOOR ---
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "IceFloor"
    floor.data.materials.append(create_mat("IceMat", (0.8, 0.9, 1.0), roughness=0.0, transmission=0.5))
    
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'
    floor.rigid_body.friction = 0.0  # ZERO FRICTION
    floor.rigid_body.restitution = 0.1

    # --- THE SLIDING BLOCK ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-15, 0, 0.5))
    block = bpy.context.active_object
    block.name = "Puck"
    block.data.materials.append(create_mat("PuckMat", (0.1, 0.1, 0.1), roughness=0.5))
    
    bpy.ops.rigidbody.object_add()
    block.rigid_body.mass = 1.0
    block.rigid_body.friction = 0.0  # ZERO FRICTION
    block.rigid_body.linear_damping = 0.0  # No air resistance
    
    # --- ANIMATION: INITIAL PUSH ---
    block.rigid_body.kinematic = True
    block.location = (-15, 0, 0.5); block.keyframe_insert(data_path="location", frame=1)
    block.location = (-13, 0, 0.5); block.keyframe_insert(data_path="location", frame=10)
    
    # Handover to physics: The block will now coast at a constant speed
    block.keyframe_insert(data_path="rigid_body.kinematic", frame=10)
    block.rigid_body.kinematic = False
    block.keyframe_insert(data_path="rigid_body.kinematic", frame=11)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (5, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-5, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -20, 10)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = block
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Slippery Ice: Zero Friction Sliding"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the puck move at a constant speed across the floor?",
                "answer": "Yes, after the initial push.",
                "rationale": "Without friction, there is no force to decelerate the puck, so it maintains its velocity."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the puck ever stop before hitting the edge of the floor?",
                "answer": "No.",
                "rationale": "Zero friction means momentum is conserved indefinitely."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Is the path of the puck a straight line or a curve?",
                "answer": "A straight line.",
                "rationale": "In the absence of external lateral forces, the object follows a linear path."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the puck change color as it slides?",
                "answer": "No.",
                "rationale": "The visual material properties are static."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the puck's size change as it travels?",
                "answer": "No.",
                "rationale": "The rigid body dimensions are constant."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What can you infer about the friction of the floor surface?",
                "answer": "It has near-zero friction.",
                "rationale": "The lack of deceleration over a long distance indicates a slippery, frictionless surface like ice."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the floor were made of sandpaper, what would happen to the puck?",
                "answer": "It would slow down and eventually stop.",
                "rationale": "Sandpaper has high friction, which converts kinetic energy into heat."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you see the ice melting under the puck?",
                "answer": "No.",
                "rationale": "The simulation handles friction but not thermodynamic phase changes or visuals of melting."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Which of Newton's Laws states that an object in motion stays in motion unless acted upon by an external force?",
                "answer": "Newton's First Law (Inertia).",
                "rationale": "This law is perfectly demonstrated by frictionless sliding."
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
        sb_normalize.apply(scene_id=168)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 13, 25, 37, 49, 62, 74, 86, 98, 110]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=168)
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