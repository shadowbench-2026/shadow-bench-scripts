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
SCENE_ID = "160"
SCENE_NAME = f"Scene_{SCENE_ID}_CausalSeverDominos"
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

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorWood", (0.4, 0.2, 0.1)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # --- THE DOMINO LINE ---
    num_dominos = 12
    spacing = 0.8
    domino_mat = create_mat("DominoWhite", (0.9, 0.9, 0.9))
    
    for i in range(num_dominos):
        # Position them in a slightly curved line to look more "natural"
        x = i * spacing
        y = math.sin(i * 0.5) * 0.5
        
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, 1.0))
        domino = bpy.context.active_object
        domino.name = f"Domino_{i}"
        domino.scale = (0.2, 0.8, 1.5)
        domino.data.materials.append(domino_mat)
        
        bpy.ops.rigidbody.object_add()
        domino.rigid_body.mass = 0.5
        domino.rigid_body.friction = 0.5
        domino.rigid_body.restitution = 0.1

    # --- THE BAIT (A ball that stops just short) ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(-5, 0, 0.5))
    ball = bpy.context.active_object
    ball.name = "TriggerBall"
    ball.data.materials.append(create_mat("BallRed", (0.8, 0.1, 0.1)))
    
    bpy.ops.rigidbody.object_add()
    ball.rigid_body.kinematic = True
    
    # Animation: Ball rolls toward the first domino but STOPS
    ball.location = (-5, 0, 0.5)
    ball.keyframe_insert(data_path="location", frame=1)
    # Stops just short of the first domino. The domino half width is 0.2 and the ball radius is 0.5, so contact begins at ball center X=-0.7.
    # X=-0.75 leaves a small physical gap while the counterfactual 0.5-unit extension causes contact.
    ball.location = (-0.75, 0, 0.5)
    ball.keyframe_insert(data_path="location", frame=50)
    ball.keyframe_insert(data_path="location", frame=120)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (10, -8, 5)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-2, -10, 3)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (4, -12, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = ball # Focus on the trigger point
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Causal Sever: The Unpushed Domino"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the first domino located to the left or right of the red ball?",
                "answer": "To the right.",
                "rationale": "The ball moves from X=-5 towards the first domino at X=0."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the red ball make contact with the first domino?",
                "answer": "No.",
                "rationale": "The ball stops at X=-0.75. The first domino extends to X=-0.2 and the ball radius is 0.5, so a small gap remains between them."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "What is the state of the dominos at the end of the video?",
                "answer": "They are all still standing.",
                "rationale": "No external force or collision occurs to trigger the fall."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Do any of the dominos disappear during the ball's movement?",
                "answer": "No.",
                "rationale": "All objects maintain their persistence throughout the sequence."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the red ball change size as it approaches the dominos?",
                "answer": "No.",
                "rationale": "The scale of the ball is constant."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why didn't the domino run start?",
                "answer": "The initial causal event (the push) never happened.",
                "rationale": "A chain reaction requires an initial input of energy/momentum which was absent here."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the ball had traveled just 0.5 units further, what would likely have happened?",
                "answer": "The first domino would have fallen, likely starting the chain reaction.",
                "rationale": "A distance of 0.5 units would have resulted in an impact with the first domino."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine if the dominos are glued to the floor?",
                "answer": "No, because they were never tested by a force.",
                "rationale": "Without an impact, we cannot observe if the rigid body constraints would have allowed them to tip."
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
        sb_normalize.apply(scene_id=160)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=160)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()