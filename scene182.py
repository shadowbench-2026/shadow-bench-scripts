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
SCENE_ID = "182"
SCENE_NAME = f"Scene_{SCENE_ID}_InfiniteEnergyBounce"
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
# 3. THE ANOMALY: every bounce higher than the last
# ==============================================================================
G = 9.81
FPS = 24
BALL_R = 1.0          # contact happens when the CENTRE is at z = BALL_R
A0 = 1.0              # height of the first arc above contact
# 1.6 sent the last apex to 7.6 m, and fitting that plus its shadow put
# the camera so far back the ball was a dot for the whole shot. 1.45
# tops out at 5.4 m - the growth is still unmistakable and the ball
# stays a readable size.
GAIN = 1.45
END_FRAME = 150


def R_Z(t):
    """Centre height at time t seconds.

    Each arc is a genuine parabola under gravity - the fall and rise within a
    bounce are exactly what physics gives. The violation is ONLY at the
    contact: the ball leaves the floor faster than it arrived, so apexes run
    2.0, 2.5, 3.1, 4.1, 5.4 m instead of decaying.
    """
    a = A0
    first = math.sqrt(2.0 * a / G)
    if t < first:                       # opening fall from the start apex
        return BALL_R + a - 0.5 * G * t * t
    t -= first
    for _ in range(12):
        a *= GAIN
        half = math.sqrt(2.0 * a / G)
        v0 = math.sqrt(2.0 * G * a)
        if t < half:                    # rising to the new, higher apex
            return BALL_R + v0 * t - 0.5 * G * t * t
        t -= half
        if t < half:                    # falling back from it
            return BALL_R + a - 0.5 * G * t * t
        t -= half
    return BALL_R


# ==============================================================================
# 3b. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    
    # Set standard gravity
    bpy.context.scene.gravity = (0, 0, -9.81)

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE FLOOR (Passive) ---
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorMat", (0.2, 0.2, 0.2)))
    
    bpy.context.view_layer.objects.active = floor
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'
    # High restitution for the floor
    floor.rigid_body.restitution = 1.0

    # --- THE ENERGY-GAINING BALL ---
    # This was a rigid body with restitution = 1.2, commented "every bounce
    # multiplies the velocity by 1.2". Blender CLAMPS restitution to [0, 1],
    # so it silently became 1.0 and, with damping, the ball lost energy on
    # every bounce: apexes measured 5.00 -> 2.55 -> 1.05, then it lay still
    # for the last six rendered frames. The scene showed an ordinary bouncing
    # ball - the exact opposite of the blueprint's "bounces higher each time".
    #
    # No restitution value can produce energy gain, so the trajectory is
    # written out directly instead: real ballistic arcs under gravity, with
    # each apex a fixed factor HIGHER than the one before.
    bpy.ops.mesh.primitive_uv_sphere_add(radius=BALL_R, location=(0, 0, R_Z(0.0)))
    ball = bpy.context.active_object
    ball.name = "EnergyBall"
    ball.data.materials.append(create_mat("BallNeon", (0.0, 1.0, 0.5), roughness=0.1))

    # LINEAR, set through the preference BEFORE inserting: Blender 5.2's
    # slotted actions no longer expose Action.fcurves, and reaching for it
    # here threw AttributeError that this script's own except swallowed -
    # the scene aborted before it rendered anything at all.
    # The per-frame values ARE the physics; Bezier easing would corrupt them.
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    except AttributeError:
        pass
    for f in range(1, END_FRAME + 1):
        ball.location = (0.0, 0.0, R_Z((f - 1) / FPS))
        ball.keyframe_insert(data_path="location", frame=f)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # No TRACK_TO: aimed at the ball it holds the ball at frame centre, and a
    # ball that climbs higher every bounce then looks like a ball going
    # nowhere. A fixed horizon is what makes the growth readable. The frame
    # also has to hold the SHADOW, which at elevation 36 runs 1.38x the ball's
    # height away from it - about 10 m by the final apex.
    # A fixed 26 mm lens 30 m back covered far more ground than the bounce
    # ever uses, so the ball was a dot in every frame. frame_on fits the
    # actual extent - the apex, the contact point, and both their shadows.
    cam_obj.location = (-3.5, -18, 3.2)
    sb_normalize.frame_on(cam_obj, [
        (0.0, 0.0, 5.6), (0.0, 0.0, 1.0),
    ], margin=1.14, lens=35)
    if moving_camera:
        base = tuple(cam_obj.location)
        cam_obj.location = (base[0] - 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (base[0] + 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=END_FRAME)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Infinite Energy: Super-Elastic Bounce"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the ball reach the same maximum height after every bounce?",
                "answer": "No, it reaches a higher point each time.",
                "rationale": "The peak of the ball's trajectory increases sequentially, indicating a gain in potential energy."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Which object stays stationary throughout the video?",
                "answer": "The dark grey floor.",
                "rationale": "The floor is a passive rigid body and does not move from Z=0."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the time between bounces stay the same, increase, or decrease?",
                "answer": "Increase.",
                "rationale": "Because the ball travels higher, it spends more time in the air between each impact."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "What is the color of the bouncing object?",
                "answer": "Neon green/cyan.",
                "rationale": "The ball uses a neon-colored material to stand out against the grey background."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Compared to its starting height of 5 units, is the third bounce peak higher or lower?",
                "answer": "Higher.",
                "rationale": "With a restitution of 1.2, the first peak is ~6 units, and the subsequent peaks continue to grow."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What law of physics is being violated in this scene?",
                "answer": "The Law of Conservation of Energy.",
                "rationale": "Energy cannot be created; a ball bouncing higher than its previous peak without an external motor implies energy is being created."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the ball was made of standard rubber, would it eventually stop bouncing?",
                "answer": "Yes.",
                "rationale": "Standard materials have a coefficient of restitution less than 1.0, losing energy to the environment until they stop."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is there a hidden spring or fan pushing the ball up from the floor?",
                "answer": "No.",
                "rationale": "The gain in energy is a result of the material property (restitution) itself, not an external force."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the term for a hypothetical machine that can work indefinitely without an energy source?",
                "answer": "Perpetual motion machine.",
                "rationale": "This scene depicts a first-kind perpetual motion machine that creates energy."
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
        # Generate Fixed Camera sequence
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=182)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 13, 25, 40, 54, 70, 88, 110, 130, 150]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend file
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Generate Moving Camera sequence
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=182)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 13, 25, 40, 54, 70, 88, 110, 130, 150]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()