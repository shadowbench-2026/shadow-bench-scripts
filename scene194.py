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
SCENE_ID = "194"
SCENE_NAME = f"Scene_{SCENE_ID}_PerpetualMotionWheel"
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

def create_mat(name, color, roughness=0.3, metallic=0.9):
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
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE BASE STAND ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
    stand = bpy.context.active_object
    stand.scale = (0.5, 2, 1)
    stand.data.materials.append(create_mat("DarkStand", (0.1, 0.1, 0.1)))

    # --- THE PERPETUAL WHEEL ---
    # We use a torus to act as a fly-wheel
    bpy.ops.mesh.primitive_torus_add(align='WORLD', location=(0, 0, 2), 
                                     major_radius=1.5, minor_radius=0.1)
    wheel = bpy.context.active_object
    wheel.name = "PerpetualWheel"
    wheel.rotation_euler[0] = math.radians(90) # Vertical wheel
    wheel.data.materials.append(create_mat("ChromeWheel", (0.8, 0.8, 0.8)))

    # Add spokes so rotation is visible
    for i in range(4):
        # depth 2.8, not 3: the rim's inner diameter is 2*(1.5-0.1) = 2.8, so
        # a 3 m spoke poked out past the wheel and read as a mast rather than
        # as a spoke - and the bit sticking up was the only part visible
        # against the dark background.
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=2.8, location=(0, 0, 2))
        spoke = bpy.context.active_object
        spoke.rotation_euler[0] = math.radians(90)
        spoke.rotation_euler[1] = math.radians(i * 45)
        spoke.parent = wheel

    # --- ANIMATION: INFINITE CONSTANT ROTATION ---
    # We use Linear interpolation to ensure no slowing down (no ease-in/out)
    wheel.rotation_mode = 'XYZ'
    wheel.rotation_euler[1] = 0
    wheel.keyframe_insert(data_path="rotation_euler", index=1, frame=1)
    
    # 2 full rotations over 100 frames
    wheel.rotation_euler[1] = math.radians(720)
    wheel.keyframe_insert(data_path="rotation_euler", index=1, frame=100)
    
    # Blender 5.x layered actions do not expose legacy fcurves here.

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (8, -8, 5)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (4, -6, 3)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (0, -10, 2)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = wheel
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Perpetual Motion: Constant Velocity Wheel"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the wheel speed up, slow down, or stay at a constant speed?",
                "answer": "Constant speed.",
                "rationale": "The rotational velocity does not change throughout the entire duration of the clip."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the wheel horizontal or vertical?",
                "answer": "Vertical.",
                "rationale": "The wheel is oriented along the Z-axis, rotating around its Y-axis."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "If you watched this wheel for an hour, would you expect it to stop based on what you see?",
                "answer": "No.",
                "rationale": "There is no visible friction or deceleration, suggesting a perpetual state."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Are there any batteries or wires connected to the wheel?",
                "answer": "No.",
                "rationale": "The stand and wheel appear as isolated mechanical components."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "How many full rotations does the wheel complete in 100 frames?",
                "answer": "Two.",
                "rationale": "The rotation is keyframed to 720 degrees (360 x 2)."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What physical force is missing from this simulation that would normally slow the wheel?",
                "answer": "Friction (or Air Resistance).",
                "rationale": "Real mechanical systems lose energy to friction; a system that never slows down implies zero friction."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If a brake was applied to the wheel, what would happen to its kinetic energy?",
                "answer": "It would be converted into heat, and the wheel would stop.",
                "rationale": "Braking introduces friction, which opposes perpetual motion."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can we confirm this is 'perpetual' motion from a short 100-frame clip?",
                "answer": "We can infer it due to the lack of any measurable deceleration.",
                "rationale": "Even over short periods, most non-powered wheels show some degree of slowing."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Which law of thermodynamics states that energy cannot be created, only transformed?",
                "answer": "The First Law of Thermodynamics.",
                "rationale": "Perpetual motion machines of the first kind are impossible because they violate this law."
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
        # Fixed Camera
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=194)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=194)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()
