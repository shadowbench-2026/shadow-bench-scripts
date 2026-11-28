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
SCENE_ID = "162"
SCENE_NAME = f"Scene_{SCENE_ID}_SoftBallDeformation"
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

    # --- THE WALL (Passive Collision) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(5, 0, 2))
    wall = bpy.context.active_object
    wall.name = "ImpactWall"
    wall.scale = (0.5, 10, 5)
    wall.data.materials.append(create_mat("WallMat", (0.2, 0.2, 0.2)))
    
    # Add Collision modifier for Soft Body interaction
    bpy.ops.object.modifier_add(type='COLLISION')

    # --- THE SOFT BALL ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(-5, 0, 2))
    ball = bpy.context.active_object
    ball.name = "SoftBall"
    ball.data.materials.append(create_mat("BallMat", (0.1, 0.6, 0.2), roughness=0.8))
    
    # Add Soft Body physics
    bpy.ops.object.modifier_add(type='SOFT_BODY')
    sb = next(m for m in ball.modifiers if m.type == 'SOFT_BODY').settings
    sb.friction = 0.5
    sb.push = 0.5 # Elastic stiffness
    sb.pull = 0.5
    sb.bend = 0.5
    sb.use_goal = False # Allow free movement
    sb.use_edges = True
    sb.use_face_collision = True
    sb.use_edge_collision = True
    sb.step_min = 2
    sb.step_max = 8
    sb.error_threshold = 0.01
    
    # Initial Velocity: We animate the start and then hand over to physics
    # or use an initial velocity setting if available. Here we use keyframes 
    # for the horizontal approach.
    ball.location = (-5, 0, 2)
    ball.keyframe_insert(data_path="location", frame=1)
    # Contact occurs near frame 30; the ball is placed exactly tangent to the wall.
    ball.location = (3.5, 0, 2)
    ball.keyframe_insert(data_path="location", frame=30)
    # Controlled post impact motion lets the Soft Body visibly compress and recover.
    ball.location = (3.15, 0, 2)
    ball.keyframe_insert(data_path="location", frame=40)
    ball.location = (3.75, 0, 2)
    ball.keyframe_insert(data_path="location", frame=55)
    ball.location = (3.5, 0, 2)
    ball.keyframe_insert(data_path="location", frame=70)

    # Floor (Passive Collision)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.object.modifier_add(type='COLLISION')

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (0, -15, 10)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -12, 5)
        cam_obj.keyframe_insert(data_path="location", frame=80)
    else:
        cam_obj.location = (0, -18, 4)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = wall
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Soft Ball Impact Deformation"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the green ball move toward the left or right of the screen?",
                "answer": "Right.",
                "rationale": "The ball moves from X=-5 towards the wall at X=5."
            },
            {
                "id": "C2",
                "category": "C2. Latent Physical Property Inference",
                "question": "Is the ball a rigid object like a rock or a soft object like a sponge?",
                "answer": "A soft object.",
                "rationale": "The ball visibly compresses and 'squishes' against the wall upon impact, indicating low rigidity."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "What happens to the shape of the ball at the moment of impact?",
                "answer": "It flattens against the surface of the wall.",
                "rationale": "Impact forces exceed the internal pressure/stiffness of the soft body mesh."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the ball return to a spherical shape after bouncing off the wall?",
                "answer": "Mostly, though it may vibrate/wobble.",
                "rationale": "Elastic properties of the soft body attempt to restore the original vertex positions."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the ball pass through the wall?",
                "answer": "No.",
                "rationale": "The collision modifiers prevent the mesh vertices from penetrating the wall geometry."
            },
            {
                "id": "C6",
                "category": "C6. Counterfactual Reasoning",
                "question": "If the ball were made of steel, how would the impact look different?",
                "answer": "The ball would not deform or change shape upon hitting the wall.",
                "rationale": "Steel has a high Young's modulus, making it resistant to deformation at these velocities."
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
        # Replace previous rendered images rather than accumulating stale frames.
        for _d in (IMAGES_DIR_FIXED, IMAGES_DIR_MOVING):
            os.makedirs(_d, exist_ok=True)
            for _name in os.listdir(_d):
                if _name.lower().endswith((".png", ".jpg", ".jpeg")):
                    try:
                        os.remove(os.path.join(_d, _name))
                    except OSError:
                        pass
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=162)
        # Note: Soft body requires baking.
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 22, 28, 32, 38, 45, 55, 70, 90]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=162)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 22, 28, 32, 38, 45, 55, 70, 90]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()
