"""
Scene 044 - The Follow-Through
==============================
A heavy ball strikes a light stationary one. The striker barely notices: it
carries on forward while the target races away much faster than the striker was
ever moving.

Physics: head-on elastic collision, m1 = 6, m2 = 1, v1 = 6 m/s.

    v1' = (m1-m2)/(m1+m2) * v1 = (5/7) * 6 = 4.29 m/s   (still forward)
    v2' =    2*m1/(m1+m2) * v1 = (12/7) * 6 = 10.29 m/s (faster than v1)

The sign of v1' is what Q1 and Q4 hinge on: it stays positive whenever
m1 > m2, so a heavy striker can never be turned around by a lighter target. In
the limit m2 -> 0 the target leaves at 2*v1 and the striker is unaffected.

Scene 45 is the same collision with the masses swapped, and the striker there
rebounds. Mass ratio alone flips the outcome; nothing else differs.

Run: blender --background --python scene44.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "044"
SCENE_NAME = "Scene_044_TheFollowThrough"

# --- Physics parameters -------------------------------------------------------
M_STRIKER = 6.0
M_TARGET = 1.0
V_IN = 6.0
MU = 0.10

R_STRIKER = 0.85          # size reads the mass ratio (Q7)
R_TARGET = 0.45

STRIKER_X0 = -8.0
TARGET_X = 0.0

V_STRIKER, V_TARGET = sb.elastic_1d(M_STRIKER, M_TARGET, V_IN)

CONTACT_X = TARGET_X - (R_STRIKER + R_TARGET)
T_HIT = (CONTACT_X - STRIKER_X0) / V_IN

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def striker_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (STRIKER_X0 + V_IN * t, 0.0, R_STRIKER)
    return (sb.slide_to_stop(CONTACT_X, V_STRIKER, MU, t - T_HIT), 0.0,
            R_STRIKER)


def target_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (TARGET_X, 0.0, R_TARGET)
    return (sb.slide_to_stop(TARGET_X, V_TARGET, MU, t - T_HIT), 0.0, R_TARGET)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    for i, x in enumerate(range(-9, 22, 3)):
        sb.cube("Tick_%d" % i, (0.1, 0.6, 0.04), (float(x), 3.0, 0.02),
                sb.SCENERY)

    striker = sb.sphere("Striker", R_STRIKER, striker_pos(1), sb.COUNTERPART)
    sb.anim_location(striker, ALL_FRAMES, striker_pos)

    target = sb.sphere("Target", R_TARGET, target_pos(1), sb.PRIMARY)
    sb.anim_location(target, ALL_FRAMES, target_pos)

    sb.add_camera((3.0, -16.0, 8.0), (3.0, 0.0, 0.5), lens=38.0)

    return {"Target": target, "Striker": striker}


VQA = {'meta_info': {'scene_id': '044',
                   'category': 'Momentum & Energy',
                   'title': 'The Follow-Through',
                   'setup': 'A large orange ball hits a small stationary blue ball.',
                   'physics_principle': 'Conservation of Momentum (Unequal Masses)'},
     'questions': [{'id': 'Q1',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the orange ball stop after hitting the blue one?',
                    'answer': 'No, it keeps moving forward.',
                    'rationale': 'It is much heavier, so it retains most of its momentum.',
                    'capability_source': 'Prediction'},
                   {'id': 'Q2',
                    'capability': 'Latent Variable Inference',
                    'question': 'Which ball is heavier?',
                    'answer': 'The orange ball.',
                    'rationale': "It plowed through the collision ('follow-through'), "
                                 'causing the blue ball to fly off rapidly.',
                    'capability_source': 'Mass Inference'},
                   {'id': 'Q3',
                    'capability': 'Temporal Reasoning',
                    'question': 'Which ball moves faster after the collision?',
                    'answer': 'The blue ball.',
                    'rationale': 'Conservation of momentum transfers velocity from high '
                                 'mass to low mass, amplifying the speed.',
                    'capability_source': 'Kinematics'},
                   {'id': 'Q4',
                    'capability': 'Latent Variable Inference',
                    'question': "Why didn't the orange ball bounce back?",
                    'answer': 'Its inertia was too great compared to the resistance '
                              'offered by the light blue ball.',
                    'rationale': 'Reflection only occurs when hitting an object of equal '
                                 'or greater effective mass.',
                    'capability_source': 'Causal Reasoning'},
                   {'id': 'Q5',
                    'capability': 'Latent Variable Inference',
                    'question': 'Did the blue ball gain energy?',
                    'answer': 'Yes, significant kinetic energy was transferred to it.',
                    'rationale': 'It went from stationary to high speed.',
                    'capability_source': 'Energy Transfer'},
                   {'id': 'Q6',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the blue ball was a heavy rock, what would happen?',
                    'answer': 'The orange ball would likely bounce back or stop.',
                    'rationale': 'Hitting a heavier object causes reflection.',
                    'capability_source': 'Counterfactual'},
                   {'id': 'Q7',
                    'capability': 'Object Permanence',
                    'question': 'How do we visually know the orange ball is massive?',
                    'answer': 'It is much larger and maintains its trajectory despite the '
                              'impact.',
                    'rationale': 'Size often correlates with mass in simple physics '
                                 'contexts, confirmed by the interaction.',
                    'capability_source': 'Visual Reasoning'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    p_before = M_STRIKER * V_IN
    p_after = M_STRIKER * V_STRIKER + M_TARGET * V_TARGET
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "The Follow-Through",
            "primary_object": "Target",
            "mass_striker_kg": M_STRIKER,
            "mass_target_kg": M_TARGET,
            "mass_ratio": M_STRIKER / M_TARGET,
            "v_in_mps": V_IN,
            "striker_v_after_mps": round(V_STRIKER, 4),
            "target_v_after_mps": round(V_TARGET, 4),
            "striker_reverses": V_STRIKER < 0,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "momentum_before": round(p_before, 6),
            "momentum_after": round(p_after, 6),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
