"""
Scene 010 - The Coriolis Effect
===============================
A ball is rolled outward from the centre of a platform that turns at a constant
1.2 rad/s. In the GROUND frame the ball travels a dead-straight line at 4 m/s -
no sideways force acts on it at all. The camera, however, is bolted to the
platform, and in that rotating frame the same straight line reads as a curve
bending away from the direction of spin.

Physics: the Coriolis "force" is fictitious. It is what you must invent to keep
F = ma working inside a rotating frame; the ball itself is doing nothing but
obeying Newton's first law.

About the moving camera - it is not incidental, it is the whole experiment. A
static camera would show a straight line and there would be no effect to see.
The curve exists only for an observer who turns with the platform, so the camera
is parented to the platform rig. The radial grid lines give the viewer the
rotating frame's own axes to judge the deflection against.

Run: blender --background --python scene10.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "010"
SCENE_NAME = "Scene_010_CoriolisEffect"

# --- Physics parameters -------------------------------------------------------
DISC_R = 5.0
DISC_T = 0.2
DISC_TOP = DISC_T
OMEGA = 1.2               # rad/s, constant
V_BALL = 4.0              # m/s, straight along +Y in the GROUND frame
BALL_R = 0.3
BALL_Z_DISC = DISC_TOP + BALL_R
BALL_Z_GROUND = BALL_R

ROLL_FRAME = 6
END_FRAME = 46
ALL_FRAMES = range(1, END_FRAME + 1)

T_ROLL = sb.t_of(ROLL_FRAME)
T_LEAVE_DISC = T_ROLL + DISC_R / V_BALL      # crosses the rim at r = 5


def theta(t):
    return OMEGA * t


def ball_pos(frame):
    t = sb.t_of(frame)

    if t <= T_ROLL:
        return (0.0, 0.0, BALL_Z_DISC)

    if t <= T_LEAVE_DISC:
        # Straight line in the ground frame, still supported by the disc.
        return (0.0, V_BALL * (t - T_ROLL), BALL_Z_DISC)

    p0 = (0.0, V_BALL * (T_LEAVE_DISC - T_ROLL), BALL_Z_DISC)
    return sb.ballistic(p0, (0.0, V_BALL, 0.0), t - T_LEAVE_DISC,
                        ground_z=BALL_Z_GROUND, restitution=0.2, mu=0.35)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    bpy.ops.object.empty_add(location=(0, 0, 0))
    rig = bpy.context.active_object
    rig.name = "TurntableRig"

    # The disc top is this scene's shadow receiver, so it is light and
    # desaturated. The turntable's identity as the counterpart body is carried
    # by an orange rim around it instead of by the surface the shadow lands on.
    rim = sb.cylinder("TurntableRim", DISC_R + 0.18, DISC_T * 0.85,
                      (0, 0, DISC_T * 0.42), sb.COUNTERPART)
    rim.parent = rig

    disc = sb.cylinder("Turntable", DISC_R, DISC_T, (0, 0, DISC_T / 2.0),
                       sb.SURFACE)
    disc.parent = rig

    # Radial spokes: the rotating frame's own coordinate grid, which is what
    # makes the deflection measurable rather than merely visible.
    for i in range(4):
        spoke = sb.cube("Spoke_%d" % i, (DISC_R * 2.0 - 0.2, 0.18, 0.06),
                        (0, 0, DISC_TOP + 0.03), sb.SCENERY)
        spoke.rotation_euler = (0.0, 0.0, i * math.pi / 4.0)
        spoke.parent = rig

    sb.anim_rotation(rig, ALL_FRAMES, lambda f: (0.0, 0.0, theta(sb.t_of(f))))

    # The ball is NOT parented - it lives in the inertial ground frame.
    ball = sb.sphere("Ball", BALL_R, (0, 0, BALL_Z_DISC), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    # Camera bolted to the platform: this is what creates the rotating frame.
    # It is aimed while the rig is still at identity, then parented, so the
    # local transform it keeps is exactly the aim computed here.
    cam = sb.add_camera((0.0, -12.0, 8.0), (0.0, 0.0, 0.5), lens=38.0)
    cam.parent = rig

    return {"Ball": ball, "Turntable": disc, "Camera": cam}


VQA = {'meta_info': {'scene_id': '010',
                   'category': 'Relative Motion & Reference Frames',
                   'title': 'The Coriolis Effect',
                   'setup': 'A ball is rolled from the center of a platform towards the '
                            'edge. The camera rotates with the platform.',
                   'physics_principle': 'Coriolis Force (Fictitious Force in Rotating '
                                        'Frame)'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the camera were detached from the platform and held '
                                'static, what path would the ball trace?',
                    'answer': 'A straight line.',
                    'rationale': 'In the inertial (ground) frame, there are no lateral '
                                 'forces on the ball (assuming low friction), so it '
                                 'travels straight.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the ball reach the edge of the platform?',
                    'answer': 'Yes.',
                    'rationale': 'The radial velocity remains positive, so it eventually '
                                 'crosses the perimeter.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is there a real physical force pushing the ball sideways?',
                    'answer': 'No.',
                    'rationale': 'The curve is an artifact of the rotating reference frame '
                                 '(Coriolis effect), not a physical force like magnetism '
                                 'or wind.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the ball roll smoothly or bounce?',
                    'answer': 'Smoothly.',
                    'rationale': 'The surface is flat and the initial velocity is purely '
                                 'horizontal.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the ball disappear from view?',
                    'answer': 'No.',
                    'rationale': 'The camera rotates to follow the platform sector, '
                                 'keeping the ball (mostly) in field of view.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Why does the ball appear to curve to the side?',
                    'answer': 'Because the camera is rotating.',
                    'rationale': 'The floor moves underneath the ball, but since the '
                                 'camera is locked to the floor, it looks like the ball is '
                                 'deviating.',
                    'capability_source': 'Reference Frame Disentanglement'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Can we determine if the platform is spinning just by '
                                "looking at the ball's path relative to the grid lines?",
                    'answer': 'Yes.',
                    'rationale': 'In a static frame, a ball rolls straight across grid '
                                 'lines. Here, it curves across them, indicating either '
                                 'the ball is turning or the grid is turning.',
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
            "title": "The Coriolis Effect",
            "primary_object": "Ball",
            "platform_omega_rad_s": OMEGA,
            "ball_ground_frame_velocity_mps": [0.0, V_BALL, 0.0],
            "ball_ground_frame_path": "straight line",
            "roll_frame": ROLL_FRAME,
            "leaves_disc_frame": round(1 + T_LEAVE_DISC * sb.FPS, 2),
            "platform_rotation_during_traverse_rad": round(
                OMEGA * (T_LEAVE_DISC - T_ROLL), 4),
            "camera": "parented to the platform (rotating frame)",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
