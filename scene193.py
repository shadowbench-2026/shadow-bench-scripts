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
SCENE_ID = "193"
SCENE_NAME = f"Scene_{SCENE_ID}_CausalityReversalShatter"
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

def create_glass_mat(name, color=(0.8, 0.9, 1.0)):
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
    bsdf.inputs['Roughness'].default_value = 0.05
    # Transmission for a glass look - but 0.9 is a window pane, and against
    # this benchmark's near-black world the shards transmitted the darkness
    # and rendered as almost-black specks. 0.25 keeps the glassiness while
    # letting the blue and the silhouette survive.
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs['Transmission Weight'].default_value = 0.25
    else:
        (bsdf.inputs.get('Transmission Weight') or bsdf.inputs.get('Transmission')).default_value = 0.25
    mat.blend_method = 'BLEND'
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
    random.seed(193)
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE FLOOR ---
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_glass_mat("Floor", (0.2, 0.2, 0.2)))

    # --- THE FALLING "GLASS" (Represented as shards) ---
    # We create several small shards that stay clumped together until a specific height
    shards = []
    num_shards = 8
    for i in range(num_shards):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.4, location=(0, 0, 6.5))
        shard = bpy.context.active_object
        shard.name = f"Shard_{i}"
        shard.data.materials.append(create_glass_mat("BlueGlass"))
        shard.scale = (random.uniform(0.5, 1.5), random.uniform(0.5, 1.5), random.uniform(0.5, 1.5))
        shards.append(shard)

    # --- ANIMATION: REVERSED CAUSALITY ---
    # Frame 1-30: Shards fall together like a single object
    # Frame 31: SHATTER MID-AIR (At Z=5, floor is at Z=0)
    # Frame 60: Shards hit the floor after already being broken
    
    # Every leg of this was keyed with two keyframes, so the "fall" ran at a
    # constant speed - a pane of glass descending like a lift. The whole
    # anomaly is one of TIMING (it breaks before it lands), and timing is
    # unreadable if the motion never accelerates. Both legs are keyed per
    # frame on a real quadratic instead.
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    except AttributeError:
        pass

    # Dropped from 10 m the intact pane was a speck a few pixels across in
    # the opening frame, with no shadow you could see. 6.5 m keeps it
    # legible as an object while still leaving room to break mid-air.
    TOP_Z, SHATTER_Z, REST_Z = 6.5, 3.4, 0.25
    SHATTER_F, LAND_F = 30, 60

    def _fall(f0, f1, z0, z1, f):
        """Quadratic from rest: the shape gravity actually makes."""
        u = (f - f0) / float(f1 - f0)
        return z0 + (z1 - z0) * u * u

    for i, shard in enumerate(shards):
        offset = Vector((random.uniform(-2.2, 2.2), random.uniform(-1.2, 1.2),
                         random.uniform(-0.8, 0.8)))
        # Leg 1: the intact pane falls, all shards locked together.
        for f in range(1, SHATTER_F + 1):
            shard.location = (0.0, 0.0, _fall(1, SHATTER_F, TOP_Z, SHATTER_Z, f))
            shard.keyframe_insert(data_path="location", frame=f)
        # Leg 2: it has ALREADY broken, in mid-air, and the pieces fly apart
        # and fall separately - the floor is never the cause.
        start = Vector((offset.x, offset.y, SHATTER_Z + offset.z))
        land = Vector((offset.x * 1.6, offset.y * 1.6, REST_Z))
        for f in range(SHATTER_F + 1, LAND_F + 1):
            u = (f - (SHATTER_F + 1)) / float(LAND_F - SHATTER_F - 1)
            shard.location = (start.x + (land.x - start.x) * u,
                              start.y + (land.y - start.y) * u,
                              start.z + (land.z - start.z) * u * u)
            shard.keyframe_insert(data_path="location", frame=f)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    # Aimed at the floor on a 50 mm lens the frame held about +/-5.4 m, so
    # the pane starting at z = 10 was above the top edge and its shadow was a
    # sliver at the left. Framed on the whole drop and the spread of shards.
    cam_obj.location = (-2, -16, 5)
    sb_normalize.frame_on(cam_obj, [
        (0.0, 0.0, 6.5), (0.0, 0.0, 3.4),
        (-3.6, 0.0, 0.25), (3.6, 0.0, 0.25),
    ], margin=1.06)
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
        "meta_info": {"scene_id": SCENE_ID, "title": "Causality Reversal: Mid-air Shatter"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the object break upon touching the floor?",
                "answer": "No, it breaks while it is still high in the air.",
                "rationale": "The fragmentation occurs at a significant distance above the floor plane."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "What is the approximate height (Z-axis) of the object when it shatters?",
                "answer": "5 units.",
                "rationale": "The shards begin to move apart at the Z=5 mark."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Is the motion before the shatter continuous or jerky?",
                "answer": "Continuous.",
                "rationale": "The object falls as a cohesive unit until the keyframed shatter event."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Do the shards disappear after hitting the floor?",
                "answer": "No, they persist on the floor surface.",
                "rationale": "The shards remain at Z=0.2 at the end of the sequence."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "How many pieces does the object break into?",
                "answer": "Eight.",
                "rationale": "The script instantiates exactly eight shard objects."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What is the physical anomaly in this scene?",
                "answer": "The effect (shattering) precedes the cause (impact).",
                "rationale": "In a causal universe, stress-induced fracture requires an external force or impact."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If causality were normal, when would the object break?",
                "answer": "Only after its Z-coordinate reached zero (the floor).",
                "rationale": "Collision with the floor is the necessary catalyst for breakage in normal physics."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is there a visible projectile (like a bullet) that hits the glass in mid-air?",
                "answer": "No.",
                "rationale": "The object shatters spontaneously without any external agent."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the term for an event where the effect happens before the cause?",
                "answer": "Retrocausality.",
                "rationale": "Scientific/philosophical term for time-reversed causal chains."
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
        sb_normalize.apply(scene_id=193)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        # Render the same 10 samples with the animated camera.
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=193)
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