"""
Scene 012 - The Chase
=====================
The camera tracks object A, translating at exactly A's 8 m/s. A therefore sits
motionless in frame while the static background pillars stream leftward past it.
Object B, faster at 14 m/s, enters from behind and overtakes.

Physics: in the camera's frame every velocity is reduced by 8 m/s.
    A  ->  0 m/s   (pinned in frame)
    B  ->  +6 m/s  (crosses left to right, overtaking A by frame ~50)
    background -> -8 m/s (streams left)
An object frozen in the image is not an object at rest - it is an object matched
to the camera. The streaming background is the only thing that says so.

Run: blender --background --python scene12.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "012"
SCENE_NAME = "Scene_012_TheChase"

# --- Physics parameters -------------------------------------------------------
V_A = 8.0                 # tracked object, matches the camera
V_B = 14.0                # chaser
A_X0 = 0.0
B_X0 = -11.0              # starts behind, just off the left edge
CUBE = 1.0
CUBE_Z = CUBE / 2.0

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def a_x(frame):
    return A_X0 + V_A * sb.t_of(frame)


def b_x(frame):
    return B_X0 + V_B * sb.t_of(frame)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=600.0)

    # --- Static background: the evidence that "static in frame" != "at rest"
    for i, x in enumerate(range(-40, 121, 8)):
        sb.cube("Pillar_%d" % i, (0.5, 0.5, 4.0), (float(x), 9.0, 2.0),
                sb.SCENERY)
        sb.cube("PillarBase_%d" % i, (1.2, 1.2, 0.2), (float(x), 9.0, 0.1),
                sb.SCENERY_LIGHT)

    # --- Object A: the primary, tracked by the camera ------------------------
    a = sb.cube("ObjectA", (CUBE,) * 3, (A_X0, 0.0, CUBE_Z), sb.PRIMARY)
    sb.anim_location(a, ALL_FRAMES, lambda f: (a_x(f), 0.0, CUBE_Z))

    # --- Object B: the chaser -------------------------------------------------
    b = sb.cube("ObjectB", (CUBE,) * 3, (B_X0, 2.6, CUBE_Z), sb.COUNTERPART)
    sb.anim_location(b, ALL_FRAMES, lambda f: (b_x(f), 2.6, CUBE_Z))

    # --- Tracking camera: translates at exactly V_A --------------------------
    cam = sb.add_camera((A_X0, -15.0, 6.0), (A_X0, 1.0, 1.0), lens=40.0)
    rot = tuple(cam.rotation_euler)
    sb.anim_location(cam, ALL_FRAMES,
                     lambda f: (a_x(f), -15.0, 6.0))
    cam.rotation_euler = rot

    return {"ObjectA": a, "ObjectB": b, "Camera": cam}


VQA = {'meta_info': {'scene_id': '012',
                   'category': 'Relative Motion & Reference Frames',
                   'title': 'The Chase',
                   'setup': 'Camera tracks Object A moving at 8 m/s. Object B chases at 14 '
                            'm/s from behind.',
                   'physics_principle': 'Relative Velocity / Tracking Shot'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the camera stopped moving, what would happen to Object '
                                'A?',
                    'answer': 'It would zoom out of the frame to the right.',
                    'rationale': 'Object A has a high velocity (8 m/s). It only looks '
                                 'static because the camera matches its speed.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does Object B overtake Object A?',
                    'answer': 'Yes.',
                    'rationale': 'Object B starts behind but ends ahead, implying V_B > '
                                 'V_A.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is Object A stationary?',
                    'answer': 'No.',
                    'rationale': 'The background pillars are moving rapidly left, '
                                 "indicating that the 'static' Object A (and camera) are "
                                 'actually moving right.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Are the objects sliding or rolling?',
                    'answer': 'Sliding.',
                    'rationale': 'No rotation is applied to the meshes.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does Object B enter the frame later?',
                    'answer': 'Yes.',
                    'rationale': 'It starts out of frame (behind) and catches up to the '
                                 "camera's view.",
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Why does the background appear to move left?',
                    'answer': 'Because the camera is moving right.',
                    'rationale': 'This is the classic train window effect.',
                    'capability_source': 'Reference Frame Disentanglement'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Can we determine the exact speed difference between A and '
                                'B?',
                    'answer': 'Yes.',
                    'rationale': 'By measuring how fast B passes A (relative speed) in the '
                                 'video, we get V_B - V_A.',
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
            "title": "The Chase",
            "primary_object": "ObjectA",
            "v_a_mps": V_A,
            "v_b_mps": V_B,
            "camera_velocity_mps": V_A,
            "relative_v_b_in_camera_frame_mps": V_B - V_A,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
