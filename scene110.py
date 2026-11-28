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
SCENE_ID = "110"
SCENE_NAME = f"Scene_{SCENE_ID}_TheSplash"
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

def create_mat(name, color, alpha=1.0, roughness=0.1):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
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
    random.seed(110)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 100
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 25))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # Large Basin
    bpy.ops.mesh.primitive_cylinder_add(radius=8, depth=2, location=(0, 0, 1))
    basin = bpy.context.active_object
    bpy.ops.object.modifier_add(type='SOLIDIFY')
    basin.modifiers["Solidify"].thickness = 0.5
    basin.data.materials.append(create_mat("BasinMat", (0.2, 0.2, 0.2)))
    bpy.ops.rigidbody.object_add(); basin.rigid_body.type = 'PASSIVE'; basin.rigid_body.collision_shape = 'MESH'

    # Particle Pool (Dense Blue spheres)
    particle_count = 350
    p_radius = 0.35
    for i in range(particle_count):
        angle = random.uniform(0, math.pi * 2)
        dist = random.uniform(0, 7.5)
        px, py = math.cos(angle) * dist, math.sin(angle) * dist
        pz = 0.5 + (i // 50) * 0.4
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=p_radius, location=(px, py, pz))
        p = bpy.context.active_object
        p.data.materials.append(create_mat(f"P_{i}", (0.1, 0.5, 0.9), alpha=0.9))
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.05
        p.rigid_body.friction = 0.05

    # THE PROJECTILE (Heavy Lead Sphere)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5, location=(0, 0, 15))
    weight = bpy.context.active_object
    weight.name = "LeadWeight"
    weight.data.materials.append(create_mat("LeadMat", (0.05, 0.05, 0.05), roughness=0.8))
    bpy.ops.rigidbody.object_add()
    weight.rigid_body.mass = 20.0 # High mass for maximum splash

    # Wide View Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 20 
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (20, -30, 15)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-20, -30, 15)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -35, 18)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = basin
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Particle Splash"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "In the video with camera motion, the basin appears to move left. Is the basin actually sliding on the floor?",
                "answer": "No, the camera is panning right.",
                "rationale": "The relationship between the basin and the static floor texture is invariant; the motion is a perspective shift."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the heavy sphere land inside the basin or outside on the gray floor?",
                "answer": "Inside the basin.",
                "rationale": "The impact and subsequent displacement occur within the circular boundary of the container."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Before the blue particles fly outward, what is the vertical direction of the dark sphere?",
                "answer": "Downward.",
                "rationale": "The sphere falls under gravity toward the pool; the splash is the reactive result of this downward momentum."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "If the heavy sphere is completely covered by blue particles after sinking, has it been deleted?",
                "answer": "No.",
                "rationale": "Object permanence dictates that it occupies space at the bottom of the basin, even if occluded."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the diameter of the basin change after the heavy object impacts the particles?",
                "answer": "No.",
                "rationale": "The basin is a passive rigid body with fixed metric dimensions."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Based on the splash height, is the falling sphere likely heavier or lighter than a single blue particle?",
                "answer": "Significantly heavier.",
                "rationale": "High-energy displacement of many smaller bodies requires a high-mass/high-momentum projectile."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the sphere were dropped from only 1cm above the particles, would a crown splash still form?",
                "answer": "No.",
                "rationale": "Kinetic energy is proportional to drop height; insufficient velocity would result in a gentle settling rather than a splash."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine the exact number of particles that flew out of the basin from this view?",
                "answer": "No.",
                "rationale": "High-speed motion blur and overlapping trajectories make an exact count visually underdetermined."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Why do the blue particles eventually fall back down toward the basin or floor after being splashed up?",
                "answer": "Due to gravity.",
                "rationale": "Gravitational pull acts on all particles, bringing them back to a supported surface."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_110_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=110)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=110)
        bpy.ops.ptcache.bake_all(bake=True)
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