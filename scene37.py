"""
Scene 037 - The Cam
===================
An elliptical cam rotates under a flat-footed rod. The rod is held in a vertical
guide, so it can only rise and fall, and it rides on whatever height the cam
presents beneath it.

Physics: for a flat follower the lift is the cam's SUPPORT FUNCTION - the
greatest extent of the profile in the vertical direction. For an ellipse with
semi-axes a and b that is exact and closed-form:

    h(th) = sqrt( a^2 cos^2(th) + b^2 sin^2(th) )

Maximum when the long axis points up (Q1), minimum a quarter turn later, so the
rod completes two full up-down cycles per revolution of the cam.

Set a = b and h collapses to a constant: a circular cam produces no motion at
all no matter how fast it spins (Q4). Nothing holds the rod down but its own
weight (Q5), which is why the follower tracks the profile rather than being
driven by it in both directions.

Run: blender --background --python scene37.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "037"
SCENE_NAME = "Scene_037_TheCam"

# --- Geometry -----------------------------------------------------------------
CAM_A = 1.4               # semi-major
CAM_B = 0.8               # semi-minor
CAM_T = 0.7               # cam thickness (Y)
CAM_Z = 1.7               # cam axle height
OMEGA = 2.2               # rad/s

ROD_W = 0.55
ROD_H = 3.2

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def lift(t):
    """Support function of the ellipse in the vertical direction."""
    th = OMEGA * t
    return math.sqrt((CAM_A * math.cos(th)) ** 2 + (CAM_B * math.sin(th)) ** 2)


def rod_pos(frame):
    return (0.0, 0.0, CAM_Z + lift(sb.t_of(frame)) + ROD_H / 2.0)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Cam: a cylinder scaled into an ellipse, lying in the XZ plane.
    cam = sb.cylinder("Cam", 1.0, CAM_T, (0.0, 0.0, CAM_Z), sb.COUNTERPART,
                      verts=64)
    cam.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    cam.scale = (CAM_A, CAM_B, 1.0)
    # Scale is applied in the object's local frame, which after the X rotation
    # puts the major axis along world X and the minor along world Z at t = 0.
    sb.anim_rotation(cam, ALL_FRAMES,
                     lambda f: (math.pi / 2.0, -OMEGA * sb.t_of(f), 0.0))

    # Guide frame that constrains the rod to pure vertical travel - scenery.
    for x in (-(ROD_W / 2.0 + 0.22), ROD_W / 2.0 + 0.22):
        sb.cube("Guide_%d" % int(x * 100), (0.18, 0.9, 4.6),
                (x, 0.0, CAM_Z + 2.3), sb.SCENERY)
    sb.cube("GuideTop", (ROD_W + 1.0, 0.9, 0.2),
            (0.0, 0.0, CAM_Z + 4.7), sb.SCENERY)
    sb.cylinder("Axle", 0.14, CAM_T + 0.7, (0.0, 0.0, CAM_Z), sb.SCENERY,
                verts=16)
    bpy.context.active_object.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    sb.cube("AxlePost", (0.3, 0.3, CAM_Z), (0.0, 0.55, CAM_Z / 2.0), sb.SCENERY)

    rod = sb.cube("Rod", (ROD_W, ROD_W, ROD_H), rod_pos(1), sb.PRIMARY)
    sb.anim_location(rod, ALL_FRAMES, rod_pos)

    sb.add_camera((0.0, -11.0, 4.2), (0.0, 0.0, 3.2), lens=40.0)

    return {"Rod": rod, "Cam": cam}


VQA = {'meta_info': {'scene_id': '037',
                   'category': 'Mechanisms & Machines',
                   'title': 'The Cam',
                   'setup': 'A rotating orange oval cam pushes a blue rod upwards.',
                   'physics_principle': 'Cam and Follower / converting rotary to linear '
                                        'motion'},
     'questions': [{'id': 'Q1',
                    'capability': 'Temporal Reasoning',
                    'question': 'When is the blue rod at its highest point?',
                    'answer': 'When the widest part of the orange cam is underneath it.',
                    'rationale': "The cam's shape determines the follower's height.",
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Latent Variable Inference',
                    'question': 'What causes the rod to move up and down?',
                    'answer': 'The rotation of the irregularly shaped cam pushing against '
                              'it, and gravity pulling it back down.',
                    'rationale': "It's a direct mechanical interaction.",
                    'capability_source': 'Causal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the rod free to move in any direction?',
                    'answer': 'No, it is constrained to move only vertically.',
                    'rationale': 'Its horizontal position and orientation remain constant.',
                    'capability_source': 'Constraints & Latent Variables'},
                   {'id': 'Q4',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the cam was a perfect circle, would the rod move?',
                    'answer': 'No (it would stay at a constant height).',
                    'rationale': "A circular cam has a constant radius, so it wouldn't "
                                 'push the follower up or down.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q5',
                    'capability': 'Physical Stability',
                    'question': 'What keeps the rod in contact with the cam?',
                    'answer': 'Gravity (its own weight).',
                    'rationale': 'Without gravity, the rod might lose contact at the top '
                                 "of the cam's lift.",
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q6',
                    'capability': 'Temporal Reasoning',
                    'question': 'What will happen after the rod reaches its peak?',
                    'answer': 'It will start to move downwards.',
                    'rationale': 'It follows the contour of the rotating cam.',
                    'capability_source': 'Prediction'}]}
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
            "title": "The Cam",
            "primary_object": "Rod",
            "cam_semi_major_m": CAM_A,
            "cam_semi_minor_m": CAM_B,
            "cam_omega_rad_s": OMEGA,
            "lift_law": "h(th) = sqrt(a^2 cos^2 th + b^2 sin^2 th)",
            "max_lift_m": CAM_A,
            "min_lift_m": CAM_B,
            "stroke_m": round(CAM_A - CAM_B, 4),
            "rod_cycles_per_cam_revolution": 2,
            "rod_degrees_of_freedom": "vertical only",
            "circular_cam_would_move_rod": False,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
