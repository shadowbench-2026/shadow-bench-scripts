"""
Scene 011 - Camera vs. Object
=============================
The camera PANS left (it rotates in place, it does not translate) while a cube
travels right at a constant 3 m/s. Panning left sweeps the whole world rightward
across the image, so the cube's apparent speed is its own motion PLUS the
induced camera motion - it crosses the frame far faster than 3 m/s would
suggest.

The static posts are the disambiguator. They have zero world velocity, so any
motion they show is purely the camera's; subtracting it from the cube's apparent
motion recovers the cube's true velocity. Without them, no assignment of motion
between camera and object is recoverable from the image.

NOTE: this file was empty in the original set, so its VQA is authored here
rather than preserved. It follows the same seven-capability structure as the
neighbouring scenes.

Run: blender --background --python scene11.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "011"
SCENE_NAME = "Scene_011_CameraVsObject"

# --- Physics parameters -------------------------------------------------------
V_OBJ = 3.0               # m/s, constant, +X
X0 = -9.0
CUBE = 0.9
CUBE_Z = CUBE / 2.0

PAN_TOTAL_DEG = 14.0      # total leftward yaw over the clip
CAM_LOC = (0.0, -14.0, 5.0)
CAM_AIM = (0.0, 3.0, 1.2)

END_FRAME = 44
ALL_FRAMES = range(1, END_FRAME + 1)


def obj_x(frame):
    return X0 + V_OBJ * sb.t_of(frame)


def pan_rad(frame):
    """Yaw offset. Increasing yaw swings the view toward -X, i.e. pans left."""
    frac = (frame - 1) / float(END_FRAME - 1)
    return math.radians(PAN_TOTAL_DEG) * frac


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=400.0)

    # --- Static reference: zero world velocity, so all their apparent motion
    # --- belongs to the camera.
    for i, x in enumerate(range(-24, 25, 6)):
        sb.cube("Post_%d" % i, (0.4, 0.4, 3.2), (float(x), 7.0, 1.6), sb.SCENERY)
        sb.cube("PostBase_%d" % i, (1.0, 1.0, 0.18), (float(x), 7.0, 0.09),
                sb.SCENERY_LIGHT)

    # --- The primary object ---------------------------------------------------
    cube = sb.cube("Object", (CUBE,) * 3, (X0, 0.0, CUBE_Z), sb.PRIMARY)
    sb.anim_location(cube, ALL_FRAMES, lambda f: (obj_x(f), 0.0, CUBE_Z))

    # --- Panning camera: fixed position, animated yaw -------------------------
    cam = sb.add_camera(CAM_LOC, CAM_AIM, lens=40.0)
    base = tuple(cam.rotation_euler)
    sb.anim_rotation(cam, ALL_FRAMES,
                     lambda f: (base[0], base[1], base[2] + pan_rad(f)))
    cam.location = CAM_LOC

    return {"Object": cube, "Camera": cam}


VQA = {'meta_info': {'scene_id': '011',
                   'category': 'Relative Motion & Reference Frames',
                   'title': 'Camera vs. Object',
                   'setup': 'The camera pans left from a fixed position while a blue cube '
                            'travels right at a constant 3 m/s. Static grey posts line the '
                            'background.',
                   'physics_principle': 'Apparent Motion = Object Motion + Camera Motion'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the camera had been locked off instead of panning, how '
                                "would the cube's apparent motion change?",
                    'answer': 'It would appear to move right more slowly.',
                    'rationale': 'The leftward pan adds its own rightward image motion on '
                                 "top of the cube's. Removing the pan leaves only the "
                                 "cube's true 3 m/s.",
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Do the background posts and the cube cross the frame at '
                                'the same rate?',
                    'answer': 'No, the cube crosses faster.',
                    'rationale': 'The posts show the camera motion alone; the cube shows '
                                 'camera motion plus its own velocity.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Are the background posts physically moving?',
                    'answer': 'No.',
                    'rationale': 'They are fixed to the ground. Their apparent drift is '
                                 "entirely produced by the camera's rotation.",
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the cube change speed during the clip?',
                    'answer': 'No.',
                    'rationale': 'It covers equal ground distance in equal time; its '
                                 'velocity is constant.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the cube remain visible for the whole clip?',
                    'answer': 'Yes.',
                    'rationale': 'The pan is sized so the cube stays within the frame from '
                                 'start to finish.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Is the camera translating sideways or rotating in place?',
                    'answer': 'Rotating in place (panning).',
                    'rationale': 'A translation would produce parallax: near and far posts '
                                 'would shift by different amounts. Here every post shifts '
                                 'together, which is the signature of pure rotation.',
                    'capability_source': 'Reference Frame Disentanglement'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': "Without the static posts, could the cube's true speed be "
                                'recovered from the video?',
                    'answer': 'No.',
                    'rationale': 'Any apparent motion could be explained by an infinite '
                                 'family of camera-motion and object-motion pairs. The '
                                 'static reference is what makes the decomposition unique.',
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
            "title": "Camera vs. Object",
            "primary_object": "Object",
            "object_velocity_mps": V_OBJ,
            "camera_motion": "pure yaw (pan left), no translation",
            "pan_total_deg": PAN_TOTAL_DEG,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
