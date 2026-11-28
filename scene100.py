"""
Scene 100 - The Grand Finale                        Group 5: Causal Chains
===============================================================================
The capstone of Group 5: a five-link chain, each link a different mechanism
already seen on its own earlier in the group.

    1. a ball rolls down a ramp                     (scene 081)
    2. and strikes a domino line, which topples     (scene 082)
    3. the last domino tips a balance beam          (scene 097)
    4. the rising arm releases a cord               (scene 083)
    5. and the blue weight falls to the ground

Physics: five stages, five different laws - rolling under gravity, inverted
pendulums, a lever in moment balance, loss of tension, free fall.  Nothing
here runs on a clock: each stage begins only when the one before it delivers
its effect, so the timings are derived by chaining the stage durations rather
than chosen independently.

The blue weight is still for four fifths of the sequence, and its cause is
four links upstream - which is what makes this the hardest attribution in the
group.

NOTE: geometry and physics only - VQA questions are written in a later pass.

Run: blender --background --python scene100.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 100
SCENE_NAME = "Scene_100_TheGrandFinale"
SCENE_TITLE = "The Grand Finale"
GROUP = "Causal Chains (Rube Goldberg)"

# --- Stage 1: ramp and ball --------------------------------------------------
RAMP_L, RAMP_W, RAMP_H = 4.6, 1.8, 2.8
RAMP_CX = -7.6
RAMP_HI_X = RAMP_CX - RAMP_L / 2.0
BALL_R = 0.32
BALL_TOP = (RAMP_HI_X + 0.45, 0.0, RAMP_H * 0.90 + BALL_R)
BALL_BOTTOM = (RAMP_CX + RAMP_L / 2.0, 0.0, BALL_R)

# --- Stage 2: dominoes -------------------------------------------------------
N_DOM = 4
DOM_H, DOM_W, DOM_T = 1.3, 0.8, 0.15
SPACING = 0.82
DOM_X0 = -4.2
CENTRES = [DOM_X0 + i * SPACING for i in range(N_DOM)]
BALL_HIT = (CENTRES[0] - 0.55, 0.0, BALL_R)

# --- Stage 3: balance beam ---------------------------------------------------
FULCRUM = (0.9, 0.0, 1.9)
ARM = 1.7
TILT = 0.36

# --- Stage 5: the weight -----------------------------------------------------
W_SIZE = 0.75
W_X = 4.4
W_HANG_Z = 3.4
W_GROUND_Z = W_SIZE / 2.0

# --- Derived timings: each stage starts when the previous one finishes -------
RELEASE = 3
AT_BOTTOM = 13
STRIKE = 19
TRIGGERS = sb.domino_trigger_times(CENTRES, DOM_H, DOM_T, sb.t_of(STRIKE),
                                   omega_first=1.6)
DOM_FRAMES = [max(1, int(round(t * sb.FPS))) for t in TRIGGERS]
DOM_DUR = 5
LAST_DOWN = DOM_FRAMES[-1] + DOM_DUR

TIP_START = LAST_DOWN
TIP_END = TIP_START + 6
CUT = TIP_END
LAND = CUT + 13
END_FRAME = LAND + 6

CORD_TOP = 5.1
CORD_BOT = W_HANG_Z + W_SIZE / 2.0

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 110.0,
    "bodies": [
        # Stage 1.
        {"name": "Ramp", "shape": "wedge", "size": (RAMP_L, RAMP_W, RAMP_H),
         "pos": (RAMP_CX, 0.0, 0.0), "role": "scenery_light", "rise_along": "-x"},
        {"name": "Ball", "shape": "sphere", "size": BALL_R, "pos": BALL_TOP,
         "role": "third",
         "segments": [
             {"kind": "hold", "start": 1, "end": RELEASE, "from": BALL_TOP},
             {"kind": "accel", "start": RELEASE, "end": AT_BOTTOM,
              "from": BALL_TOP, "to": BALL_BOTTOM},
             {"kind": "linear", "start": AT_BOTTOM, "end": STRIKE,
              "from": BALL_BOTTOM, "to": BALL_HIT},
             {"kind": "hold", "start": STRIKE, "end": END_FRAME,
              "from": BALL_HIT}]},
        # Stage 4: the cord, and stage 5: the weight.
        {"name": "Gantry", "shape": "cube", "size": (0.38, 0.38, 5.4),
         "pos": (W_X + 1.7, 0.7, 2.7), "role": "scenery"},
        {"name": "GantryArm", "shape": "cube", "size": (2.4, 0.28, 0.22),
         "pos": (W_X + 0.6, 0.7, 5.25), "role": "scenery"},
        {"name": "Cord", "shape": "cylinder", "size": (0.045, CORD_TOP - CORD_BOT),
         "pos": (W_X, 0.0, (CORD_TOP + CORD_BOT) / 2.0), "role": "scenery_light",
         "hide_after": CUT},
        {"name": "Weight", "shape": "cube", "size": (W_SIZE,) * 3,
         "pos": (W_X, 0.0, W_HANG_Z), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": CUT,
              "from": (W_X, 0.0, W_HANG_Z)},
             {"kind": "fall", "start": CUT, "end": LAND,
              "from": (W_X, 0.0, W_HANG_Z), "v0": (0.0, 0.0, 0.0),
              "ground_z": W_GROUND_Z, "restitution": 0.0, "mu": 1.0},
             {"kind": "hold", "start": LAND, "end": END_FRAME,
              "from": (W_X, 0.0, W_GROUND_Z)}]},
    ],
    "pivots": [
        # Stage 2: the domino line.
        {"name": "DomPivot%d" % i, "pos": (cx + DOM_T / 2.0, 0.0, 0.0),
         "topple": {"start": DOM_FRAMES[i], "duration": DOM_DUR,
                    "final": math.pi / 2.0, "axis": "y", "sign": -1.0},
         "bodies": [{"name": "Domino%d" % i, "shape": "cube",
                     "size": (DOM_T, DOM_W, DOM_H),
                     "local": (-DOM_T / 2.0, 0.0, DOM_H / 2.0),
                     "role": "scenery" if i % 2 else "scenery_light"}]}
        for i, cx in enumerate(CENTRES)
    ] + [
        # Stage 3: the balance beam, tipped by the last domino.
        {"name": "BeamPivot", "pos": FULCRUM,
         "swing": {"start": TIP_START, "end": TIP_END,
                   "a0": 0.0, "a1": -TILT, "axis": "y", "smooth": True},
         "bodies": [
             {"name": "Beam", "shape": "cube", "size": (2 * ARM + 0.4, 0.3, 0.18),
              "local": (0.0, 0.0, 0.0), "role": "counterpart"},
             {"name": "BeamPad", "shape": "cube", "size": (0.7, 0.8, 0.12),
              "local": (-ARM, 0.0, 0.15), "role": "counterpart"},
         ]},
    ],
    "camera": {"pos": (-1.0, -21.0, 7.0), "target": (-1.0, 0.0, 1.9),
               "margin": 1.06,
               "key_points": [(RAMP_HI_X - 0.8, 0.0, RAMP_H + 0.6),
                              (W_X + 2.6, 0.0, CORD_TOP + 0.4),
                              (W_X, 0.0, 0.0), (0.0, 0.0, 0.0),
                              sb.shadow_point((W_X, 0.0, W_HANG_Z)),
                              sb.shadow_point((RAMP_HI_X, 0.0, RAMP_H))]},
    "frame_notes": {
        "t0": "Ball at the ramp top; dominoes upright; beam level; weight hanging",
        "t1": "Ball has struck the domino line, which is toppling",
        "t2": "The last domino has tipped the beam, which has cut the cord",
        "t3": "The blue weight has fallen and landed on the ground"},
    "meta": {"primary_object": "Weight", "counterpart_object": "Beam",
             "links": 5,
             "chain": ["ball rolls down ramp", "ball strikes domino line",
                       "dominoes topple in sequence", "last domino tips the beam",
                       "beam releases the cord", "weight free-falls"],
             "stage_frames": {"release": RELEASE, "strike": STRIKE,
                              "dominoes": DOM_FRAMES, "tip": TIP_START,
                              "cut": CUT, "land": LAND},
             "note": "every stage time is derived from the previous stage, not "
                     "chosen independently"},
}


def main():
    arch.run(dict(SPEC))


if __name__ == "__main__":
    main()
