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
SCENE_ID = "163"
SCENE_NAME = f"Scene_{SCENE_ID}_ClothDraping"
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

    # Floor (Collision object)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorMat", (0.5, 0.5, 0.5)))
    bpy.ops.object.modifier_add(type='COLLISION')

    # --- THE COLLISION OBJECTS (for the cloth to drape over) ---
    
    # Sphere
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5, location=(-2, 0, 1.5))
    sphere_obj = bpy.context.active_object
    sphere_obj.name = "DrapeSphere"
    sphere_obj.data.materials.append(create_mat("ObjectMatBlue", (0.1, 0.1, 0.8)))
    bpy.ops.object.modifier_add(type='COLLISION')

    # Cube
    bpy.ops.mesh.primitive_cube_add(size=3, location=(2, 0, 1.5))
    cube_obj = bpy.context.active_object
    cube_obj.name = "DrapeCube"
    cube_obj.data.materials.append(create_mat("ObjectMatRed", (0.8, 0.1, 0.1)))
    bpy.ops.object.modifier_add(type='COLLISION')

    # --- THE CLOTH ---
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=50, y_subdivisions=50, size=7, enter_editmode=False, location=(0, 0, 8))
    cloth_obj = bpy.context.active_object
    cloth_obj.name = "DrapingCloth"
    cloth_obj.data.materials.append(create_mat("ClothMatGreen", (0.1, 0.8, 0.1), roughness=0.7))
    
    # Add Cloth physics
    bpy.ops.object.modifier_add(type='CLOTH')
    cloth_settings = cloth_obj.modifiers["Cloth"].settings
    
    # Adjust cloth properties for a softer, more draping feel
    # Blender 5.x removed quality_steps; the default solver quality is used.
    cloth_settings.mass = 0.3
    cloth_settings.bending_model = 'ANGULAR'
    # Blender 5.x removed the legacy bending scalar; cloth defaults are used.
    # Legacy tension/compression/shear/damping fields were removed in Blender 5.x.
    
    # Add a Subdivision Surface modifier for smoother appearance
    bpy.ops.object.modifier_add(type='SUBSURF')
    cloth_obj.modifiers["Subdivision"].levels = 2
    cloth_obj.modifiers["Subdivision"].render_levels = 2

    # Smooth shading
    bpy.ops.object.shade_smooth()

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (8, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-8, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -10, 8)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = bpy.data.objects["DrapeSphere"] # Track the sphere
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Cloth Draping over Objects"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the cloth start above the objects or below them?",
                "answer": "Above.",
                "rationale": "The cloth is initialized at Z=8, while the objects are at Z=1.5."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the cloth eventually rest on the floor?",
                "answer": "Yes, parts of it touch the floor.",
                "rationale": "The cloth is larger than the objects, so its edges fall to the floor."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the cloth instantly take the shape of the objects, or does it take time to settle?",
                "answer": "It takes time to settle and drape.",
                "rationale": "The cloth simulation evolves over several frames as it falls and conforms."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the green cloth change color as it drapes over the objects?",
                "answer": "No.",
                "rationale": "Material properties like color remain consistent."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the cloth completely cover both the blue sphere and the red cube?",
                "answer": "Yes.",
                "rationale": "The cloth is large enough to entirely cover both objects from above."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "How does the cloth conform differently to the sphere compared to the cube?",
                "answer": "It drapes smoothly over the sphere and with sharper folds over the cube's edges.",
                "rationale": "The cloth's flexibility interacts with the distinct geometries: curved vs. angular."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the cloth was rigid like a wooden board, what would happen when it falls?",
                "answer": "It would simply fall flat onto the objects or the floor, without draping or folding.",
                "rationale": "Rigid bodies do not deform or conform to underlying shapes."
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
        sb_normalize.apply(scene_id=163)
        bpy.ops.ptcache.bake_all(bake=True) # Cloth simulation must be baked
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=163)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()
