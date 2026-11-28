"""
Scene 024 - The Trapdoor
========================
A ball rolls onto a hinged floor panel. The panel is unlatched, so the ball's
weight swings it open and the ball drops into the pit beneath.

Physics, in three stages:

1. The ball rolls at constant speed to the hinge line.
2. The panel, a uniform plate hinged along one edge, falls under its own weight
   and the ball's. A uniform plate released from horizontal obeys

       th'' = -(3g / 2L) * cos(th)

   integrated here with the fixed-step RK4 in sb_common (no closed form). The
   ball rides the panel surface, carried round by rotate_about while keeping
   the horizontal velocity it arrived with.
3. Past a release angle the panel drops away faster than the ball can follow, so
   the ball separates and free-falls into the pit. Its release velocity is taken
   as the central difference of its own contact-stage position, so the handoff
   is continuous rather than a visible jump.

Run: blender --background --python scene24.py
"""

import bpy
import os
import sys
import math
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "024"
SCENE_NAME = "Scene_024_TheTrapdoor"

# --- Geometry -----------------------------------------------------------------
V_BALL = 3.2
BALL_R = 0.45
FLOOR_TOP = 1.8           # floor sits on stilts above the pit floor
PANEL_L = 3.4             # hinge to free edge
PANEL_W = 2.6
PANEL_T = 0.14
HINGE_X = -1.0            # ball arrives from -X and crosses this line
HINGE = (HINGE_X, 0.0, FLOOR_TOP)

X0 = -4.6                 # sized so the ball reaches the hinge early enough
T_REACH = (HINGE_X - X0) / V_BALL
RELEASE_ANGLE = math.radians(38.0)

PIT_FLOOR_Z = 0.0
END_FRAME = 56
ALL_FRAMES = range(1, END_FRAME + 1)


def panel_angle(t):
    """Uniform plate hinged at one edge, released from horizontal."""
    if t <= T_REACH:
        return 0.0
    th, _ = sb.integrate(
        lambda _t, y: (y[1], (3.0 * sb.G / (2.0 * PANEL_L)) * math.cos(y[0])),
        (0.0, 0.0), t - T_REACH)
    return min(th, math.pi / 2.0)


def _contact_pos(t):
    """Ball position while it is still riding the panel."""
    x_flat = X0 + V_BALL * t
    th = panel_angle(t)
    return sb.rotate_about(HINGE, (x_flat, 0.0, FLOOR_TOP + BALL_R), th,
                           axis='Y')


def _release_time():
    t = T_REACH
    step = 1.0 / (sb.FPS * 8)
    while t < sb.t_of(END_FRAME):
        if panel_angle(t) >= RELEASE_ANGLE:
            return t
        t += step
    return sb.t_of(END_FRAME)


T_RELEASE = _release_time()
V_RELEASE = sb.numeric_velocity(_contact_pos, T_RELEASE)
P_RELEASE = _contact_pos(T_RELEASE)


def ball_pos(frame):
    t = sb.t_of(frame)
    if t <= T_RELEASE:
        return _contact_pos(t)
    return sb.ballistic(P_RELEASE, V_RELEASE, t - T_RELEASE,
                        ground_z=PIT_FLOOR_Z + BALL_R,
                        restitution=0.25, mu=0.6)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Approach floor (shadow receiver) on visible supports, so the pit reads as
    # a real drop rather than a painted rectangle.
    sb.cube("ApproachFloor", (7.0, PANEL_W, 0.16),
            (HINGE_X - 3.5, 0.0, FLOOR_TOP - 0.08), sb.SURFACE)
    sb.cube("FarFloor", (5.0, PANEL_W, 0.16),
            (HINGE_X + PANEL_L + 2.5, 0.0, FLOOR_TOP - 0.08), sb.SURFACE)
    for x in (HINGE_X - 6.6, HINGE_X + PANEL_L + 4.6):
        for y in (-1.15, 1.15):
            sb.cube("Stilt_%d_%d" % (int(x * 10), int(y * 10)),
                    (0.3, 0.3, FLOOR_TOP), (x, y, FLOOR_TOP / 2.0), sb.SCENERY)

    # The hinged panel. Modelled about its hinge edge: the mesh is offset so the
    # object origin sits ON the hinge line, which is what lets a plain rotation
    # swing it correctly.
    panel = sb.cube("Trapdoor", (PANEL_L, PANEL_W, PANEL_T),
                    (HINGE_X + PANEL_L / 2.0, 0.0, FLOOR_TOP - PANEL_T / 2.0),
                    sb.COUNTERPART)
    panel.location = HINGE
    panel.data.transform(Matrix.Translation((PANEL_L / 2.0, 0.0,
                                             -PANEL_T / 2.0)))
    sb.anim_rotation(panel, ALL_FRAMES,
                     lambda f: (0.0, panel_angle(sb.t_of(f)), 0.0))

    sb.cube("HingeBar", (0.18, PANEL_W + 0.3, 0.18), HINGE, sb.SCENERY)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    sb.add_camera((2.0, -13.0, 9.5), (0.0, 0.0, 0.6), lens=40.0)

    return {"Ball": ball, "Trapdoor": panel}


VQA = {'meta_info': {'scene_id': '024',
                   'category': 'Mechanisms & Machines',
                   'title': 'The Trapdoor',
                   'setup': 'A heavy blue ball rolls onto a hinged wooden floor panel.',
                   'physics_principle': 'Torque / Hinge Mechanism'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the trapdoor was hinged at the far side, would the '
                                'ball fall?',
                    'answer': 'No.',
                    'rationale': 'The door would be supported by the hinge when weight is '
                                 'applied.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'When does the door open?',
                    'answer': 'When the ball touches it.',
                    'rationale': 'Weight causes torque.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the floor solid?',
                    'answer': 'No.',
                    'rationale': 'It moves.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'What happens to the ball?',
                    'answer': 'It falls.',
                    'rationale': 'Gravity pulls it into the pit.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Is the ball gone forever?',
                    'answer': 'No, just out of view.',
                    'rationale': 'It fell into the pit.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Which way does it swing?',
                    'answer': 'Down.',
                    'rationale': 'Gravity.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Can we see the hinge?',
                    'answer': 'Implicitly.',
                    'rationale': 'By the rotation point.',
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
            "title": "The Trapdoor",
            "primary_object": "Ball",
            "ball_speed_mps": V_BALL,
            "panel_length_m": PANEL_L,
            "hinge_side": "near (-X), the side the ball arrives from",
            "panel_law": "uniform plate: th'' = -(3g/2L) cos(th)",
            "reaches_hinge_frame": round(1 + T_REACH * sb.FPS, 2),
            "ball_release_frame": round(1 + T_RELEASE * sb.FPS, 2),
            "release_angle_deg": round(math.degrees(RELEASE_ANGLE), 2),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
