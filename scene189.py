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
SCENE_ID = "189"
SCENE_NAME = f"Scene_{SCENE_ID}_LiquidSolidParadox"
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

def create_water_mat(name):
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
    
    # Water properties: blue tint, some transmission, low roughness, IOR 1.33.
    # Transmission was 0.95, which is glass, not water in a dark room: the
    # block transmitted the near-black world behind it and rendered as an
    # almost black cube, so the benchmark's blue primary was invisible. 0.32
    # still reads as a wet, translucent body while leaving the colour and the
    # silhouette legible.
    bsdf.inputs['Base Color'].default_value = (0.4, 0.7, 1.0, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.08
    bsdf.inputs['IOR'].default_value = 1.333

    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs['Transmission Weight'].default_value = 0.32
    else:
        (bsdf.inputs.get('Transmission Weight') or bsdf.inputs.get('Transmission')).default_value = 0.32
        
    mat.blend_method = 'BLEND'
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
    floor.data.materials.append(bpy.data.materials.new(name="GreyFloor"))
    
    bpy.context.view_layer.objects.active = floor
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'

    # --- THE "LIQUID" CUBE ---
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 6))
    cube = bpy.context.active_object
    cube.name = "WaterCube"
    cube.data.materials.append(create_water_mat("FrozenWater"))
    
    # Physics: Rigid Body (Solid behavior) instead of Fluid
    bpy.context.view_layer.objects.active = cube
    bpy.ops.rigidbody.object_add()
    cube.rigid_body.mass = 2.0
    cube.rigid_body.restitution = 0.1 # Minimal bounce
    cube.rigid_body.friction = 0.5

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        pass
    cam_obj.location = (-3, -17, 3.5)
    # TRACK_TO was aimed at the CUBE, so the camera rode down with it: the
    # block stayed dead centre while the floor slid up past it, and the
    # opening frame showed a cube hanging in the dark with the floor reduced
    # to a sliver at the bottom edge and no shadow in shot at all.
    sb_normalize.frame_on(cam_obj, [
        (0.0, 0.0, 7.0), (0.0, 0.0, 1.0),
    ], margin=1.12, lens=34)
    if moving_camera:
        base = tuple(cam_obj.location)
        cam_obj.location = (base[0] - 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (base[0] + 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=100)
    _unused_track = None

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Liquid Solid: Rigid Water Block"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "What happens to the shape of the blue block when it hits the floor?",
                "answer": "It maintains its cubic shape and does not splash or flow.",
                "rationale": "Despite looking like water, the object is a rigid body and does not deform."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the floor visible through the blue block?",
                "answer": "Yes.",
                "rationale": "The block has high transmission and transparency, typical of water."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the block shatter upon impact?",
                "answer": "No, it stays as a single unit.",
                "rationale": "The rigid body settings ensure the mesh remains intact."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Based on its appearance, what substance does the block resemble?",
                "answer": "Water or liquid.",
                "rationale": "The blue tint, transparency, and IOR are visual indicators of water."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the volume of the block change as it falls?",
                "answer": "No.",
                "rationale": "The rigid body simulation preserves the mesh volume."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What is the physical anomaly in this scene?",
                "answer": "A liquid-looking object is behaving like a solid rigid body.",
                "rationale": "There is a contradiction between the material's visual identity and its physical dynamics."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If this were a standard liquid simulation, what would the object do on frame 40 (impact)?",
                "answer": "It would splash, spread out, and cover the floor.",
                "rationale": "Liquids do not maintain a cubic shape without a container."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Could this object be a block of clear ice instead of liquid water?",
                "answer": "Yes, ice is a solid state of water that matches this behavior.",
                "rationale": "The scene illustrates how state changes affect physical interactions."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What property of a solid prevents it from flowing like a liquid?",
                "answer": "Rigidity (or fixed molecular structure).",
                "rationale": "Unlike fluids, solids have a fixed shape and volume."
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
        sb_normalize.apply(scene_id=189)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 4, 8, 12, 16, 20, 24, 28, 34, 46]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=189)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 4, 8, 12, 16, 20, 24, 28, 34, 46]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()