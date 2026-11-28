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
SCENE_ID = "185"
SCENE_NAME = f"Scene_{SCENE_ID}_SpontaneousCreation"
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
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE STAGE ---
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorGrey", (0.2, 0.2, 0.2)))

    # --- THE CREATED OBJECT ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(0, 0, 5))
    sphere = bpy.context.active_object
    sphere.name = "CreatedSphere"
    sphere.data.materials.append(create_mat("GoldMat", (1.0, 0.8, 0.1), roughness=0.1))
    
    # --- ANIMATION: SPONTANEOUS APPEARANCE ---
    # We use both Visibility (for render) and Scale to ensure a clean appearance
    
    # Frame 1-30: Invisible and scale 0
    sphere.scale = (0, 0, 0); sphere.keyframe_insert(data_path="scale", frame=1)
    sphere.scale = (0, 0, 0); sphere.keyframe_insert(data_path="scale", frame=9)
    sphere.hide_render = True; sphere.keyframe_insert(data_path="hide_render", frame=9)
    sphere.hide_viewport = True; sphere.keyframe_insert(data_path="hide_viewport", frame=9)

    # Frame 31: Instant appearance
    sphere.scale = (1, 1, 1); sphere.keyframe_insert(data_path="scale", frame=10)
    sphere.hide_render = False; sphere.keyframe_insert(data_path="hide_render", frame=10)
    sphere.hide_viewport = False; sphere.keyframe_insert(data_path="hide_viewport", frame=10)

    # Set interpolation to constant for the jump
    # Blender 5.x layered actions do not expose legacy fcurves here.

    # Frame 31 onward: falls to the floor.
    # Two keys 29 frames apart interpolate at CONSTANT SPEED - the sphere
    # descended like a lift. Everything except the appearance itself has to
    # look ordinary, or there is no anomaly to single out, so the drop is
    # keyed per frame as a real accelerating fall: 4 m takes sqrt(2*4/9.81)
    # = 0.90 s, i.e. 22 frames.
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    except AttributeError:
        pass
    G_, FPS_ = 9.81, 24.0
    DROP_TOP, REST_Z = 5.0, 1.0
    land = 10 + int(round(math.sqrt(2.0 * (DROP_TOP - REST_Z) / G_) * FPS_))
    for f in range(10, land + 1):
        t = (f - 10) / FPS_
        sphere.location = (0, 0, max(REST_Z, DROP_TOP - 0.5 * G_ * t * t))
        sphere.keyframe_insert(data_path="location", frame=f)
    sphere.location = (0, 0, REST_Z)
    sphere.keyframe_insert(data_path="location", frame=60)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Aimed at the floor's centre through a 50 mm lens, the frame held about
    # +/-5.4 m. The sphere appears at z = 5, which put it through the TOP
    # edge, and its shadow lands 1.38*5 = 6.9 m out, which put that through
    # the LEFT edge. Both halves of the evidence were outside the picture.
    cam_obj.data.lens = 28
    cam_obj.rotation_euler = (math.radians(90), 0, 0)
    if moving_camera:
        cam_obj.location = (-7, -17, 4.0)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (1, -17, 4.0)
        cam_obj.keyframe_insert(data_path="location", frame=60)
    else:
        cam_obj.location = (-2.5, -17, 4.0)
    # (The TRACK_TO constraint that used to be here is gone on purpose - see
    # the framing note above.)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Creation: Spontaneous Object Appearance"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the golden sphere visible at the very beginning of the video?",
                "answer": "No.",
                "rationale": "The object is hidden from the render and scaled to zero until frame 31."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Where does the object first appear in the scene?",
                "answer": "In mid-air, above the floor.",
                "rationale": "The initial appearance location is Z=5, which is 5 units above the floor plane."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the object enter the frame from the top or sides, or does it pop into existence?",
                "answer": "It pops into existence (appears from thin air).",
                "rationale": "There is no continuous motion into the frame; the object's presence is a binary change between frame 30 and 31."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Is the object that appears the same one that eventually lands on the floor?",
                "answer": "Yes.",
                "rationale": "The sphere maintains its golden material and shape once it is created."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "How many seconds (assuming 30fps) does the scene stay empty before the object appears?",
                "answer": "1 second.",
                "rationale": "The appearance happens at frame 31."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What fundamental law of matter is violated here?",
                "answer": "The Conservation of Mass (Matter cannot be created or destroyed).",
                "rationale": "The spontaneous appearance of mass without a source violates standard physics."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the object was dropped from a height of 10 instead of 5, would it appear sooner or later?",
                "answer": "Neither; the timing of appearance is independent of its location.",
                "rationale": "The creation is a keyframed temporal event, not a result of travel time."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is there a portal, flash of light, or smoke accompanying the appearance?",
                "answer": "No.",
                "rationale": "The object appears instantly without any secondary visual effects or 'logical' explanations."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the magic term often used for making things appear out of nowhere?",
                "answer": "Conjuring or Manifestation.",
                "rationale": "Relates the anomalous physical event to cultural concepts of magic or advanced technology."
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
        sb_normalize.apply(scene_id=185)
        for f in [1, 6, 10, 14, 18, 22, 26, 30, 38, 50]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=185)
        for f in [1, 6, 10, 14, 18, 22, 26, 30, 38, 50]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()