"""
Scene 057 - Multiple Impacts: Energy Decay
==========================================
A ball rebounds back and forth between two walls, losing a fixed FRACTION of its
speed on every contact. Each leg of the journey is shorter and slower than the
one before, and it eventually stops.

Physics: the coefficient of restitution is a ratio, not a subtraction.

    v_(n+1) = e * v_n,    e = 0.70

so after n bounces the speed is e^n * v0 - a geometric decay. That is why the
loss looks dramatic early and negligible late (C1, C5). Restitution is the
single property controlling it (C6).

Set e = 1.0 and no energy leaves the system at any contact: the ball would
shuttle between the walls forever (C7). Real restitution is below 1 because part
of each impact goes into deformation and heat.

A little rolling friction acts between bounces too, which is what finally brings
it to rest rather than leaving it creeping indefinitely (C3).

Run: blender --background --python scene57.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "057"
SCENE_NAME = "Scene_057_MultipleImpactsDecay"

# --- Physics parameters -------------------------------------------------------
V0 = 9.0
E_WALL = 0.70
MU = 0.05                 # gentle roll between contacts
BALL_R = 0.42

WALL_L = -5.0             # inner faces
WALL_R = 5.0
WALL_T = 0.5
WALL_H = 1.4

X_MIN = WALL_L + BALL_R
X_MAX = WALL_R - BALL_R
X0 = 0.0

END_FRAME = 72
ALL_FRAMES = range(1, END_FRAME + 1)


def _solve(t):
    """
    Exact 1-D position: closed-form slide between wall contacts.

    Each leg is a constant-deceleration slide ended by reaching a wall, running
    out of time, or stopping. Solving leg by leg puts every contact at its true
    instant instead of on a sampled timestep.
    """
    x, v = X0, V0
    remaining = t
    decel = MU * sb.G
    guard = 0
    while remaining > 1e-9 and guard < 256:
        guard += 1
        speed = abs(v)
        if speed < 1e-6:
            return x
        direction = 1.0 if v > 0 else -1.0
        t_stop = speed / decel if decel > 0 else 1e9

        target = X_MAX if direction > 0 else X_MIN
        gap = abs(target - x)
        disc = speed * speed - 2.0 * decel * gap
        t_wall = (speed - math.sqrt(disc)) / decel if disc >= 0 else None

        if t_wall is not None and t_wall <= min(t_stop, remaining):
            x = target
            v = -E_WALL * (speed - decel * t_wall)
            remaining -= t_wall
            continue
        dt = min(t_stop, remaining)
        x += direction * (speed * dt - 0.5 * decel * dt * dt)
        return x
    return x


def bounce_count(t):
    """How many wall contacts have happened by time t."""
    n, x, v = 0, X0, V0
    remaining, decel = t, MU * sb.G
    guard = 0
    while remaining > 1e-9 and guard < 256:
        guard += 1
        speed = abs(v)
        if speed < 1e-6:
            break
        direction = 1.0 if v > 0 else -1.0
        t_stop = speed / decel
        target = X_MAX if direction > 0 else X_MIN
        disc = speed * speed - 2.0 * decel * abs(target - x)
        t_wall = (speed - math.sqrt(disc)) / decel if disc >= 0 else None
        if t_wall is not None and t_wall <= min(t_stop, remaining):
            n += 1
            x = target
            v = -E_WALL * (speed - decel * t_wall)
            remaining -= t_wall
            continue
        break
    return n


def ball_pos(frame):
    return (_solve(sb.t_of(frame)), 0.0, BALL_R)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    for name, x in (("WallLeft", WALL_L - WALL_T / 2.0),
                    ("WallRight", WALL_R + WALL_T / 2.0)):
        sb.cube(name, (WALL_T, 5.0, WALL_H), (x, 0.0, WALL_H / 2.0), sb.SCENERY)

    # The lane: light, so the ball's shadow reads across the whole run.
    sb.cube("Lane", (WALL_R - WALL_L, 4.2, 0.08), (0.0, 0.0, 0.04), sb.SURFACE)
    for i, x in enumerate(range(-4, 5, 2)):
        sb.cube("Tick_%d" % i, (0.08, 4.0, 0.02), (float(x), 0.0, 0.09),
                sb.SCENERY)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    sb.add_camera((0.0, -13.0, 8.0), (0.0, 0.0, 0.3), lens=40.0)

    return {"Ball": ball}


VQA = {'meta_info': {'scene_id': '057', 'title': 'Multiple Impacts: Energy Decay'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Does the ball bounce higher or lower after each hit? '
                                '(Assuming gravity interaction, or just speed decay)',
                    'answer': 'It bounces slower (less distance/speed) after each hit.',
                    'rationale': 'Energy is lost in every collision due to restitution < '
                                 '1.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Is the ball moving horizontally or vertically?',
                    'answer': 'Horizontally (primarily).',
                    'rationale': 'It bounces back and forth between the left and right '
                                 'walls.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'Does the ball ever stop bouncing?',
                    'answer': 'Eventually, yes.',
                    'rationale': 'Continuous energy loss will reduce velocity to zero over '
                                 'time.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Does the ball change color when it hits the wall?',
                    'answer': 'No.',
                    'rationale': 'Material properties remain constant.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Is the speed after the first bounce same as the initial '
                                'speed?',
                    'answer': 'No, it is lower.',
                    'rationale': 'Inelastic collision mechanics.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'What property controls how much the ball slows down per '
                                'bounce?',
                    'answer': 'Restitution (or Bounciness).',
                    'rationale': 'This coefficient determines the ratio of final to '
                                 'initial relative velocity.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the restitution was 1.0 (perfectly elastic), what '
                                'would happen?',
                    'answer': 'The ball would bounce forever without slowing down.',
                    'rationale': 'No energy would be lost in the collisions.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Is there air resistance in this scene?',
                    'answer': 'Likely negligible compared to collision loss.',
                    'rationale': 'The visible decay is step-wise at the walls, indicating '
                                 'collision loss is dominant.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What is a real-world example of this motion?',
                    'answer': 'A billiard ball rebounding off cushions.',
                    'rationale': 'Similar physics of horizontal bouncing with gradual '
                                 'slowing.',
                    'capability_source': 'C9. World Knowledge Grounding',
                    'capability': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    n = bounce_count(sb.t_of(END_FRAME))
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "Multiple Impacts: Energy Decay",
            "primary_object": "Ball",
            "initial_speed_mps": V0,
            "restitution": E_WALL,
            "decay_law": "v_(n+1) = e * v_n  (geometric)",
            "speed_after_1_bounce_mps": round(V0 * E_WALL, 4),
            "speed_after_3_bounces_mps": round(V0 * E_WALL ** 3, 4),
            "bounces_in_clip": n,
            "motion_axis": "horizontal",
            "perfectly_elastic_would_never_stop": True,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
