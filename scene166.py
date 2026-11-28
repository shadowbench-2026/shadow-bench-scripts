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
SCENE_ID = "166"
SCENE_NAME = f"Scene_{SCENE_ID}_StickyWallAdhesion"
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

    # Floor (Passive)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # --- THE STICKY WALL ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(6, 0, 4))
    wall = bpy.context.active_object
    wall.name = "StickyWall"
    wall.scale = (0.2, 5, 5)
    wall.data.materials.append(create_mat("WallTeal", (0.0, 0.4, 0.4), roughness=1.0))
    bpy.ops.rigidbody.object_add(); wall.rigid_body.type = 'PASSIVE'

    # --- THE THROWN OBJECT ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(-6, 0, 4))
    projectile = bpy.context.active_object
    projectile.name = "StickyProjectile"
    projectile.data.materials.append(create_mat("SlimeGreen", (0.2, 0.8, 0.1), roughness=0.8))
    
    # Physics: Kinematic for controlled throw, then fixed upon contact
    bpy.ops.rigidbody.object_add()
    projectile.rigid_body.kinematic = True
    
    # --- ANIMATION: THROW AND STICK ---
    # Frame 1-30: Projectile travels toward the wall
    projectile.location = (-6, 0, 4)
    projectile.keyframe_insert(data_path="location", frame=1)
    
    # Impact at Frame 30
    # The wall surface is at X = 6 - (0.2/2) = 5.9
    projectile.location = (5.4, 0, 4) 
    projectile.keyframe_insert(data_path="location", frame=30)
    
    # After impact: Object STAYS at the wall (ignores gravity)
    projectile.keyframe_insert(data_path="location", frame=120)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (12, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (2, -12, 6)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -18, 5)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = wall
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Sticky Wall: Object Adhesion"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the projectile moving toward the left or the right of the wall?",
                "answer": "Toward the right.",
                "rationale": "The projectile moves from X=-6 toward the wall located at X=6."
            },
            {
                "id": "C2",
                "category": "C2. Latent Physical Property Inference",
                "question": "Based on the interaction, is the wall surface bouncy or sticky?",
                "answer": "Sticky.",
                "rationale": "The object remains attached to the vertical surface upon impact instead of rebounding."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the projectile fall to the floor after hitting the wall?",
                "answer": "No, it remains stuck to the wall.",
                "rationale": "Adhesive forces (simulated by kinematic positioning) counteract the force of gravity."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the green sphere break apart when it hits the wall?",
                "answer": "No.",
                "rationale": "The object persists as a single rigid body throughout the sequence."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the height (Z-coordinate) of the sphere change after it hits the wall?",
                "answer": "No.",
                "rationale": "The sphere maintains its vertical position at Z=4 after sticking."
            },
            {
                "id": "C6",
                "category": "C6. Counterfactual Reasoning",
                "question": "If the sphere was a standard rubber ball, what would have happened after frame 30?",
                "answer": "It would have bounced off the wall and fallen to the floor.",
                "rationale": "Elastic materials conserve kinetic energy by reversing velocity vectors upon impact."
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
        sb_normalize.apply(scene_id=166)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=166)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()