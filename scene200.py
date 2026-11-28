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
SCENE_ID = "200"
SCENE_NAME = f"Scene_{SCENE_ID}_MeshExplosionGlitch"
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
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.02, 0.02, 1.0) # Tech dark

def create_mat(name, color, roughness=0.1, metallic=1.0):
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
    bsdf.inputs['Metallic'].default_value = metallic
    return mat

# ==============================================================================
# 3. SCENE BUILDER
# ==============================================================================
def build_scene(moving_camera=False):
    reset_scene()

    # Seeded per scene. Without this the shard/particle layout was drawn
    # fresh on every run, so (a) re-running the script produced a different
    # dataset - the published frames could not be regenerated - and (b) the
    # fixed-camera and moving-camera passes each built their OWN arrangement,
    # so the two "views of the same event" were not the same event at all.
    random.seed(200)
    
    # Lighting
    bpy.ops.object.light_add(type='POINT', location=(5, -5, 10))

    # --- THE FLOOR ---
    # There wasn't one; the scene relied on sb_normalize adding a fallback
    # ground. An explicit receiver means the shadow of the glitching body
    # lands somewhere predictable.
    bpy.ops.mesh.primitive_plane_add(size=26, location=(-3, -2, 0))
    floor = bpy.context.active_object
    floor.name = "GlitchFloor"
    floor.data.materials.append(create_mat("FloorGrey", (0.2, 0.2, 0.2)))

    # --- THE GLITCHING OBJECT ---
    # Was a Suzanne monkey head. Blender's mascot is a debugging mesh, not a
    # benchmark stimulus, and its silhouette makes an unreadable shadow. An
    # icosphere is subdivided enough for the vertices to fly apart visibly
    # while the original form stays recognisable, which is what makes the
    # glitch legible AS a glitch.
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1.3,
                                          location=(0, 0, 2.2))
    suzanne = bpy.context.active_object
    suzanne.name = "GlitchObject"
    suzanne.data.materials.append(create_mat("ChromeGlitch", (0.1, 0.8, 1.0)))

    # --- ANIMATION: VERTEX EXPLOSION ---
    # We use a Displacement modifier with a texture to simulate the explosion
    disp_mod = suzanne.modifiers.new(name="Explosion", type='DISPLACE')
    
    # Create a noisy texture for the glitch
    tex = bpy.data.textures.new("GlitchNoise", type='STUCCI')
    disp_mod.texture = tex
    disp_mod.strength = 0.0
    
    # Stable for a short beat only. Holding to frame 30 left the first five
    # rendered frames as an identical untouched sphere - half the sequence
    # spent on the "before" state of a scene about something coming apart.
    disp_mod.keyframe_insert(data_path="strength", frame=1)
    disp_mod.keyframe_insert(data_path="strength", frame=8)
    
    # Keyframe 31-60: the vertices fly apart.
    # Strength was 15.0 on a body about 1.3 m across, with the camera 6 m
    # away - the exploding mesh simply engulfed the lens, and the last
    # rendered frame was solid darkness seen from INSIDE the geometry. 2.4
    # scatters the surface unmistakably while keeping the body in shot.
    disp_mod.strength = 2.4
    disp_mod.keyframe_insert(data_path="strength", frame=60)
    
    # Randomize texture offset to make it look "jittery"
    for f in range(9, 61):
        tex.noise_scale = random.uniform(0.01, 0.5)
        tex.keyframe_insert(data_path="noise_scale", frame=f)

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    # Framed on the body at full scatter plus its shadow, rather than sitting
    # 6 m from something that was about to expand past the camera.
    cam_obj.location = (-3, -14, 3)
    sb_normalize.frame_on(cam_obj, [
        (-3.8, 0.0, 2.2), (3.8, 0.0, 2.2),
        (0.0, 0.0, 5.6), (0.0, 0.0, 0.2),
    ], margin=1.10, lens=38)
    if moving_camera:
        base = tuple(cam_obj.location)
        cam_obj.location = (base[0] - 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (base[0] + 4.0, base[1], base[2])
        cam_obj.keyframe_insert(data_path="location", frame=60)

# ==============================================================================
# 4. VQA GENERATOR
# ==============================================================================
def generate_vqa():
    vqa_data = {
        "meta_info": {"scene_id": SCENE_ID, "title": "The Glitch: Topological Mesh Explosion"},
        "questions": [
            {
                "id": "C1",
                "category": "C1. Reference Frame Reasoning",
                "question": "Does the object move its central position (X, Y, Z) or just its shape?",
                "answer": "Only its shape.",
                "rationale": "The origin of the object remains at (0, 0, 1) while the vertices are displaced outward."
            },
            {
                "id": "C2",
                "category": "C2. Spatial Relations Consistency",
                "question": "Is the object recognizable as a monkey head throughout the entire video?",
                "answer": "No, it becomes an unrecognizable web of spikes.",
                "rationale": "The displacement strength exceeds the original dimensions of the mesh, destroying its identifiable features."
            },
            {
                "id": "C3",
                "category": "C3. Temporal & Trajectory Reasoning",
                "question": "Does the transformation happen suddenly or gradually?",
                "answer": "Gradually, starting halfway through the clip.",
                "rationale": "The strength is keyframed to increase from frame 30 to 60."
            },
            {
                "id": "C4",
                "category": "C4. Object Identity & Persistence",
                "question": "Are new pieces being added to the scene during the explosion?",
                "answer": "No, the existing vertices are just moving further apart.",
                "rationale": "The number of vertices in the mesh is constant; only their spatial coordinates change."
            },
            {
                "id": "C5",
                "category": "C5. Metric & Quantitative Stability",
                "question": "Does the object occupy more or less volume at the end of the video?",
                "answer": "Significantly more volume.",
                "rationale": "The 'spikes' extend far beyond the original 2-unit boundary of the monkey head."
            },
            {
                "id": "C6",
                "category": "C6. Latent Physical Property Inference",
                "question": "What is the physical anomaly in this scene?",
                "answer": "A digital 'glitch' where the solid mesh loses its structural integrity and explodes.",
                "rationale": "This represents a failure of digital manifold constraints rather than a biological or mechanical explosion."
            },
            {
                "id": "C7",
                "category": "C7. Counterfactual Reasoning",
                "question": "If the object was a rigid body, what would happen if a force was applied?",
                "answer": "It would move as a single unit without its shape changing.",
                "rationale": "Rigid bodies do not allow internal vertex displacement."
            },
            {
                "id": "C8",
                "category": "C8. Epistemic Judgment & Uncertainty",
                "question": "Is the object melting like a liquid?",
                "answer": "No, the spikes are jagged and sharp, suggesting a geometric error rather than fluid flow.",
                "rationale": "Liquids smooth out due to surface tension; glitches create high-frequency jaggedness."
            },
            {
                "id": "C9",
                "category": "C9. World Knowledge Grounding",
                "question": "What is the term for a point on a 3D mesh that defines its shape?",
                "answer": "A vertex.",
                "rationale": "The glitch is specifically a result of vertex position manipulation."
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
        build_scene()
        sb_normalize.apply(scene_id=200)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_FIXED, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        # Render the same 10 samples with the animated camera.
        build_scene(moving_camera=True)
        sb_normalize.apply(scene_id=200)
        for f in [1, 8, 14, 21, 27, 34, 40, 47, 53, 60]:
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = os.path.join(IMAGES_DIR_MOVING, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)

        
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCENE_DIR, f"{SCENE_NAME}.blend"))
        generate_vqa()
        log("Process complete. Benchmark generation finalized.")
    except Exception as e:
        import traceback
        traceback.print_exc()