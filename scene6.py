"""
Scene 006 - The Elevator (Up)
=============================
An open-fronted elevator car accelerates upward at 3 m/s^2 from rest. At the
same instant (frame 1, when the car's velocity is still exactly zero) a ball is
released from its ceiling. The floor accelerates up to meet the falling ball, so
it strikes the floor much sooner than a 5.1 m drop normally takes.

Physics: in the car's frame the effective gravity is g' = g + a = 12.81 m/s^2.
    contact time = sqrt(2h / (g + a)) = 0.892 s
versus sqrt(2h/g) = 1.020 s if the car were standing still.

Releasing at t = 0 matters: the car starts from rest, so at that instant the
ball is simultaneously "released from the ceiling" and "released from rest in
the ground frame". A ground observer therefore sees it move only downward.

A static striped pole beside the shaft is the ground reference that makes the
car's acceleration measurable (the gaps it passes per frame keep growing).

Run: blender --background --python scene6.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "006"
SCENE_NAME = "Scene_006_ElevatorUp"

# --- Physics parameters -------------------------------------------------------
A_ELEVATOR = 3.0          # m/s^2 upward, from rest at t = 0
FLOOR_TOP = 0.2           # interior floor height at t = 0
CEIL_UNDER = 6.2          # interior ceiling height at t = 0
BALL_R = 0.45
BALL_Z0 = CEIL_UNDER - BALL_R

CAR_HALF_W = 2.0
SLAB_T = 0.2

END_FRAME = 48
ALL_FRAMES = range(1, END_FRAME + 1)

# Relative drop, and when the ball meets the rising floor.
_DROP = (BALL_Z0 - BALL_R) - FLOOR_TOP
T_CONTACT = math.sqrt(2.0 * _DROP / (sb.G + A_ELEVATOR)) if (_DROP > 0) else 0.0


def rise(t):
    """How far the car has travelled upward by time t."""
    return 0.5 * A_ELEVATOR * t * t


def ball_z(frame):
    t = sb.t_of(frame)
    if t <= T_CONTACT:
        return BALL_Z0 - 0.5 * sb.G * t * t
    # After impact the ball rides the floor upward.
    return FLOOR_TOP + rise(t) + BALL_R


def build():
    sb.reset()
    # Light enters through the car's open front (-Y) instead of the usual
    # -Y-facing azimuth. With the default the back wall shades the whole
    # interior and the ball casts no readable shadow at all; from here the ball
    # throws a clear shadow onto the back wall and the rising floor.
    # Low elevation on purpose: a high sun drops the ball's shadow onto the
    # floor where the car's own walls hide it. At 30 deg the shadow is thrown
    # back onto the interior wall, where it tracks the ball all the way down.
    sb.add_sun(elevation_deg=30.0, azimuth_deg=20.0)
    sb.add_ground(size=400.0)

    # --- Static ground reference ---------------------------------------------
    # Scenery: hue-free on purpose, so it reads as the reference frame rather
    # than competing with the objects the questions are about.
    pole = sb.cube("ReferencePole", (0.5, 0.5, 28.0), (-4.2, 0.6, 13.0),
                   sb.SCENERY_LIGHT)
    for z in range(0, 28, 3):
        sb.cube("PoleBand_%d" % z, (0.62, 0.62, 0.6), (-4.2, 0.6, float(z)),
                sb.SCENERY)

    # --- The elevator car: open front so the ball stays visible ---------------
    bpy.ops.object.empty_add(location=(0, 0, 0))
    car = bpy.context.active_object
    car.name = "ElevatorRig"

    floor = sb.cube("ElevatorFloor", (CAR_HALF_W * 2, CAR_HALF_W * 2, SLAB_T),
                    (0, 0, FLOOR_TOP - SLAB_T / 2.0), sb.COUNTERPART)
    ceiling = sb.cube("ElevatorCeiling", (CAR_HALF_W * 2, CAR_HALF_W * 2, SLAB_T),
                      (0, 0, CEIL_UNDER + SLAB_T / 2.0), sb.COUNTERPART)
    # The back wall is this scene's shadow SCREEN - it is where the ball's
    # shadow lands - so it is light and desaturated even though it is part of
    # the orange car. Shadow legibility outranks body-colour consistency.
    back = sb.cube("ElevatorBack", (CAR_HALF_W * 2, 0.15, CEIL_UNDER - FLOOR_TOP),
                   (0, CAR_HALF_W - 0.075, (FLOOR_TOP + CEIL_UNDER) / 2.0),
                   sb.SURFACE)
    left = sb.cube("ElevatorLeft", (0.15, CAR_HALF_W * 2, CEIL_UNDER - FLOOR_TOP),
                   (-CAR_HALF_W + 0.075, 0, (FLOOR_TOP + CEIL_UNDER) / 2.0),
                   sb.COUNTERPART_DARK)
    for part in (floor, ceiling, back, left):
        part.parent = car

    sb.anim_location(car, ALL_FRAMES, lambda f: (0.0, 0.0, rise(sb.t_of(f))))

    # --- The primary object ---------------------------------------------------
    ball = sb.sphere("Ball", BALL_R, (0, 0, BALL_Z0), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, lambda f: (0.0, 0.0, ball_z(f)))

    # Tall subject: the car rises ~5.8 m, so the shot has to carry z = 0..13.
    sb.add_camera((4.5, -21.0, 7.5), (0.0, 0.0, 6.5), lens=35.0)

    return {"Ball": ball, "ElevatorFloor": floor, "ReferencePole": pole}


VQA = {'meta_info': {'scene_id': '006',
                   'category': 'Relative Motion & Reference Frames',
                   'title': 'The Elevator (Up)',
                   'setup': 'An elevator accelerates upward at 5 m/s². A ball is released '
                            'from the ceiling.',
                   'physics_principle': 'Relative Acceleration / Equivalence Principle'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the elevator had been stationary, would the ball have '
                                'hit the floor later or sooner?',
                    'answer': 'Later.',
                    'rationale': 'In a stationary elevator, the ball falls distance h with '
                                 'acceleration g. Here, the floor accelerates up to meet '
                                 'the ball, reducing the time.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the ball hit the floor before the video ends?',
                    'answer': 'Yes.',
                    'rationale': 'The combined relative acceleration (g + a) makes the '
                                 'impact happen very quickly.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Does the ball appear to fall faster than normal gravity '
                                'to a person inside?',
                    'answer': 'Yes.',
                    'rationale': "To an internal observer, effective gravity is g' = g + "
                                 'a.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'When the ball hits the floor, is the impact harder or '
                                'softer than a normal drop?',
                    'answer': 'Harder.',
                    'rationale': 'The relative velocity at impact is higher because the '
                                 'floor is moving upward against the falling ball.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Is the ball visible through the front of the elevator?',
                    'answer': 'Yes.',
                    'rationale': 'The elevator front is open/transparent.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'To the camera (ground observer), does the ball move up or '
                                'down?',
                    'answer': 'Down.',
                    'rationale': 'The ball is released from rest relative to the ground. '
                                 'It falls down. The elevator moves up.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Can we determine if the elevator is moving at constant '
                                'velocity or accelerating?',
                    'answer': 'Yes.',
                    'rationale': 'By observing the static poles in the background, we can '
                                 "see the elevator's speed increasing (distance between "
                                 'frames increases).',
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
            "title": "The Elevator (Up)",
            "primary_object": "Ball",
            "elevator_acceleration_mps2": A_ELEVATOR,
            "effective_gravity_inside_mps2": round(sb.G + A_ELEVATOR, 4),
            "drop_height_m": round(_DROP, 4),
            "contact_time_s": round(T_CONTACT, 4),
            "contact_frame": round(1 + T_CONTACT * sb.FPS, 2),
            "contact_time_if_stationary_s": round(math.sqrt(2 * _DROP / sb.G), 4),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
