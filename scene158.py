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
SCENE_ID = "158"
SCENE_NAME = f"Scene_{SCENE_ID}_ImplosionVacuumCounterfactual"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.05, 0.05, 0.05, 1.0) # Darker for vacuum theme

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

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorDark", (0.1, 0.1, 0.1)))
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # --- THE OBJECTS (Surrounding the vacuum point) ---
    # Placed in a ring around the center
    num_objects = 6
    radius = 5.0
    for i in range(num_objects):
        angle = (i / num_objects) * math.pi * 2
        x = math.cos(angle) * radius
        y = math.sin(angle) * radius
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(x, y, 0.5))
        obj = bpy.context.active_object
        obj.name = f"Object_{i}"
        obj.data.materials.append(create_mat(f"Mat_{i}", (0.8, 0.2, 0.2)))
        bpy.ops.rigidbody.object_add()
        obj.rigid_body.mass = 1.0
        obj.rigid_body.linear_damping = 0.1

    # --- THE VACUUM (Negative Radial Force) ---
    # Origin at X=0, Y=0
    bpy.ops.object.effector_add(type='FORCE', location=(0, 0, 1))
    vacuum = bpy.context.active_object
    vacuum.name = "VacuumForce"
    vacuum.field.strength = 0 # Starts inactive
    
    # Keyframe: Negative strength (suction) at frame 30
    vacuum.field.keyframe_insert(data_path="strength", frame=29)
    vacuum.field.strength = -8000 # Negative pull
    vacuum.field.keyframe_insert(data_path="strength", frame=30)
    vacuum.field.keyframe_insert(data_path="strength", frame=80)

    # Visual Cue: Purple "Singularity" light
    bpy.ops.object.light_add(type='POINT', location=(0, 0, 1))
    singularity = bpy.context.active_object
    singularity.data.color = (0.5, 0.0, 1.0)
    singularity.data.energy = 0
    singularity.data.keyframe_insert(data_path="energy", frame=29)
    singularity.data.energy = 3000
    singularity.data.keyframe_insert(data_path="energy", frame=30)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (15, -15, 12)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (10, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -22, 14)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Implosion: Vacuum Force Counterfactual"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the purple light source moving across the floor or stationary?",
                "answer": "Stationary.",
                "rationale": "The origin of the vacuum force and light is fixed at the center (0,0,1)."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Are the red spheres moving toward the purple light or away from it?",
                "answer": "Toward the light.",
                "rationale": "Suction (negative radial force) pulls objects toward the center of the field."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the speed of the spheres increase or decrease as they get closer to the center?",
                "answer": "Increase.",
                "rationale": "Radial forces follow an inverse distance law; the pull gets stronger as distance decreases."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Do the spheres overlap and occupy the same space once they reach the center?",
                "answer": "No, they collide and cluster.",
                "rationale": "Rigid body physics prevents the spheres from passing through each other at the focal point."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the total number of spheres change during the implosion?",
                "answer": "No.",
                "rationale": "Object permanence holds; all six spheres are accounted for in the central cluster."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "How does this force differ from the force in the previous explosion scene?",
                "answer": "It is attractive (pulling) rather than repulsive (pushing).",
                "rationale": "Explosions push objects away from the origin; implosions draw them in."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the vacuum strength were reduced by 90%, would the spheres still reach the center as quickly?",
                "answer": "No.",
                "rationale": "Lower force magnitude results in lower acceleration and a slower transit time."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you see the air being sucked into the center?",
                "answer": "No.",
                "rationale": "Only the effect on the rigid bodies is visible; the medium (air/vacuum) is not rendered."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What astronomical object is famous for having a gravitational pull so strong that nothing can escape?",
                "answer": "A Black Hole.",
                "rationale": "This is a standard world-knowledge analogy for a powerful central attractive force."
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
        sb_normalize.apply(scene_id=158)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=158)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()