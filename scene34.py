"""scene34_fixed.py - reproduces the released ShadowBench images of scene 34.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene34.py with the library of that time.
`scene34.py` has changed since, and its render differs from the release by
6.7/255 on average at worst. This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene34.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
"""
Scene 034 - The Domino Effect
=============================
A ball strikes the first of ten dominoes and the cascade runs the length of the
line, travelling in +Y.

Physics: each domino stores potential energy as an upright body whose centre of
mass sits above its base. Tipping it past the base edge releases that energy as
rotation (Q7), and the falling piece hands part of it to the next as angular
velocity.

Propagation is governed by one inequality. A domino of height H sweeps its top
through an arc of radius H, so it can reach a neighbour only if the free gap is
shorter than that reach:

    sin(alpha_contact) = (spacing - thickness) / H
    here               = (1.3 - 0.35) / 2.0 = 0.475  ->  alpha = 28.4 deg

Comfortably reachable, so the chain completes. Widen the spacing to 3.0 m with
the same 2.0 m height and the ratio exceeds 1: the arc can no longer span the
gap and the chain dies - that is Q1's answer, and scene 35 renders it.

Each strike hands over angular velocity rather than releasing the next domino
from rest, which is what makes a real cascade fast.

Run: blender --background --python scene34.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_common as sb

SCENE_ID = "034"
SCENE_NAME = "Scene_034_TheDominoEffect"

# --- Geometry -----------------------------------------------------------------
N = 10
SPACING = 1.3
HEIGHT = 2.0
THICK = 0.35
WIDTH = 1.2

CENTRES = [(-(N - 1) / 2.0 + i) * SPACING for i in range(N)]

BALL_R = 0.45
V_BALL = 4.0
T_FIRST = 0.25            # ball reaches domino 0 here
BALL_Y0 = CENTRES[0] - THICK / 2.0 - BALL_R - V_BALL * T_FIRST
V_BALL_AFTER = 1.0        # slowed by the strike

TRIGGERS = sb.domino_trigger_times(CENTRES, HEIGHT, THICK, T_FIRST)

END_FRAME = 56
ALL_FRAMES = range(1, END_FRAME + 1)


def domino_state(i, frame):
    t = sb.t_of(frame)
    trig = TRIGGERS[i]
    th = 0.0 if (trig is None or t <= trig) else \
        sb.domino_fall_angle(t - trig, HEIGHT)
    pivot = (0.0, CENTRES[i] + THICK / 2.0, 0.0)
    centre = (0.0, CENTRES[i], HEIGHT / 2.0)
    return sb.rotate_about(pivot, centre, -th, axis='X'), (-th, 0.0, 0.0)


def ball_pos(frame):
    t = sb.t_of(frame)
    if t <= T_FIRST:
        y = BALL_Y0 + V_BALL * t
    else:
        y = BALL_Y0 + V_BALL * T_FIRST + V_BALL_AFTER * (t - T_FIRST)
    return (0.0, y, BALL_R)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # No separate table slab here. One placed flush with the ground renders as
    # its own unlit underside (the two surfaces are coplanar and the depth test
    # picks arbitrarily), which blacks out the floor and hides every domino
    # shadow. The ground plane is already the light shadow receiver we want.

    for i in range(N):
        d = sb.cube("Domino_%02d" % i, (WIDTH, THICK, HEIGHT),
                    (0.0, CENTRES[i], HEIGHT / 2.0), sb.PRIMARY)
        for f in ALL_FRAMES:
            loc, rot = domino_state(i, f)
            d.location = loc
            d.rotation_euler = rot
            d.keyframe_insert(data_path="location", frame=f)
            d.keyframe_insert(data_path="rotation_euler", frame=f)
        sb.linearize(d)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.COUNTERPART)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    # Camera on +X: that puts +Y to screen-right, so the wave reads left-to-right.
    sb.add_camera((14.0, -2.0, 8.0), (0.0, 0.0, 1.0), lens=40.0)

    return {"Ball": ball}


VQA = {'meta_info': {'scene_id': '034',
                   'category': 'Multi-Body Dynamics',
                   'title': 'The Domino Effect',
                   'setup': 'An orange ball hits a line of blue dominos.',
                   'physics_principle': 'Chain Reaction / Energy Transfer'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the spacing was 3.0 meters (height is 2.0), would the '
                                'chain continue?',
                    'answer': 'No.',
                    'rationale': 'The dominos would fall flat without touching the next '
                                 'one.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the last domino fall at the same time as the first?',
                    'answer': 'No.',
                    'rationale': 'There is a propagation delay as each collision occurs '
                                 'sequentially.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is friction required?',
                    'answer': 'Yes.',
                    'rationale': 'Without friction, the bottom of the dominos would slide '
                                 'backwards instead of pivoting to fall forward.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Are the dominos stable initially?',
                    'answer': 'Yes.',
                    'rationale': 'They are standing still until the external force (ball) '
                                 'acts on them.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Do the dominos disappear after falling?',
                    'answer': 'No.',
                    'rationale': 'They remain visible on the floor.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Which direction does the wave travel?',
                    'answer': 'Positive Y direction (Left to Right in camera view).',
                    'rationale': 'Following the path of the ball.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'What converts Potential Energy to Kinetic Energy?',
                    'answer': 'The falling of the center of mass of each block.',
                    'rationale': 'Gravity pulls the raised COM down, accelerating the '
                                 'rotation.',
                    'capability_source': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    standing = sum(1 for t in TRIGGERS if t is None)
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "The Domino Effect",
            "primary_object": "Domino chain",
            "count": N,
            "spacing_m": SPACING,
            "height_m": HEIGHT,
            "thickness_m": THICK,
            "reach_ratio": round((SPACING - THICK) / HEIGHT, 4),
            "contact_angle_deg": round(
                math.degrees(math.asin((SPACING - THICK) / HEIGHT)), 3),
            "chain_completes": standing == 0,
            "left_standing": standing,
            "wave_direction": "+Y",
            "trigger_frames": [None if t is None else round(1 + t * sb.FPS, 2)
                               for t in TRIGGERS],
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
