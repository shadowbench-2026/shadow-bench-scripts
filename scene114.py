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
SCENE_ID = "114"
SCENE_NAME = f"Scene_{SCENE_ID}_FluidPressure"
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
    random.seed(114)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 80
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=50, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # --- TALL CYLINDER WITH SIDE HOLE ---
    # Create outer shell
    bpy.ops.mesh.primitive_cylinder_add(radius=2.0, depth=10, location=(0, 0, 5))
    cylinder = bpy.context.active_object
    
    # Create the hole cutter
    bpy.ops.mesh.primitive_cylinder_add(radius=0.8, depth=2, location=(2, 0, 1))
    cutter_hole = bpy.context.active_object
    cutter_hole.rotation_euler = (0, math.radians(90), 0)
    
    # Create the inner cavity cutter
    bpy.ops.mesh.primitive_cylinder_add(radius=1.8, depth=10, location=(0, 0, 5.2))
    cutter_inner = bpy.context.active_object

    # Boolean Operations
    bpy.context.view_layer.objects.active = cylinder
    for cutter in [cutter_inner, cutter_hole]:
        bool_mod = cylinder.modifiers.new(name="Cut", type='BOOLEAN')
        bool_mod.object = cutter
        bool_mod.operation = 'DIFFERENCE'
        bpy.ops.object.modifier_apply(modifier="Cut")
    
    # Cleanup cutters
    bpy.ops.object.select_all(action='DESELECT')
    cutter_inner.select_set(True); cutter_hole.select_set(True); bpy.ops.object.delete()
    
    cylinder.name = "Column"
    cylinder.data.materials.append(create_mat("Glass", (0.7, 0.8, 1.0), alpha=0.3))
    bpy.ops.rigidbody.object_add(); cylinder.rigid_body.type = 'PASSIVE'; cylinder.rigid_body.collision_shape = 'MESH'

    # --- THE GATE (Plug) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(2.2, 0, 1))
    gate = bpy.context.active_object
    gate.scale = (0.2, 1.2, 1.2)
    gate.data.materials.append(create_mat("MetalGate", (0.1, 0.1, 0.1)))
    bpy.ops.rigidbody.object_add(); gate.rigid_body.type = 'PASSIVE'; gate.rigid_body.kinematic = True
    
    # Open gate at frame 30
    gate.keyframe_insert("location", frame=30)
    gate.location = (2.2, 0, 4)
    gate.keyframe_insert("location", frame=45)

    # --- PARTICLES ---
    particle_count = 180
    for i in range(particle_count):
        px = random.uniform(-1.2, 1.2)
        py = random.uniform(-1.2, 1.2)
        pz = 0.5 + (i // 15) * 0.7
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(px, py, pz))
        p = bpy.context.active_object
        p.data.materials.append(create_mat(f"Liquid_{i}", (0.1, 0.4, 0.8)))
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.1
        p.rigid_body.friction = 0.05 # Low friction to simulate fluid pressure

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 20
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (15, -20, 10)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-15, -20, 10)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (15, -25, 10)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = cylinder
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Fluid Pressure Simulation"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "If the camera moves to the right, does the exit stream of particles appear to shoot further to the left or right in the video frame?",
                "answer": "Further to the left.",
                "rationale": "Camera movement in one direction causes world objects to shift in the opposite direction relative to the observer's frame."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the exit hole located at the top or the bottom of the transparent cylinder?",
                "answer": "The bottom.",
                "rationale": "Visual evidence shows the particles shooting out from the base of the column near the floor."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the speed of the escaping particles increase or decrease as the cylinder empties?",
                "answer": "Decrease.",
                "rationale": "As the particle column height drops, the gravitational pressure at the bottom reduces, resulting in a lower exit velocity."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does a blue particle change into a different object once it leaves the cylinder?",
                "answer": "No.",
                "rationale": "Identity is persistent; the rigid spheres maintain their shape and properties regardless of their location."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the diameter of the glass cylinder change as the particles push against its walls?",
                "answer": "No.",
                "rationale": "The container is a rigid passive body with fixed metric dimensions."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why do the particles shoot out horizontally instead of just falling straight down inside the tube?",
                "answer": "Because the weight of the column above creates lateral pressure at the bottom opening.",
                "rationale": "The redirection of downward gravitational force into horizontal kinetic energy is a sign of internal pressure."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the cylinder were only 10% full, would the particles shoot out as far across the floor?",
                "answer": "No.",
                "rationale": "Lower height equals lower potential energy and lower pressure at the exit point."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine the exact volume of a single particle in milliliters from this video?",
                "answer": "No, this is underdetermined.",
                "rationale": "Relative sizes are visible, but absolute metric units require a known reference scale not present in the scene."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What real-world object does this setup most closely resemble in function?",
                "answer": "A water tank with a faucet or a grain silo.",
                "rationale": "Both rely on gravity-fed pressure to expel material from a base opening."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_114_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # Fixed
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=114)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # Moving
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=114)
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