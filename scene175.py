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
# Output belongs beside the scripts folder, not inside it: a single
# dirname() here put 327 MB of rendered frames into "scripts final".
OUTPUT_ROOT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "175"
SCENE_NAME = f"Scene_{SCENE_ID}_WetSurfaceSplash"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.9, 0.9, 0.9, 1.0)

def create_mat(name, color, roughness=0.5, specular=0.5):
    mat = bpy.data.materials.new(name=name)
    # Attached schema palette: primary blue, measured body orange,
    # third references amber/purple, scenery neutral gray, receivers desaturated.
    role = name.lower()
    if any(k in role for k in ("floor", "ground", "wall", "ceiling", "platform", "ramp", "road", "asphalt", "stone", "stand", "table", "grid", "reference", "grey", "gray")):
        color = (0.52, 0.55, 0.58)
    elif any(k in role for k in ("shadow", "receiver")):
        color = (0.72, 0.75, 0.78)
    elif any(k in role for k in ("box", "block", "domino", "weight", "target", "body", "door", "barrier", "cube", "wood")):
        color = (0.90, 0.28, 0.04)
    elif any(k in role for k in ("purple", "violet")):
        color = (0.48, 0.08, 0.68)
    elif any(k in role for k in ("amber", "gold", "yellow", "third", "trigger")):
        color = (0.88, 0.52, 0.05)
    else:
        color = (0.04, 0.20, 0.86)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Specular IOR Level'].default_value = specular
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE WET FLOOR ---
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "WetFloor"
    # Low roughness + High specular = Wet Look
    floor.data.materials.append(create_mat("WetPavement", (0.1, 0.1, 0.1), roughness=0.02, specular=1.0))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.rigid_body.friction = 0.1 # Slippery when wet

    # --- THE SLIDER (Cube) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-8, 0, 0.5))
    slider = bpy.context.active_object
    slider.name = "Slider"
    slider.data.materials.append(create_mat("PlasticCube", (0.8, 0.2, 0.1), roughness=0.5))
    
    # Physics: Kinematic for controlled slide
    bpy.ops.rigidbody.object_add()
    slider.rigid_body.kinematic = True
    
    # --- ANIMATION: SLIDING ---
    slider.location = (-8, 0, 0.5); slider.keyframe_insert(data_path="location", frame=1)
    slider.location = (8, 0, 0.5); slider.keyframe_insert(data_path="location", frame=80)

    # --- THE SPLASH ---
    # Deterministic animated droplets are used instead of the removed/legacy
    # particle API so Blender 5.2 renders the same benchmark reliably.
    water_mat = create_mat("Water", (0.8, 0.9, 1.0), roughness=0.0, specular=1.0)
    random.seed(175)
    for i in range(36):
        x0 = -7.5 + (i % 18) * 0.45
        y0 = (i // 18 - 0.5) * 0.35
        z0 = 0.08 + random.uniform(0.0, 0.12)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(x0, y0, z0))
        droplet = bpy.context.active_object
        droplet.name = f"Droplet_{i:02d}"
        droplet.data.materials.append(water_mat)
        droplet.scale = (1.0, 1.0, 0.5)
        droplet.hide_render = True
        start_frame = 8 + (i % 18) * 3
        end_frame = min(start_frame + 12, 78)
        droplet.hide_render = True
        droplet.keyframe_insert(data_path="hide_render", frame=max(1, start_frame - 1))
        droplet.hide_render = False
        droplet.keyframe_insert(data_path="hide_render", frame=start_frame)
        droplet.location = (x0, y0, z0)
        droplet.keyframe_insert(data_path="location", frame=start_frame)
        droplet.location = (x0 - 0.25, y0 + random.uniform(-0.12, 0.12), z0 + random.uniform(0.25, 0.55))
        droplet.keyframe_insert(data_path="location", frame=min(start_frame + 5, 80))
        droplet.location = (x0 - 0.5, y0 + random.uniform(-0.18, 0.18), z0 + 0.05)
        droplet.keyframe_insert(data_path="location", frame=end_frame)
        droplet.hide_render = True
        droplet.keyframe_insert(data_path="hide_render", frame=min(end_frame + 1, 120))

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (12, -12, 6)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -15, 4)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -18, 5)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Wet Surface: Sliding with Splash"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the floor surface matte or reflective?",
                "answer": "Reflective.",
                "rationale": "The low roughness and high specular values create mirror-like reflections on the floor."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the splash appear behind or in front of the moving red cube?",
                "answer": "Behind.",
                "rationale": "Particles are emitted from the contact point as the cube moves forward, leaving a trail."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the splash happen for the entire duration of the slide?",
                "answer": "Yes, from frame 5 to 75.",
                "rationale": "The particle emission is keyframed to match the active sliding phase."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Do the water droplets eventually disappear from the view?",
                "answer": "Yes.",
                "rationale": "The particle lifetime is set to 10 frames, after which they are removed."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the red cube change its height while sliding?",
                "answer": "No.",
                "rationale": "The Z-coordinate is constant at 0.5 throughout the animation."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What does the presence of a splash indicate about the floor's condition?",
                "answer": "It is wet or covered in a liquid layer.",
                "rationale": "Splashes only occur during contact with fluids; a dry surface would only produce friction or dust."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the floor were dry and rough, what would happen instead of a splash?",
                "answer": "There would be no splash, and the cube would likely slow down faster due to higher friction.",
                "rationale": "Dry surfaces do not exhibit fluid displacement (splashing)."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is the depth of the water visible on the floor?",
                "answer": "No, it is inferred to be a thin layer.",
                "rationale": "The floor is a flat plane with a wet material; the 'liquid' is represented by effects, not a 3D volume."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the common term for a vehicle losing traction on a wet surface like this?",
                "answer": "Hydroplaning (or Aquaplaning).",
                "rationale": "Hydroplaning occurs when a layer of water builds up between the wheels and the road surface."
            }
        ]
    }
    with open(os.path.join(SCENE_DIR, f"scene_{SCENE_ID}_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # Replace previous rendered images rather than accumulating stale frames.
        for _d in (IMAGES_DIR_FIXED, IMAGES_DIR_MOVING):
            os.makedirs(_d, exist_ok=True)
            for _name in os.listdir(_d):
                if _name.lower().endswith((".png", ".jpg", ".jpeg")):
                    try:
                        os.remove(os.path.join(_d, _name))
                    except OSError:
                        pass
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=175)
        for f in [5, 12, 20, 28, 36, 45, 54, 63, 72, 82]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=175)
        for f in [5, 12, 20, 28, 36, 45, 54, 63, 72, 82]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()