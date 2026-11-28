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
SCENE_ID = "184"
SCENE_NAME = f"Scene_{SCENE_ID}_SolidPenetration"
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

def create_mat(name, color, alpha=1.0):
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
    
    if alpha < 1.0:
        mat.blend_method = 'BLEND'
        bsdf.inputs['Alpha'].default_value = alpha
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # --- THE STATIC WALL ---
    bpy.ops.mesh.primitive_cube_add(size=4, location=(0, 0, 2))
    wall = bpy.context.active_object
    wall.name = "StaticWall"
    # Was scale (0.5, 4, 2) on a size-4 cube: 2 m thick but SIXTEEN metres
    # deep in Y. The camera looks along +Y, so that depth came straight at
    # the lens and the wall filled the whole frame while the sphere sat cut
    # in half at the left edge. A wall only has to be wide enough to be
    # unambiguously in the way.
    wall.scale = (0.25, 1.1, 1.0)
    wall.data.materials.append(create_mat("WallGreen", (0.1, 0.8, 0.2)))

    # --- THE PENETRATING SPHERE ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(-6, 0, 2))
    sphere = bpy.context.active_object
    sphere.name = "GhostSphere"
    sphere.data.materials.append(create_mat("SphereRed", (0.8, 0.1, 0.1)))
    
    # --- ANIMATION: PASSING THROUGH ---
    # Frame 1: Left of wall
    sphere.location = (-6, 0, 2); sphere.keyframe_insert(data_path="location", frame=1)
    # Frame 40: Inside the wall (Penetration state)
    sphere.location = (0, 0, 2); sphere.keyframe_insert(data_path="location", frame=40)
    # Frame 80: Right of wall
    sphere.location = (6, 0, 2); sphere.keyframe_insert(data_path="location", frame=80)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Side-on and level, with no TRACK_TO. What proves penetration here is
    # not the sphere vanishing behind the wall - that would equally well be a
    # sphere going around it - but the two SHADOWS on the floor: the sphere's
    # shadow runs dead straight through the wall's shadow and out the far
    # side. So the floor has to be in frame, and the sphere is kept a metre
    # clear of it so its shadow reads separately.
    cam_obj.data.lens = 28
    cam_obj.rotation_euler = (math.radians(90), 0, 0)
    if moving_camera:
        cam_obj.location = (-4, -18, 6)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (4, -18, 6)
        cam_obj.keyframe_insert(data_path="location", frame=80)
    else:
        cam_obj.location = (-1.5, -18, 6)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Penetration: Solid Passing Through Solid"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the red sphere stop when it makes contact with the green wall?",
                "answer": "No, it passes directly through it.",
                "rationale": "The animation shows the sphere's volume intersecting and emerging from the wall's volume without resistance."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "At frame 40, what is the spatial relationship between the sphere and the wall?",
                "answer": "They are occupying the same space (interpenetrating).",
                "rationale": "The sphere is centered at X=0, which is the exact location of the wall's center."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Is there any change in the sphere's speed as it passes through the wall?",
                "answer": "No, it moves at a constant speed.",
                "rationale": "The linear interpolation of the keyframes indicates no deceleration due to friction or impact."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the wall break, crack, or deform during the event?",
                "answer": "No, the wall remains perfectly intact.",
                "rationale": "The wall mesh is static and does not respond to the sphere's presence."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Is the sphere's diameter larger or smaller than the wall's thickness?",
                "answer": "Larger.",
                "rationale": "The sphere radius is 1.0 (diameter 2.0), while the wall thickness (X-scale) is 0.5 (scaled size 1.0)."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What physical property is being ignored in this scene?",
                "answer": "Solid-body collision (or Impenetrability).",
                "rationale": "Real-world solid objects cannot pass through one another due to electromagnetic repulsion between atoms."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If standard rigid body physics were applied, what would happen at frame 20?",
                "answer": "The sphere would bounce off the wall or stop moving.",
                "rationale": "Collision detection would prevent the meshes from overlapping."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Does the sphere turn transparent to move through the wall?",
                "answer": "No, it remains opaque.",
                "rationale": "The material properties do not change to signify a 'ghost' state; the meshes simply overlap."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "In 3D modeling, what is the term for when two meshes occupy the same space and cause visual flickering?",
                "answer": "Z-fighting (though here it is simple interpenetration).",
                "rationale": "Relates the anomaly to common artifacts in computer graphics and engine failures."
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
        sb_normalize.apply(scene_id=184)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=184)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()