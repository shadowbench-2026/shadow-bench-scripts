"""
Scene 022 - The Barred Door
===========================
A slider runs at a constant 6 m/s into a beam bolted across its path. The beam
does not budge; the slider rebounds.

Physics: the beam is effectively infinite-mass (bolted to the ground), so the
collision is a wall bounce. Momentum is not conserved within the visible pair -
it is passed into the ground through the beam's mounts, which is exactly why the
beam can stop a moving object without moving itself.

    v_after = -e * v_before,   e = 0.55

The rebound is deliberately sub-elastic so the slider leaves slower than it
arrived, and the impact lands mid-clip so the approach, the contact and the
aftermath are all sampled (Q2).

Run: blender --background --python scene22.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "022"
SCENE_NAME = "Scene_022_TheBarredDoor"

# --- Physics parameters -------------------------------------------------------
V = 6.0
E_REST = 0.55
MU_AFTER = 0.35           # ground friction slows the rebound

SLIDER = (1.4, 1.4, 1.0)
SLIDER_Z = SLIDER[2] / 2.0
X0 = -11.0

BEAM_X = 2.0
BEAM_T = 0.5
CONTACT_X = BEAM_X - BEAM_T / 2.0 - SLIDER[0] / 2.0

T_HIT = (CONTACT_X - X0) / V

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def slider_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (X0 + V * t, 0.0, SLIDER_Z)
    # Rebound, then decelerate under ground friction to a stop.
    dt = t - T_HIT
    v0 = E_REST * V
    decel = MU_AFTER * sb.G
    t_stop = v0 / decel
    d = (v0 * dt - 0.5 * decel * dt * dt) if dt < t_stop else (0.5 * v0 * t_stop)
    return (CONTACT_X - d, 0.0, SLIDER_Z)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # The beam: immovable, and visibly anchored so "why doesn't it move" has a
    # visual answer rather than needing to be taken on faith.
    sb.cube("Beam", (BEAM_T, 6.0, 2.2), (BEAM_X, 0.0, 1.1), sb.COUNTERPART)
    for y in (-2.9, 2.9):
        sb.cube("BeamMount_%d" % int(y * 10), (1.0, 0.7, 2.6),
                (BEAM_X, y, 1.3), sb.COUNTERPART_DARK)

    for i, x in enumerate(range(-12, 5, 2)):
        sb.cube("Tick_%d" % i, (0.12, 0.7, 0.05), (float(x), 3.6, 0.025),
                sb.SCENERY)

    slider = sb.cube("Slider", SLIDER, (X0, 0.0, SLIDER_Z), sb.PRIMARY)
    sb.anim_location(slider, ALL_FRAMES, slider_pos)

    sb.add_camera((-3.0, -15.0, 8.0), (-3.0, -0.5, 0.9), lens=40.0)

    return {"Slider": slider}


VQA = {'meta_info': {'scene_id': '022',
                   'category': 'Constraints & Collisions',
                   'title': 'The Barred Door',
                   'setup': 'A blue slider moves rapidly into a fixed orange beam.',
                   'physics_principle': 'Collision / Physical Constraint'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the orange beam was removed, would the slider stop?',
                    'answer': 'No.',
                    'rationale': "Without the obstacle, Newton's first law implies "
                                 'continuous motion (assuming negligible friction).',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the collision occur at the start or middle of the '
                                'video?',
                    'answer': 'Middle.',
                    'rationale': 'We see the approach, the impact, and the aftermath.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Does the slider pass through the beam?',
                    'answer': 'No.',
                    'rationale': 'It bounces off, respecting the solidity of the object.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the beam move?',
                    'answer': 'No.',
                    'rationale': 'It acts as an immovable static object.',
                    'capability_source': 'Physical Stability'}]}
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
            "title": "The Barred Door",
            "primary_object": "Slider",
            "approach_speed_mps": V,
            "restitution": E_REST,
            "rebound_speed_mps": round(E_REST * V, 4),
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "beam_moves": False,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
