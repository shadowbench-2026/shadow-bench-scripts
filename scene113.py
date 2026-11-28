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
SCENE_ID = "113"
SCENE_NAME = f"Scene_{SCENE_ID}_AngleOfRepose"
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
    random.seed(113)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 60
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    floor.rigid_body.friction = 0.9

    # Particles (Sand Stream)
    particle_count = 200
    sand_mat = create_mat("SandGrain", (0.76, 0.7, 0.5))
    for i in range(particle_count):
        # Staggered emission from a central point
        z_start = 12 + (i * 0.25)
        # Small random offset to allow a pile to form naturally
        x_off = random.uniform(-0.1, 0.1)
        y_off = random.uniform(-0.1, 0.1)
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(x_off, y_off, z_start))
        p = bpy.context.active_object
        p.data.materials.append(sand_mat)
        
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.1
        p.rigid_body.friction = 0.8  # High friction is key for the cone shape
        p.rigid_body.restitution = 0.1

    # Camera Setup
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 24
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (15, -20, 10)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-15, -20, 15)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -30, 12)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    # Aim at the pile base
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Angle of Repose"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "In the moving camera version, the floor seems to tilt upward. Is the world actually rotating?",
                "answer": "No, the camera is changing its height and angle while orbiting.",
                "rationale": "Static objects like the floor grid show a perspective shift, but the direction of falling particles remains aligned with the global Z-axis."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the pile of particles forming directly under the source or is it being blown to one side?",
                "answer": "Directly under the source.",
                "rationale": "The vertical trajectory of the particles and the symmetry of the resulting cone confirm a central accumulation point."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "As more particles are added, does the pile get taller, wider, or both?",
                "answer": "Both.",
                "rationale": "The pile maintains a constant slope (angle of repose); to increase in height while keeping that angle, the base must also expand."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "When a particle lands and is buried by the next one, does its physical volume still support the pile?",
                "answer": "Yes.",
                "rationale": "Object permanence in the simulation ensures that occluded particles still act as rigid supports for those on the surface."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the slope of the pile's side stay roughly the same throughout the video, or does it get steeper and steeper?",
                "answer": "It stays roughly the same.",
                "rationale": "The angle of repose is a material constant; once reached, additional material simply slides down the existing slope."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "If these particles were perfectly smooth ice spheres with zero friction, would they form a tall cone like this?",
                "answer": "No, they would spread out into a flat layer.",
                "rationale": "A vertical pile requires internal friction to prevent particles from sliding outward indefinitely."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "What would happen to the pile's shape if the floor started vibrating violently?",
                "answer": "The pile would flatten or collapse.",
                "rationale": "Vibration overcomes the static friction holding the slope together, forcing a lower angle of repose."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "By looking at the pile, can you determine the exact weight of a single particle in grams?",
                "answer": "No.",
                "rationale": "The visual behavior determines the ratio of forces (friction vs gravity), but absolute mass units are underdetermined."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Why does the sand form a cone shape instead of a cube or a cylinder?",
                "answer": "Because granular materials naturally flow until they reach their stable angle of repose.",
                "rationale": "Gravity and friction combine to create the most stable geometric distribution for loose solids."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_113_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # Fixed
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=113)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # Moving
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=113)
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