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
SCENE_ID = "120"
SCENE_NAME = f"Scene_{SCENE_ID}_SiphonEffect"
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
    random.seed(120)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 100
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # --- THE VESSELS ---
    # Container A (High)
    bpy.ops.mesh.primitive_cylinder_add(radius=2, depth=4, location=(-4, 0, 6))
    vessel_a = bpy.context.active_object
    bpy.ops.object.modifier_add(type='SOLIDIFY')
    vessel_a.modifiers["Solidify"].thickness = 0.2
    vessel_a.data.materials.append(create_mat("Glass", (0.8, 0.9, 1.0), alpha=0.3))
    bpy.ops.rigidbody.object_add(); vessel_a.rigid_body.type = 'PASSIVE'; vessel_a.rigid_body.collision_shape = 'MESH'

    # Container B (Low)
    bpy.ops.mesh.primitive_cylinder_add(radius=2, depth=4, location=(4, 0, 2))
    vessel_b = bpy.context.active_object
    bpy.ops.object.modifier_add(type='SOLIDIFY')
    vessel_b.modifiers["Solidify"].thickness = 0.2
    vessel_b.data.materials.append(create_mat("Glass", (0.8, 0.9, 1.0), alpha=0.3))
    bpy.ops.rigidbody.object_add(); vessel_b.rigid_body.type = 'PASSIVE'; vessel_b.rigid_body.collision_shape = 'MESH'

    # --- THE TUBE ---
    # Simplified tube using a path or a torus segment
    bpy.ops.mesh.primitive_torus_add(major_radius=4, minor_radius=0.5, location=(0, 0, 7.5))
    tube = bpy.context.active_object
    tube.rotation_euler[0] = math.radians(90)
    # Boolean to make it a hollow tube
    bpy.ops.object.modifier_add(type='SOLIDIFY')
    tube.modifiers["Solidify"].thickness = 0.1
    tube.data.materials.append(create_mat("Tube", (0.7, 0.7, 0.7), alpha=0.4))
    bpy.ops.rigidbody.object_add(); tube.rigid_body.type = 'PASSIVE'; tube.rigid_body.collision_shape = 'MESH'

    # --- THE PARTICLES ---
    # Pre-filled in Vessel A and some inside the tube to 'prime' the siphon
    particle_count = 150
    for i in range(particle_count):
        px = -4 + random.uniform(-1.2, 1.2)
        py = random.uniform(-1.2, 1.2)
        pz = 5.0 + (i // 15) * 0.4
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, location=(px, py, pz))
        p = bpy.context.active_object
        p.data.materials.append(create_mat(f"Liquid_{i}", (0.1, 0.3, 0.8)))
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.05
        p.rigid_body.friction = 0.02
        p.rigid_body.restitution = 0.1

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 22
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (18, -25, 12)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-18, -25, 12)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -32, 12)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Siphon Effect"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "If the camera moves left, do the vessels appear to move right in the frame or do they stay in the center?",
                "answer": "They appear to move right.",
                "rationale": "Static objects shift in the opposite direction of camera translation relative to the viewport."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Which container is higher in elevation, the one on the left or the one on the right?",
                "answer": "The one on the left.",
                "rationale": "The left vessel is positioned at Z=6, while the right vessel is at Z=2."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "What is the direction of particle flow through the tube over time?",
                "answer": "From the higher vessel to the lower vessel.",
                "rationale": "Potential energy drives the flow from high to low until equilibrium or depletion."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does a particle lose its shape as it squeezes through the tube?",
                "answer": "No.",
                "rationale": "The particles are rigid bodies with invariant geometric properties."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the length of the glass tube change while particles are flowing through it?",
                "answer": "No.",
                "rationale": "The tube is a passive rigid body with static metric dimensions."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What force is primarily responsible for the particles entering the lower vessel?",
                "answer": "Gravity.",
                "rationale": "The gravitational pull on the particles in the downward arm of the tube creates the pressure difference necessary for the siphon effect."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If both vessels were at the exact same height, would the particles continue to flow between them?",
                "answer": "No.",
                "rationale": "Without a height/pressure differential, there is no net force to drive the siphon."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine the exact air pressure inside the tube from the video?",
                "answer": "No.",
                "rationale": "Visual evidence shows mechanical flow but does not provide atmospheric or gas pressure readings."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the common name for this method of moving liquid over an obstacle without a pump?",
                "answer": "Siphoning.",
                "rationale": "World knowledge identifies the gravity-fed transfer through a tube as a siphon."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_120_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=120)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=120)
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