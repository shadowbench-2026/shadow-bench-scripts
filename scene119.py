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
SCENE_ID = "119"
SCENE_NAME = f"Scene_{SCENE_ID}_Quicksand"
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

def create_mat(name, color, alpha=1.0, roughness=0.5):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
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
    random.seed(119)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 80
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 25))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # Transparent Sand Pit
    bpy.ops.mesh.primitive_cube_add(size=6, location=(0, 0, 3))
    pit = bpy.context.active_object
    bpy.ops.object.modifier_add(type='SOLIDIFY')
    pit.modifiers["Solidify"].thickness = 0.2
    pit.data.materials.append(create_mat("Glass", (0.8, 0.9, 1.0), alpha=0.3))
    bpy.ops.rigidbody.object_add(); pit.rigid_body.type = 'PASSIVE'; pit.rigid_body.collision_shape = 'MESH'

    # Loose Sand Particles
    # We use low friction to simulate the "quick" nature
    particle_count = 250
    for i in range(particle_count):
        px = random.uniform(-2.6, 2.6)
        py = random.uniform(-2.6, 2.6)
        pz = 0.5 + (i // 25) * 0.5
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(px, py, pz))
        p = bpy.context.active_object
        p.data.materials.append(create_mat(f"Sand_{i}", (0.8, 0.7, 0.4)))
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.05
        p.rigid_body.friction = 0.1 # Crucial for sinking

    # THE HEAVY BLOCK (Lead)
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 7))
    block = bpy.context.active_object
    block.name = "HeavyBlock"
    block.data.materials.append(create_mat("Lead", (0.1, 0.1, 0.1), roughness=0.9))
    bpy.ops.rigidbody.object_add()
    block.rigid_body.mass = 15.0 # High density causes it to "sink"
    block.rigid_body.friction = 0.2

    # Camera Setup
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 22
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (18, -25, 12)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-12, -22, 18)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -30, 15)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = pit
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Quicksand Simulation"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "If the camera orbits the pit clockwise, does the dark block appear to spin in the opposite direction in the image frame?",
                "answer": "Yes.",
                "rationale": "Relative to the camera's moving coordinate system, a stationary object appears to rotate in the opposite direction of the camera's orbital path."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the dark block land in the center of the particle bed or near one of the glass walls?",
                "answer": "In the center.",
                "rationale": "The block is dropped from a central X-Y position, maintaining its vertical alignment as it sinks."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the block stop moving immediately upon touching the sand surface?",
                "answer": "No, it continues to sink downward through the particles.",
                "rationale": "The loose packing of the particles provides insufficient upward force to arrest the heavy block's momentum."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "When the dark block is partially submerged, is the portion under the sand still solid?",
                "answer": "Yes.",
                "rationale": "The block is a rigid body; its physical integrity and shape are preserved even when occluded by the granular medium."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the total height of the glass pit change while the block is sinking?",
                "answer": "No.",
                "rationale": "The container is a passive rigid body with invariant metric height."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Based on the fact that the block sinks while the sand is displaced upward, is the block more or less dense than the sand pile?",
                "answer": "More dense.",
                "rationale": "In a granular bed, a high-density object will displace lighter particles and move toward the center of gravity."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the sand particles were replaced with a solid concrete block, would the dark block still sink?",
                "answer": "No.",
                "rationale": "A solid substrate provides a fixed normal force that prevents penetration, unlike the individual particles which can be displaced."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine the exact friction coefficient of the sand particles just by watching the block sink?",
                "answer": "No.",
                "rationale": "While we can infer friction is low enough to allow sinking, the exact numerical value is underdetermined visually."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the common name for a bed of loose particles that behaves like a fluid when disturbed?",
                "answer": "Quicksand.",
                "rationale": "World knowledge links the phenomenon of sinking in granular media to the term 'quicksand' or 'liquefied soil'."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_119_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # Fixed
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=119)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 13, 25, 37, 49, 62, 74, 86, 98, 110]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # Moving
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=119)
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