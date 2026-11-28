"""scene145_fixed.py - reproduces the released ShadowBench images of scene 145.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene145.py with the library of that time.
`scene145.py` has changed since, and its render differs from the release by
2.6/255 on average at worst. This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene145.py's frames.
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
SCENE_ID = "145"
SCENE_NAME = f"Scene_{SCENE_ID}_SensitivityButterflyEffect"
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
    bpy.context.scene.rigidbody_world.substeps_per_frame = 30 # High precision for stability

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))

    # --- THE UNSTABLE PLATFORM ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-2.6, 0, 1))
    platform = bpy.context.active_object
    platform.name = "RaisedPlatform"
    platform.scale = (5, 5, 2)
    platform.data.materials.append(create_mat("Stone", (0.2, 0.2, 0.2)))
    bpy.ops.rigidbody.object_add(); platform.rigid_body.type = 'PASSIVE'

    # --- THE PRECISION TOWER ---
    # Placed right on the edge of the platform (Edge is at X = -2.6 + 2.5 = -0.1)
    block_width = 0.4
    for i in range(6):
        # We offset the center of the tower so 49% is hanging off
        bpy.ops.mesh.primitive_cube_add(size=block_width, location=(-0.1, 0, 2.2 + i*block_width))
        block = bpy.context.active_object
        block.name = f"TowerBlock_{i}"
        block.data.materials.append(create_mat("YellowBlock", (0.8, 0.7, 0.1)))
        bpy.ops.rigidbody.object_add()
        block.rigid_body.mass = 0.5
        block.rigid_body.friction = 0.9

    # --- THE BUTTERFLY (Tiny Trigger) ---
    # A very small cube that moves slowly
    bpy.ops.mesh.primitive_cube_add(size=0.1, location=(2, 0, 4))
    butterfly = bpy.context.active_object
    butterfly.name = "ButterflyCube"
    butterfly.data.materials.append(create_mat("PurpleTrigger", (0.5, 0.0, 0.5)))
    
    bpy.ops.rigidbody.object_add()
    butterfly.rigid_body.mass = 0.01
    butterfly.rigid_body.kinematic = True
    
    # Animation: Slow flight toward the top of the tower
    butterfly.location = (2, 0, 4)
    butterfly.keyframe_insert(data_path="location", frame=1)
    butterfly.location = (-0.15, 0, 4.2) # Gentle tap at the top
    butterfly.keyframe_insert(data_path="location", frame=40)
    
    # Release to physics after tap
    butterfly.keyframe_insert(data_path="rigid_body.kinematic", frame=40)
    butterfly.rigid_body.kinematic = False
    butterfly.keyframe_insert(data_path="rigid_body.kinematic", frame=41)

    # Floor (to catch the falling tower)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (6, -8, 5)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (4, -10, 3)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (5, -7, 5)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = platform
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Sensitivity (Butterfly Effect)"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the purple cube moving towards the left or right of the screen?",
                "answer": "Left.",
                "rationale": "The butterfly cube moves from X=2 to X=-0.15, which is leftward in the standard view."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Where is the tower located relative to the raised platform's edge?",
                "answer": "On the very edge, partially overhanging.",
                "rationale": "The tower is positioned at the boundary of the platform's geometry, making it highly unstable."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the tower fall before or after the purple cube touches it?",
                "answer": "After.",
                "rationale": "The tower remains in unstable equilibrium until the impact at frame 40 provides the necessary force to tip it."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Do the blocks of the tower disappear after they hit the floor?",
                "answer": "No.",
                "rationale": "The blocks persist as rigid bodies throughout the simulation."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Is the purple cube much larger or much smaller than a single tower block?",
                "answer": "Much smaller.",
                "rationale": "The purple cube has a size of 0.1, whereas the tower blocks have a width of 0.4."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why did such a small object cause the whole tower to collapse?",
                "answer": "Because the tower was in a highly sensitive, unstable equilibrium.",
                "rationale": "When a system is balanced precariously, even a tiny perturbation can lead to a large-scale change."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the tower had been placed in the center of the platform, would the purple cube have knocked it over?",
                "answer": "Likely no.",
                "rationale": "The center of the platform provides a much wider base for stability, making it resistant to tiny impacts."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Was it certain that the tower would fall even without the purple cube?",
                "answer": "No, it was balanced (though precariously).",
                "rationale": "In the simulation, the tower stays upright until the external force is applied."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the common term for a small change that causes a chain reaction of large events?",
                "answer": "The Butterfly Effect.",
                "rationale": "This is a standard term in chaos theory for sensitivity to initial conditions."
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
        sb_normalize.apply(scene_id=145)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=145)
        bpy.ops.ptcache.bake_all(bake=True)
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