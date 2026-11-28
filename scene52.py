"""
Scene 052 - Spin Collision: Ball Climbing Wall
==============================================
A spinning ball is thrown horizontally at a wall and comes off it heading
UPWARD. Nothing pushed it up but its own spin.

Physics: two impulses act at the contact patch, not one.

    normal (horizontal) : v_x -> -e * v_x                  reverses it
    friction (vertical) : v_z ->  mu * (1 + e) * |v_x|     lifts it

The friction impulse exists only because the ball's surface is moving DOWNWARD
against the wall at the contact point - that is what backspin means here, and
friction opposes it by pushing the ball up (C6). On a frictionless wall the
tangential impulse is zero and the ball would rebound flat (C7).

With mu = 0.5, e = 0.8 and an 8 m/s approach the ball leaves at 7.2 m/s upward -
enough to rise above the wall it just bounced off (C5).

A contrasting band makes the spin visible; a plain sphere would show none.

Run: blender --background --python scene52.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "052"
SCENE_NAME = "Scene_052_SpinCollisionClimb"

# --- Physics parameters -------------------------------------------------------
V_IN = 8.0
E_WALL = 0.8
MU_WALL = 0.5
BALL_R = 0.42
SPIN_IN = -9.0            # rad/s; backspin, contact patch moving down the wall

WALL_X = 3.0
WALL_T = 0.5
WALL_H = 2.0

# The ball ROLLS in along the ground rather than flying: a projectile approach
# over this distance would drop it several metres before it ever reached the
# wall, and the lift the scene is about would be invisible under the fall.
ROLL_Z = BALL_R
X0 = -7.0
CONTACT_X = WALL_X - BALL_R
T_HIT = (CONTACT_X - X0) / V_IN
Z_HIT = ROLL_Z

V_OUT = (-E_WALL * V_IN, 0.0, MU_WALL * (1.0 + E_WALL) * V_IN)
SPIN_OUT = SPIN_IN * 0.35

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def ball_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (X0 + V_IN * t, 0.0, ROLL_Z)
    return sb.ballistic((CONTACT_X, 0.0, Z_HIT), V_OUT, t - T_HIT,
                        ground_z=BALL_R, restitution=0.35, mu=0.4)


def ball_spin(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return SPIN_IN * t
    return SPIN_IN * T_HIT + SPIN_OUT * (t - T_HIT)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    sb.cube("Wall", (WALL_T, 6.0, WALL_H),
            (WALL_X + WALL_T / 2.0, 0.0, WALL_H / 2.0), sb.SCENERY)
    # Height reference, so "higher than the wall" is checkable.
    sb.cube("WallTopMark", (WALL_T + 0.3, 6.2, 0.06),
            (WALL_X + WALL_T / 2.0, 0.0, WALL_H), sb.THIRD)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.PRIMARY)
    band = sb.cylinder("Ball_Band", BALL_R * 1.01, BALL_R * 0.4,
                       ball_pos(1), sb.SCENERY, verts=26)
    for f in ALL_FRAMES:
        p = ball_pos(f)
        a = ball_spin(f)
        ball.location = p
        ball.rotation_euler = (0.0, a, 0.0)
        band.location = p
        band.rotation_euler = (0.0, a, 0.0)
        for o in (ball, band):
            o.keyframe_insert(data_path="location", frame=f)
            o.keyframe_insert(data_path="rotation_euler", frame=f)
    sb.linearize(ball)
    sb.linearize(band)

    sb.add_camera((-0.5, -13.0, 4.5), (0.0, 0.0, 2.2), lens=40.0)

    return {"Ball": ball}


VQA = {'meta_info': {'scene_id': '052', 'title': 'Spin Collision: Ball Climbing Wall'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Does the ball bounce straight back horizontally?',
                    'answer': 'No, it bounces upwards.',
                    'rationale': 'Upon impact, the ball shoots vertically into the air.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Is the ball rotating before it hits the wall?',
                    'answer': 'Yes, rapidly.',
                    'rationale': 'The textured pattern on the ball blurs due to high '
                                 'angular velocity.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': "What happens to the ball's path at the moment of impact?",
                    'answer': 'It climbs the wall.',
                    'rationale': 'The contact point drives the ball up due to friction.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Is the ball solid or liquid?',
                    'answer': 'Solid.',
                    'rationale': 'It maintains its shape throughout the high-speed '
                                 'collision.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Does the ball go higher than the wall?',
                    'answer': 'Likely yes (or very close).',
                    'rationale': 'The transfer of rotational energy to vertical kinetic '
                                 'energy is significant.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'What kind of spin did the ball have? (Topspin or '
                                'Backspin)',
                    'answer': 'Backspin.',
                    'rationale': 'Backspin causes the contact point to move downwards '
                                 'against the wall, creating an upward friction force.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the wall was made of frictionless ice, would the ball '
                                'climb?',
                    'answer': 'No.',
                    'rationale': 'Without friction, the rotational energy cannot be '
                                 'converted into vertical motion.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Is the ball filled with helium?',
                    'answer': 'No.',
                    'rationale': 'The upward movement is sudden and impact-based, not a '
                                 'slow buoyant drift.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': "What sport uses this 'spin' effect to control ball "
                                'trajectory?',
                    'answer': 'Tennis (or Table Tennis/Ping Pong).',
                    'rationale': 'Players use topspin and backspin to alter bounce '
                                 'characteristics.',
                    'capability_source': 'C9. World Knowledge Grounding',
                    'capability': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    apex = Z_HIT + max(0.0, V_OUT[2]) ** 2 / (2 * sb.G)
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "Spin Collision: Ball Climbing Wall",
            "primary_object": "Ball",
            "approach_speed_mps": V_IN,
            "spin_rad_s": SPIN_IN,
            "spin_type": "backspin",
            "wall_restitution": E_WALL,
            "wall_friction": MU_WALL,
            "rebound_velocity_mps": [round(v, 4) for v in V_OUT],
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "apex_after_bounce_m": round(apex, 4),
            "wall_height_m": WALL_H,
            "rises_above_wall": bool(apex > WALL_H),
            "frictionless_wall_would_climb": False,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
