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
SCENE_ID = "176"
SCENE_NAME = f"Scene_{SCENE_ID}_HeavyVsLightWeightCues"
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

    # Seeded per scene: an unseeded layout is redrawn on every run, so the
    # published frames cannot be regenerated, and the fixed-camera and
    # moving-camera passes each build their own arrangement - two "views of
    # the same event" that are not the same event.
    random.seed(176)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # Floor (Passive)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("Floor", (0.2, 0.2, 0.2)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # --- THE HEAVY OBJECT (Lead Cube) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-3, 0, 8))
    heavy = bpy.context.active_object
    heavy.name = "HeavyCube"
    heavy.data.materials.append(create_mat("LeadMat", (0.1, 0.1, 0.12), roughness=0.4, metallic=0.7))
    bpy.ops.rigidbody.object_add()
    heavy.rigid_body.mass = 50.0 # High mass

    # --- THE LIGHT OBJECT (Cardboard Cube) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(3, 0, 8))
    light = bpy.context.active_object
    light.name = "LightCube"
    light.data.materials.append(create_mat("CardboardMat", (0.6, 0.4, 0.2), roughness=0.9))
    bpy.ops.rigidbody.object_add()
    light.rigid_body.mass = 0.5 # Low mass

    # --- CAMERA & SCREEN SHAKE ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_obj.location = (0, -20, 8)
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 4))
    cam_target = bpy.context.active_object
    cam_target.name = "CameraTarget"
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = cam_target
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'
    
    # Impact for heavy cube happens around frame 30
    # We animate a "shake" by keyframing random small offsets
    frames_shake = range(30, 45)
    for f in frames_shake:
        intensity = 0.1 * (1.0 - (f - 30) / 15.0) # Decay
        cam_obj.location = (random.uniform(-intensity, intensity), 
                            -20 + random.uniform(-intensity, intensity), 
                            8 + random.uniform(-intensity, intensity))
        cam_obj.keyframe_insert(data_path="location", frame=f)
    
    # Reset camera location after shake
    cam_obj.location = (0, -20, 8)
    cam_obj.keyframe_insert(data_path="location", frame=46)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Heavy vs. Light: Visual Cues of Weight"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the camera shake when the dark metallic cube hits the floor?",
                "answer": "Yes.",
                "rationale": "The camera simulates environmental vibration (shake) upon the impact of the high-mass object."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Which cube is located on the left side of the screen?",
                "answer": "The dark metallic (heavy) cube.",
                "rationale": "The LeadCube is initialized at X=-3."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Do both cubes hit the floor at exactly the same time?",
                "answer": "Yes.",
                "rationale": "In a simulation without air resistance, objects of different masses fall at the same rate of gravity."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Which cube appears to be made of a heavier material based on the camera's reaction?",
                "answer": "The dark metallic one.",
                "rationale": "Screen shake is a cinematic cue for high kinetic energy impact, associated with heavy objects."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the brown cube cause the camera to vibrate when it lands?",
                "answer": "No.",
                "rationale": "The brown (light) cube does not have enough mass to trigger the simulated environmental shake."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What is the primary visual cue used to distinguish the weight of these two identical-sized cubes?",
                "answer": "The camera shake (vibration) upon impact.",
                "rationale": "Since size and fall speed are identical, the environmental response is the only latent variable cue."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the brown cube were made of lead, would the camera have shaken twice?",
                "answer": "Yes.",
                "rationale": "Lead has high density; two lead impacts would both trigger the shake response."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine the exact weight in kilograms of the cubes just by watching?",
                "answer": "No.",
                "rationale": "You can infer relative weight (heavy vs. light), but not precise metric units without a scale."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Why does a heavy object create a larger impact force than a light one if they fall at the same speed?",
                "answer": "Because of Force = mass x acceleration ($F=ma$) or higher momentum ($p=mv$).",
                "rationale": "Even with identical velocity, higher mass results in a greater force transferred during the sudden deceleration of impact."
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
        sb_normalize.apply(scene_id=176)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        # Render the same 10 samples with the animated camera.
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=176)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()
