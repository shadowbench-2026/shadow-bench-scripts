import bpy
import os
import math
import json
import random

# ==============================================================================
# 1. CONFIGURATION
# ==============================================================================
OUTPUT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "069"
SCENE_NAME = f"Scene_{SCENE_ID}_JengaLoadBearingFail"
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
    
    # High fidelity physics
    bpy.context.scene.rigidbody_world.substeps_per_frame = 40
    bpy.context.scene.rigidbody_world.solver_iterations = 40
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))
    bpy.ops.object.light_add(type='POINT', location=(-5, 5, 8), radius=5)

    # --- THE FLOOR ---
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("FloorWood", (0.3, 0.2, 0.1)))
    
    bpy.ops.rigidbody.object_add()
    floor.rigid_body.type = 'PASSIVE'
    floor.rigid_body.friction = 1.0

    # --- THE JENGA TOWER ---
    block_dims = (3.0, 1.0, 0.6) 
    layers = 12
    
    mat_wood = create_mat("BlockWood", (0.8, 0.6, 0.4))
    mat_target = create_mat("TargetBlock", (0.8, 0.2, 0.2)) # Red
    
    # Target: Layer 6, Block 0 (The Outer/Left block)
    target_layer = 6
    target_index = 0
    
    for l in range(layers):
        is_even = (l % 2 == 0)
        z = 0.3 + l * 0.6
        
        for b in range(3):
            offset = (b - 1) * 1.0 # -1, 0, 1
            
            if is_even:
                # Even layers (0, 2...): Aligned X (Long on X), Stacked along Y
                loc = (0, offset, z)
                rot = (0, 0, 0)
                scale = list(block_dims)
            else:
                # Odd layers: Aligned Y (Long on Y), Stacked along X
                loc = (offset, 0, z)
                rot = (0, 0, math.radians(90))
                scale = list(block_dims)
            
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
            block = bpy.context.active_object
            block.rotation_euler = rot
            block.scale = scale
            
            # Identify Target and Setup Physics Trap
            is_target = (l == target_layer and b == target_index)
            is_middle_neighbor = (l == target_layer and b == 1) # The middle block next to target
            
            if is_target:
                block.name = "TargetLoadBearing"
                block.data.materials.append(mat_target)
            elif is_middle_neighbor:
                # TRICK: Make the middle block slightly shorter.
                # This forces the weight to rest ONLY on the two outer blocks (Target and Block 2).
                # Removing the Target will leave the tower supported on only ONE side (Block 2).
                block.name = "MiddleLoose"
                block.scale[2] *= 0.95 # Visibly slightly thinner if looked closely, physically loose
                block.data.materials.append(mat_wood)
            else:
                block.name = f"Block_L{l}_B{b}"
                block.data.materials.append(mat_wood)

            bpy.ops.rigidbody.object_add()
            rb = block.rigid_body
            rb.mass = 0.5
            rb.friction = 0.9 # High friction
            rb.restitution = 0.1
            rb.collision_shape = 'BOX'
            
            # Deactivation prevents early jitter
            rb.use_deactivation = True
            rb.use_start_deactivated = True

    # --- THE PUSHER ---
    # Target is Layer 6 (Even -> Long X, stacked Y). Block 0 is at offset Y = -1.
    # We push along the long axis (X). 
    # Position: Y=-1. Z=height. Push from -X to +X.
    
    target_z = 0.3 + target_layer * 0.6
    push_y = -1.0
    
    bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=2, location=(-4, push_y, target_z))
    pusher = bpy.context.active_object
    pusher.rotation_euler[1] = math.radians(90) # Orient along X
    pusher.name = "Pusher"
    pusher.data.materials.append(create_mat("PusherMetal", (0.2, 0.2, 0.2)))
    
    bpy.ops.rigidbody.object_add()
    rb_push = pusher.rigid_body
    rb_push.type = 'PASSIVE'
    rb_push.kinematic = True
    
    # Animation
    # Wait for frame 10
    pusher.keyframe_insert(data_path="location", frame=10)
    
    # Push through by frame 40
    pusher.location.x = 4.0
    pusher.keyframe_insert(data_path="location", frame=40)
    
    # Retract
    pusher.location.x = -5.0
    pusher.keyframe_insert(data_path="location", frame=60)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        # Action cam view
        cam_obj.location = (6, -6, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (6, 6, 4)
        cam_obj.keyframe_insert(data_path="location", frame=80)
    else:
        cam_obj.location = (8, -8, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = floor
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
        "meta_info": {"scene_id": SCENE_ID, "title": "Jenga Fail: Load Bearing Removal"},
        "questions": [
            {"id": "C1", "category": "C1. Reference Frame Reasoning", "question": "Does the tower remain standing after the red block is pushed out?", "answer": "No, it collapses.", "rationale": "The red block was supporting a significant portion of the weight."},
            {"id": "C2", "category": "C2. Spatial Relations Consistency", "question": "Which way does the tower tip?", "answer": "Towards the side where the block was removed.", "rationale": "Removing the outer support creates an unsupported overhang on that side."},
            {"id": "C3", "category": "C3. Temporal & Trajectory Reasoning", "question": "When does the collapse start?", "answer": "As soon as the red block clears the stack.", "rationale": "Structural integrity is lost immediately upon removal."},
            {"id": "C4", "category": "C4. Object Identity & Persistence", "question": "Do the blocks break upon hitting the floor?", "answer": "No, they scatter as individual pieces.", "rationale": "Rigid body physics simulation."},
            {"id": "C5", "category": "C5. Metric & Quantitative Stability", "question": "Was the red block in the middle or on the edge?", "answer": "On the edge.", "rationale": "Edge blocks in Jenga are usually load-bearing."},
            {"id": "C6", "category": "C6. Latent Physical Property Inference", "question": "Why did this block cause a crash when the previous scene's block didn't?", "answer": "This block was load-bearing (supporting weight), while the previous one was loose.", "rationale": "Difference in weight distribution."},
            {"id": "C7", "category": "C7. Counterfactual Reasoning", "question": "If we held the top of the tower while removing the block, would it fall?", "answer": "No.", "rationale": "External support would compensate for the lost base."},
            {"id": "C8", "category": "C8. Epistemic Judgment & Uncertainty", "question": "Is there glue between the blocks?", "answer": "No.", "rationale": "The blocks slide freely and separate completely."},
            {"id": "C9", "category": "C9. World Knowledge Grounding", "question": "What physics concept explains the fall?", "answer": "Center of Mass shifting outside the Base of Support.", "rationale": "Stability condition violation."}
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
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. MOVING CAMERA
        build_scene(moving_camera=True)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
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