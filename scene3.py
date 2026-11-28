"""
Scene 003 - The Vertical Toss
=============================
A flatcar rolls at a constant 6 m/s. A ball resting on the deck is tossed
straight up at 9 m/s *relative to the car*. In the ground frame its velocity is
(6, 0, 9): the vertical and horizontal components are independent, so the ball
traces a parabola and comes back down to the exact spot on the deck it left.

Physics: Galilean relativity. Gravity has no horizontal component, so vx stays
at 6 m/s for the whole flight - identical to the car's - and the ball's position
relative to the car never changes horizontally.

Flight time is 2*u/g = 1.835 s, so the frame budget is sized to show launch,
apex and the landing bounce rather than cutting off mid-arc.

Run: blender --background --python scene3.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "003"
SCENE_NAME = "Scene_003_VerticalToss"

# --- Physics parameters -------------------------------------------------------
V_CAR = 4.0           # m/s, constant
U_TOSS = 9.0          # m/s upward, relative to the car
X0 = -7.0
DECK_TOP = 0.7
BALL_R = 0.4
REST_Z = DECK_TOP + BALL_R      # ball centre when sitting on the deck

TOSS_FRAME = 6
END_FRAME = 56
ALL_FRAMES = range(1, END_FRAME + 1)

T_TOSS = sb.t_of(TOSS_FRAME)


def car_x(frame):
    return X0 + V_CAR * sb.t_of(frame)


def ball_pos(frame):
    if frame <= TOSS_FRAME:
        return (car_x(frame), 0.0, REST_Z)
    p0 = (car_x(TOSS_FRAME), 0.0, REST_Z)
    # The deck is a horizontal plane at a constant height and the ball has zero
    # horizontal velocity relative to it, so bouncing off the moving deck is
    # exactly a bounce off a static plane at REST_Z.
    return sb.ballistic(p0, (V_CAR, 0.0, U_TOSS), sb.t_of(frame) - T_TOSS,
                        ground_z=REST_Z, restitution=0.4, mu=0.0)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=400.0)

    bpy.ops.object.empty_add(location=(0, 0, 0))
    car = bpy.context.active_object
    car.name = "CarRig"

    deck = sb.cube("CarDeck", (5.0, 2.4, 0.4), (X0, 0, DECK_TOP - 0.2), sb.COUNTERPART)
    # Low wheel blocks so the car reads as a vehicle and casts a grounded shadow.
    front = sb.cube("CarWheelFront", (0.8, 2.0, 0.5), (X0 + 1.7, 0, 0.25), sb.COUNTERPART_DARK)
    rear = sb.cube("CarWheelRear", (0.8, 2.0, 0.5), (X0 - 1.7, 0, 0.25), sb.COUNTERPART_DARK)
    for part in (deck, front, rear):
        part.parent = car

    sb.anim_location(car, ALL_FRAMES, lambda f: (car_x(f) - X0, 0.0, 0.0))

    ball = sb.sphere("Ball", BALL_R, (X0, 0, REST_Z), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    # Static shot covering the car's ~9 m run plus the z = 5.2 apex.
    sb.add_camera((-2.4, -18.0, 10.0), (-2.4, -1.0, 2.4), lens=40.0)

    return {"Ball": ball, "Car": deck}


VQA = {'meta_info': {'scene_id': '003',
                   'category': 'Relative Motion & Reference Frames',
                   'title': 'The Vertical Toss',
                   'setup': 'An orange cart moves right at a constant 8 m/s. A blue ball '
                            'on the cart is tossed straight up (relative to the cart) at '
                            '12 m/s.',
                   'physics_principle': 'Independence of Motion Components (Galilean '
                                        'Relativity)'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the cart stopped instantly the moment the ball was '
                                'thrown, where would the ball land?',
                    'answer': 'Ahead of the cart.',
                    'rationale': "The ball retains the cart's forward velocity (inertia). "
                                 'If the cart stops, the ball flies forward in an arc and '
                                 'lands on the ground ahead.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Will the ball land back on the cart or behind it?',
                    'answer': 'On the cart.',
                    'rationale': 'Since horizontal velocity is conserved for both (no '
                                 'drag), they travel forward at the same rate. The ball '
                                 'lands exactly where it started relative to the cart.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Does the ball have any horizontal velocity while it is in '
                                'the air?',
                    'answer': 'Yes.',
                    'rationale': 'To an external observer (the camera), the ball traces a '
                                 'parabola because it maintains the constant forward '
                                 'velocity it inherited from the cart.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the ball bounce off the cart upon landing?',
                    'answer': 'Likely bounces vertically.',
                    'rationale': 'Assuming standard elastic materials, it will bounce. '
                                 'Since relative horizontal speed is zero, it bounces '
                                 'straight up relative to the cart.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Is the ball visible at the peak of its trajectory?',
                    'answer': 'Yes.',
                    'rationale': 'The wide camera angle captures the entire parabolic arc.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': "What shape describes the ball's path relative to the "
                                'ground?',
                    'answer': 'A Parabola.',
                    'rationale': 'Constant horizontal velocity + gravitational vertical '
                                 'acceleration = Parabola.',
                    'capability_source': 'Reference Frame Disentanglement'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Can we calculate the maximum height of the ball from this '
                                'video?',
                    'answer': 'Yes.',
                    'rationale': 'By measuring the time between launch and landing, we can '
                                 'calculate height using h = 1/2 * g * (t/2)^2.',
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
            "title": "The Vertical Toss",
            "primary_object": "Ball",
            "car_velocity_mps": V_CAR,
            "toss_speed_mps": U_TOSS,
            "toss_frame": TOSS_FRAME,
            "flight_time_s": round(2 * U_TOSS / sb.G, 4),
            "apex_height_m": round(REST_Z + U_TOSS ** 2 / (2 * sb.G), 4),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
