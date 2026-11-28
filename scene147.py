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
SCENE_ID = "147"
SCENE_NAME = f"Scene_{SCENE_ID}_TensionLimit"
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
    
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- CEILING (Anchor) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 8))
    ceiling = bpy.context.active_object
    ceiling.name = "CeilingAnchor"
    ceiling.scale = (5, 5, 0.5)
    ceiling.data.materials.append(create_mat("CeilingMat", (0.3, 0.3, 0.3)))
    bpy.ops.rigidbody.object_add(); ceiling.rigid_body.type = 'PASSIVE'

    # --- THE WEIGHT (Heavy Object) ---
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 4))
    weight = bpy.context.active_object
    weight.name = "HeavyWeight"
    weight.data.materials.append(create_mat("MetalHeavy", (0.2, 0.2, 0.2)))
    
    bpy.ops.rigidbody.object_add()
    weight.rigid_body.mass = 100.0 # Very heavy
    weight.rigid_body.linear_damping = 0.1

    # --- THE ROPE (Visual + Constraint) ---
    # Visual Rope: A thin cylinder connecting anchor and weight
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=4, location=(0, 0, 6))
    rope = bpy.context.active_object
    rope.name = "RopeVisual"
    rope.data.materials.append(create_mat("RopeMat", (0.8, 0.6, 0.4)))
    
    # We parent the rope to the weight so it falls with it (or part of it does)
    # Actually, let's make the rope separate. 
    # Better visual: Split rope.
    # For simplicity: Rope is parented to ceiling. When snap happens, we hide it and show "broken" rope.
    # Approach: Rope is just visual. The physics is the constraint.
    
    # Physics Constraint (The "Real" Rope)
    bpy.ops.object.empty_add(location=(0, 0, 8))
    constraint = bpy.context.active_object
    constraint.name = "RopeConstraint"
    bpy.ops.rigidbody.constraint_add(type='POINT')
    rbc = constraint.rigid_body_constraint
    rbc.object1 = ceiling
    rbc.object2 = weight
    rbc.use_breaking = False # We will manually break it for timing control

    # Animation: The Snap
    # Frame 60: Constraint disables. Rope visual changes.
    rbc.enabled = True
    rbc.keyframe_insert(data_path="enabled", frame=1)
    rbc.keyframe_insert(data_path="enabled", frame=59)
    rbc.enabled = False
    rbc.keyframe_insert(data_path="enabled", frame=60)
    
    # Visual Snap:
    # Scale the rope to 0 width at frame 60? Or hide it?
    # Let's hide the taut rope and show two broken segments.
    rope.hide_render = False
    rope.keyframe_insert(data_path="hide_render", frame=59)
    rope.hide_render = True
    rope.keyframe_insert(data_path="hide_render", frame=60)
    
    # Broken Top Segment (Attached to ceiling)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=2, location=(0, 0, 7))
    rope_top = bpy.context.active_object
    rope_top.name = "RopeTop"
    rope_top.data.materials.append(bpy.data.materials["RopeMat"])
    rope_top.hide_render = True
    rope_top.keyframe_insert(data_path="hide_render", frame=59)
    rope_top.hide_render = False
    rope_top.keyframe_insert(data_path="hide_render", frame=60)
    
    # Broken Bottom Segment (Falls with weight)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=2, location=(0, 0, 5))
    rope_bot = bpy.context.active_object
    rope_bot.name = "RopeBot"
    rope_bot.data.materials.append(bpy.data.materials["RopeMat"])
    # Parent to weight so it moves with it
    rope_bot.parent = weight
    rope_bot.hide_render = True
    rope_bot.keyframe_insert(data_path="hide_render", frame=59)
    rope_bot.hide_render = False
    rope_bot.keyframe_insert(data_path="hide_render", frame=60)
    # Give it a little rotation to look chaotic? 
    # Since it's parented to the falling block, it will just fall straight unless the block tumbles.

    # Floor (Far below)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -10))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (10, -10, 5)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (8, -12, 3)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (0, -15, 5)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = weight
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Tension Limit (Rope Snap)"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the weight move before the rope breaks?",
                "answer": "No (or negligibly).",
                "rationale": "The weight is suspended in equilibrium until the constraint is removed."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the weight above or below the ceiling anchor?",
                "answer": "Below.",
                "rationale": "Gravity pulls the weight down, suspending it below the support point."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "What happens at the moment the rope visual changes?",
                "answer": "The weight begins to fall.",
                "rationale": "The visual snap coincides with the disabling of the physics constraint."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the weight disappear when the rope breaks?",
                "answer": "No.",
                "rationale": "The object remains visible as it accelerates downward due to gravity."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the weight change size as it falls?",
                "answer": "No.",
                "rationale": "The rigid body maintains its dimensions."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why did the rope break?",
                "answer": "The tension (force of gravity on the weight) exceeded the rope's strength.",
                "rationale": "Structural failure occurs when load > capacity."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the rope had been made of stronger material (e.g., steel cable), what would have happened?",
                "answer": "The weight would have remained suspended.",
                "rationale": "A stronger material would have a higher tension limit, accommodating the load."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Could you predict exactly when the rope would snap just by looking at the first frame?",
                "answer": "No.",
                "rationale": "The material strength and the exact mass are latent properties not visible in the static appearance."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the physical force pulling the weight down?",
                "answer": "Gravity.",
                "rationale": "Gravity is the constant downward force acting on mass."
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
        sb_normalize.apply(scene_id=147)
        bpy.ops.ptcache.bake_all(bake=True)
        # Capture: Suspend, Snap, Fall
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=147)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()