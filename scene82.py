"""
Scene 082 - Domino -> Ball -> Cup                   Group 5: Causal Chains
===============================================================================
A five-domino line topples in sequence, the last domino strikes the blue ball,
and the ball rolls into an orange cup and stops against its far wall.

Physics: each domino is an inverted pendulum,
    theta(t) = theta0 * cosh(w t) + (omega0 / w) * sinh(w t),
    w = sqrt(3g / 2h)
and it triggers its neighbour once it leans far enough to touch, at
theta = asin(gap / h).  The impact also hands the next domino a share of the
striker's angular velocity - that omega0 term matters: a domino released from
true rest takes about three times as long to come over as one that has been
struck, so ignoring the handover makes the chain crawl.  With the transfer
modelled, the delay settles to a visibly CONSTANT rate along an evenly spaced
line (here 7, 8, 9, 8 frames).

The chain has three stages with different physics - toppling, rolling, then
arrest by a barrier - which is what lets the questions separate "what moved"
from "what caused it to move".

Run: blender --background --python scene82.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 82
SCENE_NAME = "Scene_082_DominoBallCup"
SCENE_TITLE = "Domino -> Ball -> Cup"
GROUP = "Causal Chains (Rube Goldberg)"

N_DOM = 5
DOM_H, DOM_W, DOM_T = 1.5, 0.9, 0.16
SPACING = 0.95
FIRST_X = -6.2
CENTRES = [FIRST_X + i * SPACING for i in range(N_DOM)]

T_FIRST = sb.t_of(4)
# omega_first is the shove that starts the chain; without it the first
# domino falls from rest and takes ~3x as long as every later one.
TRIGGERS = sb.domino_trigger_times(CENTRES, DOM_H, DOM_T, T_FIRST,
                                   omega_first=1.5)
FALL_FRAMES = [max(1, int(round(t * sb.FPS))) for t in TRIGGERS]
FALL_DUR = 6

BALL_R = 0.42
BALL_X0 = CENTRES[-1] + DOM_H * 0.72
BALL_START = (BALL_X0, 0.0, BALL_R)

CUP_X = 4.4
CUP_IN = 0.62
BALL_REST = (CUP_X + CUP_IN, 0.0, BALL_R)

ROLL_START = FALL_FRAMES[-1] + FALL_DUR
ROLL_END = ROLL_START + 12
END_FRAME = ROLL_END + 6

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        # The cup: a floor and two walls, open toward the incoming ball.
        {"name": "CupFloor", "shape": "cube", "size": (2.0, 1.4, 0.12),
         "pos": (CUP_X + 0.3, 0.0, 0.06), "role": "counterpart"},
        {"name": "CupFarWall", "shape": "cube", "size": (0.16, 1.4, 1.0),
         "pos": (CUP_X + 1.22, 0.0, 0.5), "role": "counterpart"},
        {"name": "CupNearWall", "shape": "cube", "size": (0.16, 1.4, 0.34),
         "pos": (CUP_X - 0.62, 0.0, 0.17), "role": "counterpart"},
        # Link 2 -> 3: the blue ball.
        {"name": "Ball", "shape": "sphere", "size": BALL_R, "pos": BALL_START,
         "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": ROLL_START, "from": BALL_START},
             {"kind": "decel", "start": ROLL_START, "end": ROLL_END,
              "from": BALL_START, "to": BALL_REST},
             {"kind": "hold", "start": ROLL_END, "end": END_FRAME,
              "from": BALL_REST}]},
    ],
    "pivots": [
        # Link 1: the domino line. Each topples about its downstream base edge.
        {"name": "DomPivot%d" % i, "pos": (cx + DOM_T / 2.0, 0.0, 0.0),
         "topple": {"start": FALL_FRAMES[i], "duration": FALL_DUR,
                    "final": math.pi / 2.0, "axis": "y", "sign": -1.0},
         "bodies": [{"name": "Domino%d" % i, "shape": "cube",
                     "size": (DOM_T, DOM_W, DOM_H),
                     "local": (-DOM_T / 2.0, 0.0, DOM_H / 2.0),
                     "role": "scenery" if i % 2 else "scenery_light"}]}
        for i, cx in enumerate(CENTRES)
    ],
    "camera": {"pos": (-0.5, -15.0, 4.0), "target": (-0.5, 0.0, 0.9),
               "margin": 1.08,
               "key_points": [(FIRST_X - 1.0, 0.0, DOM_H + 0.4),
                              (CUP_X + 1.8, 0.0, 1.2), BALL_START, BALL_REST,
                              sb.shadow_point((FIRST_X, 0.0, DOM_H)),
                              sb.shadow_point((CUP_X + 1.22, 0.0, 1.0))]},
    "frame_notes": {
        "t0": "Five dominoes upright, blue ball at rest, orange cup waiting",
        "t1": "The first dominoes have fallen; the wave is moving along the line",
        "t2": "The last domino strikes the ball, which begins to roll",
        "t3": "The ball has come to rest inside the cup against its far wall"},
    "meta": {"primary_object": "Ball", "counterpart_object": "CupFloor",
             "chain": ["first domino pushed", "wave propagates", "last domino "
                       "strikes ball", "ball rolls", "cup wall stops it"],
             "domino_spacing_m": SPACING, "domino_height_m": DOM_H,
             "trigger_times_s": TRIGGERS, "trigger_frames": FALL_FRAMES},
}

QUESTIONS = [
    ("The camera is static. What does the travelling change along the domino "
     "line represent?",
     ["A lighting effect", "A real wave of toppling passing along the line",
      "The camera tracking sideways", "The ground moving"],
     "B",
     "Each domino changes orientation in turn against a fixed background, so a "
     "real disturbance propagates along the line."),

    ("When the ball begins to move, where is the last domino?",
     ["Still fully upright", "Just reaching the ball",
      "Already flat on the ground long before", "Behind the cup"],
     "B",
     "The ball starts moving as the final domino arrives against it, which "
     "identifies that impact as the trigger."),

    ("What is the correct order of events?",
     ["Ball rolls, then dominoes fall, then it enters the cup",
      "Dominoes fall in sequence, then the ball rolls, then it stops in the cup",
      "The cup moves first, then the ball, then the dominoes",
      "Everything happens at the same instant"],
     "B",
     "The sequence runs strictly along the chain, each stage beginning only "
     "after the previous one delivers its effect."),

    ("Is the ball resting in the cup the same one that was struck?",
     ["Yes, the same ball", "No, it was swapped inside the cup",
      "No, the struck ball stopped and another rolled on",
      "It cannot be determined"],
     "A",
     "The ball is continuously visible on a single path from its start position "
     "into the cup."),

    ("How does the time between successive dominoes falling behave?",
     ["It grows steadily along the line", "It shrinks along the line",
      "It is roughly constant, because the spacing is even",
      "It is completely random"],
     "C",
     "The delay is set by how far a domino must lean to reach its neighbour. "
     "With even spacing that angle, and so the delay, is the same each time."),

    ("What does the ball slowing to a stop inside the cup indicate?",
     ["The ball lost mass", "The cup's far wall and friction removed its "
      "kinetic energy",
      "Gravity stopped acting", "The ball was never really moving"],
     "B",
     "The ball decelerates as it rolls and is finally arrested by the barrier, "
     "which is where the remaining kinetic energy goes."),

    ("If one domino in the middle had been removed, leaving a wide gap, what "
     "would have happened?",
     ["The wave would have jumped the gap unchanged",
      "The wave would have stopped at the gap and the ball would never move",
      "The ball would have moved sooner",
      "The dominoes would have fallen the other way"],
     "B",
     "A domino can only trigger a neighbour it can reach. If the gap exceeds "
     "the domino's height the chain cannot propagate and every later link "
     "never happens."),

    ("Can you tell from the frames what pushed the FIRST domino?",
     ["Yes, a hand is visible", "Yes, the cup pushed it",
      "No; the first domino's own cause lies outside the sequence",
      "Yes, the ball pushed it"],
     "C",
     "The frames begin with the first domino already tipping. Whatever "
     "initiated it is not shown."),

    ("Why is a domino able to knock over a neighbour at all?",
     ["Dominoes are magnetic",
      "Standing upright stores gravitational potential energy, which is "
      "released as it falls and delivers more than enough to tip the next one",
      "The air current from the fall pushes the next one",
      "The ground transmits the shock"],
     "B",
     "Each upright domino holds potential energy; toppling converts it to "
     "kinetic energy, and only a small fraction is needed to push the next "
     "past its own tipping point, which is why the chain can even amplify."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
