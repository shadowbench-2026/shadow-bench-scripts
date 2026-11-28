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
SCENE_ID = "142"
SCENE_NAME = f"Scene_{SCENE_ID}_TheLuckyStop"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0) # White void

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
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -10, 20))
    sun = bpy.context.active_object
    sun.data.energy = 4.0

    # --- THE CLIFF (Floor) ---
    # A plane that ends at X=5.
    # Dimensions: X from -20 to 5. width 10.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-7.5, 0, -0.5))
    cliff = bpy.context.active_object
    cliff.name = "CliffFloor"
    cliff.scale = (25, 10, 1) # X length 25 (ends at +5, starts at -20)
    cliff.data.materials.append(create_mat("GroundMat", (0.3, 0.3, 0.3)))

    # --- THE CAR ---
    # represented by a blue box
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-15, 0, 0.5))
    car = bpy.context.active_object
    car.name = "Car"
    car.scale = (1.5, 0.8, 0.5) # Car shape
    car.data.materials.append(create_mat("CarBlue", (0.1, 0.1, 0.9)))

    # --- ANIMATION (Kinematic Stop) ---
    # We animate the location to simulate heavy braking.
    
    # Frame 1: Start far back
    car.location.x = -15
    car.keyframe_insert(data_path="location", frame=1)
    
    # Frame 60: Near the edge, slowing down
    # Interpolation handles the "slowing" if we use Bezier, but let's be explicit
    # Fast section
    car.location.x = -5
    car.keyframe_insert(data_path="location", frame=40)
    
    # Frame 90: THE STOP (Just at the edge, X=4.0, Cliff ends at X=5.0)
    car.location.x = 4.0
    car.keyframe_insert(data_path="location", frame=90)
    
    # Frame 120: Stay stopped
    car.location.x = 4.0
    car.keyframe_insert(data_path="location", frame=120)

    # Pitch animation (Suspension dip)
    # When braking hard, car noses down (positive Y rotation in Blender if moving +X?)
    # Moving +X. Front is +X. Braking pitches nose DOWN.
    # Nose down means rotating around Y axis.
    car.rotation_euler = (0, 0, 0)
    car.keyframe_insert(data_path="rotation_euler", frame=1)
    
    # Start braking at 40
    car.rotation_euler = (0, 0, 0)
    car.keyframe_insert(data_path="rotation_euler", frame=40)
    
    # Max brake dip at 70
    car.rotation_euler = (0, math.radians(5), 0) # Nose dip
    car.keyframe_insert(data_path="rotation_euler", frame=70)
    
    # Rebound at stop (90)
    car.rotation_euler = (0, math.radians(-2), 0) # Slight recoil
    car.keyframe_insert(data_path="rotation_euler", frame=90)
    
    # Settle
    car.rotation_euler = (0, 0, 0)
    car.keyframe_insert(data_path="rotation_euler", frame=110)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Side view showing the gap
    if moving_camera:
        # Pan to keep car in frame
        cam_obj.location = (-5, -15, 5)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (5, -15, 5)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        # Fixed view of the cliff edge
        cam_obj.location = (2, -18, 6)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = cliff # Look at ground/cliff area
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "The Lucky Stop",
            "description": "A car speeds towards a cliff edge and brakes hard, stopping just before falling off."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Motion attribution",
                "question": "Is the car accelerating or decelerating in the second half of the video?",
                "answer": "Decelerating.",
                "rationale": "The distance covered per frame decreases significantly as it approaches the edge."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Spatial relations (multi-view)",
                "question": "At the end of the video, is the car on solid ground or hovering in the air?",
                "answer": "On solid ground.",
                "rationale": "The car stops at X=4.0, while the cliff floor extends to X=5.0."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Temporal continuation",
                "question": "Does the car fall off the cliff?",
                "answer": "No.",
                "rationale": "It comes to a complete halt before its center of mass crosses the edge."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Object permanence",
                "question": "Does the car disappear after stopping?",
                "answer": "No.",
                "rationale": "The object remains visible and stationary at the end of the sequence."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Distance constancy",
                "question": "Approximately how close is the car to the edge at the end?",
                "answer": "Very close (within 1 unit).",
                "rationale": "The car stops at X=4, and the edge is at X=5."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Friction / damping inference",
                "question": "What force caused the car to stop?",
                "answer": "Friction (or braking).",
                "rationale": "To stop a moving mass on a flat surface, an opposing force (friction from brakes) must be applied."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual continuation",
                "question": "If the car had been moving faster or braked later, what would have happened?",
                "answer": "It would have fallen off the cliff.",
                "rationale": "Higher momentum or delayed braking would increase the stopping distance beyond the available floor space."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Hallucination resistance",
                "question": "Did the car hit a wall at the end?",
                "answer": "No.",
                "rationale": "There is no visible obstacle at the edge; the stop was due to internal braking, not collision."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Typical affordances",
                "question": "What usually happens to vehicles that drive off cliffs?",
                "answer": "They fall and crash.",
                "rationale": "Gravity acts on unsupported objects, causing them to plummet."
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
        # 1. Render Fixed
        build_scene(moving_camera=False)
        sb_normalize.apply(scene_id=142)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=142)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # 3. Save
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
        
    except Exception as e:
        import traceback
        traceback.print_exc()