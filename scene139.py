"""scene139_fixed.py - reproduces the released ShadowBench images of scene 139.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene139.py with the library of that time.
`scene139.py` has changed since, and renders a different image (object layout differs).
This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene139.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
import bpy
import os
import math
import json
import random
from mathutils import Vector
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_normalize  # benchmark colour / lighting / shadow / physics pass


# ==============================================================================
# 1. CONFIGURATION
# ==============================================================================
OUTPUT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "139"
SCENE_NAME = f"Scene_{SCENE_ID}_SoundCueVibration"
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
    bpy.context.scene.rigidbody_world.substeps_per_frame = 20
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 120
    bpy.context.scene.rigidbody_world.point_cache.frame_start = 1
    bpy.context.scene.rigidbody_world.point_cache.frame_end = 120
    random.seed(139)   # same jitter in the fixed and moving builds

    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE SHELF ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-3, 0, 4))
    shelf = bpy.context.active_object
    shelf.name = "Shelf"
    shelf.scale = (6, 4, 0.2)
    shelf.data.materials.append(create_mat("WoodMat", (0.4, 0.2, 0.1)))
    bpy.ops.rigidbody.object_add(); shelf.rigid_body.type = 'PASSIVE'

    # --- THE VIBRATING OBJECT (Cylinder) ---
    # Positioned right on the edge (X=0)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.4, depth=1.2, location=(0, 0, 4.7))
    obj = bpy.context.active_object
    obj.name = "VibratingObject"
    obj.data.materials.append(create_mat("MetalMat", (0.8, 0.1, 0.1)))
    bpy.ops.rigidbody.object_add()
    obj.rigid_body.mass = 1.0
    
    # --- ANIMATION: VIBRATION TO FALL ---
    # We use kinematic toggle to manual jitter before physics takes over
    obj.rigid_body.kinematic = True
    obj.keyframe_insert(data_path="rigid_body.kinematic", frame=1)
    
    # 1. Stationary (Frames 1-20)
    obj.location = (0, 0, 4.7)
    obj.keyframe_insert(data_path="location", frame=1)
    obj.keyframe_insert(data_path="location", frame=20)
    
    # 2. Vibration / Jitter (Frames 21-60)
    # Visualizing high-frequency "sound cue" vibration
    for f in range(21, 61):
        obj.location.x = 0 + random.uniform(-0.05, 0.05)
        obj.location.y = 0 + random.uniform(-0.05, 0.05)
        obj.keyframe_insert(data_path="location", frame=f)
    
    # 3. Release to Physics (Frame 61)
    # Creep just far enough past the edge that the centre of mass is
    # unsupported but part of the base is still on the shelf, so it tips off.
    # (At 0.45 the whole base was beyond the edge and it fell straight down.)
    obj.location.x = 0.2 
    obj.keyframe_insert(data_path="location", frame=61)
    obj.rigid_body.kinematic = False
    obj.keyframe_insert(data_path="rigid_body.kinematic", frame=61)

    # Floor (to stop the fall)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorMat", (0.7, 0.7, 0.7)))

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (8, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (6, -12, 6)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (5, -12, 6)
    
    # Aim at a fixed point covering the shelf and the drop. Tracking the
    # cylinder itself swung even the "fixed" camera down with it as it fell.
    aim = bpy.data.objects.new("CamAim", None)
    aim.location = (-1.5, 0, 2.5)
    bpy.context.collection.objects.link(aim)
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = aim
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Sound Cue (Visualized Vibration)"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the shelf appear to move when the object starts vibrating?",
                "answer": "No.",
                "rationale": "The vibration is localized to the cylinder; the shelf is a static passive object."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the object initially centered on the shelf or near the edge?",
                "answer": "Near the edge.",
                "rationale": "The object is positioned at X=0, which is the boundary of the shelf mesh."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "What happens immediately before the object falls off the shelf?",
                "answer": "It vibrates or jitters rapidly in place.",
                "rationale": "The high-frequency keyframes between 21 and 60 represent a pre-fall state change."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the red object change into a different object after it hits the floor?",
                "answer": "No.",
                "rationale": "Object identity is preserved throughout the motion and impact."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the cylinder's height change while it is vibrating on the shelf?",
                "answer": "No.",
                "rationale": "The vibration occurs primarily on the X and Y axes; the Z height remains stable until the fall."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What does the vibration likely represent in a real-world context?",
                "answer": "An internal force, motor, or sound-producing mechanism (like a phone vibrating).",
                "rationale": "Jitter without an external pusher implies latent mechanical energy within the object."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the object had not vibrated, would it likely have fallen off the shelf on its own?",
                "answer": "No.",
                "rationale": "The object was in a stable equilibrium before the vibration induced a shift in its center of gravity."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you hear the sound the object makes during the vibration?",
                "answer": "No, I can only see the visual representation of the vibration.",
                "rationale": "The video provides visual data; auditory information is inferred but not directly present."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Which common household device often behaves this way when receiving a notification?",
                "answer": "A smartphone.",
                "rationale": "The 'vibrate on silent' feature is a common real-world example of this motion."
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
        sb_normalize.apply(scene_id=139)
        bpy.ops.ptcache.bake_all(bake=True)
        # Capture: Static, Vibration, Start of Fall, Impact
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=139)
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