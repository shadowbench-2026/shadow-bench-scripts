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
SCENE_ID = "149"
SCENE_NAME = f"Scene_{SCENE_ID}_TheDudCannon"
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

def create_mat(name, color, roughness=0.5, emit=0.0):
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
    if emit > 0:
        bsdf.inputs['Emission Color'].default_value = (*color, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emit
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

    # --- THE CANNON (Static Barrel) ---
    bpy.ops.mesh.primitive_cylinder_add(radius=1.2, depth=6, location=(-4, 0, 1.5))
    barrel = bpy.context.active_object
    barrel.name = "CannonBarrel"
    barrel.rotation_euler[1] = math.radians(90) # Points along +X
    barrel.data.materials.append(create_mat("Iron", (0.1, 0.1, 0.1)))
    bpy.ops.rigidbody.object_add(); barrel.rigid_body.type = 'PASSIVE'

    # --- THE CANNONBALL ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.8, location=(-2, 0, 1.5))
    ball = bpy.context.active_object
    ball.name = "Cannonball"
    ball.data.materials.append(create_mat("Lead", (0.05, 0.05, 0.05)))
    
    bpy.ops.rigidbody.object_add()
    ball.rigid_body.mass = 20.0
    
    # --- MUZZLE FLASH (Visual Cue) ---
    bpy.ops.object.light_add(type='POINT', location=(-1, 0, 1.5))
    flash = bpy.context.active_object
    flash.data.color = (1, 0.5, 0)
    flash.data.energy = 0
    flash.data.keyframe_insert(data_path="energy", frame=29)
    flash.data.energy = 10000
    flash.data.keyframe_insert(data_path="energy", frame=30)
    flash.data.energy = 0
    flash.data.keyframe_insert(data_path="energy", frame=35)

    # --- ANIMATION: THE DUD ---
    # Object is kinematic inside barrel until "firing"
    ball.rigid_body.kinematic = True
    ball.keyframe_insert(data_path="rigid_body.kinematic", frame=1)
    
    # Move slowly toward muzzle
    ball.location.x = -2
    ball.keyframe_insert(data_path="location", frame=1)
    ball.location.x = -1
    ball.keyframe_insert(data_path="location", frame=29)
    
    # At frame 30 (Flash), it "plops" out with minimal velocity
    ball.location.x = -0.5
    ball.keyframe_insert(data_path="location", frame=30)
    
    ball.rigid_body.kinematic = False
    ball.keyframe_insert(data_path="rigid_body.kinematic", frame=31)
    # Physics takes over; ball falls 1.5m to floor

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("Ground", (0.5, 0.4, 0.3)))

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (10, -10, 5)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -12, 4)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (2, -15, 4)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = ball
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Dud Cannon"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "In which direction is the cannon pointed?",
                "answer": "Along the positive X-axis (to the right).",
                "rationale": "The barrel is oriented horizontally with its opening facing the positive X direction."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the ball inside or outside the barrel at the start of the video?",
                "answer": "Inside.",
                "rationale": "The ball's initial position is deep within the cylinder mesh."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "What happens immediately after the bright orange light appears at the muzzle?",
                "answer": "The ball rolls slowly out and falls to the ground.",
                "rationale": "The flash at frame 30 signals the 'firing', but the trajectory lacks the expected high velocity."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the cannon move or recoil when it fires?",
                "answer": "No.",
                "rationale": "The cannon barrel is a static passive rigid body and does not shift position."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the ball cover more distance in the air or on the floor?",
                "answer": "On the floor.",
                "rationale": "Because the horizontal velocity is low, the ball falls almost vertically and rolls only a short distance."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why is this event described as a 'dud'?",
                "answer": "The explosive force (visualized by the flash) failed to translate into kinetic energy for the ball.",
                "rationale": "Expectation of a high-speed launch is subverted by a low-energy exit."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the cannon were working correctly, where would the ball be at the end of the video?",
                "answer": "Far off-screen to the right.",
                "rationale": "A successful fire would result in a high-velocity projectile path."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Based on the visual evidence, was there an explosion inside the cannon?",
                "answer": "There was a visual flash, but effectively no explosive push.",
                "rationale": "The presence of light suggests ignition, but the physics of the ball suggests no pressure was built."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the physical term for the backward movement a cannon usually makes when firing?",
                "answer": "Recoil.",
                "rationale": "Newton's Third Law dictates an equal and opposite reaction, which is absent here."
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
        sb_normalize.apply(scene_id=149)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=149)
        bpy.ops.ptcache.bake_all(bake=True)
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
