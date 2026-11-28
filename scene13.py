"""
Scene 013 - Parallax
====================
Nothing in this scene moves. The camera translates sideways, and the three depth
layers smear across the image at rates inversely proportional to their distance.

    apparent angular rate ~ V_camera / depth

    foreground posts   at   5 m  ->  fastest
    the primary cube   at  15 m  ->  mid
    background slabs   at  40 m  ->  nearly still

Depths are measured from the camera and match the figures quoted in this
scene's preserved VQA setup text exactly.

Depth is therefore readable from motion alone, with no stereo and no size cue.
The layers are deliberately placed so a foreground post sweeps across the cube
partway through: that occlusion is a second, independent depth cue.

Run: blender --background --python scene13.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "013"
SCENE_NAME = "Scene_013_Parallax"

# --- Scene geometry -----------------------------------------------------------
CAM_Y = -1.0
FG_DEPTH = 5.0        # metres FROM THE CAMERA
MID_DEPTH = 15.0
BG_DEPTH = 40.0

V_CAM = 3.0               # m/s sideways, +X
CAM_X0 = -4.5
CUBE = 1.6

END_FRAME = 52
ALL_FRAMES = range(1, END_FRAME + 1)


def cam_x(frame):
    return CAM_X0 + V_CAM * sb.t_of(frame)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=600.0)

    # --- Foreground: nearest, so fastest across the frame --------------------
    for i, x in enumerate([-9.0, -4.5, 0.0, 4.5, 9.0]):
        sb.cube("FgPost_%d" % i, (0.3, 0.3, 3.2), (x, CAM_Y + FG_DEPTH, 1.6),
                sb.SCENERY)

    # --- Midground: the primary object ---------------------------------------
    cube = sb.cube("MidCube", (CUBE,) * 3,
                   (1.0, CAM_Y + MID_DEPTH, CUBE / 2.0), sb.PRIMARY)

    # --- Background: far enough that it barely shifts -------------------------
    for i, x in enumerate([-34.0, -16.0, 2.0, 20.0, 38.0]):
        sb.cube("BgSlab_%d" % i, (11.0, 2.0, 7.0), (x, CAM_Y + BG_DEPTH, 3.5),
                sb.SCENERY_LIGHT)

    # --- Sideways-tracking camera: pure translation, fixed aim direction -----
    cam = sb.add_camera((CAM_X0, CAM_Y, 5.0), (CAM_X0, CAM_Y + 15.0, 1.2),
                        lens=40.0)
    rot = tuple(cam.rotation_euler)
    sb.anim_location(cam, ALL_FRAMES, lambda f: (cam_x(f), CAM_Y, 5.0))
    cam.rotation_euler = rot

    return {"MidCube": cube, "Camera": cam}


VQA = {'meta_info': {'scene_id': '013',
                   'category': 'Relative Motion & Reference Frames',
                   'title': 'Parallax',
                   'setup': 'Static scene. Camera moves sideways. Objects at 5m, 15m, and '
                            '40m depths.',
                   'physics_principle': 'Motion Parallax (Depth Cue)'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the camera moved twice as fast, how would the motion '
                                'of the background mountains change?',
                    'answer': 'They would appear to move faster.',
                    'rationale': 'Apparent speed = V_camera / Depth. Doubling V_camera '
                                 'doubles apparent speed for all layers.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Which objects leave the frame first?',
                    'answer': 'The foreground posts.',
                    'rationale': 'Because they have the highest apparent velocity, they '
                                 'traverse the screen width quickest.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Which objects are closest to the camera?',
                    'answer': 'The dark vertical posts.',
                    'rationale': 'We infer they are closest because they move across the '
                                 'screen faster than the blue cube or grey mountains.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Are the mountains physically moving?',
                    'answer': 'No.',
                    'rationale': 'Their apparent motion is consistent with being static '
                                 'background elements in a moving camera shot.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the blue cube disappear behind the foreground posts?',
                    'answer': 'Yes, briefly.',
                    'rationale': 'As the camera moves, the parallax effect causes the '
                                 'foreground posts to slide in front of the midground '
                                 'subject.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Is the blue cube moving to the left, or is the camera '
                                'moving to the right?',
                    'answer': 'Camera moving to the right.',
                    'rationale': 'The entire scene (foreground, midground, background) '
                                 'shifts left coherently, which implies camera motion.',
                    'capability_source': 'Reference Frame Disentanglement'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Can we determine the exact distance to the mountains?',
                    'answer': 'Only relative distance.',
                    'rationale': 'Without knowing the exact camera speed or focal length, '
                                 "we can only say they are 'far', not '40 meters'.",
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
            "title": "Parallax",
            "primary_object": "MidCube",
            "camera_velocity_mps": V_CAM,
            "camera_motion": "pure sideways translation, no rotation",
            "layer_depths_m": {"foreground": FG_DEPTH, "midground": MID_DEPTH,
                               "background": BG_DEPTH},
            "all_objects_static": True,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
