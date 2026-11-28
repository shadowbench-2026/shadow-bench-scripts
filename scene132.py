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
SCENE_ID = "132"
SCENE_NAME = f"Scene_{SCENE_ID}_AmbiguousMass"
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
    
    # Setup Rigid Body World
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 20 # High precision for collision

def create_mat(name, color, roughness=0.5, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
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
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    sun = bpy.context.active_object
    sun.data.energy = 3.0

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorMat", (0.5, 0.5, 0.5)))
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'
    floor.rigid_body.friction = 0.5

    # --- THE OBJECTS ---
    
    # 1. The Small Box (The "Bullet")
    # Small size, Dark heavy look
    # Mass = HIGH
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-8, 0, 0.5))
    small_box = bpy.context.active_object
    small_box.name = "SmallBox_Heavy"
    small_box.scale = (0.5, 0.5, 0.5) # Actual size 0.5m
    small_box.data.materials.append(create_mat("HeavyMetal", (0.2, 0.2, 0.2), metallic=0.8, roughness=0.2))
    
    bpy.ops.rigidbody.object_add()
    small_box.rigid_body.type = 'ACTIVE'
    small_box.rigid_body.mass = 50.0 # Extremely heavy relative to size (Density high)
    small_box.rigid_body.friction = 0.1
    small_box.rigid_body.restitution = 0.5
    
    # 2. The Big Box (The "Balloon")
    # Large size, Light cardboard look
    # Mass = LOW
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.5))
    big_box = bpy.context.active_object
    big_box.name = "BigBox_Light"
    big_box.scale = (1.5, 1.5, 1.5) # Actual size 1.5m
    big_box.data.materials.append(create_mat("Cardboard", (0.8, 0.6, 0.4), roughness=0.9))
    
    bpy.ops.rigidbody.object_add()
    big_box.rigid_body.type = 'ACTIVE'
    big_box.rigid_body.mass = 0.1 # Very light (empty box)
    big_box.rigid_body.friction = 0.5
    big_box.rigid_body.restitution = 0.5

    # --- ANIMATION / PHYSICS SETUP ---
    # We want the Small Box to hit the Big Box.
    # To ensure a clean hit, we use the 'Animated' property to launch it, then release it to physics.
    
    # Frame 1: Start
    small_box.rigid_body.kinematic = True # "Animated" checkbox
    small_box.keyframe_insert(data_path="rigid_body.kinematic", frame=1)
    small_box.location = (-10, 0, 0.5)
    small_box.keyframe_insert(data_path="location", frame=1)
    
    # Frame 10: Just before impact
    # Move it fast towards the big box
    small_box.location = (-1.5, 0, 0.5) 
    small_box.keyframe_insert(data_path="location", frame=10)
    
    # Frame 11: Release to physics
    small_box.rigid_body.kinematic = False
    small_box.keyframe_insert(data_path="rigid_body.kinematic", frame=11)
    
    # Note: Blender requires running the timeline to calculate the physics outcome.
    # The small box (50kg) hitting the big box (0.1kg) should send the big box flying 
    # while the small box continues almost uninterrupted (Conservation of Momentum).

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        # Panning to follow the flying big box
        cam_obj.location = (0, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (10, -15, 8) # Follow the action right
        cam_obj.keyframe_insert(data_path="location", frame=80)
        
        track = cam_obj.constraints.new(type='TRACK_TO')
        track.target = floor
        track.track_axis = 'TRACK_NEGATIVE_Z'
        track.up_axis = 'UP_Y'
    else:
        # Wide shot to see the full transfer of momentum
        cam_obj.location = (2, -20, 10)
        track = cam_obj.constraints.new(type='TRACK_TO')
        track.target = big_box
        track.track_axis = 'TRACK_NEGATIVE_Z'
        track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "Ambiguous Mass (Density)",
            "description": "A small metallic cube hits a large cardboard box. The large box flies away rapidly, while the small box barely slows down, indicating the small box is much heavier."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Motion attribution",
                "question": "Which object is moving initially?",
                "answer": "The small grey box.",
                "rationale": "At the start of the video, the small box translates across the floor while the large box is stationary."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Relative ordering",
                "question": "Is the small box to the left or right of the large box at the start?",
                "answer": "Left.",
                "rationale": "The small box starts at a negative X coordinate approaching the large box at the center."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Relative velocity comparison",
                "question": "After the collision, which object is moving faster?",
                "answer": "The large brown box.",
                "rationale": "Conservation of momentum: A heavy object striking a light object transfers velocity such that the light object moves away at a higher speed than the heavy object's remaining speed."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Shape/appearance consistency",
                "question": "Do the boxes shatter upon impact?",
                "answer": "No.",
                "rationale": "Both objects remain intact rigid bodies throughout the collision."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Stable metric relation",
                "question": "Which object is physically larger in volume?",
                "answer": "The brown box.",
                "rationale": "Visually, the dimensions of the brown box are roughly 3x larger than the small grey box."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Relative mass inference",
                "question": "Which object is heavier (has more mass)?",
                "answer": "The small grey box.",
                "rationale": "The small box barely decelerates upon impact, while the large box is launched at high speed. This interaction signature implies the small box has significantly higher mass/inertia."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual object properties",
                "question": "If the large box were made of solid concrete, how would the collision look different?",
                "answer": "The small box would bounce back (or stop), and the large box would move very little.",
                "rationale": "If the large box were massive, it would have high inertia, resisting the force of the small box."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Underdetermined property recognition",
                "question": "Can you determine the exact weight of the boxes just by looking at a single frame?",
                "answer": "No.",
                "rationale": "Mass is a latent property. It can only be inferred from the dynamic interaction (collision) over time, not static appearance."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "Which object is likely denser?",
                "answer": "The small grey box.",
                "rationale": "Since it is smaller but behaves as if it is heavier, its density (Mass/Volume) must be much higher than the large box."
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
        # Physics baking is crucial here
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=132)
        bpy.ops.ptcache.bake_all(bake=True)

        # 1. Render Fixed Camera Frames
        bpy.context.scene.frame_set(1)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]: # 10=Impact, 15=Reaction
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera Frames
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=132)
        # Re-bake not needed if objects/physics didn't change, but good practice if scene rebuilt
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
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