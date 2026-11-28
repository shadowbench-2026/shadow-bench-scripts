"""
Scene 058 - The Pile-Up: Rear-End Collision
===========================================
Two cars travel the same way down the road. The one behind is faster, closes the
gap and strikes the one in front. The rear car slows sharply; the front car is
knocked forward.

Physics: what matters is the RELATIVE velocity, not either car's speed over the
ground. Both are moving forward, so the closing speed is only

    v_rel = 12 - 4 = 8 m/s

Resolving the impact with restitution e = 0.3 and equal masses:

    v1' = ((m1-e*m2)*v1 + (1+e)*m2*v2) / (m1+m2) = 6.8 m/s   (rear, slowed)
    v2' = ((m2-e*m1)*v2 + (1+e)*m1*v1) / (m1+m2) = 9.2 m/s   (front, pushed)

Momentum is conserved exactly (16 before, 16 after); kinetic energy is not,
because e < 1 - that lost energy is what a real crash spends on crumpling.

Match the two speeds (C7) and v_rel goes to zero: they travel nose to tail
indefinitely and never touch. A collision needs a difference, not motion.

Run: blender --background --python scene58.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "058"
SCENE_NAME = "Scene_058_RearEndCollision"

# --- Physics parameters -------------------------------------------------------
M_REAR = 1.0
M_FRONT = 1.0
V_REAR = 12.0
V_FRONT = 4.0
E_REST = 0.3
MU = 0.25

CAR_L, CAR_W, CAR_H = 3.2, 1.7, 1.0
BODY_Z = 0.55

REAR_X0 = -14.0
FRONT_X0 = 0.0

_T = M_REAR + M_FRONT
V_REAR_AFTER = ((M_REAR - E_REST * M_FRONT) * V_REAR
                + (1.0 + E_REST) * M_FRONT * V_FRONT) / _T
V_FRONT_AFTER = ((M_FRONT - E_REST * M_REAR) * V_FRONT
                 + (1.0 + E_REST) * M_REAR * V_REAR) / _T

# Contact when the gap between centres closes to one car length.
T_HIT = ((FRONT_X0 - REAR_X0) - CAR_L) / (V_REAR - V_FRONT)
REAR_HIT_X = REAR_X0 + V_REAR * T_HIT
FRONT_HIT_X = FRONT_X0 + V_FRONT * T_HIT

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def rear_x(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return REAR_X0 + V_REAR * t
    return sb.slide_to_stop(REAR_HIT_X, V_REAR_AFTER, MU, t - T_HIT)


def front_x(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return FRONT_X0 + V_FRONT * t
    return sb.slide_to_stop(FRONT_HIT_X, V_FRONT_AFTER, MU, t - T_HIT)


def car(name, colour, dark):
    """A body plus four wheels, rigged to one empty so it moves as a unit."""
    bpy.ops.object.empty_add(location=(0, 0, 0))
    rig = bpy.context.active_object
    rig.name = name + "Rig"
    body = sb.cube(name, (CAR_L, CAR_W, CAR_H), (0.0, 0.0, BODY_Z), colour)
    body.parent = rig
    cabin = sb.cube(name + "_Cabin", (CAR_L * 0.45, CAR_W * 0.9, 0.5),
                    (-0.2, 0.0, BODY_Z + 0.72), dark)
    cabin.parent = rig
    for sx in (-1, 1):
        for sy in (-1, 1):
            w = sb.cylinder("%s_Wheel_%d%d" % (name, sx, sy), 0.35, 0.25,
                            (sx * CAR_L * 0.32, sy * CAR_W * 0.55, 0.35),
                            sb.SCENERY, verts=20)
            w.rotation_euler = (1.5707963, 0.0, 0.0)
            w.parent = rig
    return rig, body


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=400.0)

    # Lane markings - scenery, and a static reference for both speeds.
    for i, x in enumerate(range(-16, 26, 4)):
        sb.cube("Lane_%d" % i, (1.8, 0.16, 0.03), (float(x), 2.4, 0.015),
                sb.SCENERY)

    rear_rig, rear_body = car("RearCar", sb.COUNTERPART, sb.COUNTERPART_DARK)
    sb.anim_location(rear_rig, ALL_FRAMES, lambda f: (rear_x(f), 0.0, 0.0))

    front_rig, front_body = car("FrontCar", sb.PRIMARY, sb.PRIMARY_ALT)
    sb.anim_location(front_rig, ALL_FRAMES, lambda f: (front_x(f), 0.0, 0.0))

    sb.add_camera((2.0, -20.0, 9.0), (2.0, 0.0, 0.8), lens=38.0)

    return {"FrontCar": front_body, "RearCar": rear_body}


VQA = {'meta_info': {'scene_id': '058', 'title': 'The Pile-Up: Rear-End Collision'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Are both cars moving in the same direction before the '
                                'crash?',
                    'answer': 'Yes.',
                    'rationale': 'Both are traveling along the positive X-axis, but at '
                                 'different speeds.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Which car is hit from behind?',
                    'answer': 'The blue car.',
                    'rationale': 'It is positioned ahead of the faster orange car.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': "What happens to the orange car's speed after impact?",
                    'answer': 'It slows down drastically.',
                    'rationale': 'It transfers a large portion of its momentum to the blue '
                                 'car.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Do the cars merge into one object?',
                    'answer': 'No, they remain separate rigid bodies.',
                    'rationale': 'They may slide together briefly but are distinct '
                                 'entities.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Does the blue car speed up after being hit?',
                    'answer': 'Yes.',
                    'rationale': 'It receives a kinetic energy boost from the rear impact.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'Why is the collision destructive/violent?',
                    'answer': 'Due to the high relative velocity difference.',
                    'rationale': 'The orange car is moving much faster than the blue car.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the blue car was moving as fast as the orange car, '
                                'would they crash?',
                    'answer': 'No.',
                    'rationale': 'The relative velocity would be zero; they would maintain '
                                 'constant distance.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Are there drivers inside the cars?',
                    'answer': 'Unknown/No visual evidence.',
                    'rationale': 'They appear as simple geometric blocks.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What is the common term for this type of traffic '
                                'accident?',
                    'answer': 'Rear-end collision.',
                    'rationale': 'Standard terminology for front-to-back vehicle impacts.',
                    'capability_source': 'C9. World Knowledge Grounding',
                    'capability': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    p_before = M_REAR * V_REAR + M_FRONT * V_FRONT
    p_after = M_REAR * V_REAR_AFTER + M_FRONT * V_FRONT_AFTER
    ke_before = 0.5 * (M_REAR * V_REAR ** 2 + M_FRONT * V_FRONT ** 2)
    ke_after = 0.5 * (M_REAR * V_REAR_AFTER ** 2
                      + M_FRONT * V_FRONT_AFTER ** 2)
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "The Pile-Up: Rear-End Collision",
            "primary_object": "FrontCar",
            "same_direction": True,
            "v_rear_mps": V_REAR,
            "v_front_mps": V_FRONT,
            "closing_speed_mps": V_REAR - V_FRONT,
            "restitution": E_REST,
            "v_rear_after_mps": round(V_REAR_AFTER, 4),
            "v_front_after_mps": round(V_FRONT_AFTER, 4),
            "rear_slows": V_REAR_AFTER < V_REAR,
            "front_speeds_up": V_FRONT_AFTER > V_FRONT,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "momentum_before": round(p_before, 6),
            "momentum_after": round(p_after, 6),
            "kinetic_energy_retained_fraction": round(ke_after / ke_before, 4),
            "equal_speeds_would_never_collide": True,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
