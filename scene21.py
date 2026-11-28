"""
Scene 021 - The Tether
======================
A ball swings around a pole on a rigid tether. This is a true conical pendulum,
not an arbitrary circle: the cone angle and the angular rate are locked to each
other by the force balance.

    vertical:   T cos(th) = m g
    horizontal: T sin(th) = m w^2 r,    r = L sin(th)
    dividing:   w = sqrt( g / (L cos th) )

With L = 4.0 m and th = 50 deg that fixes w = 1.953 rad/s. Nothing here is
hand-tuned to look right - pick the rope length and the cone angle and the
period follows.

The tether is drawn as a real link between pivot and ball on every frame, so
"the rope keeps the radius constant" is visible rather than asserted.

The original VQA for this scene carries only three questions; it is preserved
exactly as found rather than padded out.

Run: blender --background --python scene21.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "021"
SCENE_NAME = "Scene_021_TheTether"

# --- Physics parameters -------------------------------------------------------
L_ROPE = 4.0
THETA = math.radians(50.0)        # cone half-angle from vertical
POLE_TOP = 5.4
POLE_R = 0.22
BALL_R = 0.42

R_ORBIT = L_ROPE * math.sin(THETA)
OMEGA = math.sqrt(sb.G / (L_ROPE * math.cos(THETA)))
BALL_Z = POLE_TOP - L_ROPE * math.cos(THETA)
PIVOT = (0.0, 0.0, POLE_TOP)

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def ball_pos(frame):
    a = OMEGA * sb.t_of(frame)
    return (R_ORBIT * math.cos(a), R_ORBIT * math.sin(a), BALL_Z)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Pole and tether are scenery: they constrain the motion but no question
    # asks about their own trajectory.
    sb.cube("Pole", (POLE_R * 2, POLE_R * 2, POLE_TOP),
            (0, 0, POLE_TOP / 2.0), sb.SCENERY)
    sb.cube("PoleBase", (1.6, 1.6, 0.18), (0, 0, 0.09), sb.SCENERY_LIGHT)

    tether = sb.cylinder("Tether", 0.055, 1.0, (0, 0, 0), sb.SCENERY, verts=12)
    sb.anim_segment(tether, ALL_FRAMES, lambda f: PIVOT, ball_pos,
                    unit_length=1.0)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    sb.add_camera((0.0, -13.0, 8.0), (0.0, 0.0, 2.6), lens=40.0)

    return {"Ball": ball}


VQA = {'meta_info': {'scene_id': '021',
                   'category': 'Circular Motion & Gravity',
                   'title': 'The Tether',
                   'setup': 'A blue ball swings around a central pole, connected by a '
                            'rigid grey tether.',
                   'physics_principle': 'Tension as Centripetal Force'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the rope disappeared, how would the ball move?',
                    'answer': 'Straight line tangent to the circle.',
                    'rationale': 'Without tension, inertia dominates.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the ball get closer to the pole?',
                    'answer': 'No.',
                    'rationale': 'The rigid tether maintains a constant radius.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the rope under tension or compression?',
                    'answer': 'Tension.',
                    'rationale': 'It pulls the ball inward to maintain the circular path.',
                    'capability_source': 'Latent Variable Inference'}]}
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
            "title": "The Tether",
            "primary_object": "Ball",
            "rope_length_m": L_ROPE,
            "cone_angle_deg": round(math.degrees(THETA), 4),
            "orbit_radius_m": round(R_ORBIT, 4),
            "omega_rad_s": round(OMEGA, 4),
            "period_s": round(2 * math.pi / OMEGA, 4),
            "speed_mps": round(OMEGA * R_ORBIT, 4),
            "rope_tension_N_per_kg": round(sb.G / math.cos(THETA), 4),
            "radius_constant": True,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
