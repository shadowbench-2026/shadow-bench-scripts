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
OUTPUT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "122"
SCENE_NAME = f"Scene_{SCENE_ID}_TheShellGame"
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

def create_mat(name, color, alpha=1.0, roughness=0.5):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    if alpha < 1.0:
        mat.blend_method = 'BLEND'
        bsdf.inputs['Alpha'].default_value = alpha
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -10, 15))
    sun = bpy.context.active_object
    sun.data.energy = 4.0

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Table"
    floor.data.materials.append(create_mat("TableMat", (0.1, 0.1, 0.1))) # Dark table to contrast cups

    # --- THE OBJECTS ---
    # The Ball (The target)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(0, 0, 0.3))
    ball = bpy.context.active_object
    ball.name = "Ball"
    ball.data.materials.append(create_mat("BallRed", (0.9, 0.1, 0.1)))

    # The Cups (Occluders)
    cups = []
    positions = [(-3, 0), (0, 0), (3, 0)] # Left, Center, Right
    colors = [(0.8, 0.8, 0.2), (0.2, 0.8, 0.2), (0.2, 0.2, 0.8)] # Distinct colors initially helps, but typically shell game cups are identical. Let's make them Identical Blue.
    cup_color = (0.05, 0.3, 0.8)

    for i, pos in enumerate(positions):
        # Create Cup (Cylinder with open bottom)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.8, depth=2, location=(pos[0], pos[1], 1.0))
        cup = bpy.context.active_object
        cup.name = f"Cup_{i}" # 0=Left, 1=Center, 2=Right
        
        # Hollow it out
        bpy.ops.object.modifier_add(type='SOLIDIFY')
        cup.modifiers["Solidify"].thickness = 0.1
        cup.data.materials.append(create_mat("CupMat", cup_color))
        cups.append(cup)

    # --- ANIMATION SEQUENCE ---
    # Initial State: Cups are lifted to show the ball is under the CENTER cup (Cup_1)
    
    # Frame 1-20: Cups hover above table (Reveal)
    for cup in cups:
        cup.location.z = 1.5
        cup.keyframe_insert(data_path="location", frame=1)
        cup.location.z = 1.5
        cup.keyframe_insert(data_path="location", frame=20)
    
    # Frame 30: Cups lower (Cover the ball)
    for cup in cups:
        cup.location.z = 1.0 # Touches table (depth 2 means center is at 1.0)
        cup.keyframe_insert(data_path="location", frame=30)
    
    # PARENTING LOGIC SIMULATION
    # The ball is under Cup_1 (Center) at start. It must follow Cup_1.
    # Since we aren't using rigid body physics for complex shuffling, we will manually animate the ball 
    # to perfectly match Cup_1's X,Y coordinates while hidden.
    
    target_cup = cups[1] # The Center Cup

    # --- SWAP 1: Center (Cup_1) swaps with Left (Cup_0) ---
    # Time: 40 -> 70
    c_left = cups[0]
    c_center = cups[1] # Holding ball
    
    # Keyframe start of swap
    c_left.keyframe_insert(data_path="location", frame=40)
    c_center.keyframe_insert(data_path="location", frame=40)
    
    # Midpoint (Arc motion to look natural)
    c_left.location = (-1.5, 1.5, 1.0)
    c_left.keyframe_insert(data_path="location", frame=55)
    c_center.location = (-1.5, -1.5, 1.0)
    c_center.keyframe_insert(data_path="location", frame=55)

    # End of swap
    c_left.location = (0, 0, 1.0) # Left moves to Center
    c_left.keyframe_insert(data_path="location", frame=70)
    c_center.location = (-3, 0, 1.0) # Center moves to Left (Ball is here now)
    c_center.keyframe_insert(data_path="location", frame=70)

    # --- SWAP 2: New Center (Cup_0) swaps with Right (Cup_2) ---
    # (Just a distractor move, ball stays on Left)
    # Time: 80 -> 110
    c_new_center = cups[0] # The one that moved to center
    c_right = cups[2]

    c_new_center.keyframe_insert(data_path="location", frame=80)
    c_right.keyframe_insert(data_path="location", frame=80)

    c_new_center.location = (3, 0, 1.0)
    c_new_center.keyframe_insert(data_path="location", frame=110)
    c_right.location = (0, 0, 1.0)
    c_right.keyframe_insert(data_path="location", frame=110)

    # --- SYNC BALL ---
    # Ball is under c_center (original Cup_1). 
    # It starts at (0,0). Moves to (-3,0) during Swap 1. Stays there during Swap 2.
    
    ball.location = (0, 0, 0.3)
    ball.keyframe_insert(data_path="location", frame=30) # Hidden

    # Follow Swap 1
    ball.location = (-3, 0, 0.3)
    ball.keyframe_insert(data_path="location", frame=70) 

    # Stay put during Swap 2
    ball.location = (-3, 0, 0.3)
    ball.keyframe_insert(data_path="location", frame=120)

    # Reveal at end (Frame 115) - Lift the cup with the ball
    c_center.location.z = 1.0
    c_center.keyframe_insert(data_path="location", frame=110)
    c_center.location.z = 2.0
    c_center.keyframe_insert(data_path="location", frame=120)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Position: High angle front view
    if moving_camera:
        cam_obj.location = (0, -12, 10)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (2, -10, 8) # Slight push in
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -12, 9)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Shell Game - Tracking"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "At the start of the video, is the ball located under the left, right, or center cup?",
                "answer": "Center.",
                "rationale": "At frame 1, the ball is visible directly beneath the middle cup before they are lowered."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "After the first swap, which position (left, center, right) does the cup containing the ball occupy?",
                "answer": "Left.",
                "rationale": "The center cup (containing the ball) swapped with the left cup, ending up at x=-3."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "How many distinct swapping movements occurred in the sequence?",
                "answer": "Two.",
                "rationale": "First swap: Center <-> Left. Second swap: Center <-> Right."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Is the ball revealed at the end the same ball shown at the beginning?",
                "answer": "Yes.",
                "rationale": "No object substitution occurred; the ball maintained continuous existence under the occluder."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Do the cups change size or shape while they are moving?",
                "answer": "No.",
                "rationale": "The cups are rigid bodies with fixed scale factors throughout the animation."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why does the ball move along with the cup?",
                "answer": "It is trapped inside.",
                "rationale": "The physical boundary of the cup pushes the ball along with it (or friction/containment implies movement)."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the center cup had not been lowered at frame 30, would the ball have moved to the left?",
                "answer": "No.",
                "rationale": "If the cup were not lowered, it would not encase the ball, and thus moving the cup would leave the ball stationary at the center."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Between frames 40 and 110, can you see the ball?",
                "answer": "No.",
                "rationale": "The ball is fully occluded by the opaque cup material. Its location is known only through tracking inference, not visual perception."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is this game of hiding a ball under swapping cups commonly called?",
                "answer": "The Shell Game.",
                "rationale": "Cultural knowledge identifies this specific setup as the Shell Game or Thimblerig."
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
        # 1. Render Fixed Camera
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=122)
        bpy.context.scene.frame_set(1)
        # Capture critical moments: Start, Occlusion, Mid-Swap, End
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=122)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # 3. Save
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
        
    except Exception as e:
        import traceback
        traceback.print_exc()