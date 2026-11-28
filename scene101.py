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
SCENE_ID = "101"
SCENE_NAME = f"Scene_{SCENE_ID}_ThePour"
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
    random.seed(101)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 60
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    
    # Hollow Cup via Boolean
    bpy.ops.mesh.primitive_cylinder_add(radius=1.5, depth=4, location=(0, 0, 2))
    outer = bpy.context.active_object
    bpy.ops.mesh.primitive_cylinder_add(radius=1.3, depth=4, location=(0, 0, 2.2))
    inner = bpy.context.active_object
    
    bpy.context.view_layer.objects.active = outer
    bool_mod = outer.modifiers.new(name="Hole", type='BOOLEAN')
    bool_mod.object = inner
    bool_mod.operation = 'DIFFERENCE'
    bpy.ops.object.modifier_apply(modifier="Hole")
    
    bpy.ops.object.select_all(action='DESELECT')
    inner.select_set(True)
    bpy.ops.object.delete()
    
    cup = outer
    cup.name = "Cup"
    cup.data.materials.append(create_mat("GlassCup", (0.7, 0.8, 1.0), alpha=0.4))
    bpy.ops.rigidbody.object_add()
    cup.rigid_body.type = 'PASSIVE'
    cup.rigid_body.collision_shape = 'MESH'
    
    # Particles
    particle_count = 80
    for i in range(particle_count):
        z_start = 12 + (i * 0.4)
        x_off = random.uniform(-0.3, 0.3)
        y_off = random.uniform(-0.3, 0.3)
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(x_off, y_off, z_start))
        p = bpy.context.active_object
        p.data.materials.append(create_mat(f"P_{i}", (0.1, 0.3, 0.9)))
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.1
        p.rigid_body.collision_shape = 'SPHERE'

    # Wide View Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 20 
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (18, -25, 14)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-18, -25, 14)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -32, 14)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = cup
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'
    return cup

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Pour"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "In the video with a moving viewpoint, the floor appears to slide to the right. Is the floor actually moving in world space?",
                "answer": "No, the camera is panning left, creating the illusion of floor motion.",
                "rationale": "The relationship between the cup and the floor is static; both remain stationary relative to each other."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "From the perspective of the camera looking down at the cup, is the particle emitter located directly above the cup or offset to the side?",
                "answer": "Directly above.",
                "rationale": "The particles fall vertically into the center of the cup's opening regardless of the camera's angle."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "If we track a single particle from the top of the screen, does it follow a straight vertical path or a curved parabolic path?",
                "answer": "A straight vertical path.",
                "rationale": "There is no horizontal velocity or wind force applied; gravity acts purely on the Z-axis."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "When a particle reaches the bottom and is buried by subsequent spheres, does it disappear from the simulation?",
                "answer": "No, it remains as a physical volume supporting the spheres above it.",
                "rationale": "Object permanence in a physics engine ensures rigid bodies occupy space even when occluded."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "As the camera pans, does the height of the cup's rim relative to the floor change?",
                "answer": "No, the height remains constant.",
                "rationale": "Metric relations are stable; the distance from floor to rim is an invariant physical property."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Based on the particles forming a stable pile rather than splashing like water, are they likely solid or liquid?",
                "answer": "Solid particles.",
                "rationale": "The formation of a 'pile' with a specific angle of repose is a characteristic of granular solid matter."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the camera were fixed to the cup's rim instead of the world, would the particles appear to move sideways as they fall?",
                "answer": "No, they would appear to drop perfectly straight.",
                "rationale": "Removing camera rotation relative to the world frame would remove the apparent lateral drift."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "By looking only at the video, can you determine if the particles are hollow or solid inside?",
                "answer": "Information is insufficient.",
                "rationale": "The surface behavior and mass-to-volume ratio are visible, but the internal structure of the spheres cannot be determined visually."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What common physical force is responsible for the particles falling toward the cup?",
                "answer": "Gravity.",
                "rationale": "Downward acceleration toward a floor surface is the standard manifestation of gravitational pull."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_101_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # 1. FIXED VIEW
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=101)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. MOVING VIEW
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=101)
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