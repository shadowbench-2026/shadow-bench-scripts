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
SCENE_ID = "164"
SCENE_NAME = f"Scene_{SCENE_ID}_ShatteringGlassVsWood"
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

def create_mat(name, color, roughness=0.5, alpha=1.0, transmission=0.0):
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
    if transmission > 0:
        bsdf.inputs['Transmission Weight'].default_value = transmission
        mat.blend_method = 'BLEND'
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()

    # Lighting kept identical to the benchmark scene style.
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorMat", (0.2, 0.2, 0.2)))
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'

    glass_mat = create_mat("GlassMat", (0.7, 0.9, 1.0), roughness=0.05, transmission=1.0)
    glass_shards = []
    # Pre-fractured glass panel, held together until the impact.
    for i in range(12):
        col = i % 4
        row = i // 4
        bpy.ops.mesh.primitive_cube_add(
            size=0.9, location=(-3 + (col - 1.5) * 0.9, 0, 2.6 + (row - 1) * 0.9)
        )
        shard = bpy.context.active_object
        shard.name = f"GlassShard_{i:02d}"
        shard.scale = (0.45, 0.08, 0.45)
        shard.data.materials.append(glass_mat)
        bpy.ops.rigidbody.object_add()
        rb = shard.rigid_body
        rb.mass = 0.35
        rb.friction = 0.25
        rb.restitution = 0.12
        rb.kinematic = True
        rb.keyframe_insert(data_path="kinematic", frame=1)
        rb.keyframe_insert(data_path="kinematic", frame=32)
        rb.kinematic = False
        rb.keyframe_insert(data_path="kinematic", frame=33)
        glass_shards.append(shard)

    wood_mat = create_mat("WoodMat", (0.4, 0.25, 0.1), roughness=0.8)
    wood_segments = []
    for i in range(4):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(3, 0, 2.4 + i*0.75))
        segment = bpy.context.active_object
        segment.name = f"WoodSegment_{i:02d}"
        segment.scale = (0.85, 0.35, 0.28)
        segment.data.materials.append(wood_mat)
        bpy.ops.rigidbody.object_add()
        rb = segment.rigid_body
        rb.mass = 2.0
        rb.friction = 0.9
        rb.restitution = 0.05
        rb.kinematic = True
        rb.keyframe_insert(data_path="kinematic", frame=1)
        rb.keyframe_insert(data_path="kinematic", frame=32)
        rb.kinematic = False
        rb.keyframe_insert(data_path="kinematic", frame=33)
        wood_segments.append(segment)

    # Two controlled heavy steel impactors, one for each material.
    steel = create_mat("Steel", (0.5, 0.5, 0.5), roughness=0.1)
    for name, x in (("GlassImpactor", -3.0), ("WoodImpactor", 3.0)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.65, location=(x, 0, 8.0))
        impactor = bpy.context.active_object
        impactor.name = name
        impactor.data.materials.append(steel)
        bpy.ops.rigidbody.object_add()
        rb = impactor.rigid_body
        rb.mass = 12.0
        rb.friction = 0.35
        rb.restitution = 0.05
        rb.kinematic = True
        rb.keyframe_insert(data_path="kinematic", frame=1)
        rb.keyframe_insert(data_path="kinematic", frame=32)
        rb.kinematic = False
        rb.keyframe_insert(data_path="kinematic", frame=33)

    # Camera: preserve the original neutral benchmark framing while keeping both impacts visible.
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    if moving_camera:
        cam_obj.location = (11, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (8, -13, 6)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (0, -18, 7)
    track = cam_obj.constraints.new(type='TRACK_TO')
    target_data = bpy.data.objects.new("CameraTarget", None)
    bpy.context.collection.objects.link(target_data)
    target_data.location = (0, 0, 3)
    track.target = target_data
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Shattering: Glass vs. Wood Fracture"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Which material is on the left side of the impactor's path?",
                "answer": "Glass.",
                "rationale": "The glass shards are located at X=-3, while the wood is at X=3."
            },
            {
                "id": "C2",
                "category": "C2. Latent Physical Property Inference",
                "question": "Which material breaks into a higher number of small, sharp fragments?",
                "answer": "The glass.",
                "rationale": "Brittle materials like glass fail through rapid crack propagation, creating many small shards compared to the splintering of wood."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the impactor slow down more when hitting the wood or the glass?",
                "answer": "The wood.",
                "rationale": "Wood is more energy-absorbent (ductile/fibrous) and has higher mass/friction in this simulation than thin glass."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Is the material on the right translucent or opaque?",
                "answer": "Opaque.",
                "rationale": "The wood material is solid brown with no light transmission, unlike the translucent glass."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the heavy sphere change shape upon impact?",
                "answer": "No.",
                "rationale": "The steel impactor is a rigid body with much higher strength than the targets."
            },
            {
                "id": "C6",
                "category": "C6. World Knowledge Grounding",
                "question": "What property describes a material that breaks without significant deformation?",
                "answer": "Brittleness.",
                "rationale": "Glass is a classic example of a brittle material."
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
        # Replace previous rendered images rather than accumulating stale frames.
        for _d in (IMAGES_DIR_FIXED, IMAGES_DIR_MOVING):
            os.makedirs(_d, exist_ok=True)
            for _name in os.listdir(_d):
                if _name.lower().endswith((".png", ".jpg", ".jpeg")):
                    try:
                        os.remove(os.path.join(_d, _name))
                    except OSError:
                        pass
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=164)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 22, 29, 33, 38, 46, 58, 75, 95]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=164)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 22, 29, 33, 38, 46, 58, 75, 95]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()