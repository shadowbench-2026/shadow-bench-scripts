"""
Scene 048 - Conservation Chain
==============================
Three equal balls in a line with gaps between them. A strikes B, B strikes C,
and each striker stops dead as it hands the motion on.

Physics: equal masses in an elastic collision exchange velocities outright.
    elastic_1d(m, m, v, 0) -> (0, v)
So the sequence is fully determined and needs no free parameters:

    A: v -> 0   B: 0 -> v      (first collision)
    B: v -> 0   C: 0 -> v      (second collision)

Two collisions total (Q7), C is the last to start (Q3), and A ends stationary
where it made contact (Q2). Kinetic energy is conserved at each exchange (Q5);
only rolling friction between the collisions takes anything out.

The gaps matter: they space the two collisions apart in time so the causal
chain is legible frame by frame rather than happening all at once. Remove B and
the impulse has nothing to travel through (Q6).

Run: blender --background --python scene48.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "048"
SCENE_NAME = "Scene_048_ConservationChain"

# --- Physics parameters -------------------------------------------------------
MASS = 1.0                # all three identical
BALL_R = 0.45
V_IN = 5.0
MU = 0.06

A_X0 = -8.0
B_X = -2.0
C_X = 2.4

GAP = 2.0 * BALL_R

# Equal masses: the striker stops and the struck leaves at the striker's speed.
_, V_AFTER = sb.elastic_1d(MASS, MASS, V_IN)

A_STOP = B_X - GAP
T_HIT1 = (A_STOP - A_X0) / V_IN
B_STOP = C_X - GAP
T_HIT2 = T_HIT1 + (B_STOP - B_X) / V_AFTER

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def a_pos(frame):
    t = sb.t_of(frame)
    x = A_X0 + V_IN * t if t <= T_HIT1 else A_STOP
    return (x, 0.0, BALL_R)


def b_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT1:
        return (B_X, 0.0, BALL_R)
    if t <= T_HIT2:
        return (B_X + V_AFTER * (t - T_HIT1), 0.0, BALL_R)
    return (B_STOP, 0.0, BALL_R)


def c_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT2:
        return (C_X, 0.0, BALL_R)
    return (sb.slide_to_stop(C_X, V_AFTER, MU, t - T_HIT2), 0.0, BALL_R)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    for i, x in enumerate(range(-9, 16, 3)):
        sb.cube("Tick_%d" % i, (0.1, 0.6, 0.04), (float(x), 3.0, 0.02),
                sb.SCENERY)

    ball_a = sb.sphere("BallA", BALL_R, a_pos(1), sb.COUNTERPART)
    sb.anim_location(ball_a, ALL_FRAMES, a_pos)

    ball_b = sb.sphere("BallB", BALL_R, b_pos(1), sb.THIRD)
    sb.anim_location(ball_b, ALL_FRAMES, b_pos)

    ball_c = sb.sphere("BallC", BALL_R, c_pos(1), sb.PRIMARY)
    sb.anim_location(ball_c, ALL_FRAMES, c_pos)

    sb.add_camera((1.0, -15.0, 7.5), (1.0, 0.0, 0.4), lens=38.0)

    return {"BallA": ball_a, "BallB": ball_b, "BallC": ball_c}


VQA = {'meta_info': {'scene_id': '048',
                   'category': 'Momentum & Energy',
                   'title': 'Conservation Chain',
                   'setup': 'Orange ball (A) hits Amber ball (B), which then hits Blue '
                            'ball (C).',
                   'physics_principle': 'Sequential Elastic Collisions'},
     'questions': [{'id': 'Q1',
                    'capability': 'Latent Variable Inference',
                    'question': 'What is the primary cause of the blue ball moving?',
                    'answer': 'The initial impact of the orange ball on the amber ball.',
                    'rationale': 'Force is transferred through the amber ball to the blue '
                                 'ball.',
                    'capability_source': 'Causal Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'What happens to the orange ball after it hits the amber '
                                'ball?',
                    'answer': 'It stops or slows down significantly.',
                    'rationale': 'In equal mass elastic collisions, the striker transfers '
                                 'almost all its momentum.',
                    'capability_source': 'Prediction'},
                   {'id': 'Q3',
                    'capability': 'Temporal Reasoning',
                    'question': 'Which ball starts moving last?',
                    'answer': 'The blue ball.',
                    'rationale': 'It is the last in the causal chain.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q4',
                    'capability': 'Reference Frames',
                    'question': 'Do the balls stay in a straight line?',
                    'answer': 'Yes.',
                    'rationale': 'The collisions are centered and 1D.',
                    'capability_source': 'Geometric Reasoning'},
                   {'id': 'Q5',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is kinetic energy conserved in this chain?',
                    'answer': 'Yes, mostly.',
                    'rationale': 'The high restitution and low friction allow for '
                                 'efficient energy travel.',
                    'capability_source': 'Energy Transfer'},
                   {'id': 'Q6',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the amber ball was removed, would the blue ball still '
                                'move?',
                    'answer': 'No (unless the orange ball traveled far enough to hit it '
                              'directly).',
                    'rationale': 'The amber ball acts as the necessary medium for energy '
                                 'transfer at that distance.',
                    'capability_source': 'Counterfactual'},
                   {'id': 'Q7',
                    'capability': 'Object Permanence',
                    'question': 'How many total collisions occur in this sequence?',
                    'answer': 'Two.',
                    'rationale': 'A-B collision and B-C collision.',
                    'capability_source': 'Observational Skills'}]}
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
            "title": "Conservation Chain",
            "primary_object": "BallC",
            "masses_equal": True,
            "v_in_mps": V_IN,
            "velocity_after_exchange_mps": round(V_AFTER, 4),
            "collision_count": 2,
            "first_impact_frame": round(1 + T_HIT1 * sb.FPS, 2),
            "second_impact_frame": round(1 + T_HIT2 * sb.FPS, 2),
            "last_to_move": "BallC",
            "stays_collinear": True,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
