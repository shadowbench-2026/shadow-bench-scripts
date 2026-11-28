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
SCENE_ID = "156"
SCENE_NAME = f"Scene_{SCENE_ID}_TheMagnetNonContact"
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
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE "MAGNET" (Metallic Cube) ---
    bpy.ops.mesh.primitive_cube_add(size=2, location=(4, 4, 1))
    magnet = bpy.context.active_object
    magnet.name = "MagnetCube"
    magnet.data.materials.append(create_mat("BrushedSteel", (0.5, 0.5, 0.52), roughness=0.2, metallic=1.0))
    bpy.ops.rigidbody.object_add(); magnet.rigid_body.type = 'PASSIVE'

    # --- THE OBJECT (Steel Ball) ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(-8, 0, 0.5))
    ball = bpy.context.active_object
    ball.name = "MagneticBall"
    ball.data.materials.append(create_mat("BallMat", (0.1, 0.1, 0.1), roughness=0.3, metallic=0.8))
    
    bpy.ops.rigidbody.object_add()
    ball.rigid_body.mass = 1.0
    
    # --- ANIMATION: CURVED PATH (Magnetism) ---
    # We use a kinematic trajectory to simulate the "pull" without contact
    ball.rigid_body.kinematic = True
    
    # Path: Starts straight, then curves toward the magnet at (4,4)
    path_points = [
        (-8, 0, 0.5),  # Frame 1
        (-4, 0, 0.5),  # Frame 20
        (0, 0.5, 0.5), # Frame 40 (Starts curving)
        (2.5, 2.5, 0.5),# Frame 60 (Drawn in)
        (3.5, 3.5, 0.5) # Frame 80 (Hits magnet or comes very close)
    ]
    
    frames = [1, 20, 40, 60, 80]
    for f, pos in zip(frames, path_points):
        ball.location = pos
        ball.keyframe_insert(data_path="location", frame=f)

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("Floor", (0.8, 0.8, 0.8)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (0, -15, 12)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (-2, -18, 10)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Magnet (Curved Path)"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the floor moving beneath the ball?",
                "answer": "No.",
                "rationale": "The floor is a stationary reference frame; only the ball changes position."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the ball touch the metallic cube before its path starts to curve?",
                "answer": "No.",
                "rationale": "The curvature begins while there is still a significant distance (gap) between the ball and the cube."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the ball move in a straight line for the entire duration of the video?",
                "answer": "No, it curves toward the large cube.",
                "rationale": "The trajectory deviates from a linear path starting around frame 30-40."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the ball change its shape or color as it approaches the cube?",
                "answer": "No.",
                "rationale": "The object's visual properties are consistent throughout the motion."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the ball slow down as it gets closer to the cube?",
                "answer": "No, it typically accelerates toward it.",
                "rationale": "Magnetic attraction increases with proximity, resulting in acceleration."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What invisible force is likely acting on the ball?",
                "answer": "Magnetism (or an attractive force field).",
                "rationale": "Non-contact deviation toward a metallic object is a hallmark of magnetic interaction."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the ball were made of plastic, would you expect it to curve toward the cube in this way?",
                "answer": "No.",
                "rationale": "Plastic is non-ferrous and generally unaffected by permanent magnets."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you see the magnetic field lines in the video?",
                "answer": "No.",
                "rationale": "Magnetic fields are invisible; their presence must be inferred from the ball's motion."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What physical law describes the force between two magnetic objects based on distance?",
                "answer": "The Inverse Square Law.",
                "rationale": "The strength of magnetic or electric fields decreases by the square of the distance between objects."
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
        sb_normalize.apply(scene_id=156)
        for f in [1, 11, 21, 31, 41, 50, 60, 70, 80, 90]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=156)
        for f in [1, 11, 21, 31, 41, 50, 60, 70, 80, 90]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()