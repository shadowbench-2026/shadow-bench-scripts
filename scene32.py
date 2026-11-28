"""
Scene 032 - The Zipline
=======================
A slider runs down a taut rope strung between a high anchor and a low one. It
accelerates the whole way, along a dead-straight path.

Physics: the rope is a one-dimensional constraint. Gravity resolves into a
component along the rope and one across it; only the along-rope component can do
anything, and the rope's tension cancels the rest.

    a = g * (sin(th) - mu * cos(th))
      = 9.81 * (sin 28 - 0.12 * cos 28)
      = 3.56 m/s^2

Constant acceleration, so the slider speeds up steadily (Q2) but nothing like
freefall - it reaches 36% of g (Q7). The across-rope component is exactly
balanced, which is why the path stays straight (Q3) and the slider never leaves
the rope (Q4).

Set the rope horizontal and sin(th) goes to zero: gravity then has no along-rope
component at all and the slider never starts moving (Q1).

Run: blender --background --python scene32.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "032"
SCENE_NAME = "Scene_032_TheZipline"

# --- Physics parameters -------------------------------------------------------
ANGLE_DEG = 28.0
TH = math.radians(ANGLE_DEG)
MU = 0.12
ACCEL = sb.G * (math.sin(TH) - MU * math.cos(TH))

ROPE_LEN = 14.0
TOP = (-6.5, 0.0, 7.6)
DIR = (math.cos(TH), 0.0, -math.sin(TH))
BOTTOM = (TOP[0] + DIR[0] * ROPE_LEN, 0.0, TOP[2] + DIR[2] * ROPE_LEN)

SLIDER = 0.75
HANG = 0.55               # slider centre hangs below the rope

T_END = math.sqrt(2.0 * ROPE_LEN / ACCEL)
END_FRAME = 72
ALL_FRAMES = range(1, END_FRAME + 1)


def slider_pos(frame):
    t = sb.t_of(frame)
    s = min(ROPE_LEN, 0.5 * ACCEL * t * t)
    return (TOP[0] + DIR[0] * s, 0.0, TOP[2] + DIR[2] * s - HANG)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    # Anchor towers - scenery.
    sb.cube("TowerHigh", (0.45, 0.45, TOP[2]), (TOP[0] - 0.4, 0.6, TOP[2] / 2.0),
            sb.SCENERY)
    sb.cube("TowerLow", (0.45, 0.45, BOTTOM[2] + 0.6),
            (BOTTOM[0] + 0.4, 0.6, (BOTTOM[2] + 0.6) / 2.0), sb.SCENERY)

    # The rope: a static straight link between the two anchors.
    rope = sb.cylinder("Rope", 0.06, 1.0, (0, 0, 0), sb.SCENERY, verts=10)
    loc, rot, length = sb.segment_transform(TOP, BOTTOM)
    rope.location = loc
    rope.rotation_euler = rot
    rope.scale = (1.0, 1.0, length)

    slider = sb.cube("Slider", (SLIDER, SLIDER, SLIDER), slider_pos(1),
                     sb.PRIMARY)
    sb.anim_location(slider, ALL_FRAMES, slider_pos)

    # Short hanger linking the slider to the rope, so the constraint is visible.
    hanger = sb.cylinder("Hanger", 0.05, 1.0, (0, 0, 0), sb.SCENERY, verts=8)
    sb.anim_segment(
        hanger, ALL_FRAMES,
        lambda f: (slider_pos(f)[0], 0.0, slider_pos(f)[2] + HANG),
        slider_pos, unit_length=1.0)

    sb.add_camera((0.0, -18.0, 7.0), (0.0, 0.0, 3.0), lens=38.0)

    return {"Slider": slider}


VQA = {'meta_info': {'scene_id': '032',
                   'category': 'Constraints & Collisions',
                   'title': 'The Zipline',
                   'setup': 'A blue slider block moves down a slanted grey rope.',
                   'physics_principle': 'Inclined Plane / Constrained Motion'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the rope was horizontal, would the slider move?',
                    'answer': 'No.',
                    'rationale': 'Gravity acts vertically; no force component would drive '
                                 'horizontal motion.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the slider speed up?',
                    'answer': 'Yes.',
                    'rationale': 'Gravity provides constant acceleration down the slope.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the path straight?',
                    'answer': 'Yes.',
                    'rationale': 'Defined by the taut rope.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the slider fall off?',
                    'answer': 'No.',
                    'rationale': 'It is mechanically constrained.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Is the rope visible?',
                    'answer': 'Yes.',
                    'rationale': 'Wide shot confirms visibility.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Which direction is the slider moving?',
                    'answer': 'Diagonally down-right.',
                    'rationale': 'Following the rope vector.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Is this freefall?',
                    'answer': 'No.',
                    'rationale': 'It is constrained sliding, slower than freefall.',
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
            "title": "The Zipline",
            "primary_object": "Slider",
            "rope_angle_deg": ANGLE_DEG,
            "mu": MU,
            "acceleration_mps2": round(ACCEL, 4),
            "fraction_of_g": round(ACCEL / sb.G, 4),
            "is_freefall": False,
            "path": "straight line",
            "direction": "diagonally down and to the +X side",
            "reaches_bottom_frame": round(1 + T_END * sb.FPS, 2),
            "exit_speed_mps": round(ACCEL * T_END, 4),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
