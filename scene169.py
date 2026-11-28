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
SCENE_ID = "169"
SCENE_NAME = f"Scene_{SCENE_ID}_HighFrictionSandpaper"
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

    # --- THE SANDPAPER FLOOR ---
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "SandpaperFloor"
    # Dark brown/gritty appearance
    floor.data.materials.append(create_mat("SandpaperMat", (0.2, 0.15, 0.1), roughness=1.0))
    
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'
    floor.rigid_body.friction = 1.0  # MAXIMUM FRICTION
    floor.rigid_body.restitution = 0.0

    # --- THE SLIDING BLOCK ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-15, 0, 0.5))
    block = bpy.context.active_object
    block.name = "RoughBlock"
    block.data.materials.append(create_mat("WoodBlock", (0.5, 0.3, 0.1), roughness=0.8))
    
    bpy.ops.rigidbody.object_add()
    block.rigid_body.mass = 2.0
    block.rigid_body.friction = 1.0  # MAXIMUM FRICTION
    
    # --- ANIMATION: INITIAL PUSH ---
    block.rigid_body.kinematic = True
    block.location = (-15, 0, 0.5); block.keyframe_insert(data_path="location", frame=1)
    block.location = (-13, 0, 0.5); block.keyframe_insert(data_path="location", frame=10)
    
    # Handover to physics: Friction will stop it almost immediately
    block.keyframe_insert(data_path="rigid_body.kinematic", frame=10)
    block.rigid_body.kinematic = False
    block.keyframe_insert(data_path="rigid_body.kinematic", frame=11)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (-10, -10, 5)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-5, -8, 4)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (-10, -12, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = block
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "High Friction: Sandpaper Block Stopping"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the block travel a long distance after the initial push?",
                "answer": "No, it stops almost immediately.",
                "rationale": "High friction forces acting at the contact point dissipate the kinetic energy rapidly."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the block still moving at the end of the video sequence?",
                "answer": "No, it is stationary.",
                "rationale": "The block's velocity reaches zero shortly after the kinematic push ends at frame 10."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "At what frame does the block effectively come to a complete rest?",
                "answer": "Around frame 15-20.",
                "rationale": "The rapid deceleration due to friction stops the motion within a few frames of releasing the push."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the block change its orientation (rotate) significantly while stopping?",
                "answer": "No, it slides to a halt without tipping.",
                "rationale": "The force is applied at the center of mass, and the friction is uniform across the base."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the block stay on the floor surface throughout the sequence?",
                "answer": "Yes.",
                "rationale": "There are no vertical forces applied to lift the object; it remains in contact with the passive floor."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Which surface property is higher in this scene: friction or bounciness?",
                "answer": "Friction.",
                "rationale": "The immediate halt of motion is the primary indicator of high friction; bounciness (restitution) is not demonstrated."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the friction were reduced to zero, where would the block be at frame 100?",
                "answer": "It would have slid off the edge of the floor.",
                "rationale": "Without friction, the block would maintain its initial velocity indefinitely."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is there a visible obstacle or wall that stopped the block?",
                "answer": "No.",
                "rationale": "The stop is caused by the interaction with the floor surface itself, not a physical barrier."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Why does a rougher surface like sandpaper stop an object faster than a smooth surface?",
                "answer": "Rough surfaces have more microscopic irregularities that increase the force of friction.",
                "rationale": "Friction is the resistance to motion of one object moving relative to another."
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
        sb_normalize.apply(scene_id=169)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=169)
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