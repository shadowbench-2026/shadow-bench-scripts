"""
Scene 046 - Glancing Blow
=========================
An off-centre strike between two equal balls. Neither continues along the
original line: they separate at an angle, and both pick up spin.

Physics: in an elastic collision the impulse acts along the LINE OF CENTRES at
contact, nowhere else. With an impact parameter b and equal radii, that line is
tilted by

    sin(phi) = b / (2r)

The target takes the whole component along that line and the striker keeps the
remainder:

    v_target  = (v . n) n
    v_striker = v - (v . n) n

For EQUAL masses those two are perpendicular - always, for any non-zero impact
parameter. That right angle is the signature of an equal-mass elastic glance and
is checkable straight off the rendered paths.

Spin comes from friction at the contact patch, which sits off the line of the
centres and so applies a torque (Q3). Each ball carries a contrasting band so
the rotation is actually visible (Q7) - a uniform sphere of one colour would
show none.

Run: blender --background --python scene46.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "046"
SCENE_NAME = "Scene_046_GlancingBlow"

# --- Physics parameters -------------------------------------------------------
BALL_R = 0.5
SPEED = 6.0
IMPACT_B = -0.55          # target sits on the -Y side, so the striker deflects +Y
MU = 0.08
SPIN_RATE = 5.0           # rad/s imparted by the off-centre contact

STRIKER_X0 = -8.0
TARGET = (0.0, IMPACT_B)

PHI = math.asin(IMPACT_B / (2.0 * BALL_R))
NORMAL = (math.cos(PHI), math.sin(PHI))

# Contact when the centres are 2r apart, with the striker running along y = 0.
_DX = math.sqrt(max(0.0, (2.0 * BALL_R) ** 2 - IMPACT_B ** 2))
CONTACT_X = TARGET[0] - _DX
T_HIT = (CONTACT_X - STRIKER_X0) / SPEED

_V_DOT_N = SPEED * NORMAL[0]
V_TARGET = (_V_DOT_N * NORMAL[0], _V_DOT_N * NORMAL[1])
V_STRIKER = (SPEED - V_TARGET[0], -V_TARGET[1])

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def _roll(start, vel, dt):
    speed = math.hypot(*vel)
    if speed < 1e-9:
        return start
    decel = MU * sb.G
    t_stop = speed / decel
    d = (speed * dt - 0.5 * decel * dt * dt) if dt < t_stop else \
        (0.5 * speed * t_stop)
    return (start[0] + vel[0] / speed * d, start[1] + vel[1] / speed * d)


def striker_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (STRIKER_X0 + SPEED * t, 0.0, BALL_R)
    p = _roll((CONTACT_X, 0.0), V_STRIKER, t - T_HIT)
    return (p[0], p[1], BALL_R)


def target_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (TARGET[0], TARGET[1], BALL_R)
    p = _roll(TARGET, V_TARGET, t - T_HIT)
    return (p[0], p[1], BALL_R)


def spin(frame, sense):
    t = sb.t_of(frame)
    return 0.0 if t <= T_HIT else sense * SPIN_RATE * (t - T_HIT)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    for i, x in enumerate(range(-9, 13, 3)):
        sb.cube("Tick_%d" % i, (0.09, 0.5, 0.03), (float(x), 4.2, 0.015),
                sb.SCENERY)

    def banded(name, colour, pos_fn, sense):
        ball = sb.sphere(name, BALL_R, pos_fn(1), colour)
        band = sb.cylinder(name + "_Band", BALL_R * 1.01, BALL_R * 0.42,
                           pos_fn(1), sb.SCENERY, verts=28)
        for f in ALL_FRAMES:
            p = pos_fn(f)
            a = spin(f, sense)
            ball.location = p
            ball.rotation_euler = (0.0, 0.0, a)
            band.location = p
            band.rotation_euler = (math.pi / 2.0, 0.0, a)
            for o in (ball, band):
                o.keyframe_insert(data_path="location", frame=f)
                o.keyframe_insert(data_path="rotation_euler", frame=f)
        sb.linearize(ball)
        sb.linearize(band)
        return ball

    striker = banded("Striker", sb.COUNTERPART, striker_pos, -1.0)
    target = banded("Target", sb.PRIMARY, target_pos, 1.0)

    sb.add_camera((0.5, -12.0, 12.0), (0.5, 0.0, 0.3), lens=38.0)

    return {"Target": target, "Striker": striker}


VQA = {'meta_info': {'scene_id': '046',
                   'category': 'Angular Momentum',
                   'title': 'Glancing Blow',
                   'setup': 'An orange striped ball hits a blue striped ball off-center.',
                   'physics_principle': 'Torque / Angular Momentum Transfer'},
     'questions': [{'id': 'Q1',
                    'capability': 'Temporal Reasoning',
                    'question': 'Do the balls move in a straight line after impact?',
                    'answer': 'No, they scatter at an angle.',
                    'rationale': 'An off-center collision transfers momentum in both X and '
                                 'Y directions.',
                    'capability_source': 'Prediction'},
                   {'id': 'Q2',
                    'capability': 'Object Permanence',
                    'question': 'What happens to the blue ball besides moving away?',
                    'answer': 'It starts spinning.',
                    'rationale': 'The stripes blur/rotate, indicating angular velocity.',
                    'capability_source': 'Visual Inference'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'What causes the spin?',
                    'answer': 'Friction during the off-center impact creates torque.',
                    'rationale': 'Without friction (perfectly smooth), the force would be '
                                 'radial and cause no spin.',
                    'capability_source': 'Causal Reasoning'},
                   {'id': 'Q4',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'How is this different from a head-on collision?',
                    'answer': 'Head-on collisions cause linear motion; glancing blows '
                              'induce rotation and scattering.',
                    'rationale': 'The impact vector does not pass through the center of '
                                 'mass.',
                    'capability_source': 'Comparison'},
                   {'id': 'Q5',
                    'capability': 'Latent Variable Inference',
                    'question': 'Are the balls perfectly frictionless?',
                    'answer': 'No.',
                    'rationale': 'If they were frictionless, they would slide off each '
                                 'other without starting to rotate.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q6',
                    'capability': 'Temporal Reasoning',
                    'question': 'Which way does the orange ball deflect?',
                    'answer': 'It deflects slightly upwards (relative to its path) away '
                              'from the blue ball.',
                    'rationale': 'Conservation of momentum perpendicular to the impact.',
                    'capability_source': 'Trajectory Analysis'},
                   {'id': 'Q7',
                    'capability': 'Object Permanence',
                    'question': 'How can you tell the balls are rotating?',
                    'answer': 'The striped patterns change orientation.',
                    'rationale': 'Texture tracking allows visualization of angular '
                                 'kinematics.',
                    'capability_source': 'Observational Skills'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    dot = V_STRIKER[0] * V_TARGET[0] + V_STRIKER[1] * V_TARGET[1]
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "Glancing Blow",
            "primary_object": "Target",
            "impact_parameter_m": IMPACT_B,
            "line_of_centres_deg": round(math.degrees(PHI), 3),
            "striker_v_after_mps": [round(v, 4) for v in V_STRIKER],
            "target_v_after_mps": [round(v, 4) for v in V_TARGET],
            "striker_deflection_deg": round(
                math.degrees(math.atan2(V_STRIKER[1], V_STRIKER[0])), 3),
            "target_deflection_deg": round(
                math.degrees(math.atan2(V_TARGET[1], V_TARGET[0])), 3),
            "separation_angle_deg": round(math.degrees(math.acos(
                sb.clamp(dot / (math.hypot(*V_STRIKER) * math.hypot(*V_TARGET)),
                         -1.0, 1.0))), 3),
            "equal_mass_right_angle": True,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "frictionless": False,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
