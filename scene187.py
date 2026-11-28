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
SCENE_ID = "187"
SCENE_NAME = f"Scene_{SCENE_ID}_ActionAtDistance"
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

    # Floor
    # The ball finishes its run at x = 10, which is exactly the edge of a
    # size-20 plane, so it ended up teetering on the rim with its shadow
    # falling off into space. The receiver has to outlast the motion.
    bpy.ops.mesh.primitive_plane_add(size=34, location=(3, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorGrey", (0.2, 0.2, 0.2)))

    # --- THE "WAND" (The non-touching driver) ---
    bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=4, location=(-4, 0, 1))
    wand = bpy.context.active_object
    wand.name = "Wand"
    wand.rotation_euler[1] = math.radians(90)
    wand.data.materials.append(create_mat("WandBlack", (0.05, 0.05, 0.05)))

    # --- THE RESPONDING OBJECT (The ball) ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(0, 0, 1))
    ball = bpy.context.active_object
    ball.name = "MagicBall"
    ball.data.materials.append(create_mat("GoldMat", (1.0, 0.8, 0.1), roughness=0.1))
    
    # --- ANIMATION: SYNCED MOTION WITHOUT CONTACT ---
    # Wand approaches but stops 2 units away
    # Ball begins moving as if pushed, but gap remains constant
    for f in range(1, 81):
        # Wand movement
        w_x = -4 + (f/80 * 10)
        wand.location = (w_x, 0, 1)
        wand.keyframe_insert(data_path="location", frame=f)
        
        # Ball movement - perfectly synced to stay 2 units ahead of wand tip
        # Wand tip is at w_x + 2 (since depth is 4 and rotation is 90)
        # We want ball center to stay at wand_tip + 2.0
        b_x = w_x + 2 + 2.0 
        ball.location = (b_x, 0, 1)
        ball.keyframe_insert(data_path="location", frame=f)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # The wand and ball really do travel 10 m here - but TRACK_TO was aimed
    # at the BALL, which held it at the centre of frame for the whole shot.
    # The result was a ball that looked bolted in place while the floor slid
    # around underneath it, which is the opposite of "the ball moves".
    # Framed instead on the whole run of both bodies, shadows included.
    cam_obj.location = (3, -20, 6)
    sb_normalize.frame_on(cam_obj, [
        (-4.0, 0.0, 1.0), (6.0, 0.0, 1.0),    # wand, start and end
        (0.0, 0.0, 1.0), (10.0, 0.0, 1.0),    # ball, start and end
    ], margin=1.32)   # the bodies have radius; points alone sit too tight
    if moving_camera:
        base = tuple(cam_obj.location)
        cam_obj.location = (base[0] - 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (base[0] + 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=80)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Action at a Distance: Ghost Force"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the black rod ever touch the golden sphere?",
                "answer": "No, it maintains a constant distance from it.",
                "rationale": "The animation is keyframed so that the tip of the rod and the edge of the sphere never intersect."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the ball moving in the same direction as the rod?",
                "answer": "Yes.",
                "rationale": "Both objects are moving along the positive X-axis in synchronization."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "When the rod stops moving, what does the ball do?",
                "answer": "It also stops moving.",
                "rationale": "The trajectories are perfectly coupled; velocity changes for one are mirrored by the other."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Is there a string or visible tether connecting the two objects?",
                "answer": "No.",
                "rationale": "There are no rendered meshes or lines between the rod and the sphere."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Approximately how many units of space remain between the rod and the ball during movement?",
                "answer": "2 units.",
                "rationale": "The script maintains a constant offset between the wand tip and the ball center."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What is anomalous about the ball's movement?",
                "answer": "It moves without a visible applied force or contact.",
                "rationale": "Newton's laws require a force for acceleration; without contact, magnetism or gravity would be the only 'standard' reasons, but the movement here is too specific for those."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the rod moved backward, what would you expect the ball to do in this specific 'magic' setup?",
                "answer": "It would likely move backward as well to maintain the distance.",
                "rationale": "The scene demonstrates a coupling of position rather than a standard physical interaction."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is the ball moving because of wind?",
                "answer": "Unlikely, as it moves in perfect sync with the rod's specific start and stop times.",
                "rationale": "The correlation between the rod and ball is too precise to be environmental noise like wind."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What famous physicist famously called non-contact quantum effects 'spooky action at a distance'?",
                "answer": "Albert Einstein.",
                "rationale": "Relates the visual anomaly to the historical context of non-local physics."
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
        sb_normalize.apply(scene_id=187)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=187)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()