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
SCENE_ID = "135"
SCENE_NAME = f"Scene_{SCENE_ID}_SilhouetteReveal"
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
    # Dark ambient to ensure no front lighting
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.0, 0.0, 0.0, 1.0)

def create_silhouette_mat(name):
    # A material that absorbs all light, appearing pure black
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
    bsdf.inputs['Roughness'].default_value = 1.0
    bsdf.inputs['Specular IOR Level'].default_value = 0.0 # No highlights
    # Alternatively, use an Emission node set to black, but Principled is fine with no specular.
    return mat

def create_emissive_background_mat(name, color, strength=1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    
    # Clear default nodes
    for n in nodes: nodes.remove(n)
    
    output = nodes.new(type='ShaderNodeOutputMaterial')
    emission = nodes.new(type='ShaderNodeEmission')
    emission.inputs['Color'].default_value = (*color, 1.0)
    emission.inputs['Strength'].default_value = strength
    
    links.new(emission.outputs['Emission'], output.inputs['Surface'])
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # --- LIGHTING (The Silhouette Setup) ---
    # No standard lights. We use a bright background plane.
    
    # Background Plane (Bright White)
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 10, 0))
    bg_plane = bpy.context.active_object
    bg_plane.name = "BackgroundPlane"
    bg_plane.rotation_euler = (math.radians(90), 0, 0) # Facing camera
    bg_plane.data.materials.append(create_emissive_background_mat("BacklitMat", (1.0, 1.0, 1.0), strength=5.0))

    # --- THE OBJECT ---
    # A thin disc (cylinder). Initially faces camera, looking like a 2D circle.
    # Rotates to reveal thickness.
    bpy.ops.mesh.primitive_cylinder_add(radius=2.0, depth=0.2, location=(0, 0, 0))
    disc = bpy.context.active_object
    disc.name = "SilhouetteObject"
    # Orient to face the camera initially (Camera at -Y, so disc needs to be upright along X)
    disc.rotation_euler = (math.radians(90), 0, 0) 
    
    # Apply pure black material
    disc.data.materials.append(create_silhouette_mat("BlackMat"))

    # --- ANIMATION ---
    # Rotate around the Z axis (vertical axis in world frame, or local Y after initial rotation)
    # Let's rotate around world Z to turn it edge-on.
    
    # Frame 1: Face-on (Looks like a 2D circle)
    disc.keyframe_insert(data_path="rotation_euler", frame=1)
    
    # Frame 120: Edge-on (Looks like a thin rectangle, revealing 3D thickness)
    # Add 90 degrees to Z rotation
    disc.rotation_euler = (math.radians(90), 0, math.radians(90))
    disc.keyframe_insert(data_path="rotation_euler", frame=120)

    # --- CAMERA ---
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 85 # Telephoto to flatten perspective slightly, enhancing 2D look initially
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Position: Front view
    if moving_camera:
        # Slight slow push in
        cam_obj.location = (0, -15, 0)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -12, 0)
        cam_obj.keyframe_insert(data_path="location", frame=120)
    else:
        cam_obj.location = (0, -15, 0)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = disc
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {
            "scene_id": SCENE_ID,
            "title": "Silhouette Reveal",
            "description": "A completely black object against a bright background rotates. Initially appearing as a 2D circle, its rotation reveals it is a 3D disc with thickness."
        },
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "subcategory": "Motion attribution",
                "question": "Is the object rotating, or is the camera moving around the object to show its side?",
                "answer": "The object is rotating.",
                "rationale": "The object rotates relative to the fixed background plane and the world coordinate system."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "subcategory": "Occlusion vs true spatial change",
                "question": "At the start of the video, does the object look like a flat 2D shape or a 3D object?",
                "answer": "A flat 2D shape (a circle).",
                "rationale": "Due to the silhouette lighting and facing angle, all depth cues are removed, presenting a uniform black 2D shape."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "subcategory": "Path shape inference",
                "question": "How does the apparent shape of the black object change over time?",
                "answer": "It transitions from a wide circle to a narrow rectangle.",
                "rationale": "As the disc rotates 90 degrees, its projected 2D profile changes from its face to its edge."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "subcategory": "Shape/appearance consistency",
                "question": "Does the object change its physical geometry (e.g., squash or stretch) during the video?",
                "answer": "No.",
                "rationale": "The object is a rigid body; the change in appearance is solely due to rotation changing the viewing angle."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "subcategory": "Stable metric relation",
                "question": "Does the height of the object (top to bottom) change significantly during rotation?",
                "answer": "No.",
                "rationale": "Since it is a disc rotating around its vertical diameter axis, its projected height remains constant equal to its diameter."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "subcategory": "Latent variable inference",
                "question": "What is the true 3D shape of the object revealed by the rotation?",
                "answer": "A thick disc (or short cylinder).",
                "rationale": "The initial view shows a circular face, and the rotated view shows a rectangular edge with thickness, confirming a cylindrical/disc shape."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "subcategory": "Counterfactual object properties",
                "question": "If the object were a perfect sphere instead of a disc, would its silhouette shape change during rotation?",
                "answer": "No.",
                "rationale": "A sphere's 2D projection (silhouette) is a circle from every possible angle."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "subcategory": "Underdetermined property recognition",
                "question": "Based only on the first frame, can you know the thickness of the object?",
                "answer": "No.",
                "rationale": "In the initial silhouette view, depth information is completely lost; it could be infinitely thin or very thick."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "subcategory": "Structural priors",
                "question": "What is the photographic term for this lighting technique where the subject is rendered dark against a bright background?",
                "answer": "Silhouette.",
                "rationale": "Standard photographic terminology for backlighting that leaves the subject underexposed."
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
        sb_normalize.apply(scene_id=135)
        # Capture start (circle), mid (oval), end (edge)
        for f in [1, 14, 27, 41, 54, 67, 80, 94, 107, 120]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        # 2. Render Moving Camera Frames
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=135)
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