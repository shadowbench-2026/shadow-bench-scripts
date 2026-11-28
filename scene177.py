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
SCENE_ID = "177"
SCENE_NAME = f"Scene_{SCENE_ID}_HollowOffCenterMass"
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

    # --- THE INCLINE (Passive) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    ramp = bpy.context.active_object
    ramp.name = "Ramp"
    ramp.scale = (20, 4, 0.2)
    ramp.rotation_euler[1] = math.radians(-10) # 10 degree slope
    ramp.data.materials.append(create_mat("RampMat", (0.3, 0.3, 0.3)))
    bpy.ops.rigidbody.object_add(); ramp.rigid_body.type = 'PASSIVE'
    ramp.rigid_body.friction = 0.5

    # --- THE HOLLOW SPHERE ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(-8, 0, 3.5))
    sphere = bpy.context.active_object
    sphere.name = "WobblySphere"
    # Semi-transparent to hint at hollowness
    sphere_mat = create_mat("SphereGlass", (0.1, 0.6, 0.8), roughness=0.1)
    sphere_mat.blend_method = 'BLEND'
    sphere_mat.node_tree.nodes["Principled BSDF"].inputs['Alpha'].default_value = 0.4
    sphere.data.materials.append(sphere_mat)
    
    bpy.ops.rigidbody.object_add()
    sphere.rigid_body.mass = 0.1 # Light shell
    sphere.rigid_body.friction = 0.6

    # --- THE OFF-CENTER WEIGHT ---
    # A small heavy cube parented inside the sphere but offset from center
    bpy.ops.mesh.primitive_cube_add(size=0.4, location=(-7.4, 0, 3.5)) # Offset X by 0.6
    weight = bpy.context.active_object
    weight.name = "InternalWeight"
    weight.data.materials.append(create_mat("HeavyLead", (0.1, 0.1, 0.1)))
    
    bpy.ops.rigidbody.object_add()
    weight.rigid_body.mass = 5.0 # Much heavier than shell
    
    # Create a Rigid Body Constraint to lock weight to sphere
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(-8, 0, 3.5))
    joint = bpy.context.active_object
    bpy.ops.rigidbody.constraint_add(type='FIXED')
    joint.rigid_body_constraint.object1 = sphere
    joint.rigid_body_constraint.object2 = weight

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_obj.location = (0, -15, 5)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = sphere
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Hollow Object: Off-center Mass Wobble"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the sphere roll down the ramp or up the ramp?",
                "answer": "Down the ramp.",
                "rationale": "The sphere moves along the negative X-axis gradient provided by the ramp's tilt."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is there an object visible inside the blue sphere?",
                "answer": "Yes, a small dark cube.",
                "rationale": "The sphere's alpha transparency allows the viewer to see the internal weight."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the sphere rotate smoothly like a normal ball?",
                "answer": "No, its rotation speed and vertical bounce are irregular.",
                "rationale": "The off-center mass creates an oscillating moment of inertia, causing a 'limping' roll."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the internal weight stay in the same relative position inside the sphere?",
                "answer": "Yes.",
                "rationale": "The fixed constraint ensures the weight does not slide around freely inside the shell."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the sphere's outer radius change as it wobbles?",
                "answer": "No.",
                "rationale": "The sphere is a rigid body; only its center of mass is asymmetric."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why does the sphere wobble despite the ramp being perfectly flat?",
                "answer": "Because its center of mass is not at the geometric center.",
                "rationale": "The heavy internal weight is offset, shifting the balance of the entire system."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the internal weight was moved to the exact center of the sphere, how would the motion change?",
                "answer": "It would roll smoothly without wobbling.",
                "rationale": "Centering the mass aligns the geometric center with the center of gravity."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Could you predict the wobble just by looking at the sphere while it is stationary?",
                "answer": "Yes, because the internal weight is visible and off-center.",
                "rationale": "Visual access to the internal structure provides enough data to predict the dynamic imbalance."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the physical term for the resistance of an object to changes in its rotation?",
                "answer": "Moment of Inertia.",
                "rationale": "The moment of inertia in this scene changes relative to the contact point as the sphere rotates."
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
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=177)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        # Render the same 10 samples with the animated camera.
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=177)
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