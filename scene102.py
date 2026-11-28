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
SCENE_ID = "102"
SCENE_NAME = f"Scene_{SCENE_ID}_TheOverflow"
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
    random.seed(102)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    # High substeps to prevent particles from phasing through the cup
    bpy.context.scene.rigidbody_world.substeps_per_frame = 80
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    
    # Hollow Cup
    bpy.ops.mesh.primitive_cylinder_add(radius=2.0, depth=4, location=(0, 0, 2))
    outer = bpy.context.active_object
    bpy.ops.mesh.primitive_cylinder_add(radius=1.8, depth=4, location=(0, 0, 2.3)) # Hollow it out
    inner = bpy.context.active_object
    
    bpy.context.view_layer.objects.active = outer
    bool_mod = outer.modifiers.new(name="Hole", type='BOOLEAN')
    bool_mod.object = inner
    bool_mod.operation = 'DIFFERENCE'
    bpy.ops.object.modifier_apply(modifier="Hole")
    
    bpy.ops.object.select_all(action='DESELECT')
    inner.select_set(True); bpy.ops.object.delete()
    
    cup = outer
    cup.name = "Cup"
    cup.data.materials.append(create_mat("GlassCup", (0.7, 0.8, 1.0), alpha=0.3))
    bpy.ops.rigidbody.object_add(); cup.rigid_body.type = 'PASSIVE'; cup.rigid_body.collision_shape = 'MESH'
    
    # "Water" Particles (Pre-filling the cup)
    particle_count = 120
    for i in range(particle_count):
        # Initial stack inside the cup
        z = 0.5 + (i // 10) * 0.4
        angle = (i % 10) * (math.pi * 2 / 10)
        dist = random.uniform(0, 1.5)
        px, py = math.cos(angle) * dist, math.sin(angle) * dist
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, location=(px, py, z))
        p = bpy.context.active_object
        p.data.materials.append(create_mat(f"Water_{i}", (0.1, 0.5, 0.9)))
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.05
        p.rigid_body.friction = 0.1 # Slippery "water"

    # The Stone (Dropped later)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(0, 0, 10))
    stone = bpy.context.active_object
    stone.name = "Stone"
    stone.data.materials.append(create_mat("StoneMat", (0.3, 0.2, 0.2)))
    bpy.ops.rigidbody.object_add()
    stone.rigid_body.mass = 5.0 # Heavy to cause displacement
    
    # Wide Camera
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
        cam_obj.location = (0, -28, 15)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = cup
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Overflow"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "If the camera orbits the cup clockwise, which way does the background appear to move in the video frame?",
                "answer": "To the left.",
                "rationale": "A clockwise camera orbit causes static background elements to pan in the opposite direction (counter-clockwise/left) relative to the image frame."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the stone land in the center of the cup or hit the rim?",
                "answer": "Center of the cup.",
                "rationale": "The stone's trajectory is aligned with the central Z-axis of the cylinder."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the 'overflow' of blue particles occur before or after the stone enters the cup?",
                "answer": "After.",
                "rationale": "The displacement of volume by the stone is the causal event that forces the particles upward and outward."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "When the stone is submerged under the blue particles, can we assume it has vanished?",
                "answer": "No.",
                "rationale": "Object identity is maintained; its presence is still inferred by the sustained displacement of the particles around it."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the size of the stone appear to change as the camera moves closer or further away?",
                "answer": "No, its physical dimensions are invariant.",
                "rationale": "Apparent size changes are a result of perspective, but metric properties of the rigid body are stable."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Based on the fact that the stone sinks to the bottom and pushes particles out, is the stone more or less dense than the particles?",
                "answer": "More dense.",
                "rationale": "A denser object with high mass displaces lighter particles and overcomes their collective resistance to sink."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the cup were empty when the stone fell, would any blue particles spill onto the floor?",
                "answer": "No.",
                "rationale": "The spill is a direct consequence of the interaction between the stone's volume and the pre-existing particles."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine the exact temperature of the particles from the video?",
                "answer": "No, this cannot be inferred.",
                "rationale": "Temperature is a non-visual thermal property that does not affect the rigid body dynamics shown."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Why do the particles fall 'down' toward the floor instead of floating up when pushed out of the cup?",
                "answer": "Due to gravity.",
                "rationale": "World knowledge of gravity dictates that objects with mass accelerate toward the ground plane when unsupported."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_102_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # Fixed Camera
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=102)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=102)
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