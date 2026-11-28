"""
Scene 041 - Newton's Cradle
===========================
Five identical balls hang in a touching row. The end ball is lifted and
released; it strikes the line and only the ball at the far end swings out.

Physics: equal masses in an elastic collision EXCHANGE velocities. Feeding a
moving ball into a row of touching stationary ones therefore passes the velocity
straight down the line, ball to ball, and it emerges at the far end. The middle
balls each receive and surrender the velocity in the same instant, so their net
motion is nil (Q2).

Only the one-in-one-out outcome satisfies BOTH conservation laws at once:

    momentum: m*v = n*m*u    ->  u = v/n
    energy:   m*v^2 = n*m*u^2 -> u = v/sqrt(n)

and those agree only when n = 1. Two balls in gives two balls out (Q3) by the
same argument.

The swing itself is a true large-angle pendulum, and a small loss per strike
means the amplitude decays instead of running forever (Q7).

Run: blender --background --python scene41.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "041"
SCENE_NAME = "Scene_041_NewtonsCradle"

# --- Geometry -----------------------------------------------------------------
N_BALLS = 5
BALL_R = 0.45
L_STRING = 3.4
PIVOT_Z = 4.6
THETA0 = math.radians(34.0)
LOSS = 0.94               # amplitude retained per strike

SPACING = BALL_R * 2.0
X0 = -(N_BALLS - 1) * SPACING / 2.0

END_FRAME = 72
ALL_FRAMES = range(1, END_FRAME + 1)


def _quarter_period():
    """Time for the raised ball to reach the bottom of its arc."""
    step = 1.0 / (sb.FPS * 16)
    t = step
    while t < 4.0:
        if sb.pendulum_angle(L_STRING, THETA0, t)[0] <= 0.0:
            return t
        t += step
    return 0.9


T_Q = _quarter_period()


def swing_angle(t, amplitude):
    """Angle of a ball swinging from `amplitude` back down to zero."""
    if amplitude <= 0.0:
        return 0.0
    return sb.pendulum_angle(L_STRING, amplitude, t)[0]


def ball_angle(index, t):
    """
    Phase machine. Each quarter period is one leg:
      leg 0: left end swings in       leg 1: right end swings out
      leg 2: right end swings back    leg 3: left end swings out
    Only the two end balls ever leave the vertical.
    """
    leg = int(t // T_Q)
    tau = t - leg * T_Q
    amp = THETA0 * (LOSS ** (leg // 2))

    left, right = 0, N_BALLS - 1
    phase = leg % 4
    if phase == 0:
        return -swing_angle(T_Q - tau, amp) if index == left else 0.0
    if phase == 1:
        return swing_angle(T_Q - tau, amp) if index == right else 0.0
    if phase == 2:
        return swing_angle(tau, amp) if index == right else 0.0
    return -swing_angle(tau, amp) if index == left else 0.0


def ball_pos(index, frame):
    th = ball_angle(index, sb.t_of(frame))
    anchor_x = X0 + index * SPACING
    return (anchor_x + L_STRING * math.sin(th), 0.0,
            PIVOT_Z - L_STRING * math.cos(th))


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Frame - scenery.
    for x in (X0 - 1.2, X0 + (N_BALLS - 1) * SPACING + 1.2):
        sb.cube("Post_%d" % int(x * 10), (0.2, 0.2, PIVOT_Z),
                (x, 0.0, PIVOT_Z / 2.0), sb.SCENERY)
    sb.cube("TopBar", ((N_BALLS - 1) * SPACING + 2.8, 0.18, 0.18),
            (0.0, 0.0, PIVOT_Z + 0.09), sb.SCENERY)

    balls = []
    for i in range(N_BALLS):
        anchor = (X0 + i * SPACING, 0.0, PIVOT_Z)
        string = sb.cylinder("String_%d" % i, 0.035, 1.0, (0, 0, 0),
                             sb.SCENERY, verts=8)
        sb.anim_segment(string, ALL_FRAMES, lambda f, a=anchor: a,
                        lambda f, k=i: ball_pos(k, f), unit_length=1.0)

        b = sb.sphere("Ball_%d" % i, BALL_R, ball_pos(i, 1), sb.PRIMARY)
        sb.anim_location(b, ALL_FRAMES, lambda f, k=i: ball_pos(k, f))
        balls.append(b)

    sb.add_camera((0.0, -13.0, 4.4), (0.0, 0.0, 2.4), lens=40.0)

    return {"BallFirst": balls[0], "BallLast": balls[-1],
            "BallMiddle": balls[N_BALLS // 2]}


VQA = {'meta_info': {'scene_id': '041',
                   'category': 'Momentum & Energy',
                   'title': "Newton's Cradle",
                   'setup': 'Five steel balls suspended in a line. The first ball is '
                            'pulled back and released.',
                   'physics_principle': 'Conservation of Momentum / Elastic Collisions'},
     'questions': [{'id': 'Q1',
                    'capability': 'Temporal Reasoning',
                    'question': 'What happens when the first ball hits the line?',
                    'answer': 'Only the last ball flies off.',
                    'rationale': 'Momentum is transferred through the stationary middle '
                                 'balls to the final mass.',
                    'capability_source': 'Prediction'},
                   {'id': 'Q2',
                    'capability': 'Latent Variable Inference',
                    'question': "Why don't the middle balls move significantly?",
                    'answer': 'They transfer the energy almost instantaneously without '
                              'gaining net velocity themselves.',
                    'rationale': 'Shockwave propagation in elastic solids.',
                    'capability_source': 'Causal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the first two balls were pulled back, how many would '
                                'fly off the other side?',
                    'answer': 'Two.',
                    'rationale': 'Conservation of momentum: Mass in = Mass out.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q4',
                    'capability': 'Latent Variable Inference',
                    'question': 'Are these collisions elastic or inelastic?',
                    'answer': 'Elastic.',
                    'rationale': 'Kinetic energy is conserved (mostly), causing the '
                                 'bounce.',
                    'capability_source': 'Physical Properties'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Do the balls pass through each other?',
                    'answer': 'No.',
                    'rationale': 'They collide and transfer force via physical contact.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Latent Variable Inference',
                    'question': 'What acts as the constraint for the balls?',
                    'answer': 'Strings (simulated by Point constraints).',
                    'rationale': 'The balls swing in an arc rather than falling freely.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q7',
                    'capability': 'Temporal Reasoning',
                    'question': 'Will the system swing forever?',
                    'answer': 'No.',
                    'rationale': 'In reality (and simulation with non-zero damping), air '
                                 'resistance and internal friction eventually dissipate '
                                 'the energy.',
                    'capability_source': 'Temporal Reasoning'}]}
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
            "title": "Newton's Cradle",
            "primary_object": "Ball chain",
            "ball_count": N_BALLS,
            "release_angle_deg": round(math.degrees(THETA0), 2),
            "string_length_m": L_STRING,
            "quarter_period_s": round(T_Q, 4),
            "collision_type": "elastic (equal masses exchange velocity)",
            "balls_out_per_ball_in": 1,
            "middle_balls_net_motion": 0.0,
            "amplitude_retained_per_strike": LOSS,
            "swings_forever": False,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
