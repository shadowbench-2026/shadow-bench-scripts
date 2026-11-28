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
SCENE_ID = "118"
SCENE_NAME = f"Scene_{SCENE_ID}_GranularFriction"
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

def create_mat(name, color, roughness=0.5, alpha=1.0):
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
    random.seed(118)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.substeps_per_frame = 60
    
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    
    # Floor (Global)
    bpy.ops.mesh.primitive_plane_add(size=100, location=(0, 0, -0.1))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("Floor", (0.1, 0.1, 0.1)))

    # --- LANE 1: THE SAND ---
    # Container for sand
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-5, 10, 0.1))
    sand_trough = bpy.context.active_object
    sand_trough.scale = (4, 25, 0.2)
    bpy.ops.rigidbody.object_add(); sand_trough.rigid_body.type = 'PASSIVE'
    sand_trough.data.materials.append(create_mat("Trough", (0.3, 0.3, 0.3)))

    # Sand Particles
    for i in range(150):
        px = random.uniform(-6.5, -3.5)
        py = random.uniform(-10, 30)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(px, py, 0.4))
        p = bpy.context.active_object
        p.data.materials.append(create_mat("Sand", (0.7, 0.6, 0.4), roughness=1.0))
        bpy.ops.rigidbody.object_add()
        p.rigid_body.friction = 0.9
        p.rigid_body.mass = 0.05

    # --- LANE 2: THE ICE ---
    bpy.ops.mesh.primitive_plane_add(size=1, location=(5, 10, 0.21))
    ice = bpy.context.active_object
    ice.scale = (4, 25, 1)
    bpy.ops.rigidbody.object_add(); ice.rigid_body.type = 'PASSIVE'
    ice.rigid_body.friction = 0.01
    ice.data.materials.append(create_mat("Ice", (0.4, 0.7, 1.0), roughness=0.01, alpha=0.6))

    # --- THE BOXES ---
    lanes = [(-5, "Box_Sand", (0.8, 0.2, 0.1)), (5, "Box_Ice", (0.1, 0.2, 0.8))]
    for lx, name, color in lanes:
        bpy.ops.mesh.primitive_cube_add(size=1.5, location=(lx, -12, 1.2))
        box = bpy.context.active_object
        box.name = name
        box.data.materials.append(create_mat(f"Mat_{name}", color))
        bpy.ops.rigidbody.object_add()
        box.rigid_body.mass = 2.0
        
        # Launching velocity (Kinematic trick)
        box.rigid_body.kinematic = True
        box.keyframe_insert("location", frame=1)
        box.location.y = -8
        box.keyframe_insert("location", frame=5)
        box.keyframe_insert("rigid_body.kinematic", frame=5)
        box.rigid_body.kinematic = False
        box.keyframe_insert("rigid_body.kinematic", frame=6)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 20
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (20, -15, 15)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-20, 20, 20)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -25, 25)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = ice # Center of lanes
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Granular Friction Comparison"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "In the video with camera motion, the ice lane appears to rotate. Is the lane physically turning on the floor?",
                "answer": "No, the camera is orbiting the scene.",
                "rationale": "Static objects maintain their relative distance; the apparent rotation is a projection of the camera's curved path."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Which box is on the left side from the camera's initial perspective: the one on sand or the one on ice?",
                "answer": "The one on sand.",
                "rationale": "The sand lane is positioned at X = -5, while the ice is at X = +5."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Which box travels a further total distance before coming to a stop?",
                "answer": "The box on the ice.",
                "rationale": "Lower resistive forces allow the box to preserve its kinetic energy for a longer duration."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "When the red box plows through the sand and gets partially covered in particles, has it merged with the sand?",
                "answer": "No, it remains a distinct rigid cube.",
                "rationale": "Identity is persistent; the sand is a separate many-body medium interacting with the box's surface."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Do the two boxes have different physical dimensions?",
                "answer": "No, they are identical in size.",
                "rationale": "The boxes are generated with the same 1.5-unit size parameter."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why does the red box slow down faster than the blue box?",
                "answer": "It experiences higher friction and displacement resistance from the sand particles.",
                "rationale": "The medium (sand) exerts more resistive force than the smooth ice surface."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the sand particles were replaced with smooth ball bearings, would the red box stop as quickly?",
                "answer": "No, it would likely travel further.",
                "rationale": "Rolling friction from smooth bearings is significantly lower than sliding/plowing friction of rough sand."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you determine if the boxes are empty or full of lead just by watching their motion?",
                "answer": "No, this is underdetermined.",
                "rationale": "While we see the effect of friction, without a known force measurement or collision, the absolute density cannot be confirmed."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Which lane represents a common winter hazard for vehicles?",
                "answer": "The ice lane.",
                "rationale": "Ice is known for extremely low friction, making it difficult for objects to stop or maintain traction."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, "scene_118_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=118)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=118)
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