"""
Scene 050 - The Sandwich
========================
Ball A strikes ball B, which is resting against a wall. A comes straight back;
B does not move at all.

Physics: B cannot accelerate forward, because the wall is behind it and a wall
supplies whatever normal force is needed to prevent that. B is therefore rigidly
coupled to the ground through the wall, and the pair behaves as one body of
effectively infinite mass (Q7). Feeding that into the elastic formula,

    v1' = (m1 - M)/(m1 + M) * v1   ->   -v1   as M -> infinity

so A reverses at (very nearly) its incoming speed while B stays put. B is not
crushed or bypassed - it is a rigid transmitter, passing the impulse straight
into the wall (Q4).

Take the wall away and the same three objects give the completely different
result of scene 48: equal masses, so A would stop and B would move off (Q3).
Nothing about A or B changed; only what is behind B.

Run: blender --background --python scene50.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "050"
SCENE_NAME = "Scene_050_TheSandwich"

# --- Physics parameters -------------------------------------------------------
BALL_R = 0.5
V_IN = 6.0
E_REST = 0.9              # slightly sub-elastic, so A returns a little slower
MU = 0.10

WALL_X = 2.0
WALL_T = 0.6
WALL_H = 2.2

B_X = WALL_X - BALL_R     # resting against the wall face
A_X0 = -8.0
CONTACT_X = B_X - 2.0 * BALL_R
T_HIT = (CONTACT_X - A_X0) / V_IN
V_OUT = -E_REST * V_IN

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def a_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (A_X0 + V_IN * t, 0.0, BALL_R)
    return (sb.slide_to_stop(CONTACT_X, V_OUT, MU, t - T_HIT), 0.0, BALL_R)


def b_pos(frame):
    # Held between A and the wall: no forward motion is available to it.
    return (B_X, 0.0, BALL_R)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    sb.cube("Wall", (WALL_T, 6.0, WALL_H),
            (WALL_X + WALL_T / 2.0, 0.0, WALL_H / 2.0), sb.SCENERY)

    # Alignment guide: A, B and the wall share one line (Q5).
    sb.cube("CentreLine", (12.0, 0.07, 0.03), (-3.0, 0.0, 0.015), sb.THIRD)

    for i, x in enumerate(range(-9, 3, 2)):
        sb.cube("Tick_%d" % i, (0.09, 0.5, 0.03), (float(x), 2.2, 0.015),
                sb.SCENERY)

    ball_a = sb.sphere("BallA", BALL_R, a_pos(1), sb.COUNTERPART)
    sb.anim_location(ball_a, ALL_FRAMES, a_pos)

    ball_b = sb.sphere("BallB", BALL_R, b_pos(1), sb.PRIMARY)
    sb.anim_location(ball_b, ALL_FRAMES, b_pos)

    sb.add_camera((-2.5, -13.0, 7.0), (-2.5, 0.0, 0.5), lens=40.0)

    return {"BallA": ball_a, "BallB": ball_b}


VQA = {'meta_info': {'scene_id': '050',
                   'category': 'Collisions',
                   'title': 'The Sandwich',
                   'setup': 'Orange ball (A) hits Blue ball (B), which is touching a wall.',
                   'physics_principle': 'Reaction Force / Momentum Reflection'},
     'questions': [{'id': 'Q1',
                    'capability': 'Temporal Reasoning',
                    'question': 'What happens to the orange ball after it hits the blue '
                                'ball?',
                    'answer': 'It bounces back in the direction it came from.',
                    'rationale': 'Because the blue ball cannot move forward, it transfers '
                                 "the wall's reaction force back to the orange ball.",
                    'capability_source': 'Prediction'},
                   {'id': 'Q2',
                    'capability': 'Latent Variable Inference',
                    'question': "Why doesn't the blue ball move forward?",
                    'answer': 'The wall behind it prevents any forward motion.',
                    'rationale': 'The wall acts as a fixed constraint.',
                    'capability_source': 'Causal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'What would happen if the wall was removed?',
                    'answer': 'The orange ball would stop and the blue ball would fly '
                              'forward.',
                    'rationale': 'Standard equal-mass elastic collision behavior.',
                    'capability_source': 'Counterfactual'},
                   {'id': 'Q4',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the blue ball crushed or destroyed?',
                    'answer': 'No, it acts as a rigid transmitter of force.',
                    'rationale': 'In rigid body physics, the object remains intact while '
                                 'passing momentum.',
                    'capability_source': 'Force Analysis'},
                   {'id': 'Q5',
                    'capability': 'Reference Frames',
                    'question': 'Are Ball A, Ball B, and the Wall perfectly aligned?',
                    'answer': 'Yes, they are in a straight horizontal line.',
                    'rationale': 'The impact is head-on.',
                    'capability_source': 'Geometric Reasoning'},
                   {'id': 'Q6',
                    'capability': 'Temporal Reasoning',
                    'question': 'When does the orange ball change direction?',
                    'answer': 'Immediately upon contact with the blue ball.',
                    'rationale': 'The reaction from the wall is instantaneous in this '
                                 'rigid simulation.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q7',
                    'capability': 'Latent Variable Inference',
                    'question': "Which object effectively has 'infinite' mass in this "
                                'scenario?',
                    'answer': 'The wall.',
                    'rationale': 'Passive rigid bodies pinned in space behave as infinite '
                                 'mass sinks/reflectors.',
                    'capability_source': 'Latent Variable Inference'}]}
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
            "title": "The Sandwich",
            "primary_object": "BallB",
            "v_in_mps": V_IN,
            "a_v_after_mps": round(V_OUT, 4),
            "b_v_after_mps": 0.0,
            "a_reverses": True,
            "b_moves": False,
            "effective_infinite_mass": "the wall",
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "collinear": True,
            "without_wall_outcome": "A stops, B moves off (equal-mass exchange)",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
