"""
Scene 028 - Roll vs. Slide
==========================
A sphere and a cube are released together at the top of a 30 degree ramp. The
sphere rolls, the cube slides against friction, and the sphere wins - decisively
and for a reason that is not "spheres are faster".

Physics:

    sphere, rolling without slipping (I = 2/5 m r^2):
        a = g sin(th) / (1 + I/(m r^2)) = (5/7) g sin(th) = 3.504 m/s^2
    cube, sliding with kinetic friction mu = 0.35:
        a = g (sin th - mu cos th)                       = 1.930 m/s^2

Both figures are mass-independent, which is why the comparison is about the
MODE of motion and not about weight.

Static friction on the rolling sphere does no work - the contact point is
instantaneously at rest - so the sphere converts all its lost height into
kinetic energy. The cube's kinetic friction dissipates a fraction of that as
heat on every metre. Remove friction entirely (Q1) and the rolling torque
vanishes too: both then slide at g sin(th) and tie.

This scene is the one legitimate case in the set of two primary objects, so it
uses PRIMARY and PRIMARY_ALT rather than inventing a third role.

Run: blender --background --python scene28.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "028"
SCENE_NAME = "Scene_028_RollVsSlide"

# --- Physics parameters -------------------------------------------------------
RAMP_DEG = 30.0
RAMP_TH = math.radians(RAMP_DEG)
RAMP_LEN = 6.0
MU_KINETIC = 0.35         # cube on ramp and on the flat
MU_ROLL = 0.02            # rolling resistance for the sphere on the flat

A_SPHERE = (5.0 / 7.0) * sb.G * math.sin(RAMP_TH)
A_CUBE = sb.G * (math.sin(RAMP_TH) - MU_KINETIC * math.cos(RAMP_TH))

SPHERE_R = 0.45
CUBE_S = 0.9

# Ramp runs downhill toward +X, bottom landing exactly on the ground.
TOP = (-7.0, 0.0, RAMP_LEN * math.sin(RAMP_TH))
DOWN = (math.cos(RAMP_TH), 0.0, -math.sin(RAMP_TH))
NORMAL = (math.sin(RAMP_TH), 0.0, math.cos(RAMP_TH))
BOTTOM = (TOP[0] + DOWN[0] * RAMP_LEN, 0.0, TOP[2] + DOWN[2] * RAMP_LEN)

T_SPHERE_END = math.sqrt(2.0 * RAMP_LEN / A_SPHERE)
T_CUBE_END = math.sqrt(2.0 * RAMP_LEN / A_CUBE)

END_FRAME = 76
ALL_FRAMES = range(1, END_FRAME + 1)

SPHERE_Y = -1.3
CUBE_Y = 1.3


def _on_ramp(s, half, y):
    """World position of a body whose contact point is s metres down the ramp."""
    return (TOP[0] + DOWN[0] * s + NORMAL[0] * half, y,
            TOP[2] + DOWN[2] * s + NORMAL[2] * half)


def _body_pos(t, accel, t_ramp_end, half, y, mu_flat):
    if t <= t_ramp_end:
        return _on_ramp(0.5 * accel * t * t, half, y), RAMP_TH
    # On the flat: carry the exit speed, decelerate under the flat friction.
    v_exit = accel * t_ramp_end
    dt = t - t_ramp_end
    decel = mu_flat * sb.G
    t_stop = v_exit / decel if decel > 0 else 1e9
    dt_eff = min(dt, t_stop)
    d = v_exit * dt_eff - 0.5 * decel * dt_eff * dt_eff
    return (BOTTOM[0] + d + half * 0.0, y, half), 0.0


def sphere_state(frame):
    return _body_pos(sb.t_of(frame), A_SPHERE, T_SPHERE_END, SPHERE_R,
                     SPHERE_Y, MU_ROLL)


def cube_state(frame):
    return _body_pos(sb.t_of(frame), A_CUBE, T_CUBE_END, CUBE_S / 2.0,
                     CUBE_Y, MU_KINETIC)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    # The ramp: a shadow receiver, so light and desaturated.
    ramp = sb.cube("Ramp", (RAMP_LEN + 1.2, 4.4, 0.24),
                   ((TOP[0] + BOTTOM[0]) / 2.0, 0.0,
                    (TOP[2] + BOTTOM[2]) / 2.0 - 0.12 * math.cos(RAMP_TH)),
                   sb.SURFACE)
    ramp.rotation_euler = (0.0, RAMP_TH, 0.0)

    # Buttress under the high end - scenery.
    sb.cube("RampSupport", (0.6, 4.0, TOP[2]),
            (TOP[0] - 0.3, 0.0, TOP[2] / 2.0), sb.SCENERY)

    for i, x in enumerate(range(-1, 14, 3)):
        sb.cube("Tick_%d" % i, (0.12, 4.0, 0.04), (float(x), 0.0, 0.02),
                sb.SCENERY)

    sphere = sb.sphere("Sphere", SPHERE_R, sphere_state(1)[0], sb.PRIMARY)
    sb.anim_location(sphere, ALL_FRAMES, lambda f: sphere_state(f)[0])

    # COUNTERPART, not PRIMARY_ALT. This scene exists to contrast a body that
    # ROLLS with one that SLIDES, and the two were painted two near-identical
    # blues - the same fault that made scene 170's feather and rock, and
    # scene 176's heavy and light cubes, indistinguishable. The contrast is
    # the whole content of the scene, so it gets the benchmark's contrast
    # pair: blue subject, orange counterpart.
    cube = sb.cube("Cube", (CUBE_S,) * 3, cube_state(1)[0], sb.COUNTERPART)
    for f in ALL_FRAMES:
        pos, tilt = cube_state(f)
        cube.location = pos
        cube.rotation_euler = (0.0, tilt, 0.0)
        cube.keyframe_insert(data_path="location", frame=f)
        cube.keyframe_insert(data_path="rotation_euler", frame=f)
    sb.linearize(cube)

    sb.add_camera((1.5, -17.0, 8.0), (1.5, 0.0, 1.2), lens=38.0)

    return {"Sphere": sphere, "Cube": cube}


VQA = {'meta_info': {'scene_id': '028',
                   'category': 'Motion Types',
                   'title': 'Roll vs. Slide',
                   'setup': 'A blue sphere and an orange cube are released on a '
                            'high-friction ramp.',
                   'physics_principle': 'Rolling vs Sliding Friction'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the ramp was frictionless, which would win?',
                    'answer': 'Tie (Slide).',
                    'rationale': 'Without friction, both slide at g*sin(theta).',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Which object reaches the bottom first?',
                    'answer': 'The Sphere.',
                    'rationale': 'Rolling is more efficient than sliding against friction.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Does the cube tumble?',
                    'answer': 'No.',
                    'rationale': 'It slides.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the sphere slide?',
                    'answer': 'No (it rolls).',
                    'rationale': 'Rotation is visible.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Are objects visible throughout?',
                    'answer': 'Yes.',
                    'rationale': 'Wide camera angle.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Which travels further?',
                    'answer': 'Sphere.',
                    'rationale': 'Faster acceleration.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Is the ramp steep?',
                    'answer': 'Yes.',
                    'rationale': 'Visible slope.',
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
            "title": "Roll vs. Slide",
            "primary_object": "Sphere",
            "second_primary_object": "Cube",
            "ramp_angle_deg": RAMP_DEG,
            "ramp_length_m": RAMP_LEN,
            "sphere_accel_mps2": round(A_SPHERE, 4),
            "cube_accel_mps2": round(A_CUBE, 4),
            "sphere_reaches_bottom_frame": round(1 + T_SPHERE_END * sb.FPS, 2),
            "cube_reaches_bottom_frame": round(1 + T_CUBE_END * sb.FPS, 2),
            "frictionless_accel_both_mps2": round(sb.G * math.sin(RAMP_TH), 4),
            "winner": "Sphere",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
