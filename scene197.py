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
SCENE_ID = "197"
SCENE_NAME = f"Scene_{SCENE_ID}_LightAnvilAnomaly"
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

def create_mat(name, color, roughness=0.5, metallic=0.0):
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
    bsdf.inputs['Metallic'].default_value = metallic
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()

    # Seeded per scene. Without this the shard/particle layout was drawn
    # fresh on every run, so (a) re-running the script produced a different
    # dataset - the published frames could not be regenerated - and (b) the
    # fixed-camera and moving-camera passes each built their OWN arrangement,
    # so the two "views of the same event" were not the same event at all.
    random.seed(197)
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE FLOOR ---
    # A body at 10 m throws its shadow 13.8 m out, so a 20 m plane centred on
    # the origin ran out from under the shadow for the whole first half of
    # the descent. The receiver is sized and offset to catch it.
    bpy.ops.mesh.primitive_plane_add(size=44, location=(-7, -5, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorGrey", (0.3, 0.3, 0.3)))
    
    bpy.context.view_layer.objects.active = floor
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'

    # --- THE "LIGHT" ANVIL ---
    # A single 2.0 x 0.8 x 0.5 slab read as a small blue box, and "an ANVIL
    # floats like a feather" only works if the body looks like an anvil -
    # a box drifting down is not anomalous, it is a balloon. Built as the
    # three masses an anvil actually has: a wide waisted body, a heavier
    # foot, and a tapered horn off one end.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 10))
    anvil = bpy.context.active_object
    anvil.name = "LightAnvil"
    anvil.scale = (2.2, 1.0, 0.62)
    iron = create_mat("CastIron", (0.05, 0.05, 0.05), roughness=0.4,
                      metallic=1.0)
    anvil.data.materials.append(iron)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 10 - 0.75))
    foot = bpy.context.active_object
    foot.name = "AnvilFoot"
    foot.scale = (1.15, 0.85, 0.9)
    foot.data.materials.append(iron)

    bpy.ops.mesh.primitive_cone_add(radius1=0.42, radius2=0.12, depth=1.5,
                                    vertices=16, location=(1.9, 0, 10))
    horn = bpy.context.active_object
    horn.name = "AnvilHorn"
    horn.rotation_euler[1] = math.radians(90)
    horn.data.materials.append(iron)
    # JOINED into one mesh, not parented. A rigid body uses only its own
    # object's geometry, so parented parts are ignored by the solver: the
    # anvil landed on its waist and its foot went 0.89 m THROUGH the floor.
    # Joining first means the collision shape is the whole silhouette.
    bpy.ops.object.select_all(action='DESELECT')
    foot.select_set(True)
    horn.select_set(True)
    anvil.select_set(True)
    bpy.context.view_layer.objects.active = anvil
    bpy.ops.object.join()
    anvil = bpy.context.active_object
    anvil.name = "LightAnvil"

    # Physics: Rigid Body with Extremely low mass and high damping
    bpy.context.view_layer.objects.active = anvil
    bpy.ops.rigidbody.object_add()
    # Mass 1.0, not 0.001. A near-zero mass resting against an effectively
    # infinite-mass floor makes contact resolution unstable and the solver
    # let the anvil settle 0.86 m THROUGH the ground. What makes this body
    # drift like a feather is the damping below, not its mass - gravity
    # accelerates all masses equally, so lowering it bought nothing and cost
    # the contact.
    anvil.rigid_body.mass = 1.0
    anvil.rigid_body.collision_shape = 'CONVEX_HULL'
    # Damping was 0.9, which still let the anvil cover 10 m in 67 of the 150
    # frames - only about twice as slow as a plain drop, which does not read
    # as "floating", and it left the last six rendered frames as an identical
    # still of an anvil on the floor. 0.975 gives a slow, obviously wrong
    # descent that uses the whole shot.
    anvil.rigid_body.linear_damping = 0.975
    anvil.rigid_body.angular_damping = 0.9
    anvil.rigid_body.friction = 0.5

    # Give it a slight initial rotation to induce "fluttering"
    anvil.rotation_euler = (random.uniform(0, 0.5), random.uniform(0, 0.5), 0)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Aimed at the floor on a 50 mm lens the frame held about +/-6.5 m, so
    # the anvil's whole first third of descent - starting at z = 10 - was
    # above the top edge and the opening frame was an empty floor.
    cam_obj.location = (-4, -20, 4)
    sb_normalize.frame_on(cam_obj, [
        (0.0, 0.0, 10.0), (0.0, 0.0, 0.25),
    ], margin=1.15, lens=32)
    if moving_camera:
        base = tuple(cam_obj.location)
        cam_obj.location = (base[0] - 5.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (base[0] + 5.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=150)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Light Anvil: Low Density Paradox"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the anvil fall in a straight line or does it sway/drift?",
                "answer": "It sways and drifts.",
                "rationale": "High air damping and low mass cause the object to be easily influenced by simulated aerodynamic forces, leading to a non-linear path."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the anvil reach the floor quickly?",
                "answer": "No, it descends very slowly.",
                "rationale": "The low mass-to-damping ratio results in a very low terminal velocity."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "How would you describe the landing of the anvil?",
                "answer": "A soft landing with almost no impact force.",
                "rationale": "The low momentum at contact prevents the usual heavy thud or floor vibration."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "What metal is the object's texture intended to represent?",
                "answer": "Iron or Steel.",
                "rationale": "The dark, metallic, slightly rough surface is characteristic of forged iron."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the anvil bounce when it hits the floor?",
                "answer": "No, it settles gently.",
                "rationale": "The extremely low mass means the kinetic energy at impact is negligible."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What is the physical anomaly in this scene?",
                "answer": "A massive-looking iron anvil is behaving as if it has the weight and density of a feather.",
                "rationale": "There is a severe contradiction between the object's visual schema (heavy) and its observed behavior (buoyant/light)."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the damping were set to zero, how would the anvil's fall change?",
                "answer": "It would fall rapidly in a straight line.",
                "rationale": "In a vacuum (no damping), mass does not affect falling speed, but the lack of air resistance would remove the swaying motion."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is the anvil actually made of iron in this simulation?",
                "answer": "No, physically it is modeled with the density of air or foam, despite the iron texture.",
                "rationale": "Physical properties in simulation are independent of visual shaders."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "Why do heavy objects normally fall faster through air than light objects like feathers?",
                "answer": "Because they have a higher mass-to-surface-area ratio, making air resistance less significant.",
                "rationale": "This relates the anomaly to the standard physics of drag and gravity."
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
        sb_normalize.apply(scene_id=197)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 24, 36, 48, 60, 72, 84, 96, 115]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=197)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 24, 36, 48, 60, 72, 84, 96, 115]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()