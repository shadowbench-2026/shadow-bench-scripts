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
SCENE_ID = "105"
SCENE_NAME = f"Scene_{SCENE_ID}_TheAvalanche"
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
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 60
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    floor.rigid_body.friction = 0.8 # Rough floor to support the pile
    
    # --- THE PILE ---
    sphere_radius = 0.4
    layers = 8
    pile_mat = create_mat("SnowBall", (0.9, 0.9, 1.0))
    
    for z_layer in range(layers):
        current_layer_size = layers - z_layer
        for x in range(current_layer_size):
            for y in range(current_layer_size):
                # Centering logic for a pyramid-like pile
                pos_x = (x - (current_layer_size - 1) / 2) * (sphere_radius * 2.1)
                pos_y = (y - (current_layer_size - 1) / 2) * (sphere_radius * 2.1)
                pos_z = sphere_radius + (z_layer * (sphere_radius * 1.8))
                
                bpy.ops.mesh.primitive_uv_sphere_add(radius=sphere_radius, location=(pos_x, pos_y, pos_z))
                s = bpy.context.active_object
                s.data.materials.append(pile_mat)
                bpy.ops.rigidbody.object_add()
                s.rigid_body.mass = 0.1
                s.rigid_body.friction = 0.6
                s.rigid_body.restitution = 0.1

    # --- THE DISTURBER (Trigger Object) ---
    # A block placed at the bottom edge of the pile
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(3, 0, 0.5))
    disturber = bpy.context.active_object
    disturber.name = "Disturber"
    disturber.scale = (1, 2, 0.5)
    disturber.data.materials.append(create_mat("TriggerRed", (0.8, 0.1, 0.1)))
    
    bpy.ops.rigidbody.object_add()
    disturber.rigid_body.type = 'PASSIVE'
    disturber.rigid_body.kinematic = True
    disturber.rigid_body.friction = 1.0
    
    # Animate it pulling out at frame 30
    disturber.location = (3, 0, 0.5)
    disturber.keyframe_insert(data_path="location", frame=30)
    disturber.location = (10, 0, 0.5)
    disturber.keyframe_insert(data_path="location", frame=60)

    # Wide View Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 24
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (15, -20, 10)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-15, -20, 10)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -25, 12)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor # Aim at the center of the base
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Avalanche"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "If the camera pans to the left, does the pile of spheres appear to move to the right or stay centered in the image frame?",
                "answer": "To the right.",
                "rationale": "In a stationary world, camera motion in one direction causes world objects to shift in the opposite direction relative to the frame."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Where is the red block located relative to the pile: underneath the center or at the bottom edge?",
                "answer": "At the bottom edge.",
                "rationale": "Visual evidence shows the block is positioned against one of the base sides of the pyramid-shaped pile."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the collapse of the spheres start at the top of the pile or near the red block first?",
                "answer": "Near the red block first.",
                "rationale": "The disturbance starts at the base; the loss of support propagates upward as a chain reaction."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "When a sphere from the top layer falls and rolls away, does its color or shape change?",
                "answer": "No.",
                "rationale": "The objects are rigid spheres with persistent identity and properties throughout the motion."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "During the entire video, does the floor itself move or tilt?",
                "answer": "No.",
                "rationale": "The floor is a stable, passive rigid body serving as the global frame of reference."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Before the red block moves, the pile is stationary. Does this imply the spheres are glued together or just stable under gravity?",
                "answer": "Stable under gravity.",
                "rationale": "The fact that they collapse immediately when the block moves indicates they were held by friction and structural support, not a permanent bond."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the red block were moved away extremely slowly over an hour, would the avalanche happen as violently?",
                "answer": "No, it would likely be a series of smaller, less energetic adjustments.",
                "rationale": "The speed of the trigger affects the kinetic energy release and momentum of the cascading spheres."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine if the spheres are solid wood or solid plastic based only on this video?",
                "answer": "No, this cannot be inferred with certainty.",
                "rationale": "While the behavior shows they are solid, the specific density difference between plastic and wood is not distinguishable from motion alone without a known force scale."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What common natural phenomenon does this simulation resemble?",
                "answer": "A landslide or a snow avalanche.",
                "rationale": "Both involve a stable accumulation of material that suddenly fails due to a base disturbance or external force."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_105_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # Fixed Camera
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=105)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 13, 25, 37, 49, 62, 74, 86, 98, 110]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=105)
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