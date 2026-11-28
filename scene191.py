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
SCENE_ID = "191"
SCENE_NAME = f"Scene_{SCENE_ID}_WrongShadowDirection"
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

def create_mat(name, color, roughness=0.5, alpha=1.0):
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
    bsdf.inputs['Base Color'].default_value = (*color, alpha)
    if alpha < 1.0:
        mat.blend_method = 'BLEND'
        bsdf.inputs['Alpha'].default_value = alpha
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()
    
    # Lighting: Point light on the right
    # At z = 5 the lamp sat inside the shot and blew the right-hand third of
    # the floor to pure white, which buried the fake shadow it is supposed to
    # be paired with. Lifted out of frame; the horizontal travel that the
    # anomaly depends on is unchanged.
    bpy.ops.object.light_add(type='POINT', location=(8, 0, 11))
    light = bpy.context.active_object
    light.data.energy = 2600
    light.data.shadow_soft_size = 0

    # --- THE FLOOR ---
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(create_mat("GreyFloor", (0.6, 0.6, 0.6)))

    # --- THE MAIN OBJECT ---
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
    cube = bpy.context.active_object
    cube.name = "TheBlock"
    cube.data.materials.append(create_mat("SolidBlue", (0.1, 0.2, 0.8)))
    cube.visible_shadow = False # Disable real shadow

    # --- THE "WRONG" SHADOW ---
    # A dark, semi-transparent plane that moves toward the light
    bpy.ops.mesh.primitive_plane_add(size=2, location=(3, 0, 0.01))
    fake_shadow = bpy.context.active_object
    fake_shadow.name = "InverseShadow"
    fake_shadow.scale = (1.2, 1, 1)
    # This material is built by hand, NOT through create_mat. create_mat
    # re-colours by keyword, and the name "ShadowBlack" contains "shadow",
    # so it was being mapped to the light RECEIVER grey - the fake shadow
    # rendered LIGHTER than the floor it lay on. It also cannot go through
    # the palette pass, which is why sb_palette.KEEP lists it: a shadow has
    # to stay shadow-coloured whatever role sorting says.
    shadow_mat = bpy.data.materials.new(name="ShadowBlack")
    shadow_mat.use_nodes = True
    _sb = shadow_mat.node_tree.nodes["Principled BSDF"]
    _sb.inputs['Base Color'].default_value = (0.02, 0.02, 0.025, 1.0)
    _sb.inputs['Roughness'].default_value = 1.0
    if 'Specular IOR Level' in _sb.inputs:
        _sb.inputs['Specular IOR Level'].default_value = 0.0
    fake_shadow.data.materials.append(shadow_mat)
    
    # --- ANIMATION: LIGHT AND SHADOW MOVE SYNCED ---
    # Light moves from right to far right, Shadow moves toward it (Right)
    for f in range(1, 81):
        x_off = (f/80) * 4
        light.location = (8 + x_off, 0, 11)
        light.keyframe_insert(data_path="location", frame=f)
        
        # Wrong direction: Shadow moves +X (toward light) instead of -X
        fake_shadow.location.x = 2 + (x_off * 0.5)
        fake_shadow.keyframe_insert(data_path="location", frame=f)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    
    if moving_camera:
        cam_obj.location = (0, -15, 12)
    else:
        cam_obj.location = (0, -18, 8)
    
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = cube
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "Wrong Shadow: Inverted Direction Paradox"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Which side of the blue cube is the light source located on?",
                "answer": "The right side.",
                "rationale": "The light object is visible or inferred at a positive X-coordinate (right side of the cube)."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Does the dark shadow patch on the floor sit between the cube and the light, or behind the cube?",
                "answer": "Between the cube and the light.",
                "rationale": "The shadow is placed on the same side as the light source."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "As the light source moves further to the right, in which direction does the shadow move?",
                "answer": "To the right.",
                "rationale": "The shadow follows the light instead of moving away from it."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "What is the color of the object casting the anomalous shadow?",
                "answer": "Blue.",
                "rationale": "The central cube is assigned a solid blue material."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Is there any shadow visible on the left side of the cube?",
                "answer": "No.",
                "rationale": "In this paradox, the shadow only exists on the right side."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What is fundamentally wrong with the shadow in this scene?",
                "answer": "It points toward the light source instead of away from it.",
                "rationale": "Shadows are areas where light is blocked; they must appear on the side opposite the light source."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the laws of physics were correct, where should the shadow be located?",
                "answer": "On the left side of the cube.",
                "rationale": "Light coming from the right must cast a shadow to the left."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Could the dark patch be a rug rather than a shadow?",
                "answer": "The way it moves in sync with the light suggests it is intended to be a shadow, despite its wrong position.",
                "rationale": "The temporal coupling between light and patch indicates a causal (though physically incorrect) link."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What optical principle is violated here?",
                "answer": "Linear propagation of light.",
                "rationale": "Light travels in straight lines and cannot 'curve' around an object to place a shadow in front of it."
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
        sb_normalize.apply(lights=False, scene_id=191)  # this scene's animated lamp IS the anomaly
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        # Save .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))

        # Moving Camera
        build_scene(moving_camera=True)
        sb_normalize.apply(lights=False, scene_id=191)  # this scene's animated lamp IS the anomaly
        for f in [1, 10, 19, 27, 36, 45, 54, 62, 71, 80]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        
        generate_vqa()
        log("Process complete.")
    except Exception as e:
        import traceback
        traceback.print_exc()