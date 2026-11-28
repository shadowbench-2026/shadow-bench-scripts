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
SCENE_ID = "173"
SCENE_NAME = f"Scene_{SCENE_ID}_MagnetismAttractRepel"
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

def create_mat(name, color, metallic=0.9, roughness=0.2):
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

    # Materials
    mat_north = create_mat("North_Red", (0.8, 0.0, 0.0))
    mat_south = create_mat("South_Blue", (0.0, 0.0, 0.8))

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("Floor", (0.5, 0.5, 0.5), metallic=0, roughness=1.0))

    # --- MAGNET 1 (Static Center) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
    m1 = bpy.context.active_object
    m1.name = "Magnet_Static"
    m1.data.materials.append(mat_north) # Red Face
    
    # --- MAGNET 2 (Approaching - Attract vs Repel) ---
    # We animate m2 to show both behaviors
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-8, 0, 0.5))
    m2 = bpy.context.active_object
    m2.name = "Magnet_Moving"
    
    # --- ANIMATION: ATTRACTION ---
    m2.data.materials.append(mat_south) # Blue face (Opposites attract)
    m2.location = (-8, 0, 0.5); m2.keyframe_insert(data_path="location", frame=1)
    # Snaps quickly at frame 40
    m2.location = (-1.0, 0, 0.5); m2.keyframe_insert(data_path="location", frame=40)
    
    # --- ANIMATION: REPULSION (Reset and change polarity) ---
    # Swap material to Red at frame 60
    m2.active_material_index = 0
    # Material-slot indices are not animatable in Blender 5.x.
    m2.data.materials.append(mat_north)
    m2.active_material_index = 1
    
    # Attempt to approach, but pushed back
    m2.location = (-5, 0, 0.5); m2.keyframe_insert(data_path="location", frame=60)
    m2.location = (-3, 0, 0.5); m2.keyframe_insert(data_path="location", frame=80)
    # Repelled away
    m2.location = (-7, 0, 0.5); m2.keyframe_insert(data_path="location", frame=120)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (10, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -8, 4)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -15, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = m1
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Magnetism: Attraction and Repulsion"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Which color is assigned to the stationary magnet in the center?",
                "answer": "Red.",
                "rationale": "The static magnet at (0,0,0.5) is textured with the North/Red material."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the moving magnet touch the center magnet when it is blue?",
                "answer": "Yes.",
                "rationale": "Opposite poles (Red and Blue) attract, leading to physical contact."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "What happens to the moving magnet after it turns red at frame 60?",
                "answer": "It approaches the center but is then pushed away without touching.",
                "rationale": "Same poles (Red and Red) repel, creating a non-contact force that reverses the trajectory."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the moving magnet change its shape during the repulsion phase?",
                "answer": "No.",
                "rationale": "The object remains a rigid cube; only its color (polarity) and position change."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Is the distance between the magnets smaller during attraction or repulsion?",
                "answer": "Attraction.",
                "rationale": "In the attraction phase, the distance reaches zero (contact), while in repulsion, a gap is maintained."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What magnetic rule is being demonstrated in this scene?",
                "answer": "Opposites attract, likes repel.",
                "rationale": "The interaction between red-blue (attract) and red-red (repel) illustrates the fundamental law of magnetism."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the center magnet was blue, would the second magnet have been repelled at the end?",
                "answer": "No, it would have been attracted.",
                "rationale": "The second magnet was red at the end; red and blue attract."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you see the magnetic field lines in the air?",
                "answer": "No.",
                "rationale": "Magnetic fields are invisible forces inferred by the behavior of objects."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What material are these magnets likely made of to exhibit such strong forces?",
                "answer": "Ferromagnetic materials (like iron, nickel, or neodymium).",
                "rationale": "These materials are capable of forming permanent magnets with visible attraction/repulsion."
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
        sb_normalize.apply(scene_id=173)
        for f in [1, 13, 25, 37, 49, 62, 74, 86, 98, 110]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=173)
        for f in [1, 13, 25, 37, 49, 62, 74, 86, 98, 110]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()
