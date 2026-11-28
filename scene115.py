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
SCENE_ID = "115"
SCENE_NAME = f"Scene_{SCENE_ID}_TheWave"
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

def create_mat(name, color, roughness=0.1):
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
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 100
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor and Trough
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # Trough walls to keep particles in a line
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
    trough = bpy.context.active_object
    trough.scale = (20, 1.2, 0.5)
    trough.data.materials.append(create_mat("TroughMat", (0.2, 0.2, 0.2)))
    bpy.ops.rigidbody.object_add(); trough.rigid_body.type = 'PASSIVE'; trough.rigid_body.collision_shape = 'BOX'

    # Particles (The Bed)
    particle_count = 60
    radius = 0.3
    p_mat = create_mat("ParticleBlue", (0.1, 0.4, 0.8))
    for i in range(particle_count):
        px = -18 + (i * (radius * 2.05))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=(px, 0, radius))
        p = bpy.context.active_object
        p.data.materials.append(p_mat)
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.5
        p.rigid_body.restitution = 0.9 # High elasticity for pulse travel
        p.rigid_body.friction = 0.05

    # THE PISTON (Impulse Source)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-20, 0, 0.5))
    piston = bpy.context.active_object
    piston.scale = (0.5, 1, 0.5)
    piston.data.materials.append(create_mat("PistonRed", (0.8, 0.1, 0.1)))
    bpy.ops.rigidbody.object_add(); piston.rigid_body.type = 'PASSIVE'; piston.rigid_body.kinematic = True
    
    # Strike at frame 20
    piston.keyframe_insert("location", frame=15)
    piston.location = (-18.5, 0, 0.5)
    piston.keyframe_insert("location", frame=20)
    piston.location = (-20, 0, 0.5)
    piston.keyframe_insert("location", frame=25)

    # Wide View Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 25
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (20, -15, 10)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-20, -15, 10)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -22, 12)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = trough
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Wave Pulse"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "In the moving camera video, does the trough slide to the right or does the camera pan to the left?",
                "answer": "The camera pans to the left.",
                "rationale": "Static objects like the floor grid show a consistent perspective shift, confirming camera-induced motion."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the red piston located at the start or the end of the particle line?",
                "answer": "At the start.",
                "rationale": "The piston is positioned on the negative X-axis side where the motion originates."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the last particle in the line move at the same time the piston strikes the first particle?",
                "answer": "No, there is a delay as the pulse travels through the line.",
                "rationale": "Energy propagation through successive collisions takes time to reach the opposite end."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the first blue particle travel all the way to the other end of the trough?",
                "answer": "No, it only moves a short distance.",
                "rationale": "In a wave pulse, energy moves through the medium, but the individual particles of the medium remain near their original positions."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the spacing between the trough walls change during the collision?",
                "answer": "No.",
                "rationale": "The trough is a rigid passive body; its metric width is an invariant."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Based on how far the pulse travels, are the particles likely made of soft rubber or hard steel?",
                "answer": "Hard steel.",
                "rationale": "The high elasticity (restitution) allows the momentum pulse to travel through many particles without being absorbed immediately."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If there were large gaps between every particle, would the pulse travel as efficiently?",
                "answer": "No, it would be much slower or stop entirely.",
                "rationale": "Momentum transfer requires contact; gaps would require each particle to travel across the gap, slowing the wave speed."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine the exact weight of a single particle in kilograms from the video?",
                "answer": "No.",
                "rationale": "Visual evidence shows relative momentum transfer but doesn't provide absolute mass measurements."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What common scientific toy uses this exact principle of momentum transfer?",
                "answer": "Newton's Cradle.",
                "rationale": "The setup of striking one end of a line of spheres to see energy exit the other end is the defining feature of a Newton's Cradle."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_115_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=115)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=115)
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