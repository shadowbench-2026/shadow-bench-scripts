"""
Scene 096 - The Fuse                                Group 5: Causal Chains
===============================================================================
An amber spark travels at constant speed along a cord laid across the ground.
Behind it the cord is consumed and disappears.  When the spark reaches the
charge, the blue cap is thrown clear.

Physics: a fuse is a CONSTANT-RATE delay line.  The burn front advances at a
fixed speed v, so the time to reach the charge is simply L / v - set by the
cord's length, not by anything about the charge.  Doubling the length doubles
the delay exactly.

At the end the stored energy is released suddenly: the cap leaves as a free
projectile, following a parabola once it is clear.

The consumed cord is the visible record of progress - a static frame shows how
far the burn has got, because the state persists behind the front.

NOTE: geometry and physics only - VQA questions are written in a later pass.

Run: blender --background --python scene96.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 96
SCENE_NAME = "Scene_096_TheFuse"
SCENE_TITLE = "The Fuse"
GROUP = "Causal Chains (Rube Goldberg)"

FUSE_X0, FUSE_X1 = -7.0, 3.2
N_SEG = 16
SEG_L = (FUSE_X1 - FUSE_X0) / N_SEG
FUSE_Z = 0.07

CHARGE_X = 4.0
CAP_R = 0.34
CAP_Z = 1.05

BURN_START, BURN_END = 3, 30       # constant rate along the whole length
BLOW = 30
LAND = 44
END_FRAME = 50


def _segment(i):
    """One length of cord, hidden as the burn front passes it. Because each
    stays hidden, the consumed portion is a persistent record of progress."""
    x = FUSE_X0 + (i + 0.5) * SEG_L
    gone = BURN_START + int(round((i + 1) * (BURN_END - BURN_START) / float(N_SEG)))
    return {"name": "Fuse%02d" % i, "shape": "cube",
            "size": (SEG_L * 0.92, 0.12, 0.1),
            "pos": (x, 0.0, FUSE_Z), "role": "scenery",
            "hide_after": gone}


def _spark_x(frame):
    u = sb.clamp((frame - BURN_START) / float(BURN_END - BURN_START), 0.0, 1.0)
    return FUSE_X0 + u * (FUSE_X1 - FUSE_X0)


SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 110.0,
    "bodies": [
        # The charge body: stays put, the cap is what leaves.
        {"name": "ChargeBody", "shape": "cylinder", "size": (0.55, 1.0),
         "pos": (CHARGE_X, 0.0, 0.5), "role": "counterpart"},
        # The spark: constant speed, so equal distance per frame.
        {"name": "Spark", "shape": "sphere", "size": 0.16,
         "pos": (FUSE_X0, 0.0, FUSE_Z + 0.06), "role": "third",
         "hide_after": BLOW,
         "segments": [
             {"kind": "hold", "start": 1, "end": BURN_START,
              "from": (FUSE_X0, 0.0, FUSE_Z + 0.06)},
             {"kind": "linear", "start": BURN_START, "end": BURN_END,
              "from": (FUSE_X0, 0.0, FUSE_Z + 0.06),
              "to": (FUSE_X1, 0.0, FUSE_Z + 0.06)}]},
        # The primary: still until the charge fires, then a free projectile.
        {"name": "Cap", "shape": "sphere", "size": CAP_R,
         "pos": (CHARGE_X, 0.0, CAP_Z), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": BLOW,
              "from": (CHARGE_X, 0.0, CAP_Z)},
             {"kind": "fall", "start": BLOW, "end": LAND,
              "from": (CHARGE_X, 0.0, CAP_Z), "v0": (3.4, 0.0, 7.6),
              "ground_z": CAP_R, "restitution": 0.2, "mu": 0.7}]},
    ] + [_segment(i) for i in range(N_SEG)],
    "camera": {"pos": (-0.5, -19.0, 8.5), "target": (0.0, 0.0, 1.6),
               "margin": 1.08,
               "key_points": [(FUSE_X0 - 0.8, 0.0, 0.0), (CHARGE_X, 0.0, 4.6),
                              (9.5, 0.0, 0.0), (0.0, 0.0, 0.0),
                              sb.shadow_point((CHARGE_X, 0.0, 4.2))]},
    "frame_notes": {
        "t0": "Full length of cord laid out; spark at the far end",
        "t1": "Spark part way along; the cord behind it is gone",
        "t2": "Spark reaching the charge; almost no cord remains",
        "t3": "The blue cap has been thrown clear and is arcing away"},
    "meta": {"primary_object": "Cap", "counterpart_object": "ChargeBody",
             "fuse_length_m": FUSE_X1 - FUSE_X0,
             "burn_frames": [BURN_START, BURN_END],
             "burn_rate_m_per_frame": (FUSE_X1 - FUSE_X0) / float(BURN_END - BURN_START),
             "delay_set_by": "fuse length divided by burn rate",
             "state_persists": "consumed cord records progress"},
}


def main():
    arch.run(dict(SPEC))


if __name__ == "__main__":
    main()
