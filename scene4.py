"""
Scene 004 - The Forward Toss
============================
A cart rolls at 5 m/s. A ball is thrown FORWARD from it at 8 m/s relative to the
cart, so its ground-frame speed is 13 m/s - more than twice the cart's. The gap
between ball and cart opens linearly and the ball lands far ahead.

Physics: vector addition of velocities. v_ground = v_cart + v_throw. A modest
upward component (6 m/s) is added so the throw arcs instead of skidding along
the deck.

Run: blender --background --python scene4.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "004"
SCENE_NAME = "Scene_004_ForwardToss"

# --- Physics parameters -------------------------------------------------------
V_CART = 3.0
V_THROW = 5.0                    # forward, relative to the cart
V_BALL_X = V_CART + V_THROW      # 8 m/s in the ground frame, 2.7x the cart
V_BALL_Z = 5.0
X0 = -9.0
DECK_TOP = 0.7
BALL_R = 0.4
REST_Z = DECK_TOP + BALL_R
GROUND_Z = BALL_R

THROW_FRAME = 6
END_FRAME = 44
ALL_FRAMES = range(1, END_FRAME + 1)

T_THROW = sb.t_of(THROW_FRAME)


def cart_x(frame):
    return X0 + V_CART * sb.t_of(frame)


def ball_pos(frame):
    if frame <= THROW_FRAME:
        return (cart_x(frame), 0.0, REST_Z)
    p0 = (cart_x(THROW_FRAME), 0.0, REST_Z)
    return sb.ballistic(p0, (V_BALL_X, 0.0, V_BALL_Z), sb.t_of(frame) - T_THROW,
                        ground_z=GROUND_Z, restitution=0.4, mu=0.5)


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

    # Covers the cart's start through the ball's roll-out, ~16 m of ground.
    sb.add_camera((-3.6, -20.0, 11.0), (-3.6, -1.0, 2.0), lens=40.0)

    return {"Ball": ball, "Cart": deck}


VQA = {'meta_info': {'scene_id': '004',
                   'category': 'Relative Motion & Reference Frames',
                   'title': 'The Forward Toss',
                   'setup': 'An orange cart moves right at 8 m/s. A ball is thrown FORWARD '
                            'from it at an additional 10 m/s.',
                   'physics_principle': 'Vector Addition of Velocities'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the cart had been stationary, would the ball have '
                                'traveled shorter or farther?',
                    'answer': 'Shorter.',
                    'rationale': 'Currently speed is 18 m/s (8+10). If stationary, speed '
                                 'is only 10 m/s.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Will the ball land ahead of the cart or behind it?',
                    'answer': 'Ahead of the cart.',
                    'rationale': "The ball's total speed (18 m/s) is much higher than the "
                                 "cart's speed (8 m/s), so it pulls away.",
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the ball moving faster than the cart?',
                    'answer': 'Yes.',
                    'rationale': 'Visual evidence shows the gap between the ball and cart '
                                 'increasing.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the ball stop immediately upon hitting the ground?',
                    'answer': 'No.',
                    'rationale': 'It has significant forward momentum (18 m/s) and will '
                                 'roll or bounce forward.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the ball disappear from the frame?',
                    'answer': 'No.',
                    'rationale': 'The wide camera angle captures the high-speed '
                                 'trajectory.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': "To a ground observer, what is the ball's speed relative "
                                "to the cart's speed?",
                    'answer': 'Higher.',
                    'rationale': 'Ground speed = Cart Speed + Throw Speed.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Can we determine the exact ratio of the throw speed to '
                                'the cart speed visually?',
                    'answer': 'Qualitatively yes, precisely no.',
                    'rationale': 'We can see the ball moves roughly twice as fast as the '
                                 'cart, but exact scalar values require measurement.',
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
            "title": "The Forward Toss",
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
