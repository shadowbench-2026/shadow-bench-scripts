"""
Scene 014 - The Flyby
=====================
Two cubes of identical size travel at an identical 10 m/s past a locked-off
camera. One is near (5 m), one is far (20 m). Their angular speeds differ by the
depth ratio, so the near cube appears to move exactly 4x faster despite the
two being physically identical in size and speed.

    angular rate = v / depth
    near : 10 / 5  = 2.00 rad/s
    far  : 10 / 20 = 0.50 rad/s

The floor grid is the control. It is static and evenly spaced, so both cubes can
be timed against it: they cross the same number of grid lines per second, which
is what proves the speeds are equal and the difference is pure perspective.

Run: blender --background --python scene14.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "014"
SCENE_NAME = "Scene_014_TheFlyby"

# --- Physics parameters -------------------------------------------------------
V = 10.0                  # identical for both cubes
CAM_Y = -6.0
NEAR_DEPTH = 5.0          # metres FROM THE CAMERA
FAR_DEPTH = 20.0
CUBE = 1.2                # identical for both
CUBE_Z = CUBE / 2.0

NEAR_X0 = -2.8            # just off the left edge at its own depth
FAR_X0 = -10.5

END_FRAME = 26
ALL_FRAMES = range(1, END_FRAME + 1)


def pos_x(x0, frame):
    return x0 + V * sb.t_of(frame)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=600.0)

    # --- Static depth grid: the control that makes the speeds comparable -----
    for i, x in enumerate(range(-30, 31, 5)):
        sb.cube("GridX_%d" % i, (0.12, 46.0, 0.04), (float(x), CAM_Y + 15.0, 0.02),
                sb.SCENERY)
    for i, y in enumerate(range(-4, 33, 6)):
        sb.cube("GridY_%d" % i, (60.0, 0.12, 0.04), (0.0, float(y), 0.02),
                sb.SCENERY)

    # --- Near cube: the counterpart (high apparent speed) --------------------
    near = sb.cube("NearCube", (CUBE,) * 3, (NEAR_X0, CAM_Y + NEAR_DEPTH, CUBE_Z),
                   sb.COUNTERPART)
    sb.anim_location(near, ALL_FRAMES,
                     lambda f: (pos_x(NEAR_X0, f), CAM_Y + NEAR_DEPTH, CUBE_Z))

    # --- Far cube: the primary (low apparent speed, same true speed) ---------
    far = sb.cube("FarCube", (CUBE,) * 3, (FAR_X0, CAM_Y + FAR_DEPTH, CUBE_Z),
                  sb.PRIMARY)
    sb.anim_location(far, ALL_FRAMES,
                     lambda f: (pos_x(FAR_X0, f), CAM_Y + FAR_DEPTH, CUBE_Z))

    # --- Locked-off camera ----------------------------------------------------
    sb.add_camera((0.0, CAM_Y, 1.8), (0.0, CAM_Y + 16.0, 0.9), lens=35.0)

    return {"NearCube": near, "FarCube": far}


VQA = {'meta_info': {'scene_id': '014',
                   'category': 'Relative Motion & Reference Frames',
                   'title': 'The Flyby',
                   'setup': 'Two identical cubes move at the same speed (10 m/s). The '
                            'Orange one is close (5m away), the Blue one is far (20m '
                            'away).',
                   'physics_principle': 'Angular Velocity vs Linear Velocity'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the blue cube were moved to the same depth as the '
                                'orange cube, would it appear to move faster or slower?',
                    'answer': 'Faster.',
                    'rationale': 'It would cross the visual field in less time, matching '
                                 "the orange cube's apparent speed.",
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Which object covers the width of the screen in less time?',
                    'answer': 'The orange (close) object.',
                    'rationale': 'Due to parallax/perspective, closer objects have higher '
                                 'angular velocity.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Do the objects have the same physical velocity?',
                    'answer': 'Yes.',
                    'rationale': 'They cross the grid lines at the same rate.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Are the objects changing size?',
                    'answer': 'No.',
                    'rationale': 'Any apparent size difference is due to constant '
                                 'perspective scaling.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the orange object stay in frame the whole time?',
                    'answer': 'No (or barely).',
                    'rationale': 'It enters and exits the frame boundaries faster than the '
                                 'blue object.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Is the camera moving?',
                    'answer': 'No.',
                    'rationale': 'The grid lines on the floor remain static in the frame.',
                    'capability_source': 'Reference Frame Disentanglement'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Without depth cues (grid), could we tell they are the '
                                'same speed?',
                    'answer': 'No.',
                    'rationale': 'A slow close object and a fast far object are visually '
                                 'indistinguishable without context.',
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
            "title": "The Flyby",
            "primary_object": "FarCube",
            "true_speed_both_mps": V,
            "near_depth_m": NEAR_DEPTH,
            "far_depth_m": FAR_DEPTH,
            "apparent_angular_rate_ratio": round(FAR_DEPTH / NEAR_DEPTH, 4),
            "cube_size_m": CUBE,
            "camera_motion": "static",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
