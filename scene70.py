import bpy
import os
import math
import json
import random
import bmesh

# ==============================================================================
# 1. CONFIGURATION
# ==============================================================================
OUTPUT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
SCENE_ID = "070"
SCENE_NAME = f"Scene_{SCENE_ID}_RollingBalance"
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
    
    # High steps for smooth rolling on mesh
    bpy.context.scene.rigidbody_world.substeps_per_frame = 40
    bpy.context.scene.rigidbody_world.solver_iterations = 40
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))
    bpy.ops.object.light_add(type='POINT', location=(0, 0, 8), radius=5)

    # --- THE TERRAIN (Hill and Valley) ---
    # We create a dense grid and modify Z values
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=100, y_subdivisions=10, size=20, location=(0, 0, 0))
    terrain = bpy.context.active_object
    terrain.name = "Terrain"
    terrain.scale = (1, 0.5, 1) # Narrower in Y
    
    # Modify Mesh
    bm = bmesh.new()
    bm.from_mesh(terrain.data)
    
    # Locations
    hill_x = -5.0
    valley_x = 5.0
    
    for v in bm.verts:
        x = v.co.x
        
        # Left Side: Hill (Parabola opening down)
        if x < 0:
            # Peak at x = -5
            # z = H - a(x - h)^2
            h = hill_x
            z = 2.0 - 0.15 * (x - h)**2
            # Clamp bottom to 0 to merge with floor
            if z < 0: z = 0
            v.co.z = z
            
        # Right Side: Valley (Parabola opening up)
        else:
            # Bottom at x = 5
            # z = a(x - h)^2
            h = valley_x
            z = 0.15 * (x - h)**2
            # Cap height so it doesn't go to infinity
            if z > 3: z = 3
            v.co.z = z
            
    bm.to_mesh(terrain.data)
    bm.free()
    
    # Smooth shading
    bpy.ops.object.shade_smooth()
    terrain.data.materials.append(create_mat("TerrainMat", (0.2, 0.8, 0.4)))
    
    # Physics
    bpy.ops.rigidbody.object_add()
    terrain.rigid_body.type = 'PASSIVE'
    terrain.rigid_body.collision_shape = 'MESH' # Crucial for concave valley
    terrain.rigid_body.friction = 0.5

    # --- BALL A: THE HILL (Unstable) ---
    # Placed exactly on peak (-5, 0, 2.0 + radius)
    ball_radius = 0.4
    bpy.ops.mesh.primitive_uv_sphere_add(radius=ball_radius, location=(hill_x, 0, 2.0 + ball_radius))
    ball_a = bpy.context.active_object
    ball_a.name = "BallHill"
    ball_a.data.materials.append(create_mat("Red", (0.9, 0.1, 0.1)))
    
    bpy.ops.rigidbody.object_add()
    rb_a = ball_a.rigid_body
    rb_a.mass = 1.0
    rb_a.friction = 0.5
    rb_a.linear_damping = 0.1
    
    # Perturbation: Small push to make it fall
    # If perfectly centered, simulation might keep it there.
    # We offset slightly or give tiny velocity.
    ball_a.location.x += 0.05 # Push slightly right
    
    # --- BALL B: THE VALLEY (Stable) ---
    # Placed on the slope, not the bottom. It should roll down.
    # Bottom is x=5. Start at x=7.
    z_start = 0.15 * (7 - 5)**2 + ball_radius # z = 0.15*(2)^2 = 0.6 + r
    bpy.ops.mesh.primitive_uv_sphere_add(radius=ball_radius, location=(7, 0, z_start))
    ball_b = bpy.context.active_object
    ball_b.name = "BallValley"
    ball_b.data.materials.append(create_mat("Blue", (0.1, 0.3, 0.9)))
    
    bpy.ops.rigidbody.object_add()
    rb_b = ball_b.rigid_body
    rb_b.mass = 1.0
    rb_b.friction = 0.3 # Less friction to allow oscillation
    rb_b.linear_damping = 0.2 # Damping helps it settle eventually

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (0, -15, 8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -12, 5)
        cam_obj.keyframe_insert(data_path="location", frame=100)
    else:
        cam_obj.location = (0, -14, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = terrain
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Rolling Balance: Hill vs Valley"},
        "questions": [
            {"id": "C1", "category": "C1. Reference Frame Reasoning", "question": "Does the red ball return to its starting position?", "answer": "No.", "rationale": "It is in unstable equilibrium; once it leaves the peak, gravity pulls it further away."},
            {"id": "C2", "category": "C2. Spatial Relations Consistency", "question": "Where does the blue ball end up?", "answer": "At the bottom of the curve (the valley).", "rationale": "It is in stable equilibrium; gravity pulls it towards the lowest point."},
            {"id": "C3", "category": "C3. Temporal & Trajectory Reasoning", "question": "Does the blue ball stop immediately?", "answer": "No, it oscillates back and forth before settling.", "rationale": "Conservation of energy (kinetic <-> potential) causes oscillation until friction dampens it."},
            {"id": "C4", "category": "C4. Object Identity & Persistence", "question": "Are the balls identical apart from color?", "answer": "Yes.", "rationale": "Same geometry and approximate size."},
            {"id": "C5", "category": "C5. Metric & Quantitative Stability", "question": "Which ball travels a greater vertical distance downward?", "answer": "The red ball.", "rationale": "It falls from the peak to the ground (z=2 to z=0), while the blue ball rolls from the slope to the bottom (z=0.6 to z=0)."},
            {"id": "C6", "category": "C6. Latent Physical Property Inference", "question": "Why does the red ball accelerate as it moves?", "answer": "The slope gets steeper as it moves away from the peak.", "rationale": "Shape of the convex curve."},
            {"id": "C7", "category": "C7. Counterfactual Reasoning", "question": "If we placed the red ball perfectly centered with zero vibration, would it move?", "answer": "Ideally no, but practically any perturbation causes it to fall.", "rationale": "Unstable equilibrium requires perfect zero-force balance."},
            {"id": "C8", "category": "C8. Epistemic Judgment & Uncertainty", "question": "Is there wind in the scene?", "answer": "No visual evidence.", "rationale": "Motion is explained fully by gravity and slope geometry."},
            {"id": "C9", "category": "C9. World Knowledge Grounding", "question": "Which system represents a 'stable system' in control theory?", "answer": "The blue ball in the valley.", "rationale": "System returns to equilibrium after disturbance."}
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
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. MOVING CAMERA
        build_scene(moving_camera=True)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 12, 23, 34, 45, 56, 67, 78, 89, 100]:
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