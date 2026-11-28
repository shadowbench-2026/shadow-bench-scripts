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
SCENE_ID = "109"
SCENE_NAME = f"Scene_{SCENE_ID}_Viscosity"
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
    random.seed(109)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 60
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=50, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))

    # --- TWO FUNNELS ---
    funnel_positions = [(-5, 0, 5), (5, 0, 5)]
    for pos in funnel_positions:
        bpy.ops.mesh.primitive_cone_add(radius1=3.0, radius2=0.8, depth=4, location=pos)
        outer = bpy.context.active_object
        bpy.ops.mesh.primitive_cone_add(radius1=2.8, radius2=0.6, depth=4.2, location=(pos[0], pos[1], pos[2]+0.1))
        inner = bpy.context.active_object
        
        bpy.context.view_layer.objects.active = outer
        bool_mod = outer.modifiers.new(name="Hole", type='BOOLEAN')
        bool_mod.object = inner
        bool_mod.operation = 'DIFFERENCE'
        bpy.ops.object.modifier_apply(modifier="Hole")
        
        bpy.ops.object.select_all(action='DESELECT')
        inner.select_set(True); bpy.ops.object.delete()
        
        outer.data.materials.append(create_mat("Glass", (0.8, 0.9, 1.0), alpha=0.3))
        bpy.ops.rigidbody.object_add(); outer.rigid_body.type = 'PASSIVE'; outer.rigid_body.collision_shape = 'MESH'

    # --- PARTICLES ---
    # Left: Water (Blue, Low Friction, No Damping)
    # Right: Honey (Gold, High Friction, High Damping)
    types = [
        {"name": "Water", "color": (0.1, 0.4, 0.9), "pos_x": -5, "fric": 0.05, "damp": 0.0},
        {"name": "Honey", "color": (0.9, 0.7, 0.1), "pos_x": 5, "fric": 0.9, "damp": 0.8}
    ]
    
    for t in types:
        for i in range(80):
            z = 5.5 + (i // 8) * 0.4
            angle = (i % 8) * (math.pi * 2 / 8)
            dist = random.uniform(0, 1.2)
            px, py = t["pos_x"] + math.cos(angle) * dist, math.sin(angle) * dist
            
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, location=(px, py, z))
            p = bpy.context.active_object
            p.data.materials.append(create_mat(f"{t['name']}_{i}", t["color"]))
            bpy.ops.rigidbody.object_add()
            p.rigid_body.mass = 0.1
            p.rigid_body.friction = t["fric"]
            p.rigid_body.linear_damping = t["damp"]

    # Camera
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
        cam_obj.location = (0, -32, 12)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Viscosity Comparison"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the camera rotation make the blue particles appear to fall faster than the gold ones?",
                "answer": "No.",
                "rationale": "Camera motion is horizontal (lateral) and does not affect the relative vertical velocity of the falling particles in world space."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Which particles—blue or gold—clear their funnel first?",
                "answer": "Blue particles.",
                "rationale": "The blue particles have lower resistance and flow out of the funnel much faster than the gold ones."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Describe the difference in trajectory between the two particle types as they hit the floor.",
                "answer": "Blue particles bounce and scatter widely, while gold particles land sluggishly and stay in a clump.",
                "rationale": "Internal damping and friction in the gold particles absorb kinetic energy, preventing scattering."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Based on the flow rate, which substance is intended to represent a higher viscosity?",
                "answer": "The gold particles.",
                "rationale": "High viscosity correlates with slower flow through a constriction and higher resistance to motion."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the friction of the gold particles were reduced to zero, would they still flow slower than the blue ones?",
                "answer": "No, they would flow at a similar high speed.",
                "rationale": "Friction and damping are the variables causing the slow flow; removing them removes the 'viscous' behavior."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Why do the gold particles stay on the sides of the funnel longer than the blue ones?",
                "answer": "Due to higher friction (adhesion-like behavior).",
                "rationale": "Viscous fluids often 'cling' to containers more than non-viscous ones due to high internal and surface resistance."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_109_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=109)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=109)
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