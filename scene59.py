"""
Scene 059 - The Ricochet
========================
A ball is rolled at an angled plate and banks off it to strike a target that it
could never have reached directly - a barrier stands squarely on the line of
sight between the firing point and the target.

Physics: a frictionless plate can only push along its own NORMAL, so the
velocity component parallel to the face survives untouched and the perpendicular
one reverses:

    v' = v - 2*(v . n)*n

With the plate set at 45 degrees the incoming +X path leaves along +Y - the
paths meet at exactly 90 degrees, which is the signature of a 45 degree bank and
is measurable straight off the frames. Angle in equals angle out about the
plate's normal, the same law that governs a mirror.

Aiming it is the interesting part: you do not aim at the target at all. You aim
at the plate, at the point whose reflection lands on the target. Remove the
plate and the ball simply carries on past, with the barrier still blocking the
direct route (C7) - the bank is not a flourish, it is the only path available.

NOTE: this scene did not exist in the original set. The file at scene59.py held
a "Tetherball" scene - a duplicate of scene 21's concept - declaring
SCENE_ID "060", which collided with scene60. It has been replaced with the
Ricochet the master list calls for, and the VQA below is authored here in the
same seven-capability structure as its neighbours.

Run: blender --background --python scene59.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "059"
SCENE_NAME = "Scene_059_TheRicochet"

# --- Physics parameters -------------------------------------------------------
V_IN = 7.0
E_PLATE = 0.95            # slightly sub-elastic bank
BALL_R = 0.4

X0 = -8.0                 # firing point, on the line y = 0
BOUNCE = (2.0, 0.0)       # where the ball's centre turns
TARGET = (2.0, 5.0)       # post the bank shot is aimed at
POST_R = 0.3
POST_H = 1.6

# Plate normal for a 45 degree bank that sends +X to +Y.
NORMAL = (-1.0 / math.sqrt(2.0), 1.0 / math.sqrt(2.0))
PLATE_L, PLATE_T, PLATE_H = 3.0, 0.35, 1.2

V_OUT = E_PLATE * V_IN
T_BOUNCE = (BOUNCE[0] - X0) / V_IN
_REACH = TARGET[1] - POST_R - BALL_R
T_STRIKE = T_BOUNCE + _REACH / V_OUT

# Barrier blocking the direct line of sight from the gun to the target.
BARRIER_X = -1.0
BARRIER_Y0, BARRIER_Y1 = 1.2, 6.5

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def ball_pos(frame):
    t = sb.t_of(frame)
    if t <= T_BOUNCE:
        return (X0 + V_IN * t, 0.0, BALL_R)
    if t <= T_STRIKE:
        return (BOUNCE[0], V_OUT * (t - T_BOUNCE), BALL_R)
    # Stopped against the post it was aimed at.
    return (BOUNCE[0], _REACH, BALL_R)


def post_angle(t):
    """The struck post topples away from the ball, about its base edge."""
    if t <= T_STRIKE:
        return 0.0
    th, _ = sb.integrate(
        lambda _t, y: (y[1], (3.0 * sb.G / (2.0 * POST_H)) * math.sin(y[0])),
        (0.05, 2.0), t - T_STRIKE)
    return min(th, math.pi / 2.0)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    # The angled plate: the counterpart body that does the redirecting. Placed
    # so its FACE, not its centre, passes through the ball's turn point.
    face = (BOUNCE[0] - NORMAL[0] * BALL_R, BOUNCE[1] - NORMAL[1] * BALL_R)
    centre = (face[0] - NORMAL[0] * PLATE_T / 2.0,
              face[1] - NORMAL[1] * PLATE_T / 2.0)
    plate = sb.cube("Plate", (PLATE_L, PLATE_T, PLATE_H),
                    (centre[0], centre[1], PLATE_H / 2.0), sb.COUNTERPART)
    plate.rotation_euler = (0.0, 0.0, math.pi / 4.0)
    # Anchors, so "does the plate move" has a visible answer.
    for s in (-1.0, 1.0):
        sb.cube("PlateAnchor_%d" % int(s), (0.5, 0.5, 0.5),
                (centre[0] + s * 1.1 / math.sqrt(2.0),
                 centre[1] + s * 1.1 / math.sqrt(2.0), 0.25),
                sb.COUNTERPART_DARK)

    # The barrier: this is what makes the bank shot the ONLY route.
    sb.cube("Barrier", (0.3, BARRIER_Y1 - BARRIER_Y0, 1.5),
            (BARRIER_X, (BARRIER_Y0 + BARRIER_Y1) / 2.0, 0.75), sb.SCENERY)

    # Firing point marker - scenery.
    sb.cube("Launcher", (0.9, 0.9, 0.7), (X0 - 0.7, 0.0, 0.35), sb.SCENERY)

    # The target post, amber: a third named object, neither primary nor the
    # body the primary is measured against.
    post = sb.cylinder("TargetPost", POST_R, POST_H,
                       (TARGET[0], TARGET[1], POST_H / 2.0), sb.THIRD,
                       verts=24)
    hinge = (TARGET[0], TARGET[1] + POST_R, 0.0)
    for f in ALL_FRAMES:
        th = post_angle(sb.t_of(f))
        post.location = sb.rotate_about(hinge, (TARGET[0], TARGET[1],
                                                POST_H / 2.0), -th, axis='X')
        post.rotation_euler = (-th, 0.0, 0.0)
        post.keyframe_insert(data_path="location", frame=f)
        post.keyframe_insert(data_path="rotation_euler", frame=f)
    sb.linearize(post)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    # High angle: both legs of the bank lie in the horizontal plane, so a
    # near-overhead view is the only one that shows the 90 degree turn honestly.
    sb.add_camera((-1.5, -11.0, 14.0), (-1.0, 1.8, 0.2), lens=35.0)

    return {"Ball": ball, "Plate": plate, "TargetPost": post}


VQA = {'meta_info': {'scene_id': '059',
                   'category': 'Momentum & Collisions',
                   'title': 'The Ricochet',
                   'setup': 'A blue ball is rolled at an orange plate angled at 45 degrees '
                            'and banks off it to strike an amber target post. A grey '
                            'barrier blocks the direct line from the launcher to the post.',
                   'physics_principle': 'Reflection about the surface normal (angle in = '
                                        'angle out)'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the angled plate were removed, would the ball still '
                                'reach the target post?',
                    'answer': 'No.',
                    'rationale': 'With nothing to turn it, the ball would carry straight '
                                 "on past the post's line, and the barrier blocks the only "
                                 'direct route from the launcher to the post.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the ball change direction before or after it reaches '
                                'the plate?',
                    'answer': 'After - the turn happens at the plate.',
                    'rationale': 'It travels in a straight line the whole way in, turns '
                                 'only at the moment of contact, and then travels in a '
                                 'straight line out.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'What force turns the ball?',
                    'answer': 'The normal force of the angled plate.',
                    'rationale': 'A smooth surface can only push perpendicular to itself. '
                                 'That impulse reverses the perpendicular part of the '
                                 'velocity and leaves the parallel part alone.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the plate move when the ball strikes it?',
                    'answer': 'No.',
                    'rationale': 'It is anchored to the ground, so the impulse passes '
                                 'through it into the floor rather than accelerating it.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Is the ball visible continuously, including at the '
                                'instant it turns?',
                    'answer': 'Yes.',
                    'rationale': 'The overhead framing keeps both legs of the path and the '
                                 'contact point in view; the ball is never occluded by the '
                                 'plate or the barrier.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': "What is the angle between the ball's incoming path and "
                                'its outgoing path?',
                    'answer': '90 degrees.',
                    'rationale': 'The plate sits at 45 degrees to the incoming path, and '
                                 'reflection doubles that angle, so an approach along +X '
                                 'leaves along +Y.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'From a single frame taken before the bounce, could you '
                                'predict where the ball will end up?',
                    'answer': "Not without knowing the plate's angle.",
                    'rationale': 'The incoming path alone is consistent with any outgoing '
                                 "direction. The plate's orientation is the missing "
                                 'variable, and it is what fixes the answer.',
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
            "title": "The Ricochet",
            "primary_object": "Ball",
            "plate_angle_deg": 45.0,
            "speed_in_mps": V_IN,
            "speed_out_mps": round(V_OUT, 4),
            "restitution": E_PLATE,
            "incoming_direction": "+X",
            "outgoing_direction": "+Y",
            "path_turn_deg": 90.0,
            "bounce_frame": round(1 + T_BOUNCE * sb.FPS, 2),
            "strike_frame": round(1 + T_STRIKE * sb.FPS, 2),
            "target_hit": True,
            "direct_line_blocked": True,
            "plate_moves": False,
            "replaces": "a misfiled Tetherball scene that declared SCENE_ID 060",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
