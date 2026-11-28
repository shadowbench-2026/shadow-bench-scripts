import bpy
import os
import math
import json
import random

# ==============================================================================
# 1. CONFIGURATION
# ==============================================================================
OUTPUT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "068"
SCENE_NAME = f"Scene_{SCENE_ID}_JengaLooseBlock"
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
        for item in col:
            try: col.remove(item)
            except: pass
    
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    try:
        world.node_tree.nodes['Background'].inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
    except: pass

def create_mat(name, color, roughness=0.5):
    mat = bpy.data.materials.new(name=name)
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
    
    # Critical for Jenga stability
    bpy.context.scene.rigidbody_world.substeps_per_frame = 40
    bpy.context.scene.rigidbody_world.solver_iterations = 40
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))
    bpy.ops.object.light_add(type='POINT', location=(-3, 3, 8), radius=5)

    # --- THE FLOOR ---
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorWood", (0.3, 0.2, 0.1)))
    
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'
    floor.rigid_body.friction = 1.0

    # --- THE JENGA TOWER ---
    # Dimensions based on roughly 1:3:0.6 ratio
    # Width = 1.0, Length = 3.0, Height = 0.6
    block_dims = (3.0, 1.0, 0.6) 
    
    layers = 12
    
    # Material
    mat_wood = create_mat("BlockWood", (0.8, 0.6, 0.4))
    mat_target = create_mat("TargetBlock", (0.8, 0.3, 0.3)) # Red block to push
    
    # Target definition: Layer 6 (middle), Block 1 (middle)
    target_layer = 6
    target_index = 1 
    
    for l in range(layers):
        is_even = (l % 2 == 0)
        z = 0.3 + l * 0.6 # Center Z
        
        for b in range(3): # 3 blocks per layer
            # Calculate positions
            offset = (b - 1) * 1.0 # -1, 0, 1
            
            if is_even:
                # Aligned along X, spread along Y
                loc = (0, offset, z)
                rot = (0, 0, 0)
                scale = block_dims # (3, 1, 0.6)
            else:
                # Aligned along Y, spread along X
                loc = (offset, 0, z)
                rot = (0, 0, math.radians(90))
                # For rotation 90, scale applies to local axes.
                # If we rotate cube, dimensions rotate.
                # Scale stays (3, 1, 0.6) if applied to object space.
                scale = block_dims
            
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
            block = bpy.context.active_object
            block.rotation_euler = rot
            block.scale = scale
            
            is_target = (l == target_layer and b == target_index)
            
            if is_target:
                block.name = "TargetBlock"
                block.data.materials.append(mat_target)
                # CRITICAL TRICK: Slightly reduce height to ensure it's loose
                # This ensures the weight is carried by neighbors
                block.scale[2] *= 0.98 
            else:
                block.name = f"Block_L{l}_B{b}"
                block.data.materials.append(mat_wood)
                
            bpy.ops.rigidbody.object_add()
            rb = block.rigid_body
            rb.mass = 0.5
            rb.friction = 0.8 # Grippy wood
            rb.restitution = 0.1
            rb.linear_damping = 0.1
            rb.angular_damping = 0.1
            
            # Use Box collision for stability
            rb.collision_shape = 'BOX'
            # Increase margin slightly if needed, but usually 0.04 default is okay
            
            # Deactivation helps stability until touched
            rb.use_deactivation = True
            rb.use_start_deactivated = True

    # --- THE PUSHER (Finger substitute) ---
    # Needs to align with Target Block (Layer 6, Middle)
    # Layer 6 is even -> Aligned along X. Middle block is at (0, 0, z)
    # So we push along X? No, wait.
    # Layer 6 (Even): Blocks run along X. They are stacked side-by-side along Y.
    # Block 0 at Y=-1, Block 1 at Y=0, Block 2 at Y=1.
    # To push Block 1 (at Y=0) out, we must push along X axis.
    
    target_z = 0.3 + target_layer * 0.6
    
    bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=2, location=(-3, 0, target_z))
    pusher = bpy.context.active_object
    pusher.rotation_euler[1] = math.radians(90) # Point along X
    pusher.name = "Pusher"
    pusher.data.materials.append(create_mat("PusherMetal", (0.2, 0.2, 0.2)))
    
    bpy.ops.rigidbody.object_add()
    rb_push = pusher.rigid_body
    rb_push.type = 'PASSIVE' # Or Animated
    rb_push.kinematic = True
    
    # Animate Pusher
    # Start: Frame 10 (give tower time to settle)
    pusher.keyframe_insert(data_path="location", frame=10)
    
    # End: Frame 40 (Push through)
    pusher.location.x = 3.0
    pusher.keyframe_insert(data_path="location", frame=40)
    
    # Retract?
    pusher.location.x = -4.0
    pusher.keyframe_insert(data_path="location", frame=60)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        # Orbit around
        cam_obj.location = (8, -8, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (6, 6, 8)
        cam_obj.keyframe_insert(data_path="location", frame=80)
    else:
        cam_obj.location = (7, -7, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor # Look at base
    # Actually look higher up
    bpy.ops.object.empty_add(location=(0, 0, 4))
    target_empty = bpy.context.active_object
    track.target = target_empty
    
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Jenga: Non-Load-Bearing Removal"},
        "questions": [
            {"id": "C1", "category": "C1. Reference Frame Reasoning", "question": "Does the tower collapse when the red block is removed?", "answer": "No.", "rationale": "The red block was loose and not supporting the weight above it."},
            {"id": "C2", "category": "C2. Spatial Relations Consistency", "question": "Where is the red block located in the tower?", "answer": "In the middle of a layer halfway up.", "rationale": "Layer 6, center position."},
            {"id": "C3", "category": "C3. Temporal & Trajectory Reasoning", "question": "What pushes the red block out?", "answer": "A grey cylinder (pusher).", "rationale": "An external kinematic object applies force."},
            {"id": "C4", "category": "C4. Object Identity & Persistence", "question": "Does the red block disappear?", "answer": "No, it falls to the ground/table.", "rationale": "It is ejected from the stack but persists."},
            {"id": "C5", "category": "C5. Metric & Quantitative Stability", "question": "Do the blocks above the removed one fall down?", "answer": "No, or very minimally.", "rationale": "They are supported by the two outer blocks of the red block's layer."},
            {"id": "C6", "category": "C6. Latent Physical Property Inference", "question": "Why was the red block easy to push?", "answer": "It had little to no friction/weight acting on it.", "rationale": "It was slightly shorter than its neighbors (simulated looseness)."},
            {"id": "C7", "category": "C7. Counterfactual Reasoning", "question": "If we pushed an outer block instead, would it fall?", "answer": "Likely yes (or tilt dangerously).", "rationale": "Outer blocks carry the load; removing one shifts the CoM towards the gap."},
            {"id": "C8", "category": "C8. Epistemic Judgment & Uncertainty", "question": "Is the tower perfectly straight?", "answer": "Yes, initially.", "rationale": "Constructed with precise coordinates."},
            {"id": "C9", "category": "C9. World Knowledge Grounding", "question": "What game is this?", "answer": "Jenga.", "rationale": "Wooden block tower game mechanics."}
        ]
    }
    with open(os.path.join(SCENE_DIR, f"scene_{SCENE_ID}_qa.json"), 'w') as f:
        json.dump(vqa_data, f, indent=4)

# ==============================================================================
# 5. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    try:
        # 1. FIXED CAMERA
        build_scene(moving_camera=False)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. MOVING CAMERA
        build_scene(moving_camera=True)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
            
        # 3. SAVE FILE
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()