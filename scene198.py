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
SCENE_ID = "198"
SCENE_NAME = f"Scene_{SCENE_ID}_ReverseEntropyWood"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.05, 0.05, 0.05, 1.0) # Dark world for visibility

def create_mat(name, color, roughness=0.8, is_smoke=False):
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
    
    if is_smoke:
        mat.blend_method = 'BLEND'
        bsdf.inputs['Base Color'].default_value = (0.5, 0.5, 0.5, 1.0)
        bsdf.inputs['Alpha'].default_value = 0.3
        # Volume scatter for smoke look
        volume = mat.node_tree.nodes.new('ShaderNodeVolumeScatter')
        mat.node_tree.links.new(volume.outputs[0], mat.node_tree.nodes['Material Output'].inputs[1])
    else:
        bsdf.inputs['Base Color'].default_value = (*color, 1.0)
        bsdf.inputs['Roughness'].default_value = roughness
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
    random.seed(198)
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE FLOOR ---
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("StoneFloor", (0.2, 0.2, 0.2)))

    # --- THE WOOD LOG ---
    bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=2, location=(0, 0, 1))
    log_obj = bpy.context.active_object
    log_obj.name = "WoodLog"
    log_obj.rotation_euler[1] = math.radians(90)
    log_obj.data.materials.append(create_mat("BrownWood", (0.3, 0.15, 0.05)))

    # --- THE SMOKE PARTICLES (Simplified as shrinking spheres) ---
    smokes = []
    for i in range(15):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(random.uniform(-3, 3), random.uniform(-3, 3), random.uniform(2, 6)))
        s = bpy.context.active_object
        s.data.materials.append(create_mat(f"Smoke_{i}", (0.5, 0.5, 0.5), is_smoke=True))
        smokes.append(s)

    # --- ANIMATION: REVERSE FORMATION ---
    # Frame 1: Smoke is dispersed, wood is non-existent (scale 0)
    log_obj.scale = (0, 0, 0); log_obj.keyframe_insert(data_path="scale", frame=1)
    for s in smokes:
        s.scale = (1, 1, 1); s.keyframe_insert(data_path="scale", frame=1)
        s.keyframe_insert(data_path="location", frame=1)

    # Frame 60: Smoke coalesces into the center, Wood log appears
    log_obj.scale = (1, 1, 1); log_obj.keyframe_insert(data_path="scale", frame=60)
    for s in smokes:
        s.location = (0, 0, 1)
        s.scale = (0, 0, 0)
        s.keyframe_insert(data_path="location", frame=60)
        s.keyframe_insert(data_path="scale", frame=60)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    # The smoke is scattered over a 6 m cube but the camera sat 10 m away on
    # a 50 mm lens, which covers about +/-3.6 m - so the nearest puffs were
    # cut off by every edge of frame and the ones at y = -3 loomed enormous.
    # Framed on the whole cloud and the log it collapses into.
    cam_obj.location = (0, -14, 5)
    # Including the topmost puffs pulled the camera right back, because a
    # puff at z = 6.5 throws its shadow 9 m sideways and frame_on fits the
    # shadows too. The cloud collapses inward almost immediately, so the
    # frame is built around where the action actually happens.
    sb_normalize.frame_on(cam_obj, [
        (-2.6, 0.0, 4.2), (2.6, 0.0, 4.2),
        (-2.6, 0.0, 1.0), (2.6, 0.0, 1.0),
    ], margin=1.02, lens=42)
    if moving_camera:
        base = tuple(cam_obj.location)
        cam_obj.location = (base[0] - 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (base[0] + 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=60)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Reverse Entropy: Smoke to Wood"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the wood log visible at the start of the video?",
                "answer": "No.",
                "rationale": "The wood log is scaled to zero at frame 1 and only appears as the smoke coalesces."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Where does the smoke move as the video progresses?",
                "answer": "It moves toward the center of the frame where the log eventually appears.",
                "rationale": "The smoke particles are keyframed to converge at the log's location."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the volume of smoke increase or decrease over time?",
                "answer": "Decrease.",
                "rationale": "The smoke 'un-burns' back into the solid density of the wood."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What fundamental law of physics is being reversed here?",
                "answer": "The Second Law of Thermodynamics (Entropy).",
                "rationale": "Irreversible chemical reactions like combustion do not naturally move from disorder (smoke) back to order (wood)."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the term for a chemical reaction with oxygen that produces heat and smoke?",
                "answer": "Combustion.",
                "rationale": "This scene represents the temporal reversal of a combustion reaction."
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
        build_scene()
        sb_normalize.apply(scene_id=198)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        # Render the same 10 samples with the animated camera.
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=198)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()