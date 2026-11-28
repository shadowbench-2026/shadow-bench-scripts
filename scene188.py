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
SCENE_ID = "188"
SCENE_NAME = f"Scene_{SCENE_ID}_RigidClothAnomaly"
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

def create_mat(name, color, roughness=0.9):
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

    # --- THE FLOOR ---
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorGrey", (0.2, 0.2, 0.2)))
    
    bpy.context.view_layer.objects.active = floor
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'

    # --- THE THING IT REFUSES TO DRAPE OVER ---
    # Without this the scene does not work. The slab used to land flat on an
    # empty floor, flush against it, casting no shadow worth the name - a
    # blue rectangle lying on grey, which says nothing about stiffness.
    # "Cloth stays stiff like a board" is only visible AGAINST something a
    # real cloth would sag over. Landing across a bar, the slab bridges it
    # with daylight underneath and throws a shadow with a gap in it.
    bpy.ops.mesh.primitive_cylinder_add(radius=0.55, depth=3.2,
                                        vertices=24, location=(0, 0, 0.55))
    bar = bpy.context.active_object
    bar.name = "SupportBar"
    bar.rotation_euler[0] = math.radians(90)      # lies across the fall line
    bar.data.materials.append(create_mat("BarGrey", (0.45, 0.47, 0.5)))
    bpy.context.view_layer.objects.active = bar
    bpy.ops.rigidbody.object_add()
    bar.rigid_body.type = 'PASSIVE'

    # --- THE RIGID CLOTH ---
    # We create a plane and subdivide it so it looks like it *could* be cloth
    bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, 4.2))
    cloth = bpy.context.active_object
    cloth.name = "RigidCloth"
    cloth.rotation_euler[0] = math.radians(18)  # slight tilt; it must land ACROSS the bar
    
    # Visual cues for cloth: Blue fabric texture/color
    cloth.data.materials.append(create_mat("FabricBlue", (0.1, 0.3, 0.8)))
    
    # Subdivide (to hint at flexibility that won't happen)
    bpy.ops.object.editmode_toggle()
    bpy.ops.mesh.subdivide(number_cuts=10)
    bpy.ops.object.editmode_toggle()

    # Physics: Rigid Body instead of Cloth modifier
    bpy.context.view_layer.objects.active = cloth
    bpy.ops.rigidbody.object_add()
    cloth.rigid_body.mass = 1.0
    cloth.rigid_body.collision_shape = 'BOX' # Forces it to act like a plank
    cloth.rigid_body.restitution = 0.2

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # The cloth starts at z = 5 and falls to the floor. Aimed at the floor's
    # centre on a 50 mm lens, the slab was cut off by the TOP edge at the
    # start and its shadow reduced to a sliver at the left. Framed on the
    # whole drop instead, shadows included.
    cam_obj.location = (0, -15, 4)
    sb_normalize.frame_on(cam_obj, [
        (-2.0, 0.0, 4.6), (2.0, 0.0, 4.6),     # slab at the top of its fall
        (-2.2, 0.0, 0.0), (2.2, 0.0, 1.3),     # where it comes to rest, on the bar
    ], margin=1.04)
    if moving_camera:
        base = tuple(cam_obj.location)
        cam_obj.location = (base[0] - 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (base[0] + 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=100)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Rigid Cloth: Stiff Material Anomaly"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the blue sheet fold or bend when it hits the floor?",
                "answer": "No, it remains perfectly flat and rigid.",
                "rationale": "The object behaves like a solid board despite its thin, cloth-like appearance."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Which edge of the sheet makes contact with the floor first?",
                "answer": "The bottom edge.",
                "rationale": "Because the sheet is tilted at a 45-degree angle, one edge hits before the rest of the body."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the object settle flat on the floor immediately after impact?",
                "answer": "No, it tips over or bounces slightly as a single unit.",
                "rationale": "Rigid body dynamics cause the object to rotate around its contact point rather than crumpling."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "What does the object visually resemble?",
                "answer": "A piece of cloth or a blue sheet.",
                "rationale": "Its thinness, color, and subdivided mesh structure are typical visual markers for fabric."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the surface area of the object change during the fall?",
                "answer": "No.",
                "rationale": "The mesh is not deforming; it maintains its dimensions perfectly."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What is the physical anomaly in this scene?",
                "answer": "The cloth-like object has the rigidity of a wooden board.",
                "rationale": "There is a mismatch between the object's visual identity (flexible) and its physical behavior (rigid)."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If cloth physics were enabled, how would the object look at the end of the video?",
                "answer": "It would be crumpled or draped in a pile on the floor.",
                "rationale": "Flexible materials lose their flat shape upon impacting a horizontal surface."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you tell the object is rigid while it is falling through the air before it hits the ground?",
                "answer": "Yes, because it doesn't flap or ripple despite the movement.",
                "rationale": "Even in free-fall, flexible objects usually exhibit some aerodynamic deformation."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What do you call the resistance of a material to deformation?",
                "answer": "Stiffness or Rigidity.",
                "rationale": "This scene maximizes stiffness to create a physical contradiction."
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
        sb_normalize.apply(scene_id=188)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 4, 7, 10, 13, 16, 19, 22, 28, 40]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=188)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 4, 7, 10, 13, 16, 19, 22, 28, 40]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()