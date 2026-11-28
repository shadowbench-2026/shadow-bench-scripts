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
SCENE_ID = "183"
SCENE_NAME = f"Scene_{SCENE_ID}_TeleportationInstantChange"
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

def create_mat(name, color, emission_strength=0.0):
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
    
    if emission_strength > 0:
        # Version-safe Emission Color setting
        em_key = "Emission Color" if "Emission Color" in bsdf.inputs else "Emission"
        bsdf.inputs[em_key].default_value = (*color, 1.0)
        
        # In 4.0+, 'Emission Strength' exists. In 3.x, it's often controlled via the color intensity
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs['Emission Strength'].default_value = emission_strength
            
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE FLOOR ---
    # The cube sits at x = -5 with its shadow a further 1.4 m out, which put
    # it right on the rim of a size-20 plane - the opening frame had the
    # shadow half off the edge of the world.
    bpy.ops.mesh.primitive_plane_add(size=32, location=(-2, -2, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("GridFloor", (0.1, 0.1, 0.1)))

    # --- THE TELEPORTING OBJECT ---
    # Was a Suzanne monkey head with emission_strength=5.0. Two problems:
    # the emission overrode the palette entirely (the body rendered as a
    # glowing pink blob no matter what colour it was assigned, because
    # apply_roles sets Base Color and emission sits on top of it), and a
    # self-lit object is wrong in a shadow benchmark - it ignores the key
    # light, so its shading carries no information about where the light is.
    # A plain cube also throws a shadow you can actually read; Suzanne's
    # silhouette turns into visual noise on the floor.
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(-5, 0, 1))
    mover = bpy.context.active_object
    mover.name = "Teleporter"
    mover.data.materials.append(create_mat("ElectricPurple", (0.5, 0.0, 1.0)))

    # --- ANIMATION: THE INSTANT JUMP ---
    # CONSTANT interpolation, set through the preference before inserting:
    # Blender 5.x layered actions do not expose the legacy fcurves the
    # original wanted, and it simply gave up, leaving default easing. The
    # anomaly is that the position changes with NO travel in between, so any
    # interpolation at all is the thing that must not happen.
    # The cube TRAVELS, and the teleport interrupts that travel.
    #
    # It used to sit still at x = -5 for thirty frames and still at x = +5 for
    # thirty more, so ten rendered frames contained exactly two distinct
    # pictures. Worse, a body that is stationary, then stationary somewhere
    # else, is weak evidence: it could just have been moved between shots.
    # Sliding steadily and then jumping makes the violation a DISCONTINUITY
    # in an otherwise ordinary motion - every frame differs, and the jump is
    # far larger than any step before or after it.
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    except AttributeError:
        pass
    JUMP_F = 31
    for f in range(1, 61):
        if f < JUMP_F:
            x = -7.0 + (f - 1) / float(JUMP_F - 2) * 4.0      # -7 -> -3
        else:
            x = 3.0 + (f - JUMP_F) / float(60 - JUMP_F) * 4.0  # +3 -> +7
        mover.location = (x, 0, 1)
        mover.keyframe_insert(data_path="location", frame=f)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # The object jumps between x = -5 and x = +5 and its shadow sits a further
    # 1.4 m out, so the frame has to hold roughly x = -8 .. +7. At the default
    # 50 mm from 15 m away it held +/-5.4 m, and the body at x = -5 was cut in
    # half by the left edge of frame.
    cam_obj.location = (0, -20, 4.0)
    sb_normalize.frame_on(cam_obj, [
        (-7.0, 0.0, 1.0), (7.0, 0.0, 1.0),
    ], margin=1.20, lens=30)
    if moving_camera:
        base = tuple(cam_obj.location)
        cam_obj.location = (base[0] - 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (base[0] + 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=60)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Teleportation: Instant Position Change"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the purple object slide across the floor to reach the right side?",
                "answer": "No, it changes position instantly.",
                "rationale": "There are no intermediate positions rendered; the object is at X=-5 and then immediately at X=5."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "At frame 15, which side of the center is the object on?",
                "answer": "Left side.",
                "rationale": "The teleportation occurs at frame 31; prior to that, it is at X=-5."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "In which specific frame does the object appear at the new location for the first time?",
                "answer": "Frame 31.",
                "rationale": "The animation is set to change coordinates between frame 30 and 31."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the object's appearance change after the jump?",
                "answer": "No, it remains a purple monkey head.",
                "rationale": "The mesh and material remain consistent despite the position jump."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "How many units along the X-axis did the object jump?",
                "answer": "10 units.",
                "rationale": "The displacement is from -5 to +5."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What physical law is violated in this scene?",
                "answer": "The law of continuous motion (Spacetime continuity).",
                "rationale": "Physical objects cannot move between two points without passing through the space in between."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the motion were continuous, what would you see at frame 30.5?",
                "answer": "The object would be at the center (X=0).",
                "rationale": "Continuous interpolation would place the object halfway at the temporal midpoint."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is there a portal or visual effect used to explain the movement?",
                "answer": "No, the transition is completely instantaneous and visual-free.",
                "rationale": "The jump occurs without secondary visual cues like portals or flashes."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the term for this type of movement in quantum physics?",
                "answer": "Quantum tunneling or non-locality (metaphorically).",
                "rationale": "Relates the macroscopic anomaly to theoretical subatomic behaviors."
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
        sb_normalize.apply(scene_id=183)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=183)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()