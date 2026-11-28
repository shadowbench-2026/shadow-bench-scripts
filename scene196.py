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
SCENE_ID = "196"
SCENE_NAME = f"Scene_{SCENE_ID}_HeavyBalloonAnomaly"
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

def create_mat(name, color, roughness=0.1, specular=1.0):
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
    # In Blender 4.0+ 'Specular IOR Level', in 3.x 'Specular'
    spec_key = "Specular IOR Level" if "Specular IOR Level" in bsdf.inputs else "Specular"
    bsdf.inputs[spec_key].default_value = specular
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

    # --- THE FLOOR ---
    # The balloon starts at z = 10 and throws its shadow 13.8 m out, well
    # past the edge of a +/-10 m plane - in the opening frame the shadow was
    # hanging off the corner of the floor.
    bpy.ops.mesh.primitive_plane_add(size=44, location=(-7, -5, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorGrey", (0.2, 0.2, 0.2)))
    
    bpy.context.view_layer.objects.active = floor
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'

    # --- THE HEAVY BALLOON ---
    # We use an elongated sphere to mimic a classic balloon shape
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(0, 0, 10))
    balloon = bpy.context.active_object
    balloon.name = "HeavyBalloon"
    balloon.scale = (0.8, 0.8, 1.2)
    
    # Material: Shiny pink rubber/latex look
    balloon.data.materials.append(create_mat("BalloonLatex", (1.0, 0.2, 0.6)))

    # A tie at the neck. The anomaly is "a BALLOON falls like lead", which
    # only lands if the body reads as a balloon in the first place - a plain
    # ellipsoid reads as a ball, and a ball falling fast is not anomalous at
    # all. The knot is what makes the shape legible.
    bpy.ops.mesh.primitive_cone_add(radius1=0.18, radius2=0.0, depth=0.45,
                                    location=(0, 0, 10 - 1.2))
    tie = bpy.context.active_object
    tie.name = "BalloonTie"
    tie.data.materials.append(create_mat("BalloonLatex", (1.0, 0.2, 0.6)))
    tie.parent = balloon
    tie.matrix_parent_inverse = balloon.matrix_world.inverted()

    # Physics: Rigid Body with high mass and NO damping
    bpy.context.view_layer.objects.active = balloon
    bpy.ops.rigidbody.object_add()
    balloon.rigid_body.mass = 50.0 # Like a lead weight
    balloon.rigid_body.linear_damping = 0.0 # No air resistance
    balloon.rigid_body.restitution = 0.1 # Minimal bounce to emphasize "thud"

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Aimed at the floor on a 50 mm lens the frame held about +/-5.4 m, and
    # the balloon starts at z = 10 - so the very first rendered frame was an
    # empty floor. Framed on the whole drop, shadows included.
    cam_obj.location = (-4, -18, 4)
    sb_normalize.frame_on(cam_obj, [
        (0.0, 0.0, 10.0), (0.0, 0.0, 1.2),
    ], margin=1.15, lens=32)
    if moving_camera:
        base = tuple(cam_obj.location)
        cam_obj.location = (base[0] - 5.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (base[0] + 5.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=60)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Heavy Balloon: Inverted Buoyancy Paradox"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the balloon drift slowly to the floor or fall rapidly?",
                "answer": "It falls rapidly.",
                "rationale": "Despite being a balloon, it accelerates downward with the speed of a heavy solid object."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the balloon change its shape when it hits the floor?",
                "answer": "No, it remains rigid.",
                "rationale": "It is simulated as a rigid body, not a flexible soft-body balloon."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "How long does it take for the balloon to fall 10 units?",
                "answer": "Very short time (approx. 1 second).",
                "rationale": "High mass and zero damping result in standard gravitational free-fall without terminal velocity."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "What kind of object does this visually represent?",
                "answer": "A pink latex balloon.",
                "rationale": "The elongated shape and shiny pink material are consistent with common balloons."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the balloon bounce high into the air after impact?",
                "answer": "No, it thuds and stays mostly flat on the floor.",
                "rationale": "The restitution is set low to simulate a 'heavy' impact."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What is the physical anomaly in this scene?",
                "answer": "A lightweight-looking object (balloon) has the mass and falling behavior of a heavy metal.",
                "rationale": "Balloons are expected to be buoyant or at least slow-moving due to air resistance."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the balloon were filled with helium, what would happen?",
                "answer": "It would float upward away from the floor.",
                "rationale": "Helium is less dense than air, creating an upward buoyant force."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you tell if the balloon is hollow or solid just by watching it fall?",
                "answer": "The speed suggests it is solid or extremely heavy, despite looking hollow.",
                "rationale": "Visual identity and physical behavior provide conflicting information."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What force usually slows down a real balloon's descent?",
                "answer": "Air resistance (drag).",
                "rationale": "The large surface area to mass ratio of real balloons makes air resistance a dominant force."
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
        # Fixed Camera
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=196)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 5, 9, 13, 17, 21, 25, 29, 34, 46]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=196)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 5, 9, 13, 17, 21, 25, 29, 34, 46]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()