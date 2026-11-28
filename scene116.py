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
SCENE_ID = "116"
SCENE_NAME = f"Scene_{SCENE_ID}_ArchimedesScrew"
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
    random.seed(116)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 80
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # 1. THE SCREW (Helical Geometry)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=15, location=(0,0,0))
    core = bpy.context.active_object
    
    # Simple thread creation using Screw Modifier
    bpy.ops.mesh.primitive_plane_add(size=1.5, location=(0.8, 0, 0))
    thread_profile = bpy.context.active_object
    thread_profile.rotation_euler[0] = math.radians(90)
    bpy.ops.object.modifier_add(type='SCREW')
    thread_mod = thread_profile.modifiers["Screw"]
    thread_mod.object = core
    thread_mod.screw_offset = 3.0
    thread_mod.iterations = 5
    bpy.ops.object.modifier_apply(modifier="Screw")
    
    # Join core and thread
    bpy.ops.object.select_all(action='DESELECT')
    core.select_set(True)
    thread_profile.select_set(True)
    bpy.context.view_layer.objects.active = core
    bpy.ops.object.join()
    
    screw = core
    screw.name = "ArchimedesScrew"
    screw.rotation_euler = (0, math.radians(-45), 0)
    screw.location = (0, 0, 5)
    screw.data.materials.append(create_mat("ScrewMetal", (0.3, 0.3, 0.3)))
    
    # Physics and Animation (Rotation)
    bpy.ops.rigidbody.object_add()
    screw.rigid_body.type = 'PASSIVE'
    screw.rigid_body.kinematic = True
    screw.rigid_body.collision_shape = 'MESH'
    
    screw.keyframe_insert("rotation_euler", frame=1)
    screw.rotation_euler[1] += math.radians(360 * 10) # Spin fast
    screw.keyframe_insert("rotation_euler", frame=120)

    # 2. THE TROUGH (Semi-cylinder constraint)
    bpy.ops.mesh.primitive_cylinder_add(radius=1.8, depth=15, location=(0, 0, 5))
    trough = bpy.context.active_object
    trough.rotation_euler = (0, math.radians(-45), 0)
    
    # Hollow out and cut in half
    bpy.ops.object.modifier_add(type='SOLIDIFY')
    trough.modifiers["Solidify"].thickness = 0.2
    trough.data.materials.append(create_mat("TroughGlass", (0.8, 0.9, 1.0), alpha=0.3))
    
    bpy.ops.rigidbody.object_add(); trough.rigid_body.type = 'PASSIVE'; trough.rigid_body.collision_shape = 'MESH'

    # 3. THE PARTICLE POOL (At the bottom)
    particle_count = 100
    for i in range(particle_count):
        px = -6 + random.uniform(-1, 1)
        py = random.uniform(-1, 1)
        pz = 0.5 + (i // 10) * 0.4
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, location=(px, py, pz))
        p = bpy.context.active_object
        p.data.materials.append(create_mat(f"Sand_{i}", (0.9, 0.7, 0.2)))
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.1
        p.rigid_body.friction = 0.5

    # Camera Setup
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 24
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (15, -15, 12)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-5, -20, 15)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (5, -25, 10)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = screw
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Archimedes Screw"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "As the camera orbits, does the angle of the screw relative to the floor appear to change because the screw is tilting?",
                "answer": "No, the screw is at a fixed angle; the change is due to the camera's perspective shift.",
                "rationale": "Reference frame consistency shows the screw and trough maintain a stable -45 degree tilt relative to the horizontal floor grid."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Are the particles moving from the lower left to the upper right or vice versa?",
                "answer": "Lower left to upper right.",
                "rationale": "The rotation of the screw threads pushes the particles up the incline of the trough."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "If the screw stops rotating, do the particles continue to climb the trough?",
                "answer": "No, they would likely slide back down due to gravity.",
                "rationale": "The upward trajectory is actively driven by the mechanical work of the rotating helix."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "When a particle is hidden behind the central metal core of the screw, does it still exist in the simulation?",
                "answer": "Yes.",
                "rationale": "Identity and volume persistence ensure the particle continues its path on the other side of the core."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the distance between the helical threads (the pitch) change while the screw is spinning?",
                "answer": "No.",
                "rationale": "The screw is a rigid kinematic body; its geometry is invariant."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What provides the force that moves the particles upward against gravity?",
                "answer": "The normal force from the rotating helical threads.",
                "rationale": "The screw's surface geometry converts rotational motion into linear displacement along the axis."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the trough were removed, leaving only the spinning screw in the air, would the particles still climb up?",
                "answer": "No, they would fall off the sides.",
                "rationale": "The trough provides the necessary constraint to keep particles within the threads of the screw."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Based only on the video, can you tell if the screw is solid steel or painted plastic?",
                "answer": "No.",
                "rationale": "Visual textures and rigid motion are insufficient to determine internal material density or composition."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What ancient purpose was this mechanical device originally designed for?",
                "answer": "Lifting water or irrigation.",
                "rationale": "Historical world knowledge identifies the Archimedes Screw as a primary tool for fluid and granular transport."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_116_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=116)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=116)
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