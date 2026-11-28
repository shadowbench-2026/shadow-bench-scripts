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
SCENE_ID = "111"
SCENE_NAME = f"Scene_{SCENE_ID}_Erosion"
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

def create_mat(name, color, roughness=0.5):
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
    random.seed(111)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 100
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    floor.rigid_body.friction = 0.5

    # The Retaining Wall (Movable)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(5, 0, 2))
    wall = bpy.context.active_object
    wall.name = "RetainingWall"
    wall.scale = (0.5, 6, 2)
    wall.data.materials.append(create_mat("WallStone", (0.3, 0.3, 0.3)))
    
    bpy.ops.rigidbody.object_add()
    wall.rigid_body.mass = 3.0
    wall.rigid_body.friction = 0.6
    wall.rigid_body.collision_shape = 'BOX'

    # Particle Stream (High-speed horizontal emitters)
    particle_count = 180
    for i in range(particle_count):
        z_start = 3 + random.uniform(-0.5, 0.5)
        x_start = -18 + (i * 0.1)
        y_start = random.uniform(-2, 2)
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, location=(x_start, y_start, z_start))
        p = bpy.context.active_object
        p.data.materials.append(create_mat(f"Sand_{i}", (0.8, 0.6, 0.4)))
        
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.15
        p.rigid_body.type = 'ACTIVE'
        p.rigid_body.kinematic = True
        
        # Give them "velocity" via animation frames
        p.keyframe_insert("location", frame=1)
        p.location = (x_start + 8, y_start, z_start)
        p.keyframe_insert("location", frame=5)
        
        p.keyframe_insert("rigid_body.kinematic", frame=5)
        p.rigid_body.kinematic = False
        p.keyframe_insert("rigid_body.kinematic", frame=6)

    # Wide View Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 22
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (25, -25, 12)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-5, -35, 18)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (10, -35, 14)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = wall
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Erosion Interaction"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "In the video where the camera pans left, the particles seem to curve in the air. Is this curve caused by wind or camera motion?",
                "answer": "Camera motion.",
                "rationale": "The particles follow a straight horizontal path in world-space; the apparent curvature is a projection artifact of camera translation during high-speed motion."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the dark gray wall start in front of or behind the particle stream from the camera's initial view?",
                "answer": "Behind the path of the particles (particles hit the side facing the emitter).",
                "rationale": "The stream originates from the left and hits the wall's front-facing surface relative to the emitter's position."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the wall slide along the floor at a constant speed, or does it accelerate as more particles hit it?",
                "answer": "It accelerates or moves in jolts as momentum accumulates.",
                "rationale": "Movement occurs once the collective impulse of multiple particle impacts overcomes the wall's static friction."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "When a brown particle is stuck between the wall and the floor, does it disappear or continue to exist?",
                "answer": "It continues to exist.",
                "rationale": "Object permanence ensures the rigid body persists even when occluded or wedged between larger structures."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "As the wall is pushed backward, does its actual height from the floor surface change?",
                "answer": "No, it remains a rigid 2-unit high wall.",
                "rationale": "Horizontal displacement does not alter the intrinsic metric height of the rigid body."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Based on the fact that the wall eventually moves, are the particles likely made of foam or a denser material like stone?",
                "answer": "A denser material like stone.",
                "rationale": "Moving a massive gray wall requires the collective impulse of particles with significant mass/density; foam would likely bounce off without affecting the wall's position."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the floor were perfectly frictionless (ice), would the wall move sooner or later than it does now?",
                "answer": "Sooner.",
                "rationale": "Without static friction to hold it in place, the very first particle impacts would trigger displacement."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine the exact friction coefficient between the wall and the floor just by watching this video?",
                "answer": "No, this cannot be inferred precisely.",
                "rationale": "The video shows that friction exists and is eventually overcome, but the specific numerical value (e.g., 0.5 vs 0.6) is underdetermined."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What would happen to the particles if the floor were removed and replaced by a bottomless pit?",
                "answer": "They would continue to fall downward due to gravity.",
                "rationale": "World knowledge of gravity dictates that all unsupported mass accelerates toward the center of the earth."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_111_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # Fixed
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=111)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # Moving
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=111)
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