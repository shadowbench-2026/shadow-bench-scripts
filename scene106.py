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
SCENE_ID = "106"
SCENE_NAME = f"Scene_{SCENE_ID}_TheFunnelJam"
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
    random.seed(106)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 100
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # --- THE FUNNEL ---
    # Create a funnel using two cones and a boolean
    bpy.ops.mesh.primitive_cone_add(radius1=4.0, radius2=0.6, depth=5, location=(0, 0, 5))
    outer = bpy.context.active_object
    
    bpy.ops.mesh.primitive_cone_add(radius1=3.8, radius2=0.4, depth=5.2, location=(0, 0, 5.1))
    inner = bpy.context.active_object
    
    bpy.context.view_layer.objects.active = outer
    bool_mod = outer.modifiers.new(name="Hole", type='BOOLEAN')
    bool_mod.object = inner
    bool_mod.operation = 'DIFFERENCE'
    bpy.ops.object.modifier_apply(modifier="Hole")
    
    bpy.ops.object.select_all(action='DESELECT')
    inner.select_set(True); bpy.ops.object.delete()
    
    funnel = outer
    funnel.name = "Funnel"
    funnel.data.materials.append(create_mat("GlassFunnel", (0.7, 0.8, 1.0), alpha=0.3))
    bpy.ops.rigidbody.object_add(); funnel.rigid_body.type = 'PASSIVE'; funnel.rigid_body.collision_shape = 'MESH'

    # --- THE PARTICLES ---
    # High friction and larger size relative to neck causes the jam
    particle_count = 120
    radius = 0.22
    for i in range(particle_count):
        z = 4.5 + (i // 10) * 0.45
        angle = (i % 10) * (math.pi * 2 / 10)
        dist = random.uniform(0, 1.5)
        px, py = math.cos(angle) * dist, math.sin(angle) * dist
        
        bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=(px, py, z))
        p = bpy.context.active_object
        p.data.materials.append(create_mat(f"Grain_{i}", (0.9, 0.6, 0.2)))
        bpy.ops.rigidbody.object_add()
        p.rigid_body.mass = 0.05
        p.rigid_body.friction = 1.0  # Max friction to induce jamming
        p.rigid_body.restitution = 0.0

    # Wide View Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 20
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
    track.target = funnel
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Funnel Jam"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "In the video where the camera pans, does the funnel tilt or does the horizon line stay level?",
                "answer": "The horizon line stays level.",
                "rationale": "The camera is translating/panning, not rotating its roll axis, so the world's 'up' remains consistent."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "As the camera moves, do the particles appear to be inside the funnel or floating in front of it?",
                "answer": "Inside the funnel.",
                "rationale": "Occlusion cues and the semi-transparent glass material confirm the particles are contained within the conical boundary."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Initially, particles flow out of the bottom. What happens to the flow at the end of the video?",
                "answer": "The flow stops completely (jams).",
                "rationale": "The particles form a bridge at the narrow neck, halting all downward progress."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "When the flow stops, have the particles at the bottom of the funnel merged into a single solid block?",
                "answer": "No.",
                "rationale": "They remain individual spheres that are simply interlocked; they have not undergone a phase change."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What is the most likely cause of the jam: the particles are too large for the hole, or they are sticking together due to friction?",
                "answer": "Sticking together due to friction/interlocking.",
                "rationale": "Individual particles are smaller than the opening, but multiple particles trying to pass at once create an arch."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the funnel were shaken or vibrated, would the jam likely break?",
                "answer": "Yes.",
                "rationale": "Vibration disrupts the force arches (bridges) and allows gravity to re-settle the particles for continued flow."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine if the funnel is made of plastic or tempered glass just by looking at the video?",
                "answer": "Cannot be inferred.",
                "rationale": "Visual transparency and collision behavior are shown, but the material's specific chemical composition or break-strength is not tested."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Why doesn't the sand flow upward out of the top of the funnel?",
                "answer": "Because gravity pulls it downward.",
                "rationale": "World knowledge of gravity dictates the primary direction of motion for unsupported mass."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_106_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # Fixed
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=106)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # Moving
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=106)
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