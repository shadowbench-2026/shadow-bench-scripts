"""
Scene 023 - The Rail
====================
A ball runs straight down a channel, is turned through exactly 90 degrees by the
curved section, and leaves along -Y.

Physics: the channel wall can only push PERPENDICULAR to itself. A normal force
does no work, so the ball's SPEED is unchanged by the turn - only its direction
rotates. That is why the same constant speed is used on the entry straight, the
arc and the exit straight:

    entry :  +X at v
    arc   :  quarter circle, radius R, centre offset to the -Y side
    exit  :  -Y at v,  same v

Turning it at all requires a centripetal force of m*v^2/R, supplied entirely by
the outer wall. Gravity is vertical and plays no part in a turn that happens
wholly in the horizontal plane - the point of Q7.

NOTE: scene23.py was corrupt in the original set (two partial copies spliced
together, unparseable from line 199). The VQA was recovered intact from the
readable fragment and is preserved verbatim.

Run: blender --background --python scene23.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "023"
SCENE_NAME = "Scene_023_TheRail"

# --- Physics parameters -------------------------------------------------------
V = 5.0                   # constant: the walls do no work
BALL_R = 0.4
LANE_Y = 4.0              # the entry straight runs along this line
ARC_R = 2.6
ARC_START_X = 0.0         # x at which the turn begins

BALL_Z = BALL_R + 0.12    # riding the channel floor
ARC_CX = ARC_START_X
ARC_CY = LANE_Y - ARC_R

X_ENTRY0 = -10.0
T_ARC_START = (ARC_START_X - X_ENTRY0) / V
T_ARC = (math.pi / 2.0) * ARC_R / V
T_ARC_END = T_ARC_START + T_ARC

WALL_H = 0.45   # low on purpose: taller walls turn the channel into a
WALL_T = 0.26   # light trap and the floor loses all shadow detail

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def ball_pos(frame):
    t = sb.t_of(frame)
    if t <= T_ARC_START:
        return (X_ENTRY0 + V * t, LANE_Y, BALL_Z)
    if t <= T_ARC_END:
        # Clockwise quarter turn: angle runs 90 deg -> 0 deg about the centre.
        swept = V * (t - T_ARC_START) / ARC_R
        a = math.pi / 2.0 - swept
        return (ARC_CX + ARC_R * math.cos(a),
                ARC_CY + ARC_R * math.sin(a), BALL_Z)
    # Exit straight, now heading -Y at the same speed it entered with.
    return (ARC_CX + ARC_R, ARC_CY - V * (t - T_ARC_END), BALL_Z)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Channel floor: the shadow receiver, so light and desaturated.
    sb.cube("ChannelFloorEntry", (12.0, 2.2, 0.12),
            (X_ENTRY0 + 5.0, LANE_Y, 0.06), sb.SURFACE)
    sb.cube("ChannelFloorExit", (2.2, 12.0, 0.12),
            (ARC_CX + ARC_R, ARC_CY - 5.0, 0.06), sb.SURFACE)
    sb.cylinder("ChannelFloorArc", ARC_R + 1.1, 0.12, (ARC_CX, ARC_CY, 0.06),
                sb.SURFACE)

    # Straight guide walls.
    sb.cube("EntryWallOuter", (11.0, WALL_T, WALL_H),
            (X_ENTRY0 + 5.0, LANE_Y + 1.1, WALL_H / 2.0), sb.COUNTERPART)
    sb.cube("EntryWallInner", (8.6, WALL_T, WALL_H),
            (X_ENTRY0 + 3.8, LANE_Y - 1.1, WALL_H / 2.0), sb.COUNTERPART_DARK)
    sb.cube("ExitWallOuter", (WALL_T, 11.0, WALL_H),
            (ARC_CX + ARC_R + 1.1, ARC_CY - 5.0, WALL_H / 2.0), sb.COUNTERPART)
    sb.cube("ExitWallInner", (WALL_T, 8.6, WALL_H),
            (ARC_CX + ARC_R - 1.1, ARC_CY - 3.8, WALL_H / 2.0),
            sb.COUNTERPART_DARK)

    # The curved outer wall: the only thing supplying the centripetal force.
    seg = 22
    for i in range(seg + 1):
        a = (math.pi / 2.0) * i / seg
        r = ARC_R + 1.1
        sb.cube("ArcWall_%d" % i, (0.42, 0.42, WALL_H),
                (ARC_CX + r * math.cos(a), ARC_CY + r * math.sin(a),
                 WALL_H / 2.0), sb.COUNTERPART)
    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    # Looking down the corner so both legs of the turn are visible at once.
    sb.add_camera((-1.0, -16.0, 17.0), (-1.0, 0.5, 0.4), lens=38.0)

    return {"Ball": ball}


VQA = {'meta_info': {'scene_id': '023',
                   'category': 'Constraints & Collisions',
                   'title': 'The Rail',
                   'setup': 'A ball traveling straight is forced to turn 90 degrees by a '
                            'rigid channel.',
                   'physics_principle': 'Normal Force / Constraint Satisfaction'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the outer wall (and corner deflector) were missing, '
                                'where would the ball go?',
                    'answer': 'Straight ahead.',
                    'rationale': 'Inertia dictates it would continue along the X-axis.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the ball make the turn?',
                    'answer': 'Yes.',
                    'rationale': 'It enters moving right and leaves moving down (in screen '
                                 'space).',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Are the walls rigid or soft?',
                    'answer': 'Rigid.',
                    'rationale': 'They do not deform upon impact; they force the ball to '
                                 'change direction immediately.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the ball jump over the wall?',
                    'answer': 'No.',
                    'rationale': 'The motion is constrained entirely within the channel.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Is the ball visible throughout the entire turn?',
                    'answer': 'Yes.',
                    'rationale': 'The high camera angle ensures no occlusion by the walls.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': "After the turn, what is the ball's direction relative to "
                                'its initial path?',
                    'answer': 'Perpendicular (90 degrees).',
                    'rationale': 'It switches from the X-axis to the negative Y-axis.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Is gravity causing the turn?',
                    'answer': 'No.',
                    'rationale': 'Gravity pulls down (Z-axis). The turn is in the XY '
                                 'plane, caused by the contact force with the wall.',
                    'capability_source': 'Epistemic Judgment'}]}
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
            "title": "The Rail",
            "primary_object": "Ball",
            "speed_mps": V,
            "speed_constant_through_turn": True,
            "turn_angle_deg": 90.0,
            "turn_radius_m": ARC_R,
            "centripetal_accel_in_turn_mps2": round(V * V / ARC_R, 4),
            "entry_direction": "+X",
            "exit_direction": "-Y",
            "arc_start_frame": round(1 + T_ARC_START * sb.FPS, 2),
            "arc_end_frame": round(1 + T_ARC_END * sb.FPS, 2),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
