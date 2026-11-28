"""
Scene 042 - Elastic Collision
=============================
A ball is rolled at a wall at an angle and bounces off it, keeping almost all of
its speed and mirroring its angle.

Physics: a frictionless wall can only push along its own NORMAL. The velocity
component parallel to the wall is untouched; only the perpendicular component
reverses, scaled by the restitution:

    v_perp -> -e * v_perp     (e = 0.92)
    v_para -> v_para          (unchanged)

With e near 1 the speed is nearly preserved (Q4) and the reflected angle nearly
matches the incident one (Q2) - the same law that governs light off a mirror,
for the same reason.

Give the wall friction and the parallel component would be dragged on too,
tilting the rebound and spinning the ball (Q7); that is exactly what scene 46
does deliberately.

The action is kept in the horizontal plane so both angles are measured in one
flat view and the ball's shadow tracks it the whole way.

Run: blender --background --python scene42.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "042"
SCENE_NAME = "Scene_042_ElasticCollision"

# --- Physics parameters -------------------------------------------------------
SPEED = 6.0
INCIDENCE = math.radians(38.0)     # from the wall normal
E_WALL = 0.92
MU_GROUND = 0.06                   # gentle roll, so speed is readable

BALL_R = 0.42
WALL_X = 4.0                       # wall face, normal along -X
WALL_T = 0.5
WALL_H = 1.6

START = (-6.5, -3.4, BALL_R)
VEL = (SPEED * math.cos(INCIDENCE), SPEED * math.sin(INCIDENCE), 0.0)

CONTACT_X = WALL_X - BALL_R
T_HIT = (CONTACT_X - START[0]) / VEL[0]

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def ball_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (START[0] + VEL[0] * t, START[1] + VEL[1] * t, BALL_R)
    hit = (CONTACT_X, START[1] + VEL[1] * T_HIT)
    # Normal component reverses and is damped; the parallel one carries on.
    vx, vy = -E_WALL * VEL[0], VEL[1]
    dt = t - T_HIT
    speed = math.hypot(vx, vy)
    decel = MU_GROUND * sb.G
    t_stop = speed / decel
    d = (speed * dt - 0.5 * decel * dt * dt) if dt < t_stop else \
        (0.5 * speed * t_stop)
    return (hit[0] + vx / speed * d, hit[1] + vy / speed * d, BALL_R)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # The wall is a static constraint, so it is hue-free scenery.
    sb.cube("Wall", (WALL_T, 14.0, WALL_H),
            (WALL_X + WALL_T / 2.0, 1.0, WALL_H / 2.0), sb.SCENERY)

    # Normal marker at the impact point, so incidence and reflection can be
    # compared against a drawn reference rather than estimated.
    hit_y = START[1] + VEL[1] * T_HIT
    sb.cube("NormalMark", (3.0, 0.09, 0.04), (WALL_X - 1.5, hit_y, 0.02),
            sb.THIRD)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    sb.add_camera((-1.0, -13.0, 13.0), (0.0, 1.0, 0.3), lens=38.0)

    return {"Ball": ball}


VQA = {'meta_info': {'scene_id': '042',
                   'category': 'Momentum & Energy',
                   'title': 'Elastic Collision',
                   'setup': 'A blue ball is thrown at a gray wall at an angle.',
                   'physics_principle': 'Elastic Collision / Reflection'},
     'questions': [{'id': 'Q1',
                    'capability': 'Temporal Reasoning',
                    'question': 'What happens after the ball hits the wall?',
                    'answer': 'It bounces off with nearly the same speed.',
                    'rationale': 'The collision is elastic (high restitution).',
                    'capability_source': 'Prediction'},
                   {'id': 'Q2',
                    'capability': 'Reference Frames',
                    'question': 'How does the angle of reflection compare to the angle of '
                                'incidence?',
                    'answer': 'They are approximately equal.',
                    'rationale': 'Standard law of reflection for elastic collisions.',
                    'capability_source': 'Geometric Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the ball made of soft clay or hard rubber?',
                    'answer': 'Hard rubber (or similar bouncy material).',
                    'rationale': 'A soft clay ball would stick or deform and lose energy '
                                 '(inelastic).',
                    'capability_source': 'Material Inference'},
                   {'id': 'Q4',
                    'capability': 'Latent Variable Inference',
                    'question': 'Does the ball lose significant energy?',
                    'answer': 'No.',
                    'rationale': 'It maintains its speed after the bounce.',
                    'capability_source': 'Energy Conservation'},
                   {'id': 'Q5',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the ball return to exactly where it started?',
                    'answer': 'No, it reflects at an angle.',
                    'rationale': 'It hit the wall diagonally, so it bounces diagonally '
                                 'away.',
                    'capability_source': 'Trajectory Analysis'},
                   {'id': 'Q6',
                    'capability': 'Latent Variable Inference',
                    'question': 'What causes the ball to change direction?',
                    'answer': 'The normal force from the wall.',
                    'rationale': 'The wall exerts an impulse perpendicular to its surface.',
                    'capability_source': 'Causal Reasoning'},
                   {'id': 'Q7',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the wall had friction, what would change?',
                    'answer': 'The ball might spin or bounce at a slightly different '
                              'angle/speed.',
                    'rationale': 'Friction would introduce a tangential force component.',
                    'capability_source': 'Counterfactual'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    out_angle = math.atan2(VEL[1], E_WALL * VEL[0])
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "Elastic Collision",
            "primary_object": "Ball",
            "incidence_deg": round(math.degrees(INCIDENCE), 3),
            "reflection_deg": round(math.degrees(out_angle), 3),
            "restitution": E_WALL,
            "speed_in_mps": SPEED,
            "speed_out_mps": round(math.hypot(E_WALL * VEL[0], VEL[1]), 4),
            "energy_retained_fraction": round(
                (E_WALL * VEL[0]) ** 2 + VEL[1] ** 2, 4) / SPEED ** 2,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "wall_has_friction": False,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
