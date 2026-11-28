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
OUTPUT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "121"
SCENE_NAME = f"Scene_{SCENE_ID}_TheTunnel"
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

def create_mat(name, color, alpha=1.0, roughness=0.5):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    if alpha < 1.0:
        mat.blend_method = 'BLEND'
        bsdf.inputs['Alpha'].default_value = alpha
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # Scene Physics Setup
    if not bpy.context.scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    sun = bpy.context.active_object
    sun.data.energy = 3.0

    # --- ENVIRONMENT ---
    # Floor
    bpy.ops.mesh.primitive_plane_add(size=50, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    bpy.ops.rigidbody.object_add(); floor.rigid_body.type = 'PASSIVE'
    floor.data.materials.append(create_mat("FloorGray", (0.6, 0.6, 0.6)))

    # --- THE TUNNEL (OCCLUDER) ---
    # We construct a tunnel using a Boolean difference to ensure it's hollow
    # Outer Shell
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.5))
    tunnel = bpy.context.active_object
    tunnel.name = "Tunnel"
    tunnel.scale = (6, 3, 3) # Length 12m, Width 6m, Height 6m
    
    # Cutter (Inner space)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.5))
    cutter = bpy.context.active_object
    cutter.name = "Cutter"
    cutter.scale = (7, 2, 2) # Longer than tunnel to cut through both ends
    
    # Apply Boolean
    bpy.context.view_layer.objects.active = tunnel
    mod = tunnel.modifiers.new(name="TunnelHole", type='BOOLEAN')
    mod.object = cutter
    mod.operation = 'DIFFERENCE'
    bpy.ops.object.modifier_apply(modifier="TunnelHole")
    
    # Cleanup cutter
    bpy.data.objects.remove(cutter, do_unlink=True)
    
    # Material and Physics for Tunnel
    tunnel.data.materials.append(create_mat("TunnelMat", (0.2, 0.2, 0.2))) # Dark grey
    bpy.ops.rigidbody.object_add(); tunnel.rigid_body.type = 'PASSIVE'; tunnel.rigid_body.collision_shape = 'MESH'

    # --- THE CAR (SUBJECT) ---
    # Represented as a distinct red block
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-12, 0, 0.5))
    car = bpy.context.active_object
    car.name = "Car"
    car.scale = (1.5, 0.8, 0.6)
    car.data.materials.append(create_mat("CarRed", (0.8, 0.1, 0.1)))
    
    # Animation: Driving through the tunnel
    # Frame 1: Start (Left)
    car.location.x = -12
    car.keyframe_insert(data_path="location", frame=1)
    
    # Frame 60: Middle (Hidden inside tunnel)
    car.location.x = 0
    car.keyframe_insert(data_path="location", frame=60)
    
    # Frame 120: End (Right)
    car.location.x = 12
    car.keyframe_insert(data_path="location", frame=120)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        # Camera pans parallel to the car but maintains distance
        cam_obj.location = (-5, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        # Fixed High Angle View showing entry and exit
        cam_obj.location = (0, -18, 10)
    
    # Make camera look at the center of the tunnel
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = tunnel
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR (Full 9 Categories)
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Tunnel - Object Permanence"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "If the camera pans to the right, does the tunnel appear to shift to the left in the viewport?",
                "answer": "Yes.",
                "rationale": "In the camera's reference frame, static objects move opposite to the camera's translation."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "When the car is at the midpoint of its path, is it inside or outside the tunnel?",
                "answer": "Inside.",
                "rationale": "The trajectory coordinates place the car within the bounding box of the tunnel geometry at frame 60."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Did the car enter the tunnel before or after it exited?",
                "answer": "Before.",
                "rationale": "Temporal linearity dictates that entry (frame ~20) precedes exit (frame ~100) for a continuous forward path."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Is the car that exits the tunnel the same object as the one that entered?",
                "answer": "Yes.",
                "rationale": "Object permanence principles apply; no new object was instantiated, and the original object maintained continuity."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Did the length of the tunnel change while the car was inside it?",
                "answer": "No.",
                "rationale": "The tunnel is a static rigid body with fixed metric dimensions."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Does the car require velocity to pass through the tunnel?",
                "answer": "Yes.",
                "rationale": "Motion implies velocity; without non-zero velocity, the car would remain stationary at the entrance."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the exit of the tunnel were blocked by a wall, would the car be able to leave the tunnel?",
                "answer": "No.",
                "rationale": "A solid physical barrier would impede the trajectory, causing a collision or stop."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you visually confirm the car's exact position while it is fully inside the tunnel?",
                "answer": "No.",
                "rationale": "The car is fully occluded by the tunnel walls, making visual confirmation impossible, though its position can be inferred."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the term for the cognitive understanding that the car still exists even when hidden by the tunnel?",
                "answer": "Object Permanence.",
                "rationale": "In developmental psychology, object permanence is the understanding that objects continue to exist even when they cannot be seen."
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
        # 1. Render Fixed Camera Frames
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=121)
        # No physics baking strictly needed for keyframed animation, but good practice
        bpy.context.scene.frame_set(1) 
        
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]: # Capture entry, occlusion, exit
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera Frames
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=121)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # 3. Save Source and Data
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
        
    except Exception as e:
        import traceback
        traceback.print_exc()