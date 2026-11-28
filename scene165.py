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
SCENE_ID = "165"
SCENE_NAME = f"Scene_{SCENE_ID}_MeltingSolidToLiquid"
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

def create_mat(name, color, roughness=0.1, alpha=1.0, transmission=0.0):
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
    if transmission > 0:
        bsdf.inputs['Transmission Weight'].default_value = transmission
        mat.blend_method = 'BLEND'
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # Floor (Passive hot plate)
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "HotPlate"
    floor.data.materials.append(create_mat("MetalPlate", (0.2, 0.05, 0.05), roughness=0.3))

    # --- THE SOLID (Ice Cube/Wax) ---
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
    solid = bpy.context.active_object
    solid.name = "MeltingObject"
    melt_mat = create_mat("IceMat", (0.8, 0.9, 1.0), roughness=0.05, transmission=0.9)
    solid.data.materials.append(melt_mat)

    # --- ANIMATION: VISUAL MELTING ---
    # We simulate melting by scaling the solid down on Z and expanding on X/Y
    # while gradually increasing transparency/refraction.
    
    # Frame 1-30: Solid State
    solid.scale = (1, 1, 1)
    solid.keyframe_insert(data_path="scale", frame=1)
    solid.keyframe_insert(data_path="scale", frame=30)

    # Frame 31-100: Transition to Puddle
    solid.scale = (2.5, 2.5, 0.1)
    solid.location.z = 0.1
    solid.keyframe_insert(data_path="scale", frame=100)
    solid.keyframe_insert(data_path="location", frame=100)

    # Change material properties over time (becoming more liquid-like)
    bsdf = melt_mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Roughness'].default_value = 0.05
    bsdf.inputs['Roughness'].keyframe_insert(data_path="default_value", frame=30)
    bsdf.inputs['Roughness'].default_value = 0.0
    bsdf.inputs['Roughness'].keyframe_insert(data_path="default_value", frame=100)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (8, -8, 6)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (4, -4, 3)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -8, 5)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = solid
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Melting: Solid to Liquid Transition"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the object moving horizontally across the plate or staying in the center?",
                "answer": "Staying in the center.",
                "rationale": "The object's X and Y coordinates remain at (0,0) as it changes state."
            },
            {
                "id": "C2",
                "category": "C2. Latent Physical Property Inference",
                "question": "Does the object's viscosity appear to increase or decrease over time?",
                "answer": "Decrease.",
                "rationale": "As the solid cube turns into a puddle, it loses its ability to resist deformation, signifying lower viscosity/higher fluidity."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the height of the object increase or decrease during the sequence?",
                "answer": "Decrease.",
                "rationale": "Melting into a puddle causes the vertical dimension (Z-axis) to shrink as the material spreads."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Is the puddle at the end made of the same material as the cube at the beginning?",
                "answer": "Yes.",
                "rationale": "The visual transformation is continuous, representing a phase change of a single substance."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the footprint (surface area) of the object expand or contract?",
                "answer": "Expand.",
                "rationale": "A liquid puddle occupies more surface area on the X-Y plane than a solid cube of the same volume."
            },
            {
                "id": "C6",
                "category": "C6. World Knowledge Grounding",
                "question": "What is the physical process called when a solid turns into a liquid due to heat?",
                "answer": "Melting (Fusion).",
                "rationale": "Standard scientific terminology for this phase transition."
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
        sb_normalize.apply(scene_id=165)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=165)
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