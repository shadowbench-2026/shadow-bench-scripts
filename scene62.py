"""scene62_fixed.py - reproduces the released ShadowBench images of scene 62.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene62.py with the library of that time.
`scene62.py` has changed since, and its render differs from the release by
3.4/255 on average at worst. This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene62.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
"""
Scene 062 - The Overhang: Instability
=====================================
Three books are stacked in a staircase over the edge of a table. The pile sticks
far out into space and yet stands, until a ball lands on the projecting tip and
the whole stack rotates off the edge.

Physics: a stack stands as long as its COMBINED centre of mass lies over the
support, no matter how far individual pieces overhang. Here the three centres
sit at x = -0.50, -0.15 and +0.25, so the stack's centre of mass is at

    com_x = -0.133 m      (behind the table edge at x = 0)

which is why it does not fall on its own (C1, C6, C9). Tipping it requires
first rotating the centre of mass THROUGH the vertical above the edge:

    barrier angle = atan(0.133 / 0.42) = 17.6 deg

The ball's impact supplies enough angular velocity to clear that barrier; past
it gravity takes over and drives the rotation, which is why the pile goes all at
once rather than book by book (C4). A light ball would not clear the barrier and
the stack would rock back (C7).

Past a separation angle the books are no longer supported by each other and each
falls on its own trajectory - including the bottom one, dragged off the table
(C5), because nothing glues them together (C8).

Run: blender --background --python scene62.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_common as sb

SCENE_ID = "062"
SCENE_NAME = "Scene_062_TheOverhang"

# --- Geometry -----------------------------------------------------------------
BOOK = (1.6, 1.1, 0.28)
TABLE_TOP = 2.0
EDGE = (0.0, 0.0, TABLE_TOP)
OFFSETS = (-0.50, -0.15, 0.25)      # bottom, middle, top
BOOK_COLOURS = None                 # assigned in build()

BALL_R = 0.34
BALL_DROP = 2.6
KICK = 1.6                          # rad/s handed to the stack on impact
SEP_ANGLE = math.radians(52.0)

COM_X = sum(OFFSETS) / len(OFFSETS)
STACK_H = len(OFFSETS) * BOOK[2]
COM_Z = STACK_H / 2.0
D_COM = math.hypot(COM_X, COM_Z)
BARRIER = math.atan2(-COM_X, COM_Z)

_M = float(len(OFFSETS))
I_EDGE = _M * (D_COM ** 2 + (BOOK[0] ** 2 + STACK_H ** 2) / 12.0)
K_TIP = _M * sb.G * D_COM / I_EDGE

TOP_TIP_X = OFFSETS[-1] + BOOK[0] / 2.0 - 0.2
TOP_Z = TABLE_TOP + STACK_H
T_HIT = math.sqrt(2.0 * BALL_DROP / sb.G)

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def stack_angle(t):
    if t <= T_HIT:
        return 0.0
    th, _ = sb.integrate(
        lambda _t, y: (y[1], K_TIP * math.sin(y[0] - BARRIER)),
        (0.0, KICK), t - T_HIT)
    return min(th, math.pi / 2.0)


def _contact(i, t):
    centre = (OFFSETS[i], 0.0, TABLE_TOP + BOOK[2] / 2.0 + i * BOOK[2])
    return sb.rotate_about(EDGE, centre, stack_angle(t), axis='Y')


def _sep_time():
    step = 1.0 / (sb.FPS * 8)
    t = T_HIT
    while t < sb.t_of(END_FRAME):
        if stack_angle(t) >= SEP_ANGLE:
            return t
        t += step
    return sb.t_of(END_FRAME)


T_SEP = _sep_time()


def book_pos(i, frame):
    t = sb.t_of(frame)
    if t <= T_SEP:
        return _contact(i, t)
    p0 = _contact(i, T_SEP)
    v0 = sb.numeric_velocity(lambda tt, k=i: _contact(k, tt), T_SEP)
    return sb.ballistic(p0, v0, t - T_SEP, ground_z=BOOK[2] / 2.0,
                        restitution=0.15, mu=0.6)


def ball_pos(frame):
    t = sb.t_of(frame)
    start = (TOP_TIP_X, 0.0, TOP_Z + BALL_R + BALL_DROP)
    if t <= T_HIT:
        return (start[0], 0.0, start[2] - 0.5 * sb.G * t * t)
    p0 = (TOP_TIP_X, 0.0, TOP_Z + BALL_R)
    return sb.ballistic(p0, (1.2, 0.0, -1.0), t - T_HIT, ground_z=BALL_R,
                        restitution=0.2, mu=0.5)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Table - scenery. Its top edge at x = 0 is the pivot everything turns on.
    sb.cube("TableTop", (5.0, 2.4, 0.2), (-2.5, 0.0, TABLE_TOP - 0.1),
            sb.SURFACE)
    for x in (-4.6, -0.5):
        for y in (-0.9, 0.9):
            sb.cube("TableLeg_%d_%d" % (int(x * 10), int(y * 10)),
                    (0.24, 0.24, TABLE_TOP - 0.2),
                    (x, y, (TABLE_TOP - 0.2) / 2.0), sb.SCENERY)

    colours = (sb.PRIMARY, sb.FOURTH, sb.THIRD)   # bottom, middle, top
    books = []
    for i in range(len(OFFSETS)):
        b = sb.cube("Book_%d" % i, BOOK, book_pos(i, 1), colours[i])
        for f in ALL_FRAMES:
            b.location = book_pos(i, f)
            b.rotation_euler = (0.0, min(stack_angle(sb.t_of(f)),
                                         SEP_ANGLE), 0.0)
            b.keyframe_insert(data_path="location", frame=f)
            b.keyframe_insert(data_path="rotation_euler", frame=f)
        sb.linearize(b)
        books.append(b)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.COUNTERPART)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    sb.add_camera((0.5, -11.0, 4.0), (0.0, 0.0, 1.6), lens=40.0)

    return {"BookBottom": books[0], "BookTop": books[-1], "Ball": ball}


VQA = {'meta_info': {'scene_id': '062', 'title': 'The Overhang: Instability'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Does the stack fall immediately at the start?',
                    'answer': 'No, it waits for the ball to hit.',
                    'rationale': 'The books are initially stable (deactivated) or '
                                 'balanced.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Where does the orange ball land?',
                    'answer': 'On the tip of the top amber book.',
                    'rationale': 'It is dropped at X=0.9, hitting the overhang.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'Which way does the stack tip?',
                    'answer': 'Forward (off the table edge).',
                    'rationale': 'The added weight shifts the center of mass past the '
                                 'table edge (X=0).',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Do the books slide apart or rotate together?',
                    'answer': 'They largely rotate together initially, then separate.',
                    'rationale': 'Friction holds them as a block until the angle becomes '
                                 'too steep.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Does the bottom blue book move?',
                    'answer': 'Yes, it gets dragged off the table.',
                    'rationale': 'The friction from the books above pulls it along as they '
                                 'tip.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': "Why didn't the stack fall before the ball hit?",
                    'answer': 'The combined center of mass was within the support base.',
                    'rationale': 'Static equilibrium conditions were met.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the ball was very light (like styrofoam), would the '
                                'stack fall?',
                    'answer': 'Likely no.',
                    'rationale': "A light object wouldn't provide enough torque to shift "
                                 'the CoM past the critical point.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Are the books glued together?',
                    'answer': 'No.',
                    'rationale': 'They separate as they tumble to the floor.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What physics principle allows stacks to overhang the '
                                'edge?',
                    'answer': 'Center of Mass location.',
                    'rationale': 'As long as the vertical projection of the CoM lies '
                                 'within the base, it is stable.',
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
            "title": "The Overhang: Instability",
            "primary_object": "Book stack",
            "book_count": len(OFFSETS),
            "book_offsets_m": list(OFFSETS),
            "table_edge_x_m": 0.0,
            "stack_com_x_m": round(COM_X, 4),
            "com_within_support": bool(COM_X < 0.0),
            "tipping_barrier_deg": round(math.degrees(BARRIER), 3),
            "impact_kick_rad_s": KICK,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "separation_frame": round(1 + T_SEP * sb.FPS, 2),
            "books_glued": False,
            "fall_direction": "forward, off the table edge (+X)",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
