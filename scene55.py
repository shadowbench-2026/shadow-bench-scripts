"""
Scene 055 - Seesaw: Vertical Momentum Transfer
==============================================
A heavy ball is dropped onto the left arm of a seesaw and the light box on the
right arm is thrown into the air.

Physics: a class-1 lever (C9). Resolving the strike by conservation of angular
momentum about the fulcrum, with both masses sharing one angular velocity
immediately afterwards:

    w  = m1*v1*a1 / (m1*a1^2 + m2*a2^2)
    v2 = w * a2  =  v1 * m1/(m1+m2)  for equal arms

With m1 = 6 and m2 = 1 that is 0.857*v1, so the launch height is only
0.857^2 = 73% of the drop height. The box CANNOT out-climb the ball's drop
(C5) - some energy necessarily stays with the heavy mass, which rides the plank
down instead of stopping dead.

Move the fulcrum under the box and a2 -> 0, so v2 -> 0 and nothing is launched
at all (C7). The lever arm is the whole mechanism.

Run: blender --background --python scene55.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "055"
SCENE_NAME = "Scene_055_SeesawLaunch"

# --- Physics parameters -------------------------------------------------------
M_BALL = 6.0
M_BOX = 1.0
ARM = 2.2
DROP_H = 3.2

BALL_R = 0.5
BOX = 0.6
PIVOT_H = 0.8
PIVOT = (0.0, 0.0, PIVOT_H)
PLANK_T = 0.2
PLANK_TOP = PIVOT_H + PLANK_T / 2.0

V1 = math.sqrt(2.0 * sb.G * DROP_H)
OMEGA = (M_BALL * V1 * ARM) / (M_BALL * ARM ** 2 + M_BOX * ARM ** 2)
V2 = OMEGA * ARM
LAUNCH_H = V2 ** 2 / (2.0 * sb.G)

T_DROP = V1 / sb.G
BALL_START_Z = PLANK_TOP + BALL_R + DROP_H
MAX_TILT = math.asin(min(1.0, PIVOT_H / ARM))
BOX_REST_Z = PLANK_TOP + BOX / 2.0

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def plank_tilt(t):
    """Negative tilt drops the -X (ball) end."""
    if t <= T_DROP:
        return 0.0
    return -min(MAX_TILT, OMEGA * (t - T_DROP))


def ball_pos(frame):
    t = sb.t_of(frame)
    if t <= T_DROP:
        return (-ARM, 0.0, BALL_START_Z - 0.5 * sb.G * t * t)
    return sb.rotate_about(PIVOT, (-ARM, 0.0, PLANK_TOP + BALL_R),
                           plank_tilt(t), axis='Y')


def box_pos(frame):
    t = sb.t_of(frame)
    rest = (ARM, 0.0, BOX_REST_Z)
    if t <= T_DROP:
        return rest
    return sb.ballistic(rest, (0.0, 0.0, V2), t - T_DROP,
                        ground_z=BOX / 2.0, restitution=0.25, mu=0.5)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Fulcrum: a cylinder, so C8's "pivots around it without sliding off" reads.
    sb.cylinder("Fulcrum", 0.45, 1.4, (0.0, 0.0, PIVOT_H / 2.0), sb.SCENERY,
                verts=28)
    bpy.context.active_object.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    bpy.context.active_object.scale = (1.0, 1.0, 1.0)

    plank = sb.cube("Plank", (ARM * 2.0 + 0.7, 1.1, PLANK_T),
                    (0.0, 0.0, PIVOT_H), sb.SCENERY_LIGHT)
    sb.anim_rotation(plank, ALL_FRAMES,
                     lambda f: (0.0, plank_tilt(sb.t_of(f)), 0.0))

    # Height reference at the ball's drop height, so C5 is checkable.
    sb.cube("DropHeightMark", (0.1, 1.2, 0.06), (-ARM - 1.4, 0.0,
                                                 BALL_START_Z), sb.THIRD)

    ball = sb.sphere("HeavyBall", BALL_R, ball_pos(1), sb.COUNTERPART)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    box = sb.cube("LightBox", (BOX,) * 3, box_pos(1), sb.PRIMARY)
    sb.anim_location(box, ALL_FRAMES, box_pos)

    sb.add_camera((0.0, -13.0, 4.5), (0.0, 0.0, 2.6), lens=40.0)

    return {"LightBox": box, "HeavyBall": ball}


VQA = {'meta_info': {'scene_id': '055', 'title': 'Seesaw: Vertical Momentum Transfer'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Which side of the seesaw goes down first?',
                    'answer': 'The left side.',
                    'rationale': 'The heavy ball lands on the left end.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'What happens to the blue box on the right?',
                    'answer': 'It is launched upward.',
                    'rationale': 'The seesaw acts as a lever, converting the downward '
                                 'force on the left to an upward force on the right.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'Does the blue box move before the orange ball hits the '
                                'plank?',
                    'answer': 'No.',
                    'rationale': 'The system is in equilibrium (or static) until the '
                                 'impact event.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Does the seesaw plank break?',
                    'answer': 'No.',
                    'rationale': 'It rotates around its hinge but remains a single rigid '
                                 'object.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Does the light blue box fly higher than the drop height '
                                'of the ball?',
                    'answer': 'No (likely lower due to energy loss).',
                    'rationale': 'While levers can amplify speed, energy losses in '
                                 'collision and friction usually prevent it reaching the '
                                 'full potential height without a massive lever advantage.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'Why does the orange ball push the plank down so '
                                'effectively?',
                    'answer': 'It has high mass (and thus high potential energy).',
                    'rationale': 'A lighter ball might just bounce off without rotating '
                                 'the plank significantly.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the fulcrum was moved under the blue box, would it '
                                'launch as high?',
                    'answer': 'No.',
                    'rationale': 'Moving the fulcrum closer to the load reduces the '
                                 'mechanical advantage for speed (though it increases '
                                 'force lifting capacity, the launch velocity depends on '
                                 'the arc length). Actually, for a catapult, you want the '
                                 'load far from the fulcrum for speed. Moving fulcrum to '
                                 "load reduces the radius of the load's arc, reducing its "
                                 'launch speed.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Is the plank attached to the cylinder?',
                    'answer': 'Yes, it pivots around it without sliding off.',
                    'rationale': 'The motion implies a hinge constraint.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What simple machine is this?',
                    'answer': 'A Lever (Class 1).',
                    'rationale': 'Fulcrum is between the Effort (Falling Ball) and the '
                                 'Load (Blue Box).',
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
            "title": "Seesaw: Vertical Momentum Transfer",
            "primary_object": "LightBox",
            "mass_ball_kg": M_BALL,
            "mass_box_kg": M_BOX,
            "arm_m": ARM,
            "drop_height_m": DROP_H,
            "impact_speed_mps": round(V1, 4),
            "launch_speed_mps": round(V2, 4),
            "launch_height_m": round(LAUNCH_H, 4),
            "launch_height_below_drop_height": bool(LAUNCH_H < DROP_H),
            "height_ratio": round(LAUNCH_H / DROP_H, 4),
            "launch_frame": round(1 + T_DROP * sb.FPS, 2),
            "lever_class": 1,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
