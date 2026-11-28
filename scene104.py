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
SCENE_ID = "104"
SCENE_NAME = f"Scene_{SCENE_ID}_TheDamBreak"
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
    random.seed(104)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 60
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor (Longer to accommodate the flood)
    bpy.ops.mesh.primitive_plane_add(size=50, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    
    # Static Back Wall
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-10.5, 0, 4))
    back_wall = bpy.context.active_object
    back_wall.scale = (0.5, 10, 4)
    bpy.ops.rigidbody.object_add(); back_wall.rigid_body.type = 'PASSIVE'
    
    # Side Walls
    for y_side in [-5, 5]:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y_side, 4))
        side = bpy.context.active_object
        side.scale = (10, 0.5, 4)
        bpy.ops.rigidbody.object_add(); side.rigid_body.type = 'PASSIVE'

    # --- THE DAM (Barrier to be removed) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 4))
    dam = bpy.context.active_object
    dam.name = "Dam"
    dam.scale = (0.5, 9.5, 4)
    dam.data.materials.append(create_mat("DamMat", (0.2, 0.1, 0.05)))
    
    bpy.ops.rigidbody.object_add()
    dam.rigid_body.type = 'PASSIVE'
    dam.rigid_body.kinematic = True
    
    # Animate Dam lifting up at frame 20
    dam.location = (0, 0, 4)
    dam.keyframe_insert(data_path="location", frame=20)
    dam.location = (0, 0, 15)
    dam.keyframe_insert(data_path="location", frame=40)
    
    # Particles (Stacked behind the dam)
    particle_count = 150
    for i in range(particle_count):
        px = random.uniform(-9, -1)
        py = random.uniform(-4, 4)
        pz = 0.5 + (i // 20) * 0.5
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(px, py, pz))
        p = bpy.context.active_object
        p.data.materials.append(create_mat(f"P_{i}", (0.1, 0.6, 0.2)))
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.1
        p.rigid_body.friction = 0.2

    # Camera Setup
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 20
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (20, -25, 15)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (15, -20, 20)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (15, -25, 15)
    
    # Track the center of the flood area
    empty = bpy.data.objects.new("Target", None)
    bpy.context.collection.objects.link(empty)
    empty.location = (5, 0, 0)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = empty
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Dam Break"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "When the dam barrier moves upward, does the camera tilt with it or remain fixed relative to the ground?",
                "answer": "It remains fixed relative to the ground (unless in the moving camera version, where it pans independently).",
                "rationale": "The horizon line and floor grid remain stable during the barrier's vertical ascent."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Before the dam is removed, are the particles located to the left or right of the barrier from the camera's perspective?",
                "answer": "To the left.",
                "rationale": "The particles are contained in the enclosure behind the dam's starting position."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Describe the change in the particles' movement after frame 20.",
                "answer": "They transition from being stationary to flowing outward across the floor.",
                "rationale": "Removal of the structural constraint allows gravity to convert potential energy into kinetic outward flow."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does any particle vanish when the flood reaches its maximum extent?",
                "answer": "No.",
                "rationale": "Identity is preserved; the spheres simply redistribute themselves across a larger surface area."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the total width of the container walls change when the dam is lifted?",
                "answer": "No.",
                "rationale": "The walls are passive rigid bodies and their dimensions are invariant to the simulation events."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Based on how far the particles spread, do they have high or low friction with the floor?",
                "answer": "Low friction.",
                "rationale": "The particles slide and roll a significant distance away from the source enclosure, suggesting minimal resistance."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the dam were moved only 10% of the way up, would the particles flood out as quickly?",
                "answer": "No, the flow would be constricted to a small gap at the bottom.",
                "rationale": "Flow rate in granular matter is restricted by the size of the opening (aperture effect)."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is it possible to predict the exact final resting position of the particle marked #42 before the dam is lifted?",
                "answer": "No.",
                "rationale": "In a many-body system, small perturbations and collisions make individual trajectories underdetermined from a high-level visual perspective."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What would eventually happen to the particles if the floor was not there?",
                "answer": "They would continue falling indefinitely due to gravity.",
                "rationale": "World knowledge dictates that gravity requires a support surface to reach equilibrium."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_104_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # Fixed Camera
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=104)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 13, 25, 37, 49, 62, 74, 86, 98, 110]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=104)
        bpy.ops.ptcache.bake_all(bake=True)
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