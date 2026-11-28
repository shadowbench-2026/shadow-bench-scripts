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
SCENE_ID = "152"
SCENE_NAME = f"Scene_{SCENE_ID}_ReverseTimeGlass"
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

def create_mat(name, color, alpha=1.0, transmission=0.0):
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
    if transmission > 0:
        bsdf.inputs['Transmission Weight'].default_value = transmission
        mat.blend_method = 'BLEND'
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
    random.seed(152)
    
    # Enable Physics
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()

    # Lighting
    bpy.ops.object.light_add(type='AREA', location=(0, 0, 10))
    bpy.context.active_object.data.energy = 500

    # Floor
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("Floor", (0.2, 0.2, 0.2)))

    # --- THE GLASS SHARDS (The Trick) ---
    # We will create several small fragments. To simulate "reassembly," 
    # we animate them from a scattered state on the floor back to a sphere shape.
    
    glass_mat = create_mat("Glass", (0.6, 0.8, 1.0), alpha=0.5, transmission=1.0)
    shards = []
    num_shards = 12
    radius = 1.0
    
    for i in range(num_shards):
        # Final position (forming a sphere)
        angle = (i / num_shards) * math.pi * 2
        final_loc = Vector((math.cos(angle)*radius, math.sin(angle)*radius, 4.0))
        
        # Initial position (scattered on floor)
        start_loc = Vector((random.uniform(-4, 4), random.uniform(-4, 4), 0.1))
        
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.3, location=start_loc)
        shard = bpy.context.active_object
        shard.name = f"Shard_{i}"
        shard.data.materials.append(glass_mat)
        
        # --- ANIMATION: REVERSE CAUSALITY ---
        shard.location = start_loc
        shard.keyframe_insert(data_path="location", frame=1)
        
        # Spontaneously jump and move toward the center
        shard.location = final_loc
        shard.keyframe_insert(data_path="location", frame=80)
        
        # Stay in sphere form
        shard.keyframe_insert(data_path="location", frame=120)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (10, -10, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -12, 5)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -12, 4)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Reverse Time (Glass Reassembly)"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Are the shards moving toward a central point or away from it?",
                "answer": "Toward a central point.",
                "rationale": "The fragments move from scattered locations on the floor to a clustered position in the air."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Where are the glass fragments at the start of the video?",
                "answer": "Scattered on the floor.",
                "rationale": "Frame 1 shows the shards at Z=0.1 across the floor plane."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the movement of the glass shards follow normal physical expectations for a breaking object?",
                "answer": "No, it appears to be moving in reverse.",
                "rationale": "Broken pieces do not spontaneously reassemble and lift off the ground without external energy."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Do the multiple small shards combine into a single shape by the end?",
                "answer": "Yes.",
                "rationale": "They form a spherical cluster in the air."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the total amount of glass change during the reassembly?",
                "answer": "No.",
                "rationale": "The number and size of shards remain constant throughout the animation."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What does this sequence imply about the flow of time in the video?",
                "answer": "Time is flowing backward.",
                "rationale": "Reassembling broken objects is a hallmark of reversed temporal progression."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If time were flowing forward normally, what would the first frame look like?",
                "answer": "A whole object falling or hitting the floor.",
                "rationale": "Entropy increases in forward time, meaning objects go from ordered to disordered."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you see any glue or strings pulling the glass back together?",
                "answer": "No.",
                "rationale": "The shards move autonomously without visible mechanical aids."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What law of physics states that systems naturally progress from order to disorder?",
                "answer": "The Second Law of Thermodynamics (Entropy).",
                "rationale": "This law dictates the 'arrow of time' based on statistical probability of states."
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
        sb_normalize.apply(scene_id=152)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=152)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()