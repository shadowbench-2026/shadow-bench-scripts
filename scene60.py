"""
Scene 060 - Stopped Dead: Inelastic Collision
=============================================
Two identical balls roll toward each other at the same speed and simply stop
where they meet. Neither rebounds, neither pushes the other back.

Physics: this is the perfectly inelastic case, e = 0. With equal masses and
equal, opposite velocities the total momentum is already zero:

    p = m*v + m*(-v) = 0

Momentum is conserved, so the final momentum must also be zero - and since the
two move together after a perfectly inelastic impact, the only velocity that
satisfies that is ZERO for both (C5). They meet exactly at the midpoint because
the setup is symmetric (C2).

Every joule of kinetic energy is gone, into deformation and heat. That is the
defining feature of an inelastic collision (C9); a rubber pair with e near 1
would have bounced apart with almost all of it intact.

Make one ball heavier (C7) and the momentum sum is no longer zero, so the merged
pair must drift off in the heavier ball's direction.

Run: blender --background --python scene60.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "060"
SCENE_NAME = "Scene_060_HeadOnStop"

# --- Physics parameters -------------------------------------------------------
MASS = 1.0                # identical
V = 5.0
E_REST = 0.0              # perfectly inelastic
BALL_R = 0.55

LEFT_X0 = -8.0
RIGHT_X0 = 8.0

# They touch when the centres are 2r apart, which by symmetry is at x = -r, +r.
T_HIT = (abs(LEFT_X0) - BALL_R) / V
V_FINAL = (MASS * V + MASS * -V) / (2.0 * MASS)     # exactly 0

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def left_pos(frame):
    t = sb.t_of(frame)
    x = LEFT_X0 + V * t if t <= T_HIT else -BALL_R
    return (x, 0.0, BALL_R)


def right_pos(frame):
    t = sb.t_of(frame)
    x = RIGHT_X0 - V * t if t <= T_HIT else BALL_R
    return (x, 0.0, BALL_R)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    # Centre line, so meeting at the exact centre is checkable.
    sb.cube("CentreMark", (0.08, 3.0, 0.03), (0.0, 0.0, 0.015), sb.THIRD)
    for i, x in enumerate(range(-9, 10, 3)):
        sb.cube("Tick_%d" % i, (0.1, 0.6, 0.03), (float(x), 2.4, 0.015),
                sb.SCENERY)

    left = sb.sphere("BallLeft", BALL_R, left_pos(1), sb.COUNTERPART)
    sb.anim_location(left, ALL_FRAMES, left_pos)

    right = sb.sphere("BallRight", BALL_R, right_pos(1), sb.PRIMARY)
    sb.anim_location(right, ALL_FRAMES, right_pos)

    sb.add_camera((0.0, -15.0, 7.0), (0.0, 0.0, 0.4), lens=40.0)

    return {"BallRight": right, "BallLeft": left}


VQA = {'meta_info': {'scene_id': '060', 'title': 'Stopped Dead: Inelastic Collision'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Do the balls bounce back after hitting each other?',
                    'answer': 'No, they stop.',
                    'rationale': 'Perfectly inelastic collision with equal opposing '
                                 'momentum cancels all motion.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Where do the balls meet?',
                    'answer': 'In the exact center.',
                    'rationale': 'They start at equal distances with equal speeds.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'Does one ball push the other backward?',
                    'answer': 'No.',
                    'rationale': 'The forces are equal and opposite, resulting in a net '
                                 'force of zero.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Are the two balls identical in size?',
                    'answer': 'Yes.',
                    'rationale': 'They are visually symmetric.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'What is the final velocity of the system?',
                    'answer': 'Zero.',
                    'rationale': 'Momentum p_final = p1 + p2 = mv + m(-v) = 0.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'Are these balls made of rubber or clay?',
                    'answer': 'Clay (or similar non-bouncy material).',
                    'rationale': 'Rubber would bounce (elastic); clay deforms and stops '
                                 '(inelastic).',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the orange ball was heavier, what would happen?',
                    'answer': 'The pair would continue moving to the right after impact.',
                    'rationale': 'The net momentum would be positive (towards the right).',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Did they stick together?',
                    'answer': 'Visually yes (or very close proximity).',
                    'rationale': 'They remain in contact without separating.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What physics term describes a collision where kinetic '
                                'energy is not conserved?',
                    'answer': 'Inelastic collision.',
                    'rationale': 'Energy is lost to heat/deformation, unlike elastic '
                                 'collisions.',
                    'capability_source': 'C9. World Knowledge Grounding',
                    'capability': 'Epistemic Judgment'}]}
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
            "title": "Stopped Dead: Inelastic Collision",
            "primary_object": "BallRight",
            "masses_equal": True,
            "speed_each_mps": V,
            "restitution": E_REST,
            "momentum_before": 0.0,
            "momentum_after": 0.0,
            "final_velocity_mps": V_FINAL,
            "kinetic_energy_retained_fraction": 0.0,
            "meet_at_x_m": 0.0,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "rebound": False,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
