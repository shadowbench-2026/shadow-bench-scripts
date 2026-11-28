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
SCENE_ID = "148"
SCENE_NAME = f"Scene_{SCENE_ID}_SpeedLimitSpinOut"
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
    bpy.context.scene.rigidbody_world.substeps_per_frame = 20

    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(-5, -5, 15))

    # --- THE TRACK (Curved Road) ---
    # We build a simple L-turn using planes
    # Straight section
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-10, 0, 0))
    road1 = bpy.context.active_object
    road1.scale = (10, 4, 1) # 20m long
    road1.data.materials.append(create_mat("Asphalt", (0.1, 0.1, 0.1)))
    bpy.ops.rigidbody.object_add(); road1.rigid_body.type = 'PASSIVE'; road1.rigid_body.friction = 0.5
    
    # Turn section (Corner)
    # Visual curve made of segments or just a large plane
    bpy.ops.mesh.primitive_plane_add(size=1, location=(5, 5, 0))
    road2 = bpy.context.active_object
    road2.scale = (5, 9, 1) # Intersection/Turn area
    road2.data.materials.append(bpy.data.materials["Asphalt"])
    bpy.ops.rigidbody.object_add(); road2.rigid_body.type = 'PASSIVE'; road2.rigid_body.friction = 0.5

    # Exit section (90 deg)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(5, 15, 0))
    road3 = bpy.context.active_object
    road3.scale = (4, 10, 1)
    road3.data.materials.append(bpy.data.materials["Asphalt"])
    bpy.ops.rigidbody.object_add(); road3.rigid_body.type = 'PASSIVE'; road3.rigid_body.friction = 0.5
    
    # Barriers (Visual aid to show the "off-track" area)
    # Outside barrier
    bpy.ops.mesh.primitive_cube_add(size=1, location=(8, 5, 0.5))
    barrier = bpy.context.active_object
    barrier.scale = (0.5, 10, 1)
    barrier.data.materials.append(create_mat("BarrierRed", (0.8, 0.1, 0.1)))
    bpy.ops.rigidbody.object_add(); barrier.rigid_body.type = 'PASSIVE'

    # --- THE RACER (Car) ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-18, 0, 0.6))
    car = bpy.context.active_object
    car.name = "RaceCar"
    car.scale = (1.5, 0.8, 0.4)
    car.data.materials.append(create_mat("CarBlue", (0.0, 0.2, 0.8)))
    
    bpy.ops.rigidbody.object_add()
    car.rigid_body.mass = 1000.0
    car.rigid_body.friction = 0.5 # Moderate friction
    car.rigid_body.linear_damping = 0.1
    car.rigid_body.angular_damping = 0.5 # Resist rotation slightly

    # --- ANIMATION (The Spin Out) ---
    # 1. Initial Velocity (Kinematic launch)
    car.rigid_body.kinematic = True
    car.keyframe_insert(data_path="rigid_body.kinematic", frame=1)
    
    car.location = (-18, 0, 0.6)
    car.keyframe_insert(data_path="location", frame=1)
    
    # High speed approach
    car.location = (-5, 0, 0.6) 
    car.keyframe_insert(data_path="location", frame=15)
    
    # Release to physics at frame 16
    car.rigid_body.kinematic = False
    car.keyframe_insert(data_path="rigid_body.kinematic", frame=16)

    # 2. Steering Force (Torque) at the corner
    # At X=0 (approx frame 20), car should try to turn left.
    # We apply torque using a driver or just let it slide? 
    # Rigid body won't turn on its own. We need to apply torque to simulate steering wheels turning.
    # But since it's going too fast, the momentum vector will keep going +X while the car rotates, causing a drift.
    
    # NOTE: Blender API for applying force keyframes is tricky.
    # Simpler: Use a hidden collision or "Force Field" to push the nose, or animate rotation but keep physics enabled?
    # Best way: Keyframe "Animated" property OFF, but give it initial angular velocity?
    # Let's use a "Wind" force field localized to the corner to push the SIDE of the car, simulating steering reaction? No.
    
    # Let's set initial angular velocity at the release moment to simulate "Turn-in"
    # This requires a script hack or just setting the property if supported.
    # Alternatively, we can use a constraint "Motor" to steer, but that's complex.
    
    # Simple Approach:
    # At frame 16, car has high +X velocity.
    # We also give it +Z angular velocity (Turning Left).
    # Momentum carries it +X. Rotation turns it. Result = Drift into the barrier.
    
    # Since we can't easily set initial velocity via python without running a frame update loop,
    # we rely on the kinematic motion to impart velocity.
    # To impart Angular Velocity: Rotate the car during kinematic phase!
    
    car.rotation_euler = (0, 0, 0)
    car.keyframe_insert(data_path="rotation_euler", frame=1)
    car.rotation_euler = (0, 0, 0)
    car.keyframe_insert(data_path="rotation_euler", frame=15)
    # Sharp turn input right at release
    car.rotation_euler = (0, 0, math.radians(45)) 
    car.keyframe_insert(data_path="rotation_euler", frame=16) 
    # This rapid change frame 15->16 imparts massive angular velocity.
    
    # Result: Car enters physics with High Forward Velocity + High Angular Velocity.
    # It should spin while sliding forward.

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (-10, -20, 10)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -15, 10)
        cam_obj.keyframe_insert(data_path="location", frame=60)
    else:
        cam_obj.location = (0, -25, 15)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = road2 # Look at the corner
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Speed Limit (Spin Out)"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the car moving straight or turning when it enters the frame?",
                "answer": "Moving straight.",
                "rationale": "The initial trajectory is a straight line along the X-axis."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the car stay on the road during the turn?",
                "answer": "No.",
                "rationale": "The car slides outward, crossing the road boundary and hitting the barrier."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the car follow the curve of the road?",
                "answer": "No.",
                "rationale": "Instead of following the 90-degree turn, the car's momentum carries it tangentially (sideways) into a skid."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the car break into pieces upon hitting the barrier?",
                "answer": "No.",
                "rationale": "The car remains a single rigid body object."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Did the car stop immediately when it started turning?",
                "answer": "No.",
                "rationale": "Inertia carried the car forward a significant distance while it was rotating/sliding."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "Why did the car spin out instead of turning?",
                "answer": "It was going too fast (Speed exceeded friction limits).",
                "rationale": "The centripetal force required to make the turn at that speed was greater than the available tire friction."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the car had been moving much slower, would it have stayed on the road?",
                "answer": "Yes.",
                "rationale": "Lower speed requires less centripetal force, likely falling within the friction threshold."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Can you see the driver turning the steering wheel?",
                "answer": "No.",
                "rationale": "The interior of the car is not visible/modeled; steering is inferred from the car's rotation."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the term for when a car's rear wheels lose traction in a turn?",
                "answer": "Oversteer (or drifting/spinning out).",
                "rationale": "The rotation of the car exceeds the turning radius of the path."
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
        sb_normalize.apply(scene_id=148)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=148)
        bpy.ops.ptcache.bake_all(bake=True)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()