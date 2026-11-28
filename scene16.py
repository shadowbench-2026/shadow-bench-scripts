"""
Scene 016 - Relative Collision (Head-On)
========================================
Two carts of equal mass approach each other at 5 m/s each and collide head-on.
The closing speed is 10 m/s - double either cart's ground speed - which is the
whole point of the scene.

Physics: equal masses, so the centre of mass is stationary (net momentum zero).
In that frame each cart simply reverses, scaled by the restitution coefficient:

    v_after = -e * v_before,   e = 0.85

Momentum is conserved exactly (it stays zero). Kinetic energy is not: at e=0.85
about 28% is lost to sound and heat, which is why Q7's answer is "no, but close"
rather than a clean elastic yes.

Run: blender --background --python scene16.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "016"
SCENE_NAME = "Scene_016_HeadOnCollision"

# --- Physics parameters -------------------------------------------------------
V = 5.0                   # each cart, toward the other
E_REST = 0.85             # coefficient of restitution
CART_L = 2.5
CART_W = 1.6
CART_H = 0.9
CART_Z = CART_H / 2.0
X_LEFT0 = -8.0
X_RIGHT0 = 8.0

# They touch when the gap between centres equals one cart length.
_CLOSING = 2.0 * V
T_HIT = ((X_RIGHT0 - X_LEFT0) - CART_L) / _CLOSING

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def left_x(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return X_LEFT0 + V * t
    x_hit = X_LEFT0 + V * T_HIT
    return x_hit - E_REST * V * (t - T_HIT)


def right_x(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return X_RIGHT0 - V * t
    x_hit = X_RIGHT0 - V * T_HIT
    return x_hit + E_REST * V * (t - T_HIT)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    # Static distance markers, so the symmetry of the rebound is measurable.
    for i, x in enumerate(range(-15, 16, 5)):
        sb.cube("Marker_%d" % i, (0.16, 1.0, 0.06), (float(x), 5.0, 0.03),
                sb.SCENERY)
        sb.cube("MarkerPost_%d" % i, (0.2, 0.2, 1.4), (float(x), 5.0, 0.7),
                sb.SCENERY)

    left = sb.cube("CartLeft", (CART_L, CART_W, CART_H),
                   (X_LEFT0, 0.0, CART_Z), sb.PRIMARY)
    sb.anim_location(left, ALL_FRAMES, lambda f: (left_x(f), 0.0, CART_Z))

    right = sb.cube("CartRight", (CART_L, CART_W, CART_H),
                    (X_RIGHT0, 0.0, CART_Z), sb.COUNTERPART)
    sb.anim_location(right, ALL_FRAMES, lambda f: (right_x(f), 0.0, CART_Z))

    sb.add_camera((0.0, -17.0, 8.5), (0.0, -0.5, 1.0), lens=40.0)

    return {"CartLeft": left, "CartRight": right}


VQA = {'meta_info': {'scene_id': '016',
                   'category': 'Dynamics & Collisions',
                   'title': 'Relative Collision (Head-On)',
                   'setup': 'Two identical carts move towards each other at 5 m/s. They '
                            'collide head-on.',
                   'physics_principle': 'Conservation of Momentum / Relative Velocity'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the blue cart had been stationary, would the impact be '
                                'harder or softer?',
                    'answer': 'Softer.',
                    'rationale': 'In a head-on collision, the closing speed is 10 m/s. If '
                                 'one is static, the closing speed is only 5 m/s, '
                                 'resulting in less energy transfer.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Do the carts stop dead upon impact?',
                    'answer': 'No, they bounce back.',
                    'rationale': 'It is an elastic collision. Momentum is conserved (Net P '
                                 '= 0), but Kinetic Energy is also largely conserved, '
                                 'causing a rebound.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Are the masses of the carts roughly equal?',
                    'answer': 'Yes.',
                    'rationale': 'They approach at similar speeds and rebound at similar '
                                 'speeds (symmetry), implying equal mass.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Do the carts flip over?',
                    'answer': 'No.',
                    'rationale': 'The center of mass is low and the collision is perfectly '
                                 'central.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Do the carts pass through each other?',
                    'answer': 'No.',
                    'rationale': 'Solid objects collide and repel.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'What is the relative velocity of the carts just before '
                                'impact?',
                    'answer': 'High (Sum of speeds).',
                    'rationale': 'Since they move in opposite directions, relative speed = '
                                 '|v1 - v2| = |5 - (-5)| = 10 m/s.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Can we determine if the collision is perfectly elastic?',
                    'answer': 'No, but close.',
                    'rationale': 'They rebound, but likely with slightly less speed than '
                                 'they approached, indicating some energy loss '
                                 '(sound/heat), which is realistic.',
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
            "title": "Relative Collision (Head-On)",
            "primary_object": "CartLeft",
            "speed_each_mps": V,
            "closing_speed_mps": _CLOSING,
            "restitution": E_REST,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "momentum_conserved": True,
            "kinetic_energy_retained_fraction": round(E_REST ** 2, 4),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
