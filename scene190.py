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
SCENE_ID = "190"
SCENE_NAME = f"Scene_{SCENE_ID}_ShadowlessAnomaly"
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
    
    # Lighting: A sharp point light to ensure shadows would normally be very visible
    bpy.ops.object.light_add(type='POINT', location=(0, 0, 10))
    light = bpy.context.active_object
    light.data.energy = 1000
    light.data.shadow_soft_size = 0 # Sharp shadows

    # --- THE FLOOR (Shadow Catcher) ---
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("GreyFloor", (0.5, 0.5, 0.5)))

    # --- THE SHADOWLESS OBJECT ---
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5, location=(0, 0, 4))
    sphere = bpy.context.active_object
    sphere.name = "GhostSphere"
    sphere.data.materials.append(create_mat("SolidRed", (0.8, 0.05, 0.05)))
    
    # --- ANOMALY TRIGGER: DISABLE SHADOWS ---
    # This removes the object from the shadow pass but keeps it visible
    sphere.visible_shadow = False 
    
    # --- THE REFERENCE BODY ---
    # Without this the scene is not testable. A lone sphere with no shadow on
    # an otherwise empty floor is indistinguishable from a scene where
    # NOTHING casts a shadow - a lighting failure, not an anomaly. The orange
    # counterpart is identical in every way except that it casts normally, so
    # the two side by side under one light make the violation unambiguous.
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5, location=(5.0, 0, 4))
    ref = bpy.context.active_object
    ref.name = "ReferenceSphere"
    ref.data.materials.append(create_mat("ReferenceOrange", (0.90, 0.28, 0.04)))

    # --- ANIMATION: HOVERING ---
    # Both bodies bob together, so the missing shadow cannot be explained by
    # the ghost simply being somewhere the light does not reach.
    for body in (sphere, ref):
        base_x = body.location.x
        body.location = (base_x, 0, 4); body.keyframe_insert(data_path="location", frame=1)
        body.location = (base_x, 0, 2); body.keyframe_insert(data_path="location", frame=40)
        body.location = (base_x, 0, 4); body.keyframe_insert(data_path="location", frame=80)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    # Both spheres and the patch of floor under each must be in frame - the
    # whole point is the comparison between one shadow and no shadow.
    cam_obj.location = (2.5, -16, 5)
    sb_normalize.frame_on(cam_obj, [
        (0.0, 0.0, 4.0), (0.0, 0.0, 2.0),     # the ghost
        (5.0, 0.0, 4.0), (5.0, 0.0, 2.0),     # the reference
    ], margin=1.30)
    if moving_camera:
        base = tuple(cam_obj.location)
        cam_obj.location = (base[0] - 5.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (base[0] + 5.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=80)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Shadowless: Violation of Light Transport"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Is the red sphere opaque or transparent?",
                "answer": "Opaque.",
                "rationale": "The sphere's material has a solid red base color and no transmission/alpha blending."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Where is the light source located relative to the sphere?",
                "answer": "Directly above it.",
                "rationale": "The point light is placed at Z=10, while the sphere moves between Z=2 and Z=4."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does a dark patch appear on the floor as the sphere gets closer to it?",
                "answer": "No.",
                "rationale": "The shadow visibility for the sphere has been disabled, so the floor remains evenly lit."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Does the sphere look like a real physical object despite the lack of shadow?",
                "answer": "Yes, it has shading and highlights on its own surface.",
                "rationale": "The object interacts with light (diffuse/specular) but does not block it for other objects."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "At frame 40, is the sphere closer to the light or the floor?",
                "answer": "The floor.",
                "rationale": "At frame 40, the sphere is at Z=2. The floor is at Z=0 and the light is at Z=10."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What is the physical anomaly in this scene?",
                "answer": "The object does not cast a shadow despite being opaque and placed between a light and a surface.",
                "rationale": "Standard physics requires opaque mass to obstruct light rays."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the sphere were made of clear glass, would you still expect a shadow?",
                "answer": "Yes, usually a faint or refractive one (caustics).",
                "rationale": "Even transparent objects usually distort or partially block light, unlike this anomaly."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is the light turned off?",
                "answer": "No, the floor and the sphere itself are clearly illuminated.",
                "rationale": "The presence of bright red color on the sphere and light grey on the floor confirms the light is active."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the term for a 3D rendering setting that allows an object to exist without blocking light?",
                "answer": "Disabling 'Cast Shadows'.",
                "rationale": "Relates the visual anomaly to specific computer graphics controls."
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
        sb_normalize.apply(scene_id=190)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=190)
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()