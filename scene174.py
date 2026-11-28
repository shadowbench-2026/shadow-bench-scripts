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
SCENE_ID = "174"
SCENE_NAME = f"Scene_{SCENE_ID}_StaticElectricityPeanuts"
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

def create_mat(name, color, roughness=0.8):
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

    # Seeded per scene: an unseeded layout is redrawn on every run, so the
    # published frames cannot be regenerated, and the fixed-camera and
    # moving-camera passes each build their own arrangement - two "views of
    # the same event" that are not the same event.
    random.seed(174)
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # Floor (Passive)
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("Floor", (0.3, 0.3, 0.3)))

    # --- THE "CHARGED" OBJECT (Plastic Rod) ---
    bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=6, location=(0, 0, 4))
    rod = bpy.context.active_object
    rod.name = "ChargedRod"
    rod.rotation_euler[1] = math.radians(90)
    rod.data.materials.append(create_mat("PlasticMat", (0.1, 0.1, 0.5), roughness=0.2))
    
    # The attraction is represented as controlled keyframed motion.
    # The rod is not a rigid body because no collision response is required.

    # --- THE STYROFOAM PEANUTS ---
    peanuts = []
    peanut_mat = create_mat("Styrofoam", (0.95, 0.95, 0.95), roughness=1.0)
    for i in range(15):
        x_rand = random.uniform(-1.5, 1.5)
        y_rand = random.uniform(-1.5, 1.5)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.15, location=(x_rand, y_rand, 0.15))
        p = bpy.context.active_object
        p.name = f"Peanut_{i}"
        p.scale = (1.5, 0.8, 0.8) # Peanut shape
        p.data.materials.append(peanut_mat)
        peanuts.append(p)

    # --- ANIMATION: ELECTROSTATIC LIFT ---
    # Rod descends toward the pile
    rod.location = (0, 0, 4); rod.keyframe_insert(data_path="location", frame=1)
    rod.location = (0, 0, 1); rod.keyframe_insert(data_path="location", frame=40)
    
    # Peanuts are attracted to the charged rod.
    # This is deliberately keyframed rather than simulated with rigid bodies.
    # Parenting rigid bodies to another rigid body creates a Blender dependency
    # cycle, so the electrostatic attraction is represented directly by motion.
    for p in peanuts:
        start_x = p.location.x
        start_y = p.location.y

        # Stay on the floor until the attraction begins.
        p.keyframe_insert(data_path="location", frame=1)
        p.keyframe_insert(data_path="location", frame=35)

        # Move upward toward the rod. Keep the horizontal position so the
        # motion is clearly attributable to attraction rather than teleporting.
        p.location = (start_x, start_y, 0.7)
        p.keyframe_insert(data_path="location", frame=45)

        # Continue following the rod upward without parenting.
        # Parenting animated objects can create dependency cycles in Blender's
        # dependency graph, so the electrostatic attachment is represented by
        # deterministic keyframed motion instead.
        p.location = (start_x, start_y, 0.7)
        p.keyframe_insert(data_path="location", frame=45)
        p.location = (start_x, start_y, 4.7)
        p.keyframe_insert(data_path="location", frame=100)

    # Rod lifts back up with peanuts attached
    rod.location = (0, 0, 5); rod.keyframe_insert(data_path="location", frame=100)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (6, -6, 4)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (4, -4, 2)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -8, 3)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = rod
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Static Electricity: Styrofoam Peanuts"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Are the white objects moving toward the rod or away from it?",
                "answer": "Toward the rod.",
                "rationale": "The peanuts are pulled upward against gravity to make contact with the descending rod."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Where are the peanuts located at the start of the video?",
                "answer": "On the floor.",
                "rationale": "They start at Z=0.15, resting on the passive plane."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Do the peanuts fall back to the floor when the rod lifts back up?",
                "answer": "No, they stay attached to the rod.",
                "rationale": "The electrostatic force (simulated via parenting) is strong enough to keep them coupled to the rod."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Do the peanuts change shape when they stick to the rod?",
                "answer": "No.",
                "rationale": "They remain rigid, small ellipsoid shapes."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the blue rod touch the floor at any point?",
                "answer": "No.",
                "rationale": "The rod descends to Z=1, while the floor is at Z=0."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What invisible force allows the light peanuts to jump up to the rod?",
                "answer": "Static electricity (Electrostatic force).",
                "rationale": "The non-contact attraction between a plastic object and light neutral particles is a classic sign of static charge."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the peanuts were made of heavy lead, would they still jump to the rod?",
                "answer": "No.",
                "rationale": "The electrostatic force is relatively weak and can only lift objects with very low mass-to-charge ratios."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is there any visible glue or string connecting the peanuts to the rod?",
                "answer": "No.",
                "rationale": "The attraction occurs through the air without visible mechanical constraints."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What type of particle transfer creates the static charge on the rod?",
                "answer": "Electron transfer (Triboelectric effect).",
                "rationale": "Static electricity is typically generated by friction (rubbing) which transfers electrons between surfaces."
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
        sb_normalize.apply(scene_id=174)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=174)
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