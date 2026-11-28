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
SCENE_ID = "107"
SCENE_NAME = f"Scene_{SCENE_ID}_TheSieve"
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
    random.seed(107)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 60
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # --- THE SIEVE (Grid of Holes) ---
    hole_radius = 0.45
    sieve_size = 8
    spacing = 1.2
    
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 5))
    sieve_plate = bpy.context.active_object
    sieve_plate.scale = (sieve_size, sieve_size, 0.1)
    
    # Create the mesh holes via Booleans
    for x in range(-3, 4):
        for y in range(-3, 4):
            bpy.ops.mesh.primitive_cylinder_add(radius=hole_radius, depth=1, location=(x*spacing, y*spacing, 5))
            cutter = bpy.context.active_object
            
            bpy.context.view_layer.objects.active = sieve_plate
            bool_mod = sieve_plate.modifiers.new(name="Hole", type='BOOLEAN')
            bool_mod.object = cutter
            bool_mod.operation = 'DIFFERENCE'
            bpy.ops.object.modifier_apply(modifier="Hole")
            
            bpy.ops.object.select_all(action='DESELECT')
            cutter.select_set(True); bpy.ops.object.delete()

    sieve_plate.name = "Sieve"
    sieve_plate.data.materials.append(create_mat("Metal", (0.2, 0.2, 0.2)))
    bpy.ops.rigidbody.object_add(); sieve_plate.rigid_body.type = 'PASSIVE'; sieve_plate.rigid_body.collision_shape = 'MESH'

    # --- THE PARTICLES ---
    # Small = 0.3 radius (Passes)
    # Large = 0.7 radius (Blocked)
    particle_types = [
        {"name": "Small", "radius": 0.25, "color": (0.9, 0.9, 0.1), "count": 40},
        {"name": "Large", "radius": 0.65, "color": (0.8, 0.1, 0.1), "count": 20}
    ]
    
    for pt in particle_types:
        for i in range(pt["count"]):
            z_start = 10 + (i * 0.4)
            x_off = random.uniform(-3, 3)
            y_off = random.uniform(-3, 3)
            
            bpy.ops.mesh.primitive_uv_sphere_add(radius=pt["radius"], location=(x_off, y_off, z_start))
            p = bpy.context.active_object
            p.data.materials.append(create_mat(f"{pt['name']}_{i}", pt["color"]))
            bpy.ops.rigidbody.object_add()
            p.rigid_body.mass = 0.1
            p.rigid_body.friction = 0.5

    # Wide View Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 20
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (15, -20, 12)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-15, -20, 12)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -25, 12)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = sieve_plate
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Sieve"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the sieve plate move upward at any point, or does it stay at a constant height above the floor?",
                "answer": "It stays at a constant height.",
                "rationale": "The sieve is a passive rigid body and its Z-coordinate relative to the floor grid remains unchanged."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Which color of particles ends up on the floor beneath the sieve?",
                "answer": "Yellow.",
                "rationale": "The yellow particles are small enough to pass through the grid holes, whereas the red ones are blocked."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Do all particles stop moving as soon as they touch the sieve?",
                "answer": "No, the yellow ones continue moving downward until they hit the floor.",
                "rationale": "Motion continues for objects whose diameter is less than the aperture of the sieve."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "If a red particle is covered by other red particles on top of the sieve, does its diameter change?",
                "answer": "No.",
                "rationale": "Rigid body identity and metric properties are invariant under occlusion."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Are the holes in the sieve larger than the red spheres?",
                "answer": "No.",
                "rationale": "The physical blockage of red spheres proves their diameter exceeds the hole diameter."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Based on the sorting outcome, can we infer that yellow spheres are smaller than red spheres?",
                "answer": "Yes.",
                "rationale": "The selective passage through the same mesh grid acts as a physical discriminator of size."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the holes in the sieve were doubled in size, would the red spheres still be blocked?",
                "answer": "No, they would likely pass through.",
                "rationale": "If the aperture exceeds the object's diameter, the geometric constraint is removed."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is it possible to count the exact number of holes in the sieve if the red spheres are covering half of them?",
                "answer": "No, the total count is partially occluded.",
                "rationale": "Information is insufficient due to visual blockage by the larger particles."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What real-world task does this simulation mimic?",
                "answer": "Filtering, sifting, or industrial sorting.",
                "rationale": "This uses the mechanical principle of a mesh to separate materials by size."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_107_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # Fixed
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=107)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # Moving
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=107)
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