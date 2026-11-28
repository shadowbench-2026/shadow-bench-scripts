"""
Scene 045 - The Rebound
=======================
Scene 44 with the masses swapped. A light ball strikes a heavy stationary one,
and this time the striker comes straight back while the target barely stirs.

Physics: the same elastic formula, now with m1 = 1, m2 = 6, v1 = 6 m/s.

    v1' = (m1-m2)/(m1+m2) * v1 = (-5/7) * 6 = -4.29 m/s  (reversed)
    v2' =    2*m1/(m1+m2) * v1 =  (2/7) * 6 =  1.71 m/s  (creeps forward)

The sign of v1' flips purely because m1 < m2. Nothing else about the collision
changed - same restitution, same speed, same geometry as scene 44. In the limit
m2 -> infinity this becomes a wall bounce: the striker returns at its full
incoming speed and the target never moves, which is scene 50.

Because v1' is not the full -v1, the striker did NOT hand over all its energy
(Q5): some stayed with it, and some went into the target's slow advance.

Run: blender --background --python scene45.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "045"
SCENE_NAME = "Scene_045_TheRebound"

# --- Physics parameters (masses swapped relative to scene 44) ----------------
M_STRIKER = 1.0
M_TARGET = 6.0
V_IN = 6.0
MU = 0.10

R_STRIKER = 0.45
R_TARGET = 0.85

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

    for i, x in enumerate(range(-12, 10, 3)):
        sb.cube("Tick_%d" % i, (0.1, 0.6, 0.04), (float(x), 3.0, 0.02),
                sb.SCENERY)

    striker = sb.sphere("Striker", R_STRIKER, striker_pos(1), sb.PRIMARY)
    sb.anim_location(striker, ALL_FRAMES, striker_pos)

    target = sb.sphere("Target", R_TARGET, target_pos(1), sb.COUNTERPART)
    sb.anim_location(target, ALL_FRAMES, target_pos)

    sb.add_camera((-2.0, -15.0, 7.5), (-2.0, 0.0, 0.5), lens=38.0)

    return {"Striker": striker, "Target": target}


VQA = {'meta_info': {'scene_id': '045',
                   'category': 'Momentum & Energy',
                   'title': 'The Rebound',
                   'setup': 'A small blue ball hits a large stationary orange ball.',
                   'physics_principle': 'Conservation of Momentum (Light hits Heavy)'},
     'questions': [{'id': 'Q1',
                    'capability': 'Temporal Reasoning',
                    'question': 'What happens to the blue ball after the collision?',
                    'answer': 'It bounces back (reverses direction).',
                    'rationale': 'It struck a much heavier object, which acts partially '
                                 'like a wall.',
                    'capability_source': 'Prediction'},
                   {'id': 'Q2',
                    'capability': 'Latent Variable Inference',
                    'question': 'Which ball is heavier?',
                    'answer': 'The orange ball.',
                    'rationale': 'The light ball rebounded, indicating the target had '
                                 'significantly more inertia.',
                    'capability_source': 'Mass Inference'},
                   {'id': 'Q3',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the orange ball move?',
                    'answer': 'Yes, it moves forward slowly.',
                    'rationale': 'Momentum is conserved, so it gains some velocity, but '
                                 'mass dampens the speed.',
                    'capability_source': 'Kinematics'},
                   {'id': 'Q4',
                    'capability': 'Counterfactual Reasoning',
                    'question': "How does this differ from the 'Follow-Through' case?",
                    'answer': 'Here, the striker bounces back; in the previous case, the '
                              'striker kept going.',
                    'rationale': 'The mass ratio is inverted (Light->Heavy vs '
                                 'Heavy->Light).',
                    'capability_source': 'Comparison'},
                   {'id': 'Q5',
                    'capability': 'Latent Variable Inference',
                    'question': 'Did the blue ball transfer all its energy?',
                    'answer': 'No.',
                    'rationale': 'It retained significant kinetic energy, just in the '
                                 'opposite direction.',
                    'capability_source': 'Energy Transfer'},
                   {'id': 'Q6',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the orange ball was made of styrofoam (very light), '
                                'what would happen?',
                    'answer': 'The blue ball would continue moving forward, knocking the '
                              'orange ball away fast.',
                    'rationale': 'It would behave like the heavy-hits-light scenario.',
                    'capability_source': 'Counterfactual'},
                   {'id': 'Q7',
                    'capability': 'Object Permanence',
                    'question': 'Is the collision elastic?',
                    'answer': 'Yes (mostly).',
                    'rationale': 'The objects bounce apart cleanly without sticking or '
                                 'deforming.',
                    'capability_source': 'Visual Reasoning'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    ke_before = 0.5 * M_STRIKER * V_IN ** 2
    ke_striker_after = 0.5 * M_STRIKER * V_STRIKER ** 2
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "The Rebound",
            "primary_object": "Striker",
            "mass_striker_kg": M_STRIKER,
            "mass_target_kg": M_TARGET,
            "mass_ratio": M_STRIKER / M_TARGET,
            "v_in_mps": V_IN,
            "striker_v_after_mps": round(V_STRIKER, 4),
            "target_v_after_mps": round(V_TARGET, 4),
            "striker_reverses": V_STRIKER < 0,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "energy_retained_by_striker_fraction": round(
                ke_striker_after / ke_before, 4),
            "contrast_scene": "044 (same collision, masses swapped)",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
