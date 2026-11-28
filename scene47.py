"""
Scene 047 - The Break
=====================
A cue ball strikes the apex of a racked triangle and the pack scatters.

Physics: the rack is close-packed, so every ball touches its neighbours. The
impulse does not reach only the front ball - it propagates through each contact
in turn, which is why balls at the BACK of the rack move even though nothing
touched them directly (Q2).

Modelling note, stated plainly: a fifteen-body simultaneous contact solve is
chaotic and would not be reproducible, which defeats the purpose of this set.
What is modelled instead is the momentum front - each ball leaves along the line
from the impact point through its own rack position, at a speed that falls off
with depth into the pack:

    v_i = v_front * decay^(row_i)

That is an approximation, not a solve. It preserves the properties the questions
actually test - radial scatter, back balls moving, strict left-right symmetry
for a centred hit (Q5), every ball persisting (Q3) - and it is identical on
every run.

The cue ball keeps a small fraction of its speed (Q7); the rest went into the
pack.

Run: blender --background --python scene47.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "047"
SCENE_NAME = "Scene_047_TheBreak"

# --- Geometry -----------------------------------------------------------------
BALL_R = 0.32
ROWS = 5
APEX_X = 0.0
PITCH = BALL_R * 2.02     # a hair of clearance so the rack renders cleanly

CUE_X0 = -5.0
V_CUE = 9.0
V_CUE_AFTER = 1.5
# Decay and friction are balanced so even the back row travels a visible
# distance. At decay 0.72 with mu 0.30 the row-4 balls stopped after 0.3 m and
# the rack still read as intact - the scatter has to be legible in all ten
# sampled frames, not just computed.
SCATTER_FRONT = 0.45      # fraction of the cue speed taken by the apex ball
# Decay is kept MILD on purpose. A steep row decay makes the outer balls the
# slowest, which works directly against the expansion: the pack stays bunched
# because the balls that should lead are the ones falling behind. A near-uniform
# speed with a strong directional fan is what actually separates them, and Q3
# depends on every ball staying individually distinguishable.
DECAY = 0.94
MU = 0.12

# Rack positions: rows recede in +X, spreading in Y.
RACK = []
for row in range(ROWS):
    for k in range(row + 1):
        RACK.append((APEX_X + row * PITCH * math.sqrt(3) / 2.0,
                     (k - row / 2.0) * PITCH, row))

CONTACT_X = APEX_X - 2.0 * BALL_R
T_HIT = (CONTACT_X - CUE_X0) / V_CUE

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)

IMPACT = (CONTACT_X, 0.0)


LATERAL = 3.0             # sideways amplification, see below


def scatter_velocity(x, y, row):
    """
    Outward from the impact point, with the sideways component amplified.

    A purely radial fan from a point just behind the apex points almost along
    +X for every ball in the pack, so the rack merely TRANSLATES instead of
    breaking apart. Real racks disperse because each contact is off-centre and
    deflects its neighbour sideways. Scaling the lateral component by LATERAL
    reproduces that fan while keeping the map deterministic and exactly
    symmetric about y = 0.
    """
    dx, dy = x - IMPACT[0], (y - IMPACT[1]) * LATERAL
    d = math.hypot(dx, dy)
    if d < 1e-9:
        dx, dy, d = 1.0, 0.0, 1.0
    speed = V_CUE * SCATTER_FRONT * (DECAY ** row)
    return (speed * dx / d, speed * dy / d)


def rack_pos(i, frame):
    x, y, row = RACK[i]
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (x, y, BALL_R)
    vx, vy = scatter_velocity(x, y, row)
    speed = math.hypot(vx, vy)
    dt = t - T_HIT
    decel = MU * sb.G
    t_stop = speed / decel
    d = (speed * dt - 0.5 * decel * dt * dt) if dt < t_stop else \
        (0.5 * speed * t_stop)
    return (x + vx / speed * d, y + vy / speed * d, BALL_R)


def cue_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (CUE_X0 + V_CUE * t, 0.0, BALL_R)
    return (sb.slide_to_stop(CONTACT_X, V_CUE_AFTER, MU, t - T_HIT), 0.0,
            BALL_R)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    balls = []
    for i, (x, y, row) in enumerate(RACK):
        b = sb.sphere("Rack_%02d" % i, BALL_R, rack_pos(i, 1), sb.PRIMARY)
        sb.anim_location(b, ALL_FRAMES, lambda f, k=i: rack_pos(k, f))
        balls.append(b)

    cue = sb.sphere("CueBall", BALL_R, cue_pos(1), sb.COUNTERPART)
    sb.anim_location(cue, ALL_FRAMES, cue_pos)

    sb.add_camera((1.0, -13.0, 13.0), (1.0, 0.5, 0.2), lens=35.0)

    return {"CueBall": cue, "RackApex": balls[0],
            "RackBackLeft": balls[-(ROWS)], "RackBackRight": balls[-1]}


VQA = {'meta_info': {'scene_id': '047',
                   'category': 'Momentum & Energy',
                   'title': 'The Break',
                   'setup': 'An orange ball hits an organized triangle of blue balls.',
                   'physics_principle': 'Multi-body Elastic Collisions'},
     'questions': [{'id': 'Q1',
                    'capability': 'Temporal Reasoning',
                    'question': 'What happens to the triangle after impact?',
                    'answer': 'It shatters and the balls scatter in multiple directions.',
                    'rationale': 'Force propagates through the touching spheres, pushing '
                                 'them outward.',
                    'capability_source': 'Prediction'},
                   {'id': 'Q2',
                    'capability': 'Latent Variable Inference',
                    'question': 'Why do the back balls move if the orange ball only hit '
                                'the front one?',
                    'answer': 'Momentum is transferred through each touching ball in a '
                              'chain reaction.',
                    'rationale': 'Direct mechanical contact allows force transmission '
                                 'across the group.',
                    'capability_source': 'Causal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Object Permanence',
                    'question': 'Do any balls disappear or merge?',
                    'answer': 'No, all individual balls remain distinct.',
                    'rationale': 'Standard rigid body behavior.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q4',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the scatter happen before or after the orange ball '
                                'touches the first blue ball?',
                    'answer': 'After.',
                    'rationale': 'Collision is the cause of the motion.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q5',
                    'capability': 'Reference Frames',
                    'question': 'Is the scatter symmetrical if the hit is perfectly '
                                'centered?',
                    'answer': 'Yes, theoretically.',
                    'rationale': 'Symmetrical geometry results in symmetrical force '
                                 'distribution.',
                    'capability_source': 'Geometric Reasoning'},
                   {'id': 'Q6',
                    'capability': 'Latent Variable Inference',
                    'question': 'What would happen if the balls were made of magnets with '
                                'like poles facing each other?',
                    'answer': 'They might repel and scatter before the orange ball even '
                              'touches them.',
                    'rationale': 'Magnetic field interaction vs. physical contact.',
                    'capability_source': 'Physical Properties'},
                   {'id': 'Q7',
                    'capability': 'Temporal Reasoning',
                    'question': "What happens to the orange ball's speed after hitting the "
                                'rack?',
                    'answer': 'It slows down significantly.',
                    'rationale': 'It transfers most of its kinetic energy to the blue '
                                 'balls.',
                    'capability_source': 'Prediction'}]}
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
            "title": "The Break",
            "primary_object": "Rack",
            "rack_count": len(RACK),
            "rows": ROWS,
            "cue_speed_in_mps": V_CUE,
            "cue_speed_out_mps": V_CUE_AFTER,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "scatter_model": "radial front from impact, lateral component x2.5, v = v0 * decay^row",
            "row_decay": DECAY,
            "scatter_front_fraction": SCATTER_FRONT,
            "lateral_amplification": LATERAL,
            "centred_hit": True,
            "scatter_is_symmetric": True,
            "balls_persist": True,
            "note": "approximation, not a multi-body contact solve; chosen for reproducibility",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
