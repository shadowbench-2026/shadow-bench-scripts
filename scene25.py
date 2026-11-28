"""
Scene 025 - The Cup
===================
A ball rolls into a C-shaped enclosure - back wall and two side walls, open only
on the -X side it entered from. It strikes the back wall, rebounds weakly, and
friction bleeds off what is left. It ends at rest inside the cup.

Physics: the walls are constraints, not brakes. They reverse the ball's
direction without removing much energy on their own; what actually stops the
ball is rolling friction between bounces. The two act together:

    wall contact : v -> -e*v        (e = 0.3, strongly inelastic)
    between      : dv/dt = -mu*g    (mu = 0.12)

Because e is well below 1, the ball cannot climb back out through the opening
it came in by - that combination of "not trapped geometrically on the -X side"
but "trapped energetically" is what Q4 is asking about.

The 1-D motion is integrated in closed form between events, so each wall contact
lands at an exact time rather than a stepped approximation.

Run: blender --background --python scene25.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "025"
SCENE_NAME = "Scene_025_TheCup"

# --- Physics parameters -------------------------------------------------------
V0 = 5.5
BALL_R = 0.42
MU = 0.12          # low enough that the ball actually reaches the cup
E_WALL = 0.30

X0 = -7.0
CUP_X = 1.6               # inner face of the back wall
CUP_W = 2.8               # inner width (Y)
WALL_T = 0.28
WALL_H = 1.25

X_MAX = CUP_X - BALL_R    # ball centre when touching the back wall
BALL_Z = BALL_R

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def _solve_x(t):
    """
    Exact 1-D position under constant friction with inelastic wall bounces.

    Advances event to event: each leg is a closed-form constant-deceleration
    slide, ended either by running out of time, stopping, or reaching the wall.
    """
    x = X0
    v = V0
    remaining = t
    decel = MU * sb.G
    guard = 0
    while remaining > 1e-9 and guard < 64:
        guard += 1
        speed = abs(v)
        if speed < 1e-6:
            return x
        direction = 1.0 if v > 0 else -1.0
        t_stop = speed / decel

        # Time to reach the back wall on this leg, if it happens at all.
        t_wall = None
        if direction > 0:
            gap = X_MAX - x
            disc = speed * speed - 2.0 * decel * gap
            if gap >= 0 and disc >= 0:
                t_wall = (speed - math.sqrt(disc)) / decel

        t_leg = min(t_stop, remaining if t_wall is None else min(remaining, t_wall))
        if t_wall is not None and t_wall <= min(t_stop, remaining):
            x = X_MAX
            v = -E_WALL * (speed - decel * t_wall)
            remaining -= t_wall
            continue
        if t_stop <= remaining:
            x += direction * (speed * t_stop - 0.5 * decel * t_stop * t_stop)
            return x
        x += direction * (speed * t_leg - 0.5 * decel * t_leg * t_leg)
        return x
    return x


def ball_pos(frame):
    return (_solve_x(sb.t_of(frame)), 0.0, BALL_Z)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Approach lane: the shadow receiver the ball travels across.
    sb.cube("Lane", (14.0, CUP_W, 0.08), (-4.0, 0.0, 0.04), sb.SURFACE)

    # The cup: back wall plus two sides, open on -X.
    sb.cube("CupBack", (WALL_T, CUP_W + WALL_T * 2, WALL_H),
            (CUP_X + WALL_T / 2.0, 0.0, WALL_H / 2.0), sb.COUNTERPART)
    for y in (-(CUP_W + WALL_T) / 2.0, (CUP_W + WALL_T) / 2.0):
        sb.cube("CupSide_%d" % int(y * 100), (3.0, WALL_T, WALL_H),
                (CUP_X - 1.5 + WALL_T / 2.0, y, WALL_H / 2.0), sb.COUNTERPART)

    for i, x in enumerate(range(-10, 2, 2)):
        sb.cube("Tick_%d" % i, (0.12, 0.5, 0.04), (float(x), 2.4, 0.02),
                sb.SCENERY)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    # Raised angle so the inside of the cup stays visible over the walls (Q5).
    sb.add_camera((-2.0, -11.0, 8.5), (-1.5, 0.0, 0.5), lens=40.0)

    return {"Ball": ball}


VQA = {'meta_info': {'scene_id': '025',
                   'category': 'Constraints & Collisions',
                   'title': 'The Cup',
                   'setup': 'A ball rolls into a C-shaped enclosure.',
                   'physics_principle': 'Containment / Inelastic Collision'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the back wall was missing, would the ball stop?',
                    'answer': 'No.',
                    'rationale': 'It would roll straight through the gap.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the ball eventually stop?',
                    'answer': 'Yes.',
                    'rationale': 'It hits the back wall, bounces slightly, and energy is '
                                 'dissipated by friction/damping.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the collision perfectly elastic?',
                    'answer': 'No.',
                    'rationale': 'If it were perfectly elastic, the ball would bounce back '
                                 'all the way to the start. Instead, it stays in the cup.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Is the ball trapped?',
                    'answer': 'Yes (mostly).',
                    'rationale': 'It cannot move Forward, Left, or Right. It can only exit '
                                 'the way it came, but it has lost its momentum.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Can we see the ball when it stops?',
                    'answer': 'Yes.',
                    'rationale': 'The walls are low enough or the angle is high enough to '
                                 'see inside.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Which side is the opening on?',
                    'answer': 'The left side (negative X).',
                    'rationale': 'The ball enters from the left.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Could the ball roll out sideways?',
                    'answer': 'No.',
                    'rationale': 'The side walls block lateral movement.',
                    'capability_source': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    final_x = _solve_x(sb.t_of(END_FRAME))
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "The Cup",
            "primary_object": "Ball",
            "entry_speed_mps": V0,
            "mu_rolling": MU,
            "wall_restitution": E_WALL,
            "opening_side": "-X",
            "back_wall_inner_x_m": CUP_X,
            "final_x_m": round(final_x, 4),
            "comes_to_rest_inside_cup": bool(final_x > CUP_X - 3.0),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
