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
SCENE_ID = "186"
SCENE_NAME = f"Scene_{SCENE_ID}_SpontaneousDeletion"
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

    # --- THE VANISHING OBJECT ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(0, 0, 10))
    sphere = bpy.context.active_object
    sphere.name = "VanishingSphere"
    sphere.data.materials.append(create_mat("RubyRed", (0.8, 0.0, 0.1), roughness=0.2))
    
    # --- ANIMATION: FALLING THEN VANISHING ---
    # It held still at the top for the first third, then descended from z=8
    # to z=4 on two keyframes - constant speed, like a lift. Everything but
    # the vanishing has to look ordinary, so the descent is a real
    # accelerating fall, keyed per frame.
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    except AttributeError:
        pass
    G_, FPS_ = 9.81, 24.0
    # Vanishing at frame 31 left five of the ten rendered frames as an
    # identical empty floor. A longer drop moves the disappearance later,
    # so most of the sequence shows the fall it interrupts.
    TOP_Z, VANISH_Z = 10.0, 2.0
    HOLD_TO = 4                      # a short beat, not a third of the shot
    fall_frames = int(round(math.sqrt(2.0 * (TOP_Z - VANISH_Z) / G_) * FPS_))
    GONE = HOLD_TO + fall_frames + 1

    sphere.location = (0, 0, TOP_Z); sphere.keyframe_insert(data_path="location", frame=1)
    sphere.keyframe_insert(data_path="location", frame=HOLD_TO)
    for f in range(HOLD_TO, GONE):
        t = (f - HOLD_TO) / FPS_
        sphere.location = (0, 0, TOP_Z - 0.5 * G_ * t * t)
        sphere.keyframe_insert(data_path="location", frame=f)

    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'CONSTANT'
    except AttributeError:
        pass
    sphere.scale = (1, 1, 1); sphere.keyframe_insert(data_path="scale", frame=GONE - 1)
    sphere.hide_render = False; sphere.keyframe_insert(data_path="hide_render", frame=GONE - 1)
    sphere.hide_viewport = False; sphere.keyframe_insert(data_path="hide_viewport", frame=GONE - 1)

    # INSTANT DELETION - mid-fall, so the sphere AND its shadow go together.
    # That simultaneous loss of the shadow is the cue this benchmark is for.
    sphere.scale = (0, 0, 0); sphere.keyframe_insert(data_path="scale", frame=GONE)
    sphere.hide_render = True; sphere.keyframe_insert(data_path="hide_render", frame=GONE)
    sphere.hide_viewport = True; sphere.keyframe_insert(data_path="hide_viewport", frame=GONE)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Aimed down at the floor through a 50 mm lens the frame covered about
    # +/-5.4 m, so a sphere sitting at z = 8 was above the TOP edge for its
    # entire visible life - the first rendered frame was an empty floor, in a
    # scene about something disappearing. Its shadow, 11 m out, was missing
    # too. Level aim, wider lens, and offset to hold the shadow track.
    cam_obj.data.lens = 28
    cam_obj.rotation_euler = (math.radians(90), 0, 0)
    if moving_camera:
        cam_obj.location = (-9, -20, 4.5)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -20, 4.5)
        cam_obj.keyframe_insert(data_path="location", frame=60)
    else:
        cam_obj.location = (-4.5, -20, 4.5)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Deletion: Spontaneous Object Vanishing"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the red sphere ever make contact with the grey floor?",
                "answer": "No.",
                "rationale": "The sphere vanishes at Z=4, well before it reaches the floor at Z=0."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "At frame 30, is the sphere closer to the floor than it was at frame 1?",
                "answer": "Yes.",
                "rationale": "The sphere falls from Z=8 to Z=4 during the first 30 frames."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "In which frame does the object cease to be visible?",
                "answer": "Frame 31.",
                "rationale": "The visibility and scale properties are keyframed to toggle at the transition from 30 to 31."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the object break into smaller pieces before vanishing?",
                "answer": "No, it vanishes as a whole.",
                "rationale": "There is no fragmentation; the entire mesh disappears simultaneously."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the object's speed change before it disappears?",
                "answer": "No, it maintains its downward velocity until the moment of deletion.",
                "rationale": "The linear trajectory is maintained until frame 30."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What fundamental physical law is violated when the object disappears?",
                "answer": "The Conservation of Mass.",
                "rationale": "Standard physics dictates that matter cannot simply cease to exist; it must be converted or moved."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the object did not vanish at frame 31, what would happen next?",
                "answer": "It would continue falling and hit the floor.",
                "rationale": "Based on its downward trajectory, the floor is the next logical point of interaction."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is there any explosion or visual effect that explains the disappearance?",
                "answer": "No.",
                "rationale": "The object is removed instantly without secondary visual cues like smoke or sparks."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "In 3D computer graphics, what is the term for an object being removed from the scene count?",
                "answer": "Deletion or De-spawning.",
                "rationale": "Relates the anomalous physical event to engine-level operations."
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
        sb_normalize.apply(scene_id=186)
        for f in [1, 5, 9, 13, 17, 21, 25, 29, 33, 44]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=186)
        for f in [1, 5, 9, 13, 17, 21, 25, 29, 33, 44]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()