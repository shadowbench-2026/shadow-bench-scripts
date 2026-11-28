"""
Scene 015 - Zoom vs. Move (Dolly In)
====================================
The camera DOLLIES forward at a constant 3.5 m/s through a static scene. Nothing
in the world moves and the focal length never changes.

The tell that separates a dolly from a zoom is differential magnification. A
zoom scales the whole image uniformly - every depth grows by the same factor. A
dolly does not:

    magnification ~ 1 / distance

    foreground pillars start  5 m away -> distance shrinks to 1.5 m : 3.3x growth
    background wall starts   40 m away -> distance shrinks to 36.5 m: 1.1x growth

So the pillars swing outward past the frame edge while the wall barely changes.
That divergence is the parallax a zoom can never produce, and it is what Q3 asks
the model to detect.

Run: blender --background --python scene15.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "015"
SCENE_NAME = "Scene_015_DollyIn"

# --- Scene geometry -----------------------------------------------------------
V_CAM = 3.5               # m/s forward, +Y
CAM_Y0 = -6.0
CAM_Z = 3.0

PILLAR_Y = -1.0           # 5 m ahead of the camera at t=0
WALL_Y = 34.0             # 40 m ahead at t=0
CUBE = 1.5

END_FRAME = 52
ALL_FRAMES = range(1, END_FRAME + 1)


def cam_y(frame):
    return CAM_Y0 + V_CAM * sb.t_of(frame)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=600.0)

    # --- Foreground pillars: the camera passes between them ------------------
    for i, x in enumerate([-3.2, 3.2]):
        sb.cube("Pillar_%d" % i, (0.7, 0.7, 6.5), (x, PILLAR_Y, 3.25),
                sb.SCENERY)
    for i, x in enumerate([-6.6, 6.6]):
        sb.cube("PillarOuter_%d" % i, (0.7, 0.7, 6.5), (x, PILLAR_Y + 5.0, 3.25),
                sb.SCENERY)

    # --- Background wall: far enough to barely change size -------------------
    sb.cube("BackWall", (44.0, 1.2, 11.0), (0.0, WALL_Y, 5.5), sb.SCENERY_LIGHT)

    # --- The primary object, parked midway between the two layers ------------
    cube = sb.cube("Marker", (CUBE,) * 3, (0.0, 13.0, CUBE / 2.0), sb.PRIMARY)

    # --- Dollying camera: pure forward translation, focal length fixed -------
    cam = sb.add_camera((0.0, CAM_Y0, CAM_Z), (0.0, WALL_Y, 3.2), lens=38.0)
    rot = tuple(cam.rotation_euler)
    sb.anim_location(cam, ALL_FRAMES, lambda f: (0.0, cam_y(f), CAM_Z))
    cam.rotation_euler = rot

    return {"Marker": cube, "Camera": cam}


VQA = {'meta_info': {'scene_id': '015',
                   'category': 'Optics & Perspective',
                   'title': 'Zoom vs. Move (Dolly In)',
                   'setup': 'Static scene with foreground pillars and background wall. '
                            'Camera moves forward (Dolly In).',
                   'physics_principle': 'Perspective Distortion vs. Uniform Scaling'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the camera had zoomed in (changed focal length) '
                                'instead of moving, how would the image differ?',
                    'answer': 'The foreground and background would scale up equally.',
                    'rationale': 'Zooming is 2D scaling; moving is 3D traversal. In a '
                                 'zoom, the distance ratio between objects remains '
                                 'visually constant (flat compression).',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the foreground grow faster or slower than the '
                                'background?',
                    'answer': 'Faster.',
                    'rationale': 'Because distance to foreground decreases by a larger '
                                 'percentage than distance to background.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Did the camera move physically, or was it a '
                                'digital/optical zoom?',
                    'answer': 'Physical move.',
                    'rationale': 'We observe the parallax effect: the foreground pillars '
                                 'move outwards relative to the central background, '
                                 'changing the occlusion/reveal of the scene.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Did the objects themselves change size?',
                    'answer': 'No.',
                    'rationale': 'Rigid body dimensions are constant; only the projection '
                                 'changed.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the background wall disappear?',
                    'answer': 'No.',
                    'rationale': 'It remains in the center of the frame, simply getting '
                                 'larger.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Why do the foreground pillars appear to move apart?',
                    'answer': 'Because the camera is getting closer to passing between '
                              'them.',
                    'rationale': 'As we approach, the visual angle subtended by the gap '
                                 'increases.',
                    'capability_source': 'Reference Frame Disentanglement'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Can we estimate the depth of the scene from this '
                                'movement?',
                    'answer': 'Yes.',
                    'rationale': 'The difference in expansion rates serves as a strong '
                                 'depth cue (Structure from Motion).',
                    'capability_source': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    travel = V_CAM * sb.t_of(END_FRAME)
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "Zoom vs. Move (Dolly In)",
            "primary_object": "Marker",
            "camera_motion": "dolly (translation)",
            "focal_length_mm": 38.0,
            "focal_length_changed": False,
            "camera_travel_m": round(travel, 4),
            "foreground_magnification": round(
                (PILLAR_Y - CAM_Y0) / max(0.1, PILLAR_Y - cam_y(END_FRAME)), 3),
            "background_magnification": round(
                (WALL_Y - CAM_Y0) / (WALL_Y - cam_y(END_FRAME)), 3),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
