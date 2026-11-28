"""
Scene 054 - The Shatter: Structural Failure
===========================================
A heavy ball is thrown through a wall built from loose blocks. The wall gives
way, the ball carries on, and the debris scatters forward and outward.

Physics: the wall has no tensile strength. It is an assembly of separate blocks
held in place by nothing but their own weight and friction (C6, C8), so it can
carry compression but cannot resist a concentrated impact - there are no bonds
to break, only contacts to separate.

Momentum does the sorting. Blocks near the impact take the largest share and
leave fastest; blocks further out take progressively less:

    v_block = v_front * exp(-k * distance_from_impact)

Each then falls as a plain projectile. The ball retains most of its speed
because the wall's blocks are light compared to it (C3) - reverse that ratio,
as C7 asks, and the ball would rebound while the wall stood.

Run: blender --background --python scene54.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "054"
SCENE_NAME = "Scene_054_TheShatter"

# --- Geometry -----------------------------------------------------------------
COLS = 7                  # across Y
ROWS = 5                  # up Z
BRICK = (0.5, 0.62, 0.52)
WALL_X = 2.0

BALL_R = 0.5
V_IN = 11.0
V_AFTER = 8.0             # ball keeps most of its speed
X0 = -7.0

SCATTER_FRONT = 5.0
FALLOFF = 0.45            # 1/m
MU_GROUND = 0.5

CONTACT_X = WALL_X - BRICK[0] / 2.0 - BALL_R
T_HIT = (CONTACT_X - X0) / V_IN

# Impact point: centre of the wall.
IMPACT_Y = 0.0
IMPACT_Z = ROWS * BRICK[2] / 2.0

BRICKS = []
for r in range(ROWS):
    for c in range(COLS):
        BRICKS.append(((c - (COLS - 1) / 2.0) * BRICK[1],
                       BRICK[2] / 2.0 + r * BRICK[2]))

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def brick_state(i, frame):
    y, z = BRICKS[i]
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (WALL_X, y, z)
    dy, dz = y - IMPACT_Y, z - IMPACT_Z
    dist = math.hypot(dy, dz)
    speed = SCATTER_FRONT * math.exp(-FALLOFF * dist)
    # Forward, plus outward away from the impact point.
    norm = max(dist, 1e-6)
    vel = (speed * 0.8, speed * 0.7 * dy / norm, speed * 0.5 * dz / norm)
    return sb.ballistic((WALL_X, y, z), vel, t - T_HIT,
                        ground_z=BRICK[2] / 2.0, restitution=0.15,
                        mu=MU_GROUND)


def ball_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (X0 + V_IN * t, 0.0, IMPACT_Z)
    return (CONTACT_X + V_AFTER * (t - T_HIT), 0.0, IMPACT_Z)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    bricks = []
    for i in range(len(BRICKS)):
        b = sb.cube("Brick_%02d" % i, BRICK, brick_state(i, 1), sb.PRIMARY)
        sb.anim_location(b, ALL_FRAMES, lambda f, k=i: brick_state(k, f))
        bricks.append(b)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.COUNTERPART)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    sb.add_camera((-0.5, -15.0, 6.5), (1.5, 0.0, 1.2), lens=38.0)

    return {"Ball": ball, "BrickCentre": bricks[len(BRICKS) // 2],
            "BrickCorner": bricks[0]}


VQA = {'meta_info': {'scene_id': '054', 'title': 'The Shatter: Structural Failure'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Does the wall crumble before or after the ball hits it?',
                    'answer': 'After.',
                    'rationale': 'The pieces are stationary (deactivated) until the moment '
                                 'of impact.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Where do the pieces of the wall go?',
                    'answer': 'They scatter forward and outward.',
                    'rationale': 'Momentum is transferred from the projectile to the '
                                 'constituent parts of the wall.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'Does the ball stop upon hitting the wall?',
                    'answer': 'No, it continues through.',
                    'rationale': 'The mass of the ball (20.0) is much higher than the wall '
                                 'pieces, allowing it to retain velocity.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Do the glass pieces disappear?',
                    'answer': 'No, they persist as individual debris on the floor.',
                    'rationale': 'Object permanence is maintained in rigid body '
                                 'simulation.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Does the wall break into just two pieces?',
                    'answer': 'No, it breaks into many small blocks.',
                    'rationale': 'The wall is constructed of a 6x6 grid of distinct rigid '
                                 'bodies.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'Why does the wall fall apart so easily?',
                    'answer': 'It lacks internal structural bonds (glue).',
                    'rationale': 'It is a stack of loose blocks relying on friction and '
                                 'inertia.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the ball were very light (like a ping pong ball), what '
                                'would happen?',
                    'answer': 'It would bounce off, and the wall would likely remain '
                              'standing.',
                    'rationale': 'Insufficient momentum to overcome the static inertia and '
                                 'friction of the wall blocks.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Is the wall made of a single solid piece?',
                    'answer': 'No, it is an assembly of smaller blocks.',
                    'rationale': 'Visible seams and the manner of disintegration reveal '
                                 'its composite nature.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': "What is the term for kinetic energy breaking a material's "
                                'bonds?',
                    'answer': 'Fracture (or Impact Failure).',
                    'rationale': 'The stress of impact exceeds the structural holding '
                                 'force.',
                    'capability_source': 'C9. World Knowledge Grounding',
                    'capability': 'Epistemic Judgment'}]}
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
            "title": "The Shatter: Structural Failure",
            "primary_object": "Wall bricks",
            "brick_count": len(BRICKS),
            "wall_is_single_piece": False,
            "ball_speed_in_mps": V_IN,
            "ball_speed_out_mps": V_AFTER,
            "ball_passes_through": True,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "scatter_model": "v = v_front * exp(-k * distance from impact)",
            "falloff_per_m": FALLOFF,
            "bricks_persist": True,
            "note": "approximation, not a multi-body contact solve; chosen for reproducibility",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
