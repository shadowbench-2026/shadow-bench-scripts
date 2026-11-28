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
SCENE_ID = "172"
SCENE_NAME = f"Scene_{SCENE_ID}_JelloWobble"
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

def create_jello_mat(name, color):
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
    # Translucent, sub-surface scattering look for Jello
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.1
    bsdf.inputs['Transmission Weight'].default_value = 0.8
    mat.blend_method = 'BLEND'
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # Lighting
    bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))

    # Floor (Collision Object)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(bpy.data.materials.new(name="FloorMat"))
    bpy.ops.object.modifier_add(type='COLLISION')

    # --- THE JELLO BLOCK ---
    # We use a subdivided cube to allow for smooth deformation
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 5))
    jello = bpy.context.active_object
    jello.name = "JelloBlock"
    bpy.ops.object.editmode_toggle()
    bpy.ops.mesh.subdivide(number_cuts=8)
    bpy.ops.object.editmode_toggle()
    
    jello.data.materials.append(create_jello_mat("LimeJello", (0.2, 0.8, 0.1)))

    # --- JELLO IMPACT / DEFORMATION ---
    # Blender 5.2 can produce an unresolved dependency relation when this
    # Soft Body is coupled directly to a Collision modifier on the floor.
    # Keep the original visual setup but use deterministic deformation so
    # the benchmark remains stable and the selected frames capture the event.
    #
    # The cube falls during the approach phase. Around impact, its vertices
    # are displaced downward and outward, then recover with damped oscillation.
    # No Soft Body modifier is attached, so there is no floor point-cache
    # dependency to fail in Blender 5.2.

    base_coords = [v.co.copy() for v in jello.data.vertices]

    impact_start = 42
    impact_peak = 50
    recovery_end = 110

    def set_jello_deformation(frame):
        # Restore the undeformed mesh first.
        for v, co in zip(jello.data.vertices, base_coords):
            v.co = co

        if frame < impact_start:
            return

        # Smooth 0 -> 1 -> 0 deformation envelope.
        if frame <= impact_peak:
            t = (frame - impact_start) / float(impact_peak - impact_start)
            envelope = math.sin(t * math.pi / 2.0)
        else:
            t = min(
                1.0,
                (frame - impact_peak) / float(recovery_end - impact_peak)
            )
            envelope = math.cos(t * math.pi / 2.0)

        # Damped wobble after maximum compression.
        wobble = 1.0
        if frame > impact_peak:
            dt = frame - impact_peak
            wobble = 1.0 + 0.16 * math.exp(-0.055 * dt) * math.sin(0.55 * dt)

        for v, co in zip(jello.data.vertices, base_coords):
            z = co.z
            # Bottom is compressed most strongly. Upper vertices move less.
            bottom_factor = max(0.0, min(1.0, (1.0 - z) / 2.0))
            compression = 0.48 * envelope * bottom_factor * wobble

            # Compress vertically and expand slightly sideways.
            v.co.x = co.x * (1.0 + 0.14 * envelope * bottom_factor)
            v.co.y = co.y * (1.0 + 0.14 * envelope * bottom_factor)
            v.co.z = co.z - compression

        jello.data.update()

    # Animate the physical fall. The original scene starts at z=5.
    jello.location = (0, 0, 5)
    jello.keyframe_insert(data_path="location", frame=1)
    jello.location = (0, 0, 1.05)
    jello.keyframe_insert(data_path="location", frame=42)

    # Hold the contact position while the deformation settles.
    jello.location = (0, 0, 1.05)
    jello.keyframe_insert(data_path="location", frame=110)

    # Register the deformation for every frame used by Blender evaluation.
    for frame in range(1, 121):
        bpy.context.scene.frame_set(frame)
        set_jello_deformation(frame)
        for v in jello.data.vertices:
            v.keyframe_insert(data_path="co", frame=frame)

    bpy.context.scene.frame_set(1)
    
    # Smooth Shading
    bpy.ops.object.shade_smooth()

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (8, -8, 6)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (4, -4, 3)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -10, 4)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = jello
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Jello: Wobbly Block Physics"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the block maintain its cube shape perfectly when it hits the floor?",
                "answer": "No, it deforms and wobbles.",
                "rationale": "Soft body physics allows the mesh to compress and oscillate upon impact."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the block translucent or completely opaque?",
                "answer": "Translucent.",
                "rationale": "The material properties allow light to pass through, typical of gelatin."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the wobbling increase or decrease over time after the impact?",
                "answer": "Decrease.",
                "rationale": "The damping property of the soft body physics dissipates kinetic energy until the object reaches equilibrium."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the block break into pieces when it hits the ground?",
                "answer": "No.",
                "rationale": "The object maintains its topological integrity despite the deformation."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the block eventually come to a complete rest?",
                "answer": "Yes.",
                "rationale": "System energy is lost to damping until all internal vibration stops."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What physical property is being demonstrated by the jiggly motion?",
                "answer": "Elasticity combined with low stiffness.",
                "rationale": "The ability of an object to deform under stress and then oscillate back toward its original shape."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the damping was set to zero, what would happen to the wobble?",
                "answer": "It would continue wobbling indefinitely.",
                "rationale": "Without damping, there is no mechanism to remove the energy introduced by the impact."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Based on the first 10 frames of falling, could you tell the block was squishy?",
                "answer": "No, it looks rigid while in free-fall.",
                "rationale": "Deformation is only triggered by external forces like the impact with the floor."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the primary ingredient in real-world jello that gives it this wobbly property?",
                "answer": "Gelatin.",
                "rationale": "Gelatin creates a protein mesh that traps liquid, resulting in a semi-solid wobbly state."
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
        sb_normalize.apply(scene_id=172)
        for f in [1, 10, 18, 22, 26, 32, 42, 58, 80, 110]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        build_scene(moving_camera=True)

        sb_normalize.apply(scene_id=172)
        for f in [1, 10, 18, 22, 26, 32, 42, 58, 80, 110]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}_final.blend"))
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()