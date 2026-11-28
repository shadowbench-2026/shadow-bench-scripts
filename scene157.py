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
SCENE_ID = "157"
SCENE_NAME = f"Scene_{SCENE_ID}_ExplosionRadialCounterfactual"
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

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # --- THE TOWER ---
    # Stacked at X=0, Y=0
    for i in range(5):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5 + i*1.01))
        block = bpy.context.active_object
        block.name = f"Block_{i}"
        block.data.materials.append(create_mat(f"Mat_{i}", (0.1, 0.5, 0.8)))
        bpy.ops.rigidbody.object_add()
        block.rigid_body.mass = 1.0

    # --- THE EXPLOSION (Radial Force) ---
    # Factual Origin: Placed at X=-2 (to the left of the tower)
    bpy.ops.object.effector_add(type='FORCE', location=(-2, 0, 1))
    force = bpy.context.active_object
    force.name = "RadialForce"
    force.field.strength = 0
    force.field.flow = 0
    
    # Keyframe: Strength spikes at frame 30
    force.field.keyframe_insert(data_path="strength", frame=29)
    force.field.strength = 5000
    force.field.keyframe_insert(data_path="strength", frame=30)
    force.field.strength = 0
    force.field.keyframe_insert(data_path="strength", frame=35)

    # Visual Cue: Muzzle flash/Explosion light
    bpy.ops.object.light_add(type='POINT', location=(-2, 0, 1))
    flash = bpy.context.active_object
    flash.data.color = (1, 0.4, 0.1)
    flash.data.energy = 0
    flash.data.keyframe_insert(data_path="energy", frame=29)
    flash.data.energy = 5000
    flash.data.keyframe_insert(data_path="energy", frame=30)
    flash.data.energy = 0
    flash.data.keyframe_insert(data_path="energy", frame=35)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (10, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-10, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=120)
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
        "meta_info": {"scene_id": SCENE_ID, "title": "Explosion: Radial Force Counterfactual"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Where is the explosion light centered relative to the tower?",
                "answer": "To the left of the tower.",
                "rationale": "The light flash and force origin are located at X=-2, while the tower is at X=0."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "In which direction do the blocks primarily fall?",
                "answer": "To the right.",
                "rationale": "Radial forces act outward from the origin; an explosion on the left pushes objects to the right."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Do the blocks start moving before or after the bright flash?",
                "answer": "Immediately after the flash.",
                "rationale": "The flash represents the moment of ignition and the application of force."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Do the blocks disintegrate into smaller pieces during the explosion?",
                "answer": "No.",
                "rationale": "They remain as whole cubic rigid bodies, though they are displaced."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the block closest to the flash travel farther than the block at the very top?",
                "answer": "Yes.",
                "rationale": "Force magnitude in a radial field is higher near the source (inverse distance relationship)."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What type of force is being visualized here?",
                "answer": "An outward radial force (explosion).",
                "rationale": "The displacement vectors of all objects point directly away from the light source."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the explosion flash had appeared on the right side of the tower, which way would the blocks have fallen?",
                "answer": "To the left.",
                "rationale": "Counterfactual logic requires reversing the radial vector if the origin is moved 180 degrees around the object."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Based on the first 10 frames, can you determine the power of the explosion?",
                "answer": "No.",
                "rationale": "Before frame 30, the force is dormant; the strength is a latent property revealed only upon activation."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Which of Newton's laws explains why the blocks move when the force hits them?",
                "answer": "Newton's Second Law ($F=ma$).",
                "rationale": "The application of force to a mass results in acceleration."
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
        sb_normalize.apply(scene_id=157)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=157)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()