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
SCENE_ID = "103"
SCENE_NAME = f"Scene_{SCENE_ID}_TheHourglass"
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
    random.seed(103)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 100
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    
    # --- HOURGLASS GEOMETRY ---
    # Top Cone
    bpy.ops.mesh.primitive_cone_add(radius1=2.5, radius2=0.4, depth=4, location=(0, 0, 6))
    top_cone = bpy.context.active_object
    # Bottom Cone (Inverted)
    bpy.ops.mesh.primitive_cone_add(radius1=0.4, radius2=2.5, depth=4, location=(0, 0, 2))
    bottom_cone = bpy.context.active_object
    
    # Join and Hollow
    bpy.ops.object.select_all(action='DESELECT')
    top_cone.select_set(True)
    bottom_cone.select_set(True)
    bpy.context.view_layer.objects.active = top_cone
    bpy.ops.object.join()
    hourglass = bpy.context.active_object
    
    bpy.ops.object.modifier_add(type='SOLIDIFY')
    hourglass.modifiers["Solidify"].thickness = 0.1
    hourglass.data.materials.append(create_mat("Glass", (0.7, 0.8, 1.0), alpha=0.3))
    
    bpy.ops.rigidbody.object_add(); hourglass.rigid_body.type = 'PASSIVE'; hourglass.rigid_body.collision_shape = 'MESH'
    
    # "Sand" Particles (Spheres in top chamber)
    particle_count = 100
    for i in range(particle_count):
        z = 5.0 + (i // 10) * 0.3
        angle = (i % 10) * (math.pi * 2 / 10)
        dist = random.uniform(0, 1.2)
        px, py = math.cos(angle) * dist, math.sin(angle) * dist
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.15, location=(px, py, z))
        p = bpy.context.active_object
        p.data.materials.append(create_mat(f"Sand_{i}", (0.9, 0.8, 0.4)))
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.02
        p.rigid_body.friction = 0.8 # Sand is rough

    # Wide View Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 24
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (15, -25, 10)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-15, -25, 10)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -28, 8)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = hourglass
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Hourglass"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "If the camera moves to the right, does the narrow neck of the hourglass appear to move to the left or right in the frame?",
                "answer": "To the left.",
                "rationale": "Static world objects shift in the opposite direction of camera translation relative to the viewport."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the sand currently in the top chamber, the bottom chamber, or both?",
                "answer": "Both.",
                "rationale": "Particles are visible both depleting from the top cone and accumulating in the bottom cone simultaneously."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "What happens to the volume of sand in the top chamber as time progresses?",
                "answer": "It decreases.",
                "rationale": "Continuous flow through the neck removes mass from the upper section over time."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does a particle change its identity or size when it passes through the narrow neck?",
                "answer": "No.",
                "rationale": "The particles are rigid bodies that maintain physical properties through passage."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the total height of the entire hourglass structure change during the sand flow?",
                "answer": "No.",
                "rationale": "The structure is a passive rigid body with no movement or deformation."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Based on the way the particles form a pointed pile at the bottom, do they have high or low friction?",
                "answer": "High friction.",
                "rationale": "The ability to form a conical pile (angle of repose) indicates friction/interlocking between particles."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the neck of the hourglass were wider than the particles' starting distribution, would the flow be slower or faster?",
                "answer": "Faster.",
                "rationale": "A wider opening reduces constriction and allows a higher volume of mass to pass per second."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine the exact chemical composition of the 'sand' from the video?",
                "answer": "No, this cannot be inferred.",
                "rationale": "Visual properties show mechanical behavior but do not reveal chemical identity."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What would happen if you turned the hourglass upside down once the top was empty?",
                "answer": "The sand would start flowing back into the now-bottom chamber.",
                "rationale": "World knowledge of hourglass functionality and gravitational reliance."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_103_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # Fixed Camera
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=103)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=103)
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