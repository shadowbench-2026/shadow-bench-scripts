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
SCENE_ID = "178"
SCENE_NAME = f"Scene_{SCENE_ID}_SquishyFloorSinking"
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

def create_mat(name, color, roughness=0.8):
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

    # --- THE SQUISHY MAT (Soft Body) ---
    # Needs high subdivision to show deformation
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=40, size=10, location=(0, 0, 0))
    mat = bpy.context.active_object
    mat.name = "SquishyMat"
    mat.data.materials.append(create_mat("MatPurple", (0.3, 0.1, 0.5)))
    
    # Add Collision for the cube to hit it
    bpy.ops.object.modifier_add(type='COLLISION')
    
    # Add Soft Body to the mat
    bpy.ops.object.modifier_add(type='SOFT_BODY')
    sb = next(m for m in mat.modifiers if m.type == 'SOFT_BODY').settings
    # Blender 5.x removed the legacy soft-body goal properties.
    sb.pull = 0.2
    sb.push = 0.2
    
    # Pin the outer boundary so the center can deform instead of the whole mat moving.
    vg = mat.vertex_groups.new(name="PinnedEdges")
    boundary = []
    half = 5.0
    for v in mat.data.vertices:
        x, y = v.co.x, v.co.y
        if abs(x) >= half - 0.15 or abs(y) >= half - 0.15:
            boundary.append(v.index)
    vg.add(boundary, 1.0, 'REPLACE')
    sb.use_goal = True
    sb.vertex_group_goal = "PinnedEdges"
    sb.goal_default = 1.0
    sb.goal_spring = 0.8
    sb.use_edges = True
    sb.friction = 0.8
    sb.damping = 2.0
    sb.use_face_collision = True
    sb.use_edge_collision = True
    sb.step_min = 2
    sb.step_max = 8
    sb.error_threshold = 0.01

    # --- THE HEAVY WEIGHT ---
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 5))
    weight = bpy.context.active_object
    weight.name = "HeavyWeight"
    weight.data.materials.append(create_mat("SteelCube", (0.2, 0.2, 0.2), roughness=0.2))
    
    # Rigidbody for gravity-based fall
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    bpy.ops.rigidbody.object_add()
    weight.rigid_body.mass = 25.0
    weight.rigid_body.friction = 0.8
    weight.rigid_body.restitution = 0.0

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    # Wider, elevated framing keeps both the deforming mat and falling cube
    # visible throughout the sampled frames.
    cam_obj.location = (12, -16, 11)
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 2.5))
    cam_target = bpy.context.active_object
    cam_target.name = "CameraTarget"
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = cam_target
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Squishy Floor: Heavy Object Sinking"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the purple surface remain perfectly flat after the cube lands?",
                "answer": "No, it sinks and forms a depression.",
                "rationale": "The weight of the heavy cube causes a downward deformation in the soft body mat."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the cube partially below the original level of the floor at the end?",
                "answer": "Yes.",
                "rationale": "The sinkhole created by the weight means the base of the cube is below the surrounding 'horizon' of the mat."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the sinking happen instantly or gradually after impact?",
                "answer": "Gradually.",
                "rationale": "Soft body physics involves time-stepped deformation as the mesh responds to the force."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the cube change its shape or stay rigid?",
                "answer": "It stays rigid.",
                "rationale": "The cube is a rigid body; only the floor (mat) is deformable."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the cube bounce back high into the air after hitting the mat?",
                "answer": "No, it thuds and stays in the depression.",
                "rationale": "The soft floor absorbs the kinetic energy, leading to an inelastic-style rest."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Is the floor made of a hard material like concrete or a soft material like foam?",
                "answer": "A soft material like foam.",
                "rationale": "Concrete would not deform significantly under a 100kg weight in a standard visual context."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the cube were made of cardboard, would the floor sink as much?",
                "answer": "No.",
                "rationale": "Less mass exerts less gravitational force, resulting in less deformation of the soft body."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is the mat thick or thin?",
                "answer": "It is difficult to tell the exact thickness, but it is thick enough to allow for visible sinking.",
                "rationale": "The amount of sinking implies a certain depth of deformable material."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the term for the property of a material to return to its original shape after being squished?",
                "answer": "Elasticity.",
                "rationale": "Elastic materials like memory foam or mats return to shape, whereas plastic materials stay deformed."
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
        sb_normalize.apply(scene_id=178)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 10, 18, 24, 28, 34, 42, 55, 75, 105]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        # Render the same 10 samples with the animated camera.
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=178)
        for f in [1, 10, 18, 24, 28, 34, 42, 55, 75, 105]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()
