"""
Scene 018 - The Missed Intercept
================================
Geometrically identical to scene 17, with one change: the target ACCELERATES
after the shot is away. The gun still leads for a constant velocity, so the
projectile flies to where the target would have been and the target is no longer
there.

    predicted (used for aiming) : x = x0 + v*T
    actual                      : x = x0 + v*T + a*T^2/2

The gap at impact time is exactly a*T^2/2, and the projectile passes BEHIND by
that amount. An amber ghost marker is parked at the predicted point so the
prediction and the outcome are both visible in the same frame - that marker is
what makes Q1 checkable rather than a matter of opinion.

The projectile passes through the ghost marker exactly, because the ghost is
placed at the aim solution rather than eyeballed.

Run: blender --background --python scene18.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "018"
SCENE_NAME = "Scene_018_MissedIntercept"

# --- Physics parameters (matched to scene 17, plus acceleration) -------------
V_TARGET = 6.0
A_TARGET = 5.0            # the ingredient the aim solution does not know about
TARGET_X0 = -14.0
TARGET_Y = 0.0
TARGET_SIZE = 1.1
TARGET_Z = 1.0

GUN = (-4.0, -14.0, 1.2)
PROJ_R = 0.32

T_FLIGHT = 1.5
END_FRAME = 56
ALL_FRAMES = range(1, END_FRAME + 1)

# --- The (wrong) lead: solved as if the target held a constant velocity ------
_AIM_X = TARGET_X0 + V_TARGET * T_FLIGHT
V_PROJ = (
    (_AIM_X - GUN[0]) / T_FLIGHT,
    (TARGET_Y - GUN[1]) / T_FLIGHT,
    ((TARGET_Z - GUN[2]) + 0.5 * sb.G * T_FLIGHT ** 2) / T_FLIGHT,
)
_ACTUAL_X = TARGET_X0 + V_TARGET * T_FLIGHT + 0.5 * A_TARGET * T_FLIGHT ** 2
MISS_DISTANCE = _ACTUAL_X - _AIM_X     # == a*T^2/2


def target_pos(frame):
    t = sb.t_of(frame)
    return (TARGET_X0 + V_TARGET * t + 0.5 * A_TARGET * t * t,
            TARGET_Y, TARGET_Z)


def proj_pos(frame):
    # No collision occurs, so this is one clean ballistic arc throughout.
    return sb.ballistic(GUN, V_PROJ, sb.t_of(frame),
                        ground_z=PROJ_R, restitution=0.3, mu=0.6)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=400.0)

    sb.cube("GunMount", (1.2, 1.2, 1.0), (GUN[0], GUN[1], 0.5), sb.SCENERY)

    for i, x in enumerate(range(-16, 25, 4)):
        sb.cube("Marker_%d" % i, (0.16, 0.8, 0.05), (float(x), 3.2, 0.025),
                sb.SCENERY)

    # The prediction, made visible. Amber = a third referenced object.
    sb.cube("GhostAimPoint", (TARGET_SIZE * 0.55,) * 3,
            (_AIM_X, TARGET_Y, TARGET_Z), sb.THIRD)
    sb.cube("GhostPost", (0.1, 0.1, TARGET_Z),
            (_AIM_X, TARGET_Y, TARGET_Z / 2.0), sb.THIRD)

    target = sb.cube("Target", (TARGET_SIZE,) * 3,
                     (TARGET_X0, TARGET_Y, TARGET_Z), sb.COUNTERPART)
    sb.anim_location(target, ALL_FRAMES, target_pos)

    proj = sb.sphere("Projectile", PROJ_R, GUN, sb.PRIMARY)
    sb.anim_location(proj, ALL_FRAMES, proj_pos)

    sb.add_camera((0.0, -26.0, 12.0), (0.0, -2.0, 1.4), lens=38.0)

    return {"Projectile": proj, "Target": target}


VQA = {'meta_info': {'scene_id': '018',
                   'category': 'Dynamics & Collisions',
                   'title': 'The Missed Intercept',
                   'setup': 'An orange target accelerates rightward. A blue projectile is '
                            "aimed at the target's projected position based on its initial "
                            'velocity.',
                   'physics_principle': 'Prediction Failure (Acceleration vs Constant '
                                        'Velocity)'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the target had moved at a constant speed, would the '
                                'projectile have hit it?',
                    'answer': 'Yes.',
                    'rationale': "The projectile passes exactly through the 'ghost' point "
                                 'where the target would have been without acceleration.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the projectile pass in front of or behind the '
                                'target?',
                    'answer': 'Behind.',
                    'rationale': 'The target accelerated, moving further ahead than '
                                 'predicted. The projectile passes through the space the '
                                 'target has already vacated.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Did the target accelerate or decelerate during the '
                                'sequence?',
                    'answer': 'Accelerate.',
                    'rationale': 'It covered significantly more ground than the linear '
                                 'prediction implies, outrunning the intercept.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the projectile curve mid-air?',
                    'answer': 'No (except for gravity).',
                    'rationale': 'It follows a standard ballistic parabola; it does not '
                                 'steer to correct the aim.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Is the target visible during the missed intercept?',
                    'answer': 'Yes.',
                    'rationale': 'The camera captures both the speeding target and the '
                                 'lagging projectile.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': "From the target's perspective, does the projectile appear "
                                'to be moving backwards?',
                    'answer': 'Yes (relative x-motion).',
                    'rationale': "Since the target's x-velocity exceeds the projectile's "
                                 'x-velocity component, the projectile falls behind.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Could the shooter have hit the target if they knew about '
                                'the acceleration?',
                    'answer': 'Yes.',
                    'rationale': 'They would have needed to aim further ahead (lead the '
                                 'target more).',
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
            "title": "The Missed Intercept",
            "primary_object": "Projectile",
            "target_velocity_mps": V_TARGET,
            "target_acceleration_mps2": A_TARGET,
            "flight_time_s": T_FLIGHT,
            "aim_point_x_m": round(_AIM_X, 4),
            "target_actual_x_at_flight_end_m": round(_ACTUAL_X, 4),
            "miss_distance_m": round(MISS_DISTANCE, 4),
            "miss_formula": "a*T^2/2",
            "outcome": "miss (passes behind)",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
