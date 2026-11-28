"""scene134_fixed.py - reproduces the released ShadowBench images of scene 134.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene134.py with the library of that time.
`scene134.py` has changed since, and renders a different image (the camera is framed closer, and the current script fails to bake on Blender 5.1).
This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene134.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
import bpy
import os
import math
import json
import random
from mathutils import Vector
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_normalize  # benchmark colour / lighting / shadow / physics pass


# ==============================================================================
# 1. CONFIGURATION
# ==============================================================================
OUTPUT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "134"
SCENE_NAME = f"Scene_{SCENE_ID}_TheCurtain"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.1, 0.1, 0.1, 1.0)

    # Ensure physics world exists (needed for collision, even if cloth is separate)
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()

def create_mat(name, color, roughness=0.8, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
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
    
    # Lighting - Side lighting is crucial to show folds in cloth
    bpy.ops.object.light_add(type='SUN', location=(10, -5, 10))
    sun = bpy.context.active_object
    sun.data.energy = 4.0
    sun.rotation_euler = (math.radians(45), math.radians(30), 0)

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -2))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(create_mat("FloorGray", (0.3, 0.3, 0.3)))
    bpy.ops.object.modifier_add(type='COLLISION') # Cloth can hit floor

    # --- THE CURTAIN (CLOTH) ---
    # Create high-res plane vertically
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 3))
    curtain = bpy.context.active_object
    curtain.name = "CurtainCloth"
    curtain.rotation_euler = (math.radians(90), 0, 0)
    
    # Subdivide heavily for cloth sim
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.subdivide(number_cuts=64) 
    
    # Create Pinning Group (Top vertices)
    # bpy.ops.object.vertex_group_add() takes NO arguments - passing name=
    # raises TypeError, which this script's own `except Exception` swallowed,
    # leaving the scene with no camera and no curtain at all. The data API
    # does accept a name, and works in either mode.
    curtain.vertex_groups.new(name="PinGroup")
    bpy.ops.object.mode_set(mode='OBJECT')

    vg = curtain.vertex_groups["PinGroup"]
    top_vert_indices = []
    for v in curtain.data.vertices:
        # Plane is size 10, rotated 90 deg about X: local y maps to world z,
        # so the top edge (world Z = 3 + 5 = 8) is local y = +5.
        if v.co.y > 4.9:
            top_vert_indices.append(v.index)
    vg.add(top_vert_indices, 1.0, 'ADD')

    # Add Cloth Modifier
    bpy.ops.object.modifier_add(type='CLOTH')
    cloth_mod = curtain.modifiers["Cloth"]
    cloth_settings = cloth_mod.settings
    # Default range is 1-250; only 1-120 is ever rendered.
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 120
    cloth_mod.point_cache.frame_start = 1
    cloth_mod.point_cache.frame_end = 120
    if scene.rigidbody_world:
        scene.rigidbody_world.point_cache.frame_end = 120
    cloth_settings.quality = 8
    cloth_settings.mass = 1.0
    cloth_settings.tension_stiffness = 15
    cloth_settings.compression_stiffness = 15
    cloth_settings.shear_stiffness = 5
    cloth_settings.bending_stiffness = 0.5
    # Pinning. There is no `use_pin_cloth` and no `vertex_group_pin` in this
    # API: assigning the pin vertex group to `vertex_group_mass` IS what pins
    # the cloth, and `pin_stiffness` sets how hard it holds.
    cloth_settings.vertex_group_mass = "PinGroup"
    cloth_settings.pin_stiffness = 1.0
    # Self collision lives on collision_settings, not on settings.
    cloth_collision = cloth_mod.collision_settings
    cloth_collision.use_self_collision = True
    cloth_collision.self_distance_min = 0.02

    # Smooth shading and material
    bpy.ops.object.shade_smooth()
    curtain.data.materials.append(create_mat("CurtainMat", (0.8, 0.1, 0.1), roughness=0.9)) # Red velvet look

    # Add Subsurf AFTER cloth for final rendering smoothness
    bpy.ops.object.modifier_add(type='SUBSURF')
    curtain.modifiers["Subdivision"].render_levels = 2

    # --- THE HIDDEN OBJECT ---
    # A sphere placed behind the curtain
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5, location=(0, 3, 3))
    obj = bpy.context.active_object
    obj.name = "HiddenSphere"
    # Important: Needs Collision modifier, NOT rigid body, to interact with cloth kinematically
    bpy.ops.object.modifier_add(type='COLLISION')
    # Collision thickness lives on the object's collision settings, not on
    # the modifier: obj.collision.thickness_outer, not modifiers["Collision"].
    obj.collision.thickness_outer = 0.02

    # Animation: Move forward into the cloth
    # Frame 1: Behind
    obj.location.y = 3
    obj.keyframe_insert(data_path="location", frame=1)
    
    # Frame 60: Pushing deep into cloth (Curtain is at Y=0)
    obj.location.y = -1.5
    obj.keyframe_insert(data_path="location", frame=60)
    
    # Frame 120: Hold position
    obj.location.y = -1.5
    obj.keyframe_insert(data_path="location", frame=120)


    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 40
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Front view watching the bulge form
    if moving_camera:
        # Slow truck sideways to show 3D shape of bulge
        cam_obj.location = (-5, -15, 4)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -15, 4)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -15, 4)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = curtain
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'


def ensure_cloth_baked():
    """sb_normalize.apply() already runs ptcache.bake_all, which covers cloth.
    This is a safety net. The old `bpy.ops.ptcache.bake(override_dict, ...)`
    call raised "1-2 args execution context is supported" on Blender 5.x
    (positional override dicts were removed) and aborted the whole run before
    a single frame was rendered. Use context.temp_override instead."""
    for obj in bpy.data.objects:
        for mod in obj.modifiers:
            if mod.type == 'CLOTH' and not mod.point_cache.is_baked:
                with bpy.context.temp_override(scene=bpy.context.scene,
                                               active_object=obj,
                                               point_cache=mod.point_cache):
                    bpy.ops.ptcache.bake(bake=True)


# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "The Curtain (Cloth Interaction)",
            "description": "An unseen spherical object pushes against a hanging cloth curtain from behind, creating a visible moving bulge."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Motion attribution",
                "question": "Is the bulge moving towards the camera or away from it?",
                "answer": "Towards the camera.",
                "rationale": "The object behind the curtain moves in the negative Y direction, pushing the cloth closer to the camera positioned in negative Y."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Occlusion vs true spatial change",
                "question": "Is the object causing the bulge in front of or behind the curtain?",
                "answer": "Behind.",
                "rationale": "The cloth is deforming outwards, indicating pressure from the rear side relative to the viewer."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Path shape inference",
                "question": "Does the bulge move sideways across the curtain?",
                "answer": "No.",
                "rationale": "The bulge grows in prominence at the center but its X-coordinate remains substantially stable; the causing object moves only forward (Y-axis)."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Identity through occlusion",
                "question": "Is the object pushing the curtain at the end the same one pushing at the beginning?",
                "answer": "Yes.",
                "rationale": "Continuous deformation profile implies a single, persistent object is acting upon the cloth throughout the sequence."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Stable metric relation",
                "question": "Does the curtain tear or break during the video?",
                "answer": "No.",
                "rationale": "The cloth stretches and deforms continuously without any mesh separation or topological breaks."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Latent variable inference",
                "question": "Based on the shape of the bulge, what is the likely shape of the hidden object?",
                "answer": "Spherical (or round).",
                "rationale": "The deformation is smooth and radially symmetric, characteristic of a sphere pushing against a flexible membrane."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual object properties",
                "question": "If the curtain were made of stiff cardboard instead of cloth, how would it react?",
                "answer": "It would not bulge; it might bend linearly, fall over, or be pushed as a whole unit.",
                "rationale": "Rigid or semi-rigid materials lack the low bending stiffness required to create local localized bulging deforms."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Underdetermined property recognition",
                "question": "Can you determine the color of the object hidden behind the curtain?",
                "answer": "No.",
                "rationale": "The object is fully occluded by the opaque cloth; its surface visual properties are completely hidden."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Typical affordances",
                "question": "What material property allows the curtain to deform like this?",
                "answer": "Flexibility (or low stiffness/elasticity).",
                "rationale": "Deformation under pressure is the defining characteristic of flexible materials like fabric."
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
        # Crucial: Cloth simulation must be baked for consistent rendering
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=134)
        ensure_cloth_baked()
        
        # 1. Render Fixed Camera Frames
        bpy.context.scene.frame_set(1)
        # Capture: Start, Initial push, Deep push, Hold
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera Frames
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=134)
        ensure_cloth_baked()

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