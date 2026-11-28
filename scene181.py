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
SCENE_ID = "181"
SCENE_NAME = f"Scene_{SCENE_ID}_AntiGravityInversion"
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
    
    # --- RIGID BODY WORLD SETUP ---
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    
    # Gravity points UP - that is the whole anomaly (blueprint: "Ball falls UP").
    # Its MAGNITUDE is reduced, though: at 9.81 the ball crossed the 12.5 m to
    # the ceiling in 38 frames, so frames 45-100 were an identical still of a
    # ball parked against the ceiling - more than half the sequence dead.
    # 1.6 m/s^2 still got the ball to the ceiling by frame 68, leaving the
    # last three rendered frames identical, while the first three barely
    # differed because it was still accelerating from rest. 0.85 m/s^2
    # puts the arrival at ~frame 95, so all ten frames differ.
    bpy.context.scene.gravity = (0, 0, 0.85)

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE CEILING (Passive) ---
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 9))
    ceiling = bpy.context.active_object
    ceiling.name = "Ceiling"
    ceiling.data.materials.append(create_mat("CeilingMat", (0.2, 0.2, 0.2)))
    
    bpy.context.view_layer.objects.active = ceiling
    bpy.ops.rigidbody.object_add()
    ceiling.rigid_body.type = 'PASSIVE'
    # A 40x40 plane 15 m up sits directly between the key sun and everything
    # below it, so the ball and its shadow went black the moment the camera
    # tilted up. The ceiling still STOPS the ball and still reads as "up";
    # it just no longer swallows the light.
    ceiling.visible_shadow = False

    # --- THE GROUND (Visual Reference) ---
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "Ground"
    ground.data.materials.append(create_mat("GroundMat", (0.5, 0.5, 0.5)))

    # --- THE ANTI-GRAVITY BALL ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(0, 0, 1.5))
    ball = bpy.context.active_object
    ball.name = "AntiGravityBall"
    ball.data.materials.append(create_mat("BallRed", (0.8, 0.1, 0.1)))
    
    bpy.context.view_layer.objects.active = ball
    bpy.ops.rigidbody.object_add()
    ball.rigid_body.mass = 1.0
    ball.rigid_body.restitution = 0.8

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # NO track-to constraint. It was aimed at the ball, which kept the ball
    # pinned to the centre of frame for the whole shot - so a ball falling
    # UPWARD looked like a ball sitting still while the room slid past it.
    # The rise is the entire point, and it is only visible against a fixed
    # horizon. The camera is aimed level instead, framing ground to ceiling.
    # The shadow is the evidence, so the frame is built around WHERE THE
    # SHADOW GOES, not around the ball. The key sun sits at elevation 36 and
    # azimuth 55, so a ball at height h throws its shadow h/tan(36) = 1.38h
    # away, toward -x and -y. Climbing to 8 m walks the shadow about 11 m
    # left and 8 m toward camera. Aimed at the ball alone, the shadow left
    # frame by mid-shot and the scene lost the only cue that matters.
    cam_obj.data.lens = 30
    cam_obj.rotation_euler = (math.radians(90), 0, 0)
    if moving_camera:
        # The moving variant still translates for parallax, but keeps the
        # same level aim, so the climb stays readable.
        cam_obj.location = (-11, -26, 5.5)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (3, -26, 5.5)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (-4, -26, 5.5)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Anti-Gravity: Upward Falling Ball"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "In which direction does the red ball move relative to the ground?",
                "answer": "Away from the ground (Upward).",
                "rationale": "The ball moves from Z=1.5 toward Z=15."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Which surface does the ball hit: the light grey one or the dark grey one?",
                "answer": "The dark grey one.",
                "rationale": "The dark grey ceiling is at the destination altitude (Z=15)."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the ball's velocity appear constant or accelerating?",
                "answer": "Accelerating.",
                "rationale": "The ball is under constant force from the inverted gravity field."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the ball shatter upon hitting the ceiling?",
                "answer": "No.",
                "rationale": "The ball persists as a single rigid body throughout the interaction."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Is the ball further from the camera at the start or end of the video?",
                "answer": "At the start.",
                "rationale": "Based on the fixed camera position, the ball moves closer to the camera's height as it rises."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What fundamental physical constant seems to be reversed in this scene?",
                "answer": "Gravity.",
                "rationale": "The object falls toward the sky, indicating a reversal of the standard gravitational vector."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the gravity were normal, would the ball hit the ceiling?",
                "answer": "No.",
                "rationale": "Normal gravity would pull the ball down to the ground."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is there any visible propulsion system on the ball?",
                "answer": "No.",
                "rationale": "There are no rockets or propellers; the motion is environmental."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Which direction is 'Down' in this simulated universe?",
                "answer": "Toward the top of the screen.",
                "rationale": "Functionally, gravity defines 'down'; here, gravity pulls toward the ceiling."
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
        # Generate Fixed sequence
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=181)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend file
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Generate Moving sequence
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=181)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()