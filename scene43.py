"""
Scene 043 - Inelastic Collision
===============================
A clay ball is thrown at a wall. It does not bounce: it stops dead against the
face and drops straight down.

Physics: the coefficient of restitution is the whole story.

    v_perp -> -e * v_perp,    e = 0.0 here

With e = 0 the entire perpendicular component is gone at contact. The wall has
no way to return it, because the energy did not go into elastic strain that
could spring back - it went into permanently deforming the clay, and into heat
(Q3). Scene 42 runs the identical geometry at e = 0.92 for contrast.

After contact the only force left is gravity, so the ball falls vertically from
the point of impact (Q1). It is thrown horizontally, so the flight in is a plain
projectile arc and the drop out is a straight vertical line - the visual
signature that separates plastic from elastic.

Run: blender --background --python scene43.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "043"
SCENE_NAME = "Scene_043_InelasticCollision"

# --- Physics parameters -------------------------------------------------------
E_WALL = 0.0              # perfectly plastic
V_THROW = 7.0
BALL_R = 0.4
THROW_Z = 3.4

WALL_X = 4.5
WALL_T = 0.5
WALL_H = 5.5

START_X = -5.0
CONTACT_X = WALL_X - BALL_R
T_HIT = (CONTACT_X - START_X) / V_THROW
Z_HIT = THROW_Z - 0.5 * sb.G * T_HIT ** 2

END_FRAME = 56
ALL_FRAMES = range(1, END_FRAME + 1)


def ball_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (START_X + V_THROW * t, 0.0,
                THROW_Z - 0.5 * sb.G * t * t)
    # Horizontal motion is annihilated; the vertical component carries on.
    vz_hit = -sb.G * T_HIT
    return sb.ballistic((CONTACT_X, 0.0, Z_HIT), (0.0, 0.0, vz_hit),
                        t - T_HIT, ground_z=BALL_R, restitution=0.0, mu=0.9)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    sb.cube("Wall", (WALL_T, 8.0, WALL_H),
            (WALL_X + WALL_T / 2.0, 0.0, WALL_H / 2.0), sb.SCENERY)

    # Throwing platform - scenery.
    sb.cube("Platform", (1.4, 1.4, THROW_Z - BALL_R),
            (START_X - 0.4, 0.0, (THROW_Z - BALL_R) / 2.0), sb.SCENERY)

    ball = sb.sphere("ClayBall", BALL_R, ball_pos(1), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    sb.add_camera((0.0, -13.0, 5.0), (0.3, 0.0, 2.0), lens=40.0)

    return {"ClayBall": ball}


VQA = {'meta_info': {'scene_id': '043',
                   'category': 'Momentum & Energy',
                   'title': 'Inelastic Collision',
                   'setup': 'A blue clay ball is thrown at a gray wall.',
                   'physics_principle': 'Inelastic Collision / Plastic Deformation'},
     'questions': [{'id': 'Q1',
                    'capability': 'Temporal Reasoning',
                    'question': 'What happens when the ball hits the wall?',
                    'answer': 'It stops and drops straight down.',
                    'rationale': 'The collision is inelastic; kinetic energy is absorbed.',
                    'capability_source': 'Prediction'},
                   {'id': 'Q2',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'How does this differ from a rubber ball?',
                    'answer': 'It does not bounce back.',
                    'rationale': 'A rubber ball has high restitution (elasticity), clay '
                                 'has near zero.',
                    'capability_source': 'Comparison'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Where did the kinetic energy go?',
                    'answer': 'It was converted into heat and deformation (internal '
                              'energy).',
                    'rationale': 'In inelastic collisions, mechanical energy is not '
                                 'conserved.',
                    'capability_source': 'Energy Conservation'},
                   {'id': 'Q4',
                    'capability': 'Latent Variable Inference',
                    'question': 'Does the ball behave like a rigid or soft material?',
                    'answer': 'Soft/Plastic material.',
                    'rationale': 'The lack of bounce implies it deforms to absorb the '
                                 'impact.',
                    'capability_source': 'Material Inference'},
                   {'id': 'Q5',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the ball return to the thrower?',
                    'answer': 'No.',
                    'rationale': 'It loses its horizontal velocity upon impact.',
                    'capability_source': 'Trajectory Analysis'},
                   {'id': 'Q6',
                    'capability': 'Latent Variable Inference',
                    'question': 'What is the coefficient of restitution roughly?',
                    'answer': 'Zero (or very close to it).',
                    'rationale': 'e = speed_separation / speed_approach. Since separation '
                                 'speed is 0, e is 0.',
                    'capability_source': 'Physical Properties'},
                   {'id': 'Q7',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the wall was bouncy but the ball was clay, would it '
                                'bounce?',
                    'answer': 'Very little or not at all.',
                    'rationale': 'Inelasticity in either object kills the bounce, though a '
                                 'perfectly rigid bouncy wall against clay would mainly '
                                 'just deform the clay.',
                    'capability_source': 'Counterfactual'}]}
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
            "title": "Inelastic Collision",
            "primary_object": "ClayBall",
            "restitution": E_WALL,
            "throw_speed_mps": V_THROW,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "impact_height_m": round(Z_HIT, 4),
            "horizontal_speed_after_impact_mps": 0.0,
            "path_after_impact": "straight vertical drop",
            "kinetic_energy_fate": "deformation and heat",
            "bounces_back": False,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
