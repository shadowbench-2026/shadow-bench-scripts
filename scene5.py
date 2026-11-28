"""
Scene 005 - The Backward Toss
=============================
A cart rolls right at 6 m/s. A ball is thrown BACKWARD at exactly 6 m/s relative
to the cart. The two horizontal components cancel: in the ground frame the ball
has zero horizontal velocity, so it goes straight up and straight back down
while the cart drives out from under it.

Physics: v_ground = v_cart + v_throw = (6 - 6, 0, 8) = (0, 0, 8). The ball is a
pure vertical projectile, and because it has no horizontal velocity it also
bounces straight up rather than forward or backward.

Run: blender --background --python scene5.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "005"
SCENE_NAME = "Scene_005_BackwardToss"

# --- Physics parameters -------------------------------------------------------
V_CART = 4.5
V_THROW = -4.5                    # backward, relative to the cart
V_BALL_X = V_CART + V_THROW       # exactly 0
V_BALL_Z = 7.0
X0 = -4.0
DECK_TOP = 0.7
BALL_R = 0.4
REST_Z = DECK_TOP + BALL_R
GROUND_Z = BALL_R

THROW_FRAME = 6
END_FRAME = 52
ALL_FRAMES = range(1, END_FRAME + 1)

T_THROW = sb.t_of(THROW_FRAME)


def cart_x(frame):
    return X0 + V_CART * sb.t_of(frame)


def ball_pos(frame):
    if frame <= THROW_FRAME:
        return (cart_x(frame), 0.0, REST_Z)
    p0 = (cart_x(THROW_FRAME), 0.0, REST_Z)
    return sb.ballistic(p0, (V_BALL_X, 0.0, V_BALL_Z), sb.t_of(frame) - T_THROW,
                        ground_z=GROUND_Z, restitution=0.45, mu=0.5)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=400.0)

    bpy.ops.object.empty_add(location=(0, 0, 0))
    cart = bpy.context.active_object
    cart.name = "CartRig"

    deck = sb.cube("CartDeck", (5.0, 2.4, 0.4), (X0, 0, DECK_TOP - 0.2), sb.COUNTERPART)
    front = sb.cube("CartWheelFront", (0.8, 2.0, 0.5), (X0 + 1.7, 0, 0.25), sb.COUNTERPART_DARK)
    rear = sb.cube("CartWheelRear", (0.8, 2.0, 0.5), (X0 - 1.7, 0, 0.25), sb.COUNTERPART_DARK)
    for part in (deck, front, rear):
        part.parent = cart

    sb.anim_location(cart, ALL_FRAMES, lambda f: (cart_x(f) - X0, 0.0, 0.0))

    ball = sb.sphere("Ball", BALL_R, (X0, 0, REST_Z), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    # Framed so the ball's fixed vertical line sits left of centre and the cart
    # has room to drive clear of it to the right.
    sb.add_camera((0.8, -19.0, 10.5), (0.8, -1.0, 2.0), lens=40.0)

    return {"Ball": ball, "Cart": deck}


VQA = {'meta_info': {'scene_id': '005',
                   'category': 'Relative Motion & Reference Frames',
                   'title': 'The Backward Toss',
                   'setup': 'An orange cart moves right at 8 m/s. A ball is thrown '
                            'BACKWARD from the cart at 8 m/s.',
                   'physics_principle': 'Velocity Cancellation (Resultant Velocity = 0)'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the cart had been stationary and the ball was thrown '
                                'with the same force, where would it land?',
                    'answer': 'Behind the starting point.',
                    'rationale': 'If V_cart=0 and V_throw=-8, the total velocity is -8 m/s '
                                 '(backwards).',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Will the ball land on the cart or on the floor?',
                    'answer': 'On the floor.',
                    'rationale': 'The ball has 0 horizontal velocity, but the cart keeps '
                                 'moving forward at 8 m/s. The cart moves out from under '
                                 'the ball.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'To a stationary ground observer, what is the horizontal '
                                'speed of the ball?',
                    'answer': 'Zero.',
                    'rationale': 'The forward motion of the cart exactly cancels the '
                                 'backward motion of the throw.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the ball bounce forward or backward after hitting '
                                'the ground?',
                    'answer': 'Neither (Vertically).',
                    'rationale': 'Since horizontal velocity is zero, it drops straight '
                                 'down and bounces straight up (ignoring minor '
                                 'spin/surface imperfections).',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the cart obstruct the view of the ball landing?',
                    'answer': 'No.',
                    'rationale': 'The cart moves away from the landing zone, leaving the '
                                 'view clear.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'To a person sitting on the cart, how does the ball appear '
                                'to move?',
                    'answer': 'Backward.',
                    'rationale': "In the cart's frame, the ground (and the ball, which is "
                                 'stationary relative to the ground) appears to move '
                                 'backward at 8 m/s.',
                    'capability_source': 'Reference Frame Disentanglement'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': "If we didn't know the cart was moving, could we tell the "
                                'ball was thrown backward?',
                    'answer': 'No.',
                    'rationale': 'We would just see a ball go straight up and down. We '
                                 'assume it was a vertical toss from a stationary point '
                                 'unless we see the context.',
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
            "title": "The Backward Toss",
            "primary_object": "Ball",
            "cart_velocity_mps": V_CART,
            "throw_velocity_rel_cart_mps": V_THROW,
            "ball_ground_velocity_mps": [V_BALL_X, 0.0, V_BALL_Z],
            "throw_frame": THROW_FRAME,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
