"""
Scene 017 - The Intercept
=========================
A gun fires at a target moving at CONSTANT velocity, leading it correctly. The
shot connects.

This is the control case for scene 18, which runs the identical setup with an
accelerating target and misses. Keeping the two geometrically matched is what
makes the pair diagnostic: the only difference is whether the target's velocity
is constant.

Solving the lead is a closed-form problem. For a chosen flight time T the target
will be at x_t(T) = x0 + v*T, so the launch velocity is fixed by

    vx = (x_t(T) - x_gun) / T
    vy = (y_t    - y_gun) / T
    vz = ((z_t - z_gun) + g*T^2/2) / T

The impact is a perfectly inelastic capture: the projectile buries itself in the
target and the merged body leaves on the combined-momentum velocity,
    v = (m_p*v_p + m_t*v_t) / (m_p + m_t)
and then falls as a single projectile.

NOTE: scene17.py originally held a duplicate of scene 18 (it declared
SCENE_ID "018" and carried no VQA), so "The Intercept" did not exist. This scene
and its VQA are authored fresh, in the same seven-capability structure as its
neighbours.

Run: blender --background --python scene17.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "017"
SCENE_NAME = "Scene_017_TheIntercept"

# --- Physics parameters -------------------------------------------------------
V_TARGET = 6.0            # constant, +X
TARGET_X0 = -14.0
TARGET_Y = 0.0
TARGET_SIZE = 1.1
TARGET_Z = 1.0
M_TARGET = 4.0

GUN = (-4.0, -14.0, 1.2)
PROJ_R = 0.32
M_PROJ = 1.0

T_FLIGHT = 1.5            # chosen; the lead is then solved, not guessed
T_IMPACT = T_FLIGHT

END_FRAME = 56
ALL_FRAMES = range(1, END_FRAME + 1)

# --- Solve the lead -----------------------------------------------------------
_AIM_X = TARGET_X0 + V_TARGET * T_FLIGHT          # where the target WILL be
V_PROJ = (
    (_AIM_X - GUN[0]) / T_FLIGHT,
    (TARGET_Y - GUN[1]) / T_FLIGHT,
    ((TARGET_Z - GUN[2]) + 0.5 * sb.G * T_FLIGHT ** 2) / T_FLIGHT,
)

# Velocity of the merged body immediately after capture.
_VP_AT_HIT = (V_PROJ[0], V_PROJ[1], V_PROJ[2] - sb.G * T_FLIGHT)
_M = M_PROJ + M_TARGET
V_MERGED = (
    (M_PROJ * _VP_AT_HIT[0] + M_TARGET * V_TARGET) / _M,
    (M_PROJ * _VP_AT_HIT[1] + M_TARGET * 0.0) / _M,
    (M_PROJ * _VP_AT_HIT[2] + M_TARGET * 0.0) / _M,
)
IMPACT_POINT = (_AIM_X, TARGET_Y, TARGET_Z)


def target_pos(frame):
    t = sb.t_of(frame)
    if t <= T_IMPACT:
        return (TARGET_X0 + V_TARGET * t, TARGET_Y, TARGET_Z)
    return sb.ballistic(IMPACT_POINT, V_MERGED, t - T_IMPACT,
                        ground_z=TARGET_SIZE / 2.0, restitution=0.2, mu=0.7)


def proj_pos(frame):
    t = sb.t_of(frame)
    if t <= T_IMPACT:
        return sb.ballistic(GUN, V_PROJ, t)
    # Captured: rides inside the target from here on.
    tp = target_pos(frame)
    return (tp[0], tp[1], tp[2] + 0.1)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    # Gun emplacement - scenery, not a participant in the questions.
    sb.cube("GunMount", (1.2, 1.2, 1.0), (GUN[0], GUN[1], 0.5), sb.SCENERY)

    # Range markers along the target's track.
    for i, x in enumerate(range(-16, 13, 4)):
        sb.cube("Marker_%d" % i, (0.16, 0.8, 0.05), (float(x), 3.2, 0.025),
                sb.SCENERY)

    target = sb.cube("Target", (TARGET_SIZE,) * 3,
                     (TARGET_X0, TARGET_Y, TARGET_Z), sb.COUNTERPART)
    sb.anim_location(target, ALL_FRAMES, target_pos)

    proj = sb.sphere("Projectile", PROJ_R, GUN, sb.PRIMARY)
    sb.anim_location(proj, ALL_FRAMES, proj_pos)

    sb.add_camera((-2.0, -24.0, 11.0), (-2.0, -2.0, 1.4), lens=40.0)

    return {"Projectile": proj, "Target": target}


VQA = {'meta_info': {'scene_id': '017',
                   'category': 'Dynamics & Collisions',
                   'title': 'The Intercept',
                   'setup': 'An orange target moves at a constant 6 m/s. A blue projectile '
                            'is fired with the lead angle solved for that constant '
                            'velocity, and it connects.',
                   'physics_principle': 'Predictive Aiming under Constant Velocity'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the target had accelerated after the shot was fired, '
                                'would the projectile still have hit?',
                    'answer': 'No, it would pass behind.',
                    'rationale': 'The lead was computed from a constant velocity. Any '
                                 'acceleration puts the target further downrange than '
                                 'predicted, and the projectile cannot steer to correct.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': "Does the projectile reach the target's position before, "
                                'after, or exactly as the target arrives?',
                    'answer': 'Exactly as the target arrives.',
                    'rationale': 'That coincidence in space and time is what an intercept '
                                 'is; the flight time and the lead distance were solved '
                                 'together.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Was the gun aimed directly at the target, or ahead of it?',
                    'answer': 'Ahead of it.',
                    'rationale': "The projectile's flight has a non-zero travel time, so "
                                 'the aim point must be where the target will be, not '
                                 'where it was.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the projectile curve sideways in flight to track the '
                                'target?',
                    'answer': 'No.',
                    'rationale': 'It follows a plain ballistic parabola. The only '
                                 'acceleration acting on it is gravity, which is purely '
                                 'vertical.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Is the projectile still present after the impact?',
                    'answer': 'Yes, it is embedded in the target.',
                    'rationale': 'The capture is perfectly inelastic; the two move '
                                 'together afterwards rather than either object vanishing.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': "In the target's own frame, what path does the projectile "
                                'appear to take before impact?',
                    'answer': 'A straight line closing directly on it.',
                    'rationale': 'Relative to a constant-velocity frame the projectile has '
                                 'constant horizontal velocity, so the closing path is '
                                 'straight in that frame.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': "After the impact, can the target's original mass be "
                                'determined from the video alone?',
                    'answer': 'Only the mass ratio, not the absolute mass.',
                    'rationale': 'The post-impact velocity fixes the ratio m_p : m_t '
                                 'through momentum conservation, but no visual cue gives '
                                 'an absolute scale in kilograms.',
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
            "title": "The Intercept",
            "primary_object": "Projectile",
            "target_velocity_mps": V_TARGET,
            "target_acceleration_mps2": 0.0,
            "flight_time_s": T_FLIGHT,
            "impact_frame": round(1 + T_IMPACT * sb.FPS, 2),
            "aim_point_x_m": round(_AIM_X, 4),
            "launch_velocity_mps": [round(v, 4) for v in V_PROJ],
            "outcome": "hit",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
