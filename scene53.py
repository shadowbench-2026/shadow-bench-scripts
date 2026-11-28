"""
Scene 053 - Soft Body Hit: Energy Absorption
============================================
A ball is thrown into a foam block. It does not bounce: it sinks in, the block
dents around it, and the dent wobbles back out after the ball has stopped.

Physics: a soft target converts the impact into DEFORMATION. Energy that an
elastic collision would have returned as rebound velocity instead goes into
straining the material and, through internal damping, into heat. The ball is
brought to rest over a finite penetration depth rather than an instant, so the
force it feels is far lower than a rigid stop would give - the same reason
crumple zones and crash mats work.

Modelled as constant deceleration over the penetration depth,

    a = v0^2 / (2*d),   d = 0.55 m

followed by a damped oscillation of the block's dent:

    dent(t) = D * exp(-b*t) * cos(w*t)

which is the block ringing down after absorbing the blow (C2). Make the block
rigid instead and the penetration goes to zero: the ball rebounds sharply (C7).

Run: blender --background --python scene53.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "053"
SCENE_NAME = "Scene_053_SoftBodyAbsorption"

# --- Physics parameters -------------------------------------------------------
V_IN = 7.0
BALL_R = 0.4
PENETRATION = 0.55
DECEL = V_IN * V_IN / (2.0 * PENETRATION)
T_PENETRATE = V_IN / DECEL

BLOCK = (1.6, 2.2, 2.2)
BLOCK_X = 2.0
BLOCK_Z = BLOCK[2] / 2.0
FACE_X = BLOCK_X - BLOCK[0] / 2.0

WOBBLE_DECAY = 3.2        # 1/s
WOBBLE_FREQ = 9.0         # rad/s

X0 = -7.0
CONTACT_X = FACE_X - BALL_R
T_HIT = (CONTACT_X - X0) / V_IN

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def ball_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (X0 + V_IN * t, 0.0, BLOCK_Z)
    dt = t - T_HIT
    if dt <= T_PENETRATE:
        d = V_IN * dt - 0.5 * DECEL * dt * dt
        return (CONTACT_X + d, 0.0, BLOCK_Z)
    # Held at full penetration, riding the block's ring-down.
    return (CONTACT_X + PENETRATION, 0.0, BLOCK_Z)


def dent_depth(frame):
    """Depth of the indentation in the block's front face."""
    t = sb.t_of(frame)
    if t <= T_HIT:
        return 0.0
    dt = t - T_HIT
    if dt <= T_PENETRATE:
        return V_IN * dt - 0.5 * DECEL * dt * dt
    tau = dt - T_PENETRATE
    # Damped ring-down about the residual dent.
    return PENETRATION * (0.55 + 0.45 * math.exp(-WOBBLE_DECAY * tau)
                          * math.cos(WOBBLE_FREQ * tau))


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # The foam block, subdivided so its front face can actually deform.
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(BLOCK_X, 0.0, BLOCK_Z))
    block = bpy.context.active_object
    block.name = "FoamBlock"
    block.scale = BLOCK
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.subdivide(number_cuts=7)
    bpy.ops.object.mode_set(mode='OBJECT')
    block.data.materials.append(sb.material("Foam_mat", sb.COUNTERPART, 0.8))

    # Shape key holding the dent: front-face vertices pushed in with a smooth
    # radial falloff, so the deformation reads as a soft indentation rather
    # than a hole punched through.
    block.shape_key_add(name="Rest", from_mix=False)
    dent = block.shape_key_add(name="Dent", from_mix=False)
    face_local_x = -BLOCK[0] / 2.0
    for i, v in enumerate(block.data.vertices):
        if v.co.x < face_local_x + 1e-4:
            r = math.hypot(v.co.y, v.co.z)
            falloff = max(0.0, 1.0 - (r / 0.95) ** 2)
            dent.data[i].co.x = v.co.x + falloff
    key = block.data.shape_keys.key_blocks["Dent"]
    key.slider_min, key.slider_max = 0.0, 1.0

    for f in ALL_FRAMES:
        key.value = sb.clamp(dent_depth(f) / 1.0, 0.0, 1.0)
        key.keyframe_insert(data_path="value", frame=f)
    # Shape-key curves live on the shape_keys datablock, not the object.
    # sb.linearize works on any ID with animation_data and already handles
    # Blender 4.4+ slotted actions, where action.fcurves no longer exists.
    sb.linearize(block.data.shape_keys)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    sb.add_camera((-1.0, -11.0, 4.0), (0.5, 0.0, 1.3), lens=40.0)

    return {"Ball": ball, "FoamBlock": block}


VQA = {'meta_info': {'scene_id': '053', 'title': 'Soft Body Hit: Energy Absorption'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Does the ball bounce off sharply or sink into the block?',
                    'answer': 'It sinks into the block.',
                    'rationale': 'The soft body deformability absorbs the impact energy.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Does the orange block change shape?',
                    'answer': 'Yes, it indents and wobbles.',
                    'rationale': 'Soft body physics simulates the deformation of the foam '
                                 'material.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': "What happens to the ball's speed after hitting the block?",
                    'answer': 'It decreases significantly (stops or bounces very weakly).',
                    'rationale': 'Kinetic energy is converted into deformation energy and '
                                 'heat.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Does the orange block shatter like glass?',
                    'answer': 'No.',
                    'rationale': 'It behaves like a flexible/elastic material, not a '
                                 'brittle one.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Does the ball penetrate completely through the block?',
                    'answer': 'No, it is stopped by the collision.',
                    'rationale': 'The block provides enough resistance to arrest the '
                                 "ball's motion.",
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'Is the orange block made of steel or foam?',
                    'answer': 'Foam.',
                    'rationale': 'The visible deformation and energy absorption are '
                                 'characteristic of soft, porous materials.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the orange block were a rigid steel cube, what would '
                                'happen?',
                    'answer': 'The ball would bounce off quickly.',
                    'rationale': 'Rigid collisions preserve more kinetic energy (depending '
                                 'on restitution).',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Is the ball moving under its own power?',
                    'answer': 'No, it was thrown/launched.',
                    'rationale': 'It moves via inertia after the initial launch frames.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What physics term describes the deformation of a material '
                                'under stress?',
                    'answer': 'Strain (or Elasticity/Plasticity).',
                    'rationale': 'The block exhibits strain in response to the impact '
                                 'stress.',
                    'capability_source': 'C9. World Knowledge Grounding',
                    'capability': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "Soft Body Hit: Energy Absorption",
            "primary_object": "Ball",
            "impact_speed_mps": V_IN,
            "penetration_depth_m": PENETRATION,
            "deceleration_mps2": round(DECEL, 4),
            "stopping_time_s": round(T_PENETRATE, 4),
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "rebound_speed_mps": 0.0,
            "block_deforms": True,
            "block_shatters": False,
            "penetrates_through": False,
            "energy_fate": "strain plus internal damping (heat)",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
