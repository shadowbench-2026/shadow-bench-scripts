"""scene35_fixed.py - reproduces the released ShadowBench images of scene 35.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene35.py with the library of that time.
`scene35.py` has changed since, and its render differs from the release by
4.6/255 on average at worst. This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene35.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
"""
Scene 035 - The Failed Domino
=============================
The same chain as scene 34, split by a 3.0 m gap. The first group falls; the
cascade reaches the gap and dies. Exactly five dominoes are left standing.

Physics: the reach test from scene 34, now failing.

    reach ratio = (gap - thickness) / H
    group 1 -> 2 :  (1.3 - 0.35) / 2.0 = 0.475   reachable
    across gap   :  (3.0 - 0.35) / 2.0 = 1.325   NOT reachable (> 1)

A domino's top sweeps an arc of radius H = 2.0 m. The far group sits 3.0 m away,
so the falling piece simply lands on the table with nothing in front of it.
Energy is not the limitation - geometry is. The chain has plenty of energy left;
it has run out of reach.

The second group is five dominoes, matching the count the preserved VQA asks for
in Q5, and the gap is centred at y = 0 so it sits mid-frame for Q6.

Run: blender --background --python scene35.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_common as sb

SCENE_ID = "035"
SCENE_NAME = "Scene_035_TheFailedDomino"

# --- Geometry -----------------------------------------------------------------
SPACING = 1.3
GAP = 3.0                 # centre-to-centre across the break
HEIGHT = 2.0
THICK = 0.35
WIDTH = 1.2
GROUP = 5                 # five per group; five are left standing

# Group 1 ends at -GAP/2, group 2 starts at +GAP/2, so the gap straddles y = 0.
G1 = [-GAP / 2.0 - (GROUP - 1 - i) * SPACING for i in range(GROUP)]
G2 = [GAP / 2.0 + i * SPACING for i in range(GROUP)]
CENTRES = G1 + G2

BALL_R = 0.45
V_BALL = 4.0
T_FIRST = 0.25
BALL_Y0 = CENTRES[0] - THICK / 2.0 - BALL_R - V_BALL * T_FIRST
V_BALL_AFTER = 1.0

TRIGGERS = sb.domino_trigger_times(CENTRES, HEIGHT, THICK, T_FIRST)

END_FRAME = 48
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

    for i in range(len(CENTRES)):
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

    # Centred on the gap, +X side so +Y runs screen-right.
    sb.add_camera((16.0, -2.0, 9.0), (0.0, 0.0, 1.0), lens=35.0)

    return {"Ball": ball}


VQA = {'meta_info': {'scene_id': '035',
                   'category': 'Multi-Body Dynamics',
                   'title': 'The Failed Domino',
                   'setup': 'An orange ball hits a line of blue dominos that has a large '
                            'gap in the middle.',
                   'physics_principle': 'Chain Reaction Failure / Spatial Constraints'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the gap was filled with more dominos, would the entire '
                                'line fall?',
                    'answer': 'Yes.',
                    'rationale': 'The chain reaction would propagate through the '
                                 'previously empty space.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the chain reaction stop?',
                    'answer': 'Yes.',
                    'rationale': 'It stops after the first section of dominos falls '
                                 'because the last one cannot reach across the gap.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': "Why doesn't the second group of dominos fall?",
                    'answer': 'They are too far away to be struck by the falling dominos '
                              'of the first group.',
                    'rationale': 'Physical contact is required to transfer the toppling '
                                 'force.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Are the dominos in the second group stable?',
                    'answer': 'Yes.',
                    'rationale': 'No external force acts upon them to disturb their '
                                 'equilibrium.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Temporal Reasoning',
                    'question': 'How many dominos remain standing at the end?',
                    'answer': 'Five.',
                    'rationale': 'The entire second section is unaffected.',
                    'capability_source': 'Prediction'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Where is the gap located relative to the camera?',
                    'answer': 'In the center of the frame.',
                    'rationale': 'The camera is positioned to view the entire line, '
                                 'placing the break in the middle.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Is the ball heavy enough to start the reaction?',
                    'answer': 'Yes.',
                    'rationale': 'It successfully topples the first domino upon impact.',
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
            "title": "The Failed Domino",
            "primary_object": "Domino chain",
            "count": len(CENTRES),
            "group_size": GROUP,
            "spacing_m": SPACING,
            "gap_m": GAP,
            "height_m": HEIGHT,
            "reach_ratio_within_group": round((SPACING - THICK) / HEIGHT, 4),
            "reach_ratio_across_gap": round((GAP - THICK) / HEIGHT, 4),
            "chain_completes": False,
            "left_standing": standing,
            "gap_centre_y_m": 0.0,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
