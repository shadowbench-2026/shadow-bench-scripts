"""
Scene 040 - The Gyroscope
=========================
Two identical tops start tilted at the same angle. One is spinning; the other is
not. The spinning one holds its tilt and walks its axis slowly around the
vertical. The still one falls over.

Physics: gravity applies the same torque to both, but a torque changes ANGULAR
MOMENTUM, not orientation directly.

    still top   L ~ 0, so the torque tips it straight over:
                th'' = (3g/2H) sin(th)
    spinning top L is large and along its own axis; the torque is perpendicular
                to L, so it steers L sideways instead of down. The axis sweeps
                a cone at
                    Omega = m*g*r / (I*w)
                while the tilt angle stays put.

That is precession, and it is why the spinning top does not fall (Q2) yet is not
static either (Q4) - it is turning steadily about the vertical the whole time.

The two tops are otherwise identical, so spin is the only variable (Q3).

Run: blender --background --python scene40.py
"""

import bpy
import os
import sys
import math
from mathutils import Vector, Quaternion

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "040"
SCENE_NAME = "Scene_040_TheGyroscope"

# --- Physics parameters -------------------------------------------------------
TILT = math.radians(26.0)
TOP_H = 2.4               # axle length
DISC_R = 0.75
DISC_T = 0.22

# Spin is kept visually resolvable rather than physically dramatic: at 24 fps a
# realistic 40 rad/s advances 1.7 rad per frame and strobes into visual noise,
# so the marker would read as random rather than as spin.
SPIN = 6.0                # rad/s about its own axis
PRECESS = 1.5             # rad/s about the vertical

SPIN_X = -2.6             # the spinning top (primary)
STILL_X = 2.6             # the still top (counterpart)

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def fall_angle(t):
    """The non-spinning top: a rod tipping about its foot."""
    th, _ = sb.integrate(
        lambda _t, y: (y[1], (3.0 * sb.G / (2.0 * TOP_H)) * math.sin(y[0])),
        (TILT, 0.0), t)
    return min(th, math.pi / 2.0)


def spin_axis(t):
    """Unit axis of the precessing top: constant tilt, azimuth advancing."""
    az = PRECESS * t
    return (math.sin(TILT) * math.cos(az),
            math.sin(TILT) * math.sin(az),
            math.cos(TILT))


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # --- The spinning top: precesses, tilt never changes ---------------------
    foot_a = (SPIN_X, 0.0, 0.0)
    axle_a = sb.cylinder("SpinAxle", 0.1, 1.0, (0, 0, 0), sb.SCENERY, verts=12)
    sb.anim_segment(
        axle_a, ALL_FRAMES, lambda f: foot_a,
        lambda f: tuple(foot_a[i] + spin_axis(sb.t_of(f))[i] * TOP_H
                        for i in range(3)), unit_length=1.0)

    disc_a = sb.cylinder("SpinningTop", DISC_R, DISC_T, (0, 0, 0), sb.PRIMARY,
                         verts=40)
    # A marker peg makes the fast spin visible; without it a uniform disc of
    # one colour shows no rotation at all.
    peg_a = sb.cube("SpinMarker", (0.12, DISC_R * 0.9, DISC_T + 0.06),
                    (0, 0, 0), sb.SCENERY)

    for f in ALL_FRAMES:
        t = sb.t_of(f)
        ax = spin_axis(t)
        centre = tuple(foot_a[i] + ax[i] * TOP_H * 0.78 for i in range(3))
        # Orientation = align local Z to the tilted axis, THEN spin about that
        # same local Z. Composing in this order is what makes the disc spin
        # about its own axle rather than about the world vertical.
        aim = Vector(ax).to_track_quat('Z', 'Y')
        rot = (aim @ Quaternion((0.0, 0.0, 1.0), SPIN * t)).to_euler()
        for obj in (disc_a, peg_a):
            obj.location = centre
            obj.rotation_euler = rot
            obj.keyframe_insert(data_path="location", frame=f)
            obj.keyframe_insert(data_path="rotation_euler", frame=f)
    sb.linearize(disc_a)
    sb.linearize(peg_a)

    # --- The still top: same geometry, no spin, so it topples ---------------
    foot_b = (STILL_X, 0.0, 0.0)
    axle_b = sb.cylinder("StillAxle", 0.1, 1.0, (0, 0, 0), sb.SCENERY, verts=12)

    def still_tip(f):
        th = fall_angle(sb.t_of(f))
        return (foot_b[0] + TOP_H * math.sin(th), 0.0, foot_b[2]
                + TOP_H * math.cos(th))

    sb.anim_segment(axle_b, ALL_FRAMES, lambda f: foot_b, still_tip,
                    unit_length=1.0)

    disc_b = sb.cylinder("StillTop", DISC_R, DISC_T, (0, 0, 0),
                         sb.COUNTERPART, verts=40)
    for f in ALL_FRAMES:
        th = fall_angle(sb.t_of(f))
        centre = (foot_b[0] + TOP_H * 0.78 * math.sin(th), 0.0,
                  foot_b[2] + TOP_H * 0.78 * math.cos(th))
        disc_b.location = centre
        disc_b.rotation_euler = (0.0, th, 0.0)
        disc_b.keyframe_insert(data_path="location", frame=f)
        disc_b.keyframe_insert(data_path="rotation_euler", frame=f)
    sb.linearize(disc_b)

    sb.add_camera((0.0, -12.0, 5.0), (0.0, 0.0, 1.5), lens=40.0)

    return {"SpinningTop": disc_a, "StillTop": disc_b}


VQA = {'meta_info': {'scene_id': '040',
                   'category': 'Angular Momentum',
                   'title': 'The Gyroscope',
                   'setup': 'Two tops are tilted. The blue one spins rapidly; the orange '
                            'one is stationary.',
                   'physics_principle': 'Gyroscopic Precession / Conservation of Angular '
                                        'Momentum'},
     'questions': [{'id': 'Q1',
                    'capability': 'Temporal Reasoning',
                    'question': 'Which top falls over?',
                    'answer': 'The orange one.',
                    'rationale': 'It has no angular momentum to counteract the '
                                 'gravitational torque.',
                    'capability_source': 'Prediction'},
                   {'id': 'Q2',
                    'capability': 'Latent Variable Inference',
                    'question': 'Why does the blue top stay up?',
                    'answer': 'The spin (angular momentum) stabilizes it via precession.',
                    'rationale': 'Conservation of angular momentum converts the torque '
                                 'from gravity into horizontal precession.',
                    'capability_source': 'Causal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'What is the difference between the two objects?',
                    'answer': 'The blue one is spinning; the orange one is not.',
                    'rationale': 'This initial state is the sole determinant of their '
                                 'divergent behaviors.',
                    'capability_source': 'Comparison'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Is the blue top perfectly stationary?',
                    'answer': 'No, it precesses (slowly rotates around the vertical axis).',
                    'rationale': 'Real physics simulation of gyroscopic effect.',
                    'capability_source': 'Physical Stability'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    t_end = sb.t_of(END_FRAME)
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "The Gyroscope",
            "primary_object": "SpinningTop",
            "initial_tilt_deg": round(math.degrees(TILT), 2),
            "spin_rate_rad_s": SPIN,
            "precession_rate_rad_s": PRECESS,
            "precession_turns": round(PRECESS * t_end / (2 * math.pi), 4),
            "spinning_top_tilt_constant": True,
            "still_top_final_tilt_deg": round(math.degrees(fall_angle(t_end)), 2),
            "only_difference": "spin",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
