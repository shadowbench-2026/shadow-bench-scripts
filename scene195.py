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
SCENE_ID = "195"
SCENE_NAME = f"Scene_{SCENE_ID}_FrictionlessClothSlide"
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
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE GROUND ---
    # There was none. The cloth slid off the table exactly as intended and
    # then fell through empty space out of the bottom of frame, so the last
    # rendered frames were a bare table floating in black. A scene about
    # something sliding OFF needs somewhere for it to land, and a shadow
    # receiver to land it on.
    bpy.ops.mesh.primitive_plane_add(size=22, location=(-2, 0, -2.4))
    ground = bpy.context.active_object
    ground.name = "Ground"
    ground.data.materials.append(create_mat("GroundGrey", (0.5, 0.5, 0.5)))
    bpy.ops.object.modifier_add(type='COLLISION')

    # --- THE TILTED TABLE (Collision) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    table = bpy.context.active_object
    table.name = "SlickTable"
    table.scale = (5, 5, 0.2)
    table.rotation_euler[1] = math.radians(-55)  # steep: frictionless silk has to visibly leave
    table.data.materials.append(create_mat("PolishedSteel", (0.8, 0.8, 0.9), roughness=0.05))
    
    # Add collision with ZERO friction. The comment always said "zero
    # friction" but nothing ever set it: the grip that holds cloth on a
    # collider is cloth_friction on the COLLISION OBJECT (default 5.0), not
    # anything on the cloth. With it left at the default the silk simply sat
    # on the table for the whole shot.
    bpy.ops.object.modifier_add(type='COLLISION')
    table.collision.cloth_friction = 0.0
    table.collision.stickiness = 0.0
    table.collision.damping_factor = 0.0

    # --- THE FRICTIONLESS CLOTH ---
    bpy.ops.mesh.primitive_plane_add(size=3, location=(1.6, 0, 1.6))
    cloth = bpy.context.active_object
    cloth.name = "SilkCloth"
    cloth.rotation_euler[1] = math.radians(-55)
    cloth.data.materials.append(create_mat("RedSilk", (0.8, 0.0, 0.1), roughness=0.1))
    
    # Subdivide for cloth physics
    bpy.ops.object.editmode_toggle()
    bpy.ops.mesh.subdivide(number_cuts=20)
    bpy.ops.object.editmode_toggle()
    
    # Add Cloth Physics
    bpy.ops.object.modifier_add(type='CLOTH')
    c_settings = cloth.modifiers["Cloth"].settings
    c_settings.quality = 12
    # Silk, not a rag: too little tension/bending and the sheet balls up
    # into a wad a few centimetres across and reads as debris.
    c_settings.tension_stiffness = 40
    c_settings.compression_stiffness = 40
    c_settings.shear_stiffness = 20
    c_settings.bending_stiffness = 1.5
    c_settings.air_damping = 0.0      # NO AIR RESISTANCE
    c_settings.mass = 0.1

    # THE ANOMALY. Only air damping was zeroed, which does nothing for a body
    # resting on a table. Cloth-to-collider friction lives on the cloth
    # modifier's collision_settings and defaults to 5.0, so the silk simply
    # sat where it was put: a scene called "frictionless cloth" in which the
    # cloth never moved, and which rendered invisible because it settled flush
    # with the table top.
    c_collision = cloth.modifiers["Cloth"].collision_settings
    c_collision.friction = 0.0
    c_collision.use_collision = True
    c_collision.distance_min = 0.02

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Framed on the table AND the ground below it, so the slide and the
    # landing are both in shot rather than the cloth leaving the frame.
    # Straight down -Y the table is seen edge-on: both it and the cloth
    # extend in Y, so they foreshortened into a thin diagonal strip. An
    # oblique viewpoint shows the slope as a slope and the cloth as a sheet.
    cam_obj.location = (9, -13, 5)
    # Fitting a 40 m ground 4 m below the table pushed the camera so far back
    # that the 3 m cloth was a few pixels across. The ground is now just
    # below the table and the frame is built around the table top and the
    # patch of ground the cloth actually slides onto.
    sb_normalize.frame_on(cam_obj, [
        (1.6, 0.0, 2.6), (-1.6, 0.0, -2.1),     # the steeply tilted table
        (-2.5, 0.0, -2.4), (1.5, 0.0, -2.4),    # where the cloth ends up
    ], margin=1.12)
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
        "meta_info": {"scene_id": SCENE_ID, "title": "Frictionless Cloth: Zero Resistance Slide"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the red cloth stay on the tilted table?",
                "answer": "No, it slides off immediately.",
                "rationale": "Gravity pulls the cloth down the 15-degree incline, and zero friction allows for instant movement."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the cloth flat or crumpled as it slides?",
                "answer": "It remains mostly flat but ripple-free.",
                "rationale": "The lack of air damping prevents typical cloth rippling during fast motion."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the cloth slow down as it moves further along the table?",
                "answer": "No, it accelerates.",
                "rationale": "In a frictionless environment, gravity provides a constant acceleration down the slope."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "What is the color of the sliding object?",
                "answer": "Red.",
                "rationale": "The cloth is assigned a red silk material."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the cloth appear to catch on any part of the table surface?",
                "answer": "No, the motion is perfectly smooth.",
                "rationale": "Frictionless collision ensures no surface-to-surface snagging."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What physical property of the cloth is set to an unnaturally low value?",
                "answer": "Friction (or Air Damping).",
                "rationale": "Normal cloth would move much more slowly on a 15-degree tilt due to high surface contact resistance."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the table was made of sandpaper, how would the cloth behave?",
                "answer": "It would likely remain stationary or slide very slowly.",
                "rationale": "Sandpaper provides high friction, which would oppose the gravitational pull."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is there oil on the table?",
                "answer": "The visual behavior suggests a lubricant-like effect, though no liquid is visible.",
                "rationale": "The frictionless sliding mirrors the behavior of lubricated surfaces."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the term for a material that has zero viscosity or friction?",
                "answer": "Superfluid (or ideal frictionless surface).",
                "rationale": "Relates the anomaly to extreme physics concepts."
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
        sb_normalize.apply(scene_id=195)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=195)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()
