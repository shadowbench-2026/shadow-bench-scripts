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
SCENE_ID = "112"
SCENE_NAME = f"Scene_{SCENE_ID}_Mixing"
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

def create_mat(name, color, alpha=1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    if alpha < 1.0:
        mat.blend_method = 'BLEND'
        bsdf.inputs['Alpha'].default_value = alpha
        (bsdf.inputs.get('Transmission Weight') or bsdf.inputs.get('Transmission')).default_value = 1.0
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
    random.seed(112)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 60
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # Shaking Container (Hollow Cylinder)
    bpy.ops.mesh.primitive_cylinder_add(radius=4, depth=3, location=(0, 0, 1.5))
    container = bpy.context.active_object
    bpy.ops.object.modifier_add(type='SOLIDIFY')
    container.modifiers["Solidify"].thickness = 0.2
    container.data.materials.append(create_mat("Glass", (0.8, 0.9, 1.0), alpha=0.3))
    
    bpy.ops.rigidbody.object_add()
    container.rigid_body.type = 'PASSIVE'
    container.rigid_body.kinematic = True
    container.rigid_body.collision_shape = 'MESH'

    # Animate Shaking (Oscillation)
    for f in range(1, 121, 5):
        offset_x = math.sin(f * 0.5) * 1.5
        offset_y = math.cos(f * 0.5) * 0.5
        container.location = (offset_x, offset_y, 1.5)
        container.keyframe_insert(data_path="location", frame=f)

    # Particles (Divided: Blue Left, Red Right)
    particle_count = 140
    for i in range(particle_count):
        is_red = i >= (particle_count // 2)
        x_start = random.uniform(0.5, 3.0) if is_red else random.uniform(-3.0, -0.5)
        y_start = random.uniform(-3.0, 3.0)
        z_start = 0.5 + (i // 14) * 0.4
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(x_start, y_start, z_start))
        p = bpy.context.active_object
        p.data.materials.append(create_mat("Red" if is_red else "Blue", (0.8, 0.1, 0.1) if is_red else (0.1, 0.2, 0.8)))
        
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.1
        p.rigid_body.friction = 0.4

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 24
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (15, -20, 15)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-15, -20, 15)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -25, 18)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Granular Mixing"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "In the video with a moving camera, the entire floor seems to shake. Is the floor vibrating or is this an effect of camera motion?",
                "answer": "The floor is static; only the container is vibrating.",
                "rationale": "The relationship between the floor grid and the world boundaries remains fixed; the camera's pan creates the apparent shift."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "At frame 1, are the red particles on the left or the right side of the container from the camera's perspective?",
                "answer": "Right side.",
                "rationale": "Initial state shows a clear segregation with red particles occupying the positive X-axis region."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "As the shaking continues, do the particles become more organized or more disordered?",
                "answer": "More disordered (mixed).",
                "rationale": "Mechanical energy facilitates diffusion, causing the initially segregated colors to intermingle."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "If a red particle moves behind a blue one during the shake, has its color changed when it reappears?",
                "answer": "No.",
                "rationale": "Rigid body identity and surface properties are invariant throughout the simulation."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the diameter of the glass container expand or contract while it is shaking?",
                "answer": "No, it remains a constant size.",
                "rationale": "The container is a kinematic rigid body with stable metric dimensions."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Based on the fact that red and blue particles mix easily, can we infer they have similar mass and friction?",
                "answer": "Yes.",
                "rationale": "Significant differences in mass or size would lead to Brazil Nut Effect (segregation) rather than uniform mixing."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the container stopped moving after only one vibration, would the particles be fully mixed?",
                "answer": "No.",
                "rationale": "Mixing is a time-dependent process that requires sustained energy to reach high entropy."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine the exact number of collisions that occur between blue and red particles in this video?",
                "answer": "No, this cannot be inferred visually.",
                "rationale": "High-frequency micro-interactions are occluded and too rapid for an accurate manual count."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Why don't the particles fly out of the top of the container during the shake?",
                "answer": "Gravity keeps them pulled downward into the container.",
                "rationale": "The upward acceleration of the shake is lower than the gravitational constant, keeping particles contained."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_112_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=112)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=112)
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