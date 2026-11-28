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
SCENE_ID = "130"
SCENE_NAME = f"Scene_{SCENE_ID}_MirrorCollision"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.8, 0.8, 0.8, 1.0)

    # Ensure Eevee screen-space reflections are on (this is a mirror scene).
    # Blender 5.2's EEVEE Next dropped use_ssr / use_ssr_refraction /
    # ssr_thickness in favour of use_raytracing, and the bare attribute
    # assignment raised AttributeError here - which this script's own
    # `except Exception` then swallowed, leaving a completely empty scene.
    bpy.context.scene.render.engine = 'BLENDER_EEVEE'
    _ee = bpy.context.scene.eevee
    for _attr, _val in (("use_raytracing", True), ("use_ssr", True),
                        ("use_ssr_refraction", True), ("ssr_thickness", 0.5)):
        if hasattr(_ee, _attr):
            try:
                setattr(_ee, _attr, _val)
            except (AttributeError, TypeError, ValueError):
                pass

def create_mat(name, color, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # Setup Physics World
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.context.scene.rigidbody_world.time_scale = 1.0

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 10))
    sun = bpy.context.active_object
    sun.data.energy = 3.0

    # --- ENVIRONMENT ---
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorGray", (0.5, 0.5, 0.5)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # --- THE MIRROR ---
    # A highly polished vertical plane
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 5, 2.5))
    mirror = bpy.context.active_object
    mirror.name = "MirrorSurface"
    mirror.rotation_euler = (math.radians(90), 0, 0) # Stand upright facing -Y
    mirror.scale = (1, 0.5, 1) # 10m wide, 5m tall
    
    # Perfectly reflective material
    mat_mirror = create_mat("MirrorMat", (1.0, 1.0, 1.0), metallic=1.0, roughness=0.0)
    mirror.data.materials.append(mat_mirror)
    
    # Physics for the mirror (passive wall)
    bpy.ops.rigidbody.object_add()
    mirror.rigid_body.type = 'PASSIVE'
    mirror.rigid_body.collision_shape = 'MESH'
    mirror.rigid_body.restitution = 0.8  # bounciness

    # --- THE OBJECT ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.8, location=(0, -8, 0.8))
    obj = bpy.context.active_object
    obj.name = "Ball_Red"
    obj.data.materials.append(create_mat("RedMat", (0.9, 0.1, 0.1), roughness=0.2))
    
    # Physics for the object (Active)
    bpy.ops.rigidbody.object_add()
    obj.rigid_body.type = 'ACTIVE'
    obj.rigid_body.mass = 5.0
    obj.rigid_body.restitution = 0.8 # Elastic bounce

    # Give it initial velocity towards the mirror (Y-axis)
    # We use frame 0 to set initial state for physics simulation
    bpy.context.scene.frame_set(0)
    # This requires a trick in Blender API to set initial velocity easily without keyframing everything.
    # A simpler way for this benchmark is to animate it kinematically or use keyframed forces, 
    # but let's try a simple impulse setup.
    # Instead of impulse, let's keyframe the start motion to ensure it hits frame ~60.
    
    # Alternative: Keyframed animation for predictable timing
    bpy.ops.rigidbody.object_remove() # Remove RB to use keyframes
    
    # Frame 1: Start
    obj.location = (0, -8, 0.8)
    obj.keyframe_insert(data_path="location", frame=1)
    
    # Frame 60: Impact at mirror surface (Y=5, minus radius 0.8 = 4.2)
    obj.location = (0, 4.2, 0.8)
    obj.keyframe_insert(data_path="location", frame=60)
    
    # Frame 120: Bounce back
    obj.location = (0, -8, 0.8)
    obj.keyframe_insert(data_path="location", frame=120)
    
    # Add rotation for realism
    obj.rotation_euler = (0,0,0)
    obj.keyframe_insert(data_path="rotation_euler", frame=1)
    obj.rotation_euler = (math.radians(360), 0, 0)
    obj.keyframe_insert(data_path="rotation_euler", frame=60)
    obj.rotation_euler = (0, 0, 0)
    obj.keyframe_insert(data_path="rotation_euler", frame=120)


    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Position: Side-front view to see both object and reflection clearly
    if moving_camera:
        # Slow pan around the impact point
        cam_obj.location = (-10, -5, 6)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-8, 0, 6)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (-12, -2, 7)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    # Track the point where collision happens
    emptypoint = bpy.data.objects.new("Target", None)
    bpy.context.collection.objects.link(emptypoint)
    emptypoint.location = (0, 5, 1)
    track.target = emptypoint
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "Mirror Collision",
            "description": "A red ball rolls towards a large mirror and bounces off its surface, appearing to collide with its own reflection."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Motion attribution",
                "question": "Is the reflection of the ball moving towards the real ball?",
                "answer": "Yes.",
                "rationale": "In the world reference frame, they are moving towards each other symmetrically with respect to the mirror plane."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Left/right/front/behind consistency",
                "question": "Does the reflection appear to be located behind the mirror surface?",
                "answer": "Yes.",
                "rationale": "Optically, the virtual image formed by a plane mirror is located behind the mirror at the same distance the object is in front of it."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Path shape inference",
                "question": "Describe the path of the ball.",
                "answer": "It moves in a straight line towards the mirror, reverses direction abruptly upon impact, and moves in a straight line away.",
                "rationale": "This is a standard elastic collision trajectory against a flat wall."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Identity through occlusion",
                "question": "Is the red ball seen 'inside' the mirror a second, separate physical object?",
                "answer": "No.",
                "rationale": "It is a virtual image (reflection) of the single physical red ball in the scene."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Distance constancy",
                "question": "As the ball approaches the mirror, does the apparent distance between the ball and its reflection decrease?",
                "answer": "Yes.",
                "rationale": "Since both the object and its virtual image move towards the mirror plane, the distance between them closes at twice the speed of the object."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Physical stability",
                "question": "Why does the ball bounce back instead of passing through the surface?",
                "answer": "The surface is solid.",
                "rationale": "The mirror acts as a rigid, solid wall causing a physical collision."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual object properties",
                "question": "If the surface were made of rough concrete instead of polished metal, would we see a clear reflection?",
                "answer": "No.",
                "rationale": "A rough surface causes diffuse reflection, scattering light rays and preventing the formation of a clear specular image."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Hallucination resistance",
                "question": "If you reached behind the mirror wall, would you feel the reflected ball?",
                "answer": "No.",
                "rationale": "The reflection is an optical phenomenon (virtual image), not a physical object located in the space behind the mirror."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "What physical phenomenon causes the duplicate image of the ball?",
                "answer": "Specular reflection.",
                "rationale": "Light rays from the object hit the smooth surface and reflect at the same angle, creating a virtual image."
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
        # 1. Render Fixed Camera Frames
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=130)
        bpy.context.scene.frame_set(1)
        # Capture: Start, Approach, Impact, Retreat
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera Frames
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=130)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # 3. Save
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
        
    except Exception as e:
        import traceback
        traceback.print_exc()
