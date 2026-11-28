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
SCENE_ID = "131"
SCENE_NAME = f"Scene_{SCENE_ID}_UnseenForceWind"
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
    
    # IMPORTANT: Ensure rigid body world exists
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    # Higher substeps for stable force interaction
    bpy.context.scene.rigidbody_world.substeps_per_frame = 20

def create_mat(name, color, roughness=0.8):
    mat = bpy.data.materials.new(name=name)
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

    # Seeded per scene: an unseeded layout is redrawn on every run, so the
    # published frames cannot be regenerated, and the fixed-camera and
    # moving-camera passes each build their own arrangement - two "views of
    # the same event" that are not the same event.
    random.seed(131)
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -10, 20))
    sun = bpy.context.active_object
    sun.data.energy = 3.0

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'
    floor.rigid_body.friction = 0.8

    # --- THE OBJECTS (Debris) ---
    # Mix of light objects (litter/leaves) and slightly heavier objects
    
    # Light objects (flattened cubes - represent paper or leaves)
    mat_light = create_mat("LightMat", (0.8, 0.7, 0.5)) # brownish
    for i in range(15):
        pos_x = random.uniform(-5, 0)
        pos_y = random.uniform(-3, 3)
        bpy.ops.mesh.primitive_cube_add(size=0.5, location=(pos_x, pos_y, 0.5))
        obj = bpy.context.active_object
        obj.name = f"Debris_Light_{i}"
        obj.scale = (random.uniform(0.8, 1.2), random.uniform(0.8, 1.2), 0.1) # Flattened
        obj.rotation_euler = (random.uniform(0, 0.5), random.uniform(0, 0.5), random.uniform(0, 3.14))
        obj.data.materials.append(mat_light)
        
        bpy.ops.rigidbody.object_add()
        obj.rigid_body.type = 'ACTIVE'
        obj.rigid_body.mass = 0.05 # Very light
        obj.rigid_body.friction = 0.6
        obj.rigid_body.linear_damping = 0.1
        obj.rigid_body.angular_damping = 0.1

    # Heavier objects (represent stones or heavier trash)
    mat_heavy = create_mat("HeavyMat", (0.3, 0.3, 0.3)) # grey
    for i in range(3):
        pos_x = random.uniform(-4, -1)
        pos_y = random.uniform(-2, 2)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.4, location=(pos_x, pos_y, 0.6))
        obj = bpy.context.active_object
        obj.name = f"Debris_Heavy_{i}"
        obj.data.materials.append(mat_heavy)
        
        bpy.ops.rigidbody.object_add()
        obj.rigid_body.type = 'ACTIVE'
        obj.rigid_body.mass = 1.5 # Significantly heavier
        obj.rigid_body.friction = 0.7
        obj.rigid_body.collision_shape = 'SPHERE'

    # --- THE UNSEEN FORCE (Wind Field) ---
    # Add a Wind force field positioned to the left, blowing right.
    # Force fields are invisible in renders by default.
    bpy.ops.object.effector_add(type='WIND', location=(-15, 0, 2))
    wind = bpy.context.active_object
    wind.name = "InvisibleWind"
    # Rotate to blow along +X axis (default is +Z)
    wind.rotation_euler = (0, math.radians(90), 0) 
    
    # Animate Wind Strength (Gusting)
    wind.field.strength = 0
    wind.keyframe_insert(data_path="field.strength", frame=1)
    
    # Gust starts
    wind.field.strength = 800 # Strong gust
    wind.keyframe_insert(data_path="field.strength", frame=30)
    
    # Sustained lower wind
    wind.field.strength = 300
    wind.keyframe_insert(data_path="field.strength", frame=80)
    
    # Wind dies down
    wind.field.strength = 0
    wind.keyframe_insert(data_path="field.strength", frame=120)

    # Add turbulence for realism
    bpy.ops.object.effector_add(type='TURBULENCE', location=(-5, 0, 2))
    turb = bpy.context.active_object
    turb.field.strength = 50
    turb.field.size = 2.0

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 40
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Position: Side view seeing objects move left to right
    if moving_camera:
        # Slight pan following the movement
        cam_obj.location = (0, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=120)
        
        track = cam_obj.constraints.new(type='TRACK_TO')
        track_target = bpy.data.objects.new("CamTarget", None)
        bpy.context.collection.objects.link(track_target)
        track_target.location = (2, 0, 0)
        track.target = track_target
        track.track_axis = 'TRACK_NEGATIVE_Z'
        track.up_axis = 'UP_Y'
    else:
        # Static wide view
        cam_obj.location = (2, -18, 10)
        track = cam_obj.constraints.new(type='TRACK_TO')
        track.target = floor
        track.track_axis = 'TRACK_NEGATIVE_Z'
        track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "Unseen Force (Wind)",
            "description": "Various objects on a floor are blown from left to right by an invisible wind force."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "World-frame direction inference",
                "question": "In which compass direction are the objects generally moving, assuming 'up' on the screen is North?",
                "answer": "East (Right).",
                "rationale": "The net movement of the scattered objects is from the left side of the frame towards the right side."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Relative ordering",
                "question": "Do the lighter, brownish objects end up further to the right than the heavier grey spheres?",
                "answer": "Yes.",
                "rationale": "The lighter objects are more affected by the force and travel a greater distance downwind than the heavier, more resistive spheres."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Temporal continuation",
                "question": "Describe the motion profile of the objects.",
                "answer": "They start stationary, accelerate quickly rightward, and then slow down as they slide.",
                "rationale": "This corresponds to the wind gusting (high initial force) and then dying down, combined with friction acting on the floor."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Shape/appearance consistency",
                "question": "Do the objects change their shape or melt while they are moving?",
                "answer": "No.",
                "rationale": "The objects are rigid bodies and maintain their geometric structure despite the applied force."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Stable relative positioning",
                "question": "Do the objects remain in the exact same configuration relative to each other as they move?",
                "answer": "No.",
                "rationale": "Differences in mass, shape, and initial position cause them to accelerate differently and collide, changing their relative formation."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Latent variable inference",
                "question": "What is the most likely cause of the objects' movement?",
                "answer": "An invisible force, like wind.",
                "rationale": "Multiple objects of different types accelerate simultaneously in the same direction without any visible object contacting them."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual object properties",
                "question": "If the grey spheres were as light as the flattened objects, would they have moved further?",
                "answer": "Yes.",
                "rationale": "Lower mass with the same applied force results in greater acceleration (F=ma), leading to further displacement against friction."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Underdetermined property recognition",
                "question": "Can you see the physical source generating the force (like a fan or blower)?",
                "answer": "No.",
                "rationale": "The scene contains no visible mechanisms or character acting on the objects; the source of the force is epistemically unavailable."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Typical affordances",
                "question": "What natural phenomenon commonly causes light debris to scatter like this?",
                "answer": "A gust of wind.",
                "rationale": "Scattering light objects across a surface is a typical real-world affordance of wind."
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
        # IMPORTANT: Bake physics first for consistent results across renders
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=131)
        bpy.ops.ptcache.bake_all(bake=True)

        # 1. Render Fixed Camera Frames
        bpy.context.scene.frame_set(1)
        # Capture: Start, Gust peak, Sustained motion, End
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera Frames
        # Re-build not strictly necessary if only camera moved, but safer to ensure setup.
        # Physics bake remains valid if objects aren't changed.
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=131)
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