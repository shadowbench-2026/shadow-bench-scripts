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
SCENE_ID = "171"
SCENE_NAME = f"Scene_{SCENE_ID}_SpringinessSlinkyStairs"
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

def create_mat(name, color, metallic=0.8, roughness=0.2):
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
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE STAIRS ---
    stair_mat = create_mat("StairWood", (0.3, 0.15, 0.05), metallic=0, roughness=0.8)
    for i in range(5):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(i*1.0, 0, -i*0.5))
        stair = bpy.context.active_object
        stair.scale = (1.2, 4, 0.5)
        stair.data.materials.append(stair_mat)
        
    # --- THE SLINKY (Animated to simulate spring physics) ---
    # We use a torus with keyframed deformation to mimic the 'walking' slinky
    bpy.ops.mesh.primitive_torus_add(align='WORLD', location=(0, 0, 0.6), 
                                   major_radius=0.4, minor_radius=0.05)
    slinky = bpy.context.active_object
    slinky.name = "Slinky"
    slinky.data.materials.append(create_mat("MetalChrome", (0.8, 0.8, 0.8)))

    # Simple animation path: Flip from step to step
    # Frame 1: Step 0
    slinky.location = (0, 0, 0.4); slinky.keyframe_insert(data_path="location", frame=1)
    slinky.rotation_euler = (0, 0, 0); slinky.keyframe_insert(data_path="rotation_euler", frame=1)
    
    # Frame 30: Mid-air flip to Step 1
    slinky.location = (0.5, 0, 0.8); slinky.keyframe_insert(data_path="location", frame=20)
    slinky.rotation_euler = (0, math.pi, 0); slinky.keyframe_insert(data_path="rotation_euler", frame=30)
    slinky.location = (1.0, 0, -0.1); slinky.keyframe_insert(data_path="location", frame=30)
    
    # Frame 60: Flip to Step 2
    slinky.location = (1.5, 0, 0.3); slinky.keyframe_insert(data_path="location", frame=50)
    slinky.rotation_euler = (0, math.pi*2, 0); slinky.keyframe_insert(data_path="rotation_euler", frame=60)
    slinky.location = (2.0, 0, -0.6); slinky.keyframe_insert(data_path="location", frame=60)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (8, -8, 4)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -10, 2)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (3, -12, 5)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = slinky
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Springiness: Slinky Down Stairs"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the slinky moving 'up' the stairs or 'down' the stairs?",
                "answer": "Down the stairs.",
                "rationale": "The slinky's Z-coordinate decreases as it progresses along the X-axis stairs."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the slinky move left-to-right or right-to-left across the frame?",
                "answer": "Left-to-right.",
                "rationale": "The stairs are built along the positive X-axis."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "What happens to the slinky's rotation as it reaches each new step?",
                "answer": "It flips over itself (rotating 180 degrees).",
                "rationale": "The characteristic 'walking' motion involves the top half rotating over the bottom half to land on the next step."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the slinky remain a single connected object throughout the fall?",
                "answer": "Yes.",
                "rationale": "The mesh does not break or separate into segments."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the slinky disappear at any point during the flip?",
                "answer": "No.",
                "rationale": "Object permanence is maintained throughout the keyframed sequence."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What property allows the object to 'walk' down the stairs instead of just sliding?",
                "answer": "Elasticity or springiness.",
                "rationale": "The ability to store and release tension allows the object to flip over its own center of mass."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the slinky were a rigid wooden ring, would it perform this walking motion?",
                "answer": "No, it would likely roll or bounce clumsily down.",
                "rationale": "Rigid objects cannot transfer potential energy through tension-based flipping."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is the slinky being pushed by a person in the video?",
                "answer": "No, it appears to move under its own momentum.",
                "rationale": "No external agents are visible in the scene."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What force of nature is primarily responsible for the slinky's downward progress?",
                "answer": "Gravity.",
                "rationale": "Gravity pulls the leading edge of the spring down to the next lower step."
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
        sb_normalize.apply(scene_id=171)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=171)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()