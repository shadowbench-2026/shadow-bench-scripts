"""
Scene 007 - The Elevator (Freefall)
===================================
The elevator's cable has snapped and the whole car is in freefall. A ball
released inside it falls at exactly the same rate, so their separation never
changes: to anyone inside, the ball simply hovers.

Physics: the equivalence principle. Car and ball both obey z(t) = z0 - g*t^2/2,
so the difference z_ball - z_floor is constant for all t. Inside the car the
effective gravity is zero.

The camera falls with the car, which is what makes the effect legible: the ball
sits motionless in frame while the static striped scaffold behind rushes upward.
That scaffold is the only evidence that anything is moving at all - exactly the
point of Q6 and Q7.

Run: blender --background --python scene7.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "007"
SCENE_NAME = "Scene_007_ElevatorFreefall"

# --- Physics parameters -------------------------------------------------------
Z0 = 45.0                 # interior floor height at t = 0
CAR_INTERIOR = 5.0
BALL_R = 0.45
BALL_OFFSET = 2.6         # ball centre above the interior floor - constant

CAR_HALF_W = 2.0
SLAB_T = 0.2

END_FRAME = 50
ALL_FRAMES = range(1, END_FRAME + 1)


def fall(t):
    """Displacement of anything in freefall from rest at t = 0 (negative)."""
    return -0.5 * sb.G * t * t


def build():
    sb.reset()
    # Light in through the open front, so the hovering ball casts a shadow on
    # the back wall. That shadow holds a constant position for the whole clip -
    # itself direct evidence that ball and car share one acceleration.
    sb.add_sun(elevation_deg=30.0, azimuth_deg=20.0)
    sb.add_ground(size=400.0)

    # --- Static scaffold: the only inertial reference in the shot ------------
    sb.cube("Scaffold", (0.6, 0.6, 70.0), (-4.5, 1.0, 33.0), sb.SCENERY_LIGHT)
    for z in range(0, 70, 4):
        sb.cube("ScaffoldBand_%d" % z, (0.75, 0.75, 0.8), (-4.5, 1.0, float(z)),
                sb.SCENERY)

    # --- The falling car ------------------------------------------------------
    bpy.ops.object.empty_add(location=(0, 0, 0))
    car = bpy.context.active_object
    car.name = "ElevatorRig"

    floor = sb.cube("ElevatorFloor", (CAR_HALF_W * 2, CAR_HALF_W * 2, SLAB_T),
                    (0, 0, Z0 - SLAB_T / 2.0), sb.COUNTERPART)
    ceiling = sb.cube("ElevatorCeiling", (CAR_HALF_W * 2, CAR_HALF_W * 2, SLAB_T),
                      (0, 0, Z0 + CAR_INTERIOR + SLAB_T / 2.0), sb.COUNTERPART)
    back = sb.cube("ElevatorBack", (CAR_HALF_W * 2, 0.15, CAR_INTERIOR),
                   (0, CAR_HALF_W - 0.075, Z0 + CAR_INTERIOR / 2.0), sb.SURFACE)
    leftw = sb.cube("ElevatorLeft", (0.15, CAR_HALF_W * 2, CAR_INTERIOR),
                    (-CAR_HALF_W + 0.075, 0, Z0 + CAR_INTERIOR / 2.0), sb.COUNTERPART_DARK)
    for part in (floor, ceiling, back, leftw):
        part.parent = car

    sb.anim_location(car, ALL_FRAMES, lambda f: (0.0, 0.0, fall(sb.t_of(f))))

    # --- The primary object: same acceleration, so a constant offset ---------
    ball = sb.sphere("Ball", BALL_R, (0, 0, Z0 + BALL_OFFSET), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES,
                     lambda f: (0.0, 0.0, Z0 + BALL_OFFSET + fall(sb.t_of(f))))

    # --- Co-falling camera ----------------------------------------------------
    # Aimed once at the car's centre, then translated on the same z(t) law. The
    # car and ball stay pinned in frame; the scaffold streaks upward past them.
    cam = sb.add_camera((4.5, -16.0, Z0 + 3.6), (0.0, 0.0, Z0 + 2.4), lens=40.0)
    rot = tuple(cam.rotation_euler)
    sb.anim_location(
        cam, ALL_FRAMES,
        lambda f: (4.5, -16.0, Z0 + 3.6 + fall(sb.t_of(f))),
    )
    cam.rotation_euler = rot

    return {"Ball": ball, "ElevatorFloor": floor, "Camera": cam}


VQA = {'meta_info': {'scene_id': '007',
                   'category': 'Relative Motion & Reference Frames',
                   'title': 'The Elevator (Freefall)',
                   'setup': 'An elevator cable breaks and it falls freely under gravity. A '
                            'ball is released inside.',
                   'physics_principle': 'Weightlessness / Equivalence Principle'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the elevator stopped falling suddenly, what would '
                                'happen to the ball?',
                    'answer': 'It would smash into the floor.',
                    'rationale': 'The ball has acquired significant downward velocity. If '
                                 'the floor stops, the ball continues down.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the ball hit the floor during the fall?',
                    'answer': 'No.',
                    'rationale': 'Both fall with the same acceleration g. Their relative '
                                 'distance remains constant.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Does the ball appear weightless relative to the elevator?',
                    'answer': 'Yes.',
                    'rationale': 'Since the frame of reference is accelerating at g, the '
                                 'effective gravity is zero.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Is the ball floating or falling?',
                    'answer': 'Both.',
                    'rationale': 'It is falling relative to the ground (outside), but '
                                 'floating relative to the elevator (inside).',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the ball remain in view?',
                    'answer': 'Yes.',
                    'rationale': 'The camera tracks the falling elevator.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'How do we know the elevator is falling if the ball looks '
                                'static?',
                    'answer': 'The background markers move upwards rapidly.',
                    'rationale': 'The static scaffold outside provides the reference for '
                                 'the fall.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'If the windows were closed (no background), could an '
                                'observer tell they were falling?',
                    'answer': 'No.',
                    'rationale': 'According to the Equivalence Principle, freefall is '
                                 'locally indistinguishable from zero-gravity in deep '
                                 'space.',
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
            "title": "The Elevator (Freefall)",
            "primary_object": "Ball",
            "start_floor_height_m": Z0,
            "ball_offset_above_floor_m": BALL_OFFSET,
            "note": "ball_offset_above_floor_m is invariant for the whole clip",
            "total_fall_m": round(-fall(sb.t_of(END_FRAME)), 4),
            "camera": "co-falling (rotating frame of the car)",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
