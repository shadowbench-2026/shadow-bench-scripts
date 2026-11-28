"""
Scene 039 - The Scissor Lift
============================
A scissor linkage. The left foot is pinned; the right foot is drawn inward, and
the platform rises.

Physics: the two arms are rigid bars of fixed length L pinned at their crossing
point. With the feet separated by w, the geometry is forced:

    h(w) = sqrt(L^2 - w^2)

so pulling the feet together raises the platform. Differentiating gives the
mechanical advantage:

    dh/dw = -w / sqrt(L^2 - w^2)

which exceeds 1 in magnitude whenever w > L/sqrt(2). The span here runs
4.5 m -> 3.2 m with L = 5, so |dh/dw| stays above 1 throughout and the vertical
travel is larger than the horizontal input (Q2).

The platform stays level because both arms are the same length and the linkage
is symmetric: the two top pins rise by exactly the same amount at every instant
(Q3). The ball riding on top is carried up with it.

Run: blender --background --python scene39.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "039"
SCENE_NAME = "Scene_039_TheScissorLift"

# --- Geometry -----------------------------------------------------------------
ARM_L = 5.0
W_START = 4.5
W_END = 3.2
FOOT_LEFT = 0.0           # pinned

PLATFORM_T = 0.22
BALL_R = 0.42
ARM_R = 0.12

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def span(frame):
    frac = (frame - 1) / float(END_FRAME - 1)
    return W_START + (W_END - W_START) * frac


def height(w):
    return math.sqrt(max(0.0, ARM_L ** 2 - w ** 2))


def platform_z(frame):
    return height(span(frame)) + PLATFORM_T / 2.0


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Ground rail the sliding foot runs in - scenery.
    sb.cube("Rail", (7.0, 1.8, 0.1), (2.4, 0.0, 0.05), sb.SCENERY)

    # The two arms, drawn as real links between their end pins each frame.
    arm_a = sb.cylinder("ArmA", ARM_R, 1.0, (0, 0, 0), sb.SCENERY_LIGHT,
                        verts=12)
    sb.anim_segment(
        arm_a, ALL_FRAMES,
        lambda f: (FOOT_LEFT, 0.0, 0.05),
        lambda f: (span(f), 0.0, height(span(f))), unit_length=1.0)

    arm_b = sb.cylinder("ArmB", ARM_R, 1.0, (0, 0, 0), sb.SCENERY_LIGHT,
                        verts=12)
    sb.anim_segment(
        arm_b, ALL_FRAMES,
        lambda f: (span(f), 0.0, 0.05),
        lambda f: (FOOT_LEFT, 0.0, height(span(f))), unit_length=1.0)

    # The sliding base foot is the input the questions refer to.
    foot = sb.cube("BaseFoot", (0.6, 1.2, 0.4), (W_START, 0.0, 0.2),
                   sb.COUNTERPART)
    sb.anim_location(foot, ALL_FRAMES, lambda f: (span(f), 0.0, 0.2))
    sb.cube("PinnedFoot", (0.6, 1.2, 0.4), (FOOT_LEFT, 0.0, 0.2), sb.SCENERY)

    # Platform: light, because it is what the ball's shadow lands on.
    plat = sb.cube("Platform", (6.2, 1.8, PLATFORM_T),
                   (2.2, 0.0, platform_z(1)), sb.SURFACE)
    sb.anim_location(plat, ALL_FRAMES, lambda f: (2.2, 0.0, platform_z(f)))

    ball = sb.sphere("Ball", BALL_R, (2.2, 0.0, platform_z(1) + PLATFORM_T / 2.0
                                      + BALL_R), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES,
                     lambda f: (2.2, 0.0,
                                platform_z(f) + PLATFORM_T / 2.0 + BALL_R))

    sb.add_camera((2.2, -12.0, 4.5), (2.2, 0.0, 2.6), lens=40.0)

    return {"Ball": ball, "Platform": plat, "BaseFoot": foot}


VQA = {'meta_info': {'scene_id': '039',
                   'category': 'Mechanisms & Machines',
                   'title': 'The Scissor Lift',
                   'setup': 'A scissor linkage expands vertically as the orange base moves '
                            'inwards.',
                   'physics_principle': 'Pantograph Mechanism / Mechanical Advantage'},
     'questions': [{'id': 'Q1',
                    'capability': 'Latent Variable Inference',
                    'question': 'What causes the platform to rise?',
                    'answer': 'The horizontal compression of the base feet.',
                    'rationale': 'Narrowing the base of the X-linkage forces the arms to '
                                 'become more vertical.',
                    'capability_source': 'Causal Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Reference Frames',
                    'question': 'Is the vertical motion larger than the horizontal input?',
                    'answer': 'Yes (at this angle).',
                    'rationale': 'Scissor lifts provide kinematic advantage (more lift for '
                                 'less squeeze) when starting from a flat position.',
                    'capability_source': 'Geometric Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Why does the platform stay flat?',
                    'answer': 'The symmetrical linkage maintains parallel motion.',
                    'rationale': 'The geometry ensures the top edge remains parallel to '
                                 'the bottom edge.',
                    'capability_source': 'Constraints'},
                   {'id': 'Q4',
                    'capability': 'Temporal Reasoning',
                    'question': 'What happens to the blue ball?',
                    'answer': 'It is lifted up.',
                    'rationale': 'It sits on the platform.',
                    'capability_source': 'Prediction'},
                   {'id': 'Q5',
                    'capability': 'Physical Stability',
                    'question': 'Is the mechanism anchored?',
                    'answer': 'Yes, the left foot is pinned.',
                    'rationale': 'Without an anchor, the whole assembly might slide '
                                 'instead of lifting.',
                    'capability_source': 'Physical Stability'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    rise = height(W_END) - height(W_START)
    squeeze = W_START - W_END
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "The Scissor Lift",
            "primary_object": "Ball",
            "arm_length_m": ARM_L,
            "span_start_m": W_START,
            "span_end_m": W_END,
            "height_law": "h = sqrt(L^2 - w^2)",
            "height_start_m": round(height(W_START), 4),
            "height_end_m": round(height(W_END), 4),
            "horizontal_input_m": round(squeeze, 4),
            "vertical_output_m": round(rise, 4),
            "mechanical_advantage": round(rise / squeeze, 4),
            "left_foot_pinned": True,
            "platform_stays_level": True,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
