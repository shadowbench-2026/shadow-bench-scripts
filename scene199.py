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
SCENE_ID = "199"
SCENE_NAME = f"Scene_{SCENE_ID}_InvisibleCollisionAnomaly"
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

    # --- THE FLOOR ---
    # The ball runs out to x = -8 and its shadow a further 1.4 m beyond, so a
    # +/-10 m plane left the ball balanced on the rim with its shadow hanging
    # off the edge at both ends of the bounce.
    bpy.ops.mesh.primitive_plane_add(size=34, location=(-5, -3, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorGrey", (0.2, 0.2, 0.2)))
    bpy.context.view_layer.objects.active = floor
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'

    # --- THE INVISIBLE WALL ---
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 5))
    inv_wall = bpy.context.active_object
    inv_wall.name = "InvisibleWall"
    inv_wall.rotation_euler[0] = math.radians(90)
    
    # Physics and Visibility
    inv_wall.hide_render = True
    inv_wall.hide_viewport = False
    bpy.context.view_layer.objects.active = inv_wall
    bpy.ops.rigidbody.object_add()
    inv_wall.rigid_body.type = 'PASSIVE'
    inv_wall.rigid_body.restitution = 1.0
    inv_wall.hide_viewport = True

    # --- THE COLLIDING BALL ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(-8, 0, 1))
    ball = bpy.context.active_object
    ball.name = "BouncingBall"
    ball.data.materials.append(create_mat("RubberRed", (0.8, 0.1, 0.1)))
    
    # NO rigid body on the ball. A keyframed location overrides the solver
    # completely, so the previous version - which keyed the ball from x = -8
    # straight to x = +8 - sent it clean THROUGH the invisible wall and out
    # the far side. The comment claimed this "preserved the intended
    # collision motion"; it removed it. The scene is called Invisible
    # Collision and contained no collision at all.
    #
    # The rebound is therefore written out: in at constant speed, reverse at
    # the barrier plane, back out at the same speed. Perfectly elastic, which
    # is what restitution 1.0 was asking for, and the ball's SHADOW reverses
    # with it - the cue that something is there.
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    except AttributeError:
        pass
    START_X, WALL_X, BALL_R = -8.0, 0.0, 1.0
    TURN_F, END_F = 30, 60
    contact_x = WALL_X - BALL_R          # where the surfaces would touch
    for f in range(1, END_F + 1):
        if f <= TURN_F:
            u = (f - 1) / float(TURN_F - 1)
            x = START_X + (contact_x - START_X) * u
        else:
            u = (f - TURN_F) / float(END_F - TURN_F)
            x = contact_x + (START_X - contact_x) * u
        ball.location = (x, 0.0, BALL_R)
        ball.keyframe_insert(data_path="location", frame=f)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    # Framed on the ball's whole run in and back out, plus the barrier plane
    # it turns at, so the reversal happens inside the picture rather than at
    # the edge of it.
    cam_obj.location = (-4, -22, 4)
    sb_normalize.frame_on(cam_obj, [
        (-9.0, 0.0, 1.0), (1.0, 0.0, 1.0),
        (0.0, 0.0, 4.0),
    ], margin=1.28, lens=34)  # the ball has radius; points alone clip its shadow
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
        "meta_info": {"scene_id": SCENE_ID, "title": "Invisible Collision: Mid-air Bounce"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "In which direction is the ball initially moving?",
                "answer": "Along the positive X-axis (from left to right).",
                "rationale": "The initial velocity is set to (12, 0, 0), moving the ball toward the center."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the ball hit a visible object when it reverses direction?",
                "answer": "No, it appears to bounce off thin air.",
                "rationale": "The wall collider is hidden from the render, leaving no visual explanation for the bounce."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the ball's speed change after the collision?",
                "answer": "No, it maintains the same speed in the opposite direction.",
                "rationale": "Perfect restitution (1.0) means kinetic energy is conserved during the impact."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Is the ball the same color before and after the bounce?",
                "answer": "Yes, it stays red.",
                "rationale": "No material changes are keyframed during the interaction."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "At what horizontal position (X) does the collision occur?",
                "answer": "At the center of the frame (X=0).",
                "rationale": "The invisible wall is placed at the origin of the X-axis."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What physical anomaly is occurring in this scene?",
                "answer": "An invisible collision or phantom barrier.",
                "rationale": "A rigid-body response is triggered without a corresponding visual mesh."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the ball were made of clay, would it bounce back with the same speed?",
                "answer": "No, it would likely lose its energy and stick to the invisible wall or fall straight down.",
                "rationale": "Clay has low restitution, meaning it absorbs energy rather than reflecting it."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can we determine the size of the invisible object just by the ball's bounce?",
                "answer": "We can determine its position and orientation, but not its total dimensions.",
                "rationale": "The ball only samples a single point of the hidden surface's geometry."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the physical term for a collision where no kinetic energy is lost?",
                "answer": "A perfectly elastic collision.",
                "rationale": "The restitution of 1.0 simulates an ideal elastic interaction."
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
        sb_normalize.apply(scene_id=199)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        # Render the same 10 samples with the animated camera.
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=199)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()
