"""
Scene 099 - The Mousetrap                           Group 5: Causal Chains
===============================================================================
A spring-loaded orange bar is held back under tension.  An amber trigger arm
is nudged aside, the bar snaps over in a few frames, and the blue ball resting
in its path is flung away.

Physics: STORED energy, released on a threshold.  Unlike a falling weight,
which converts potential energy as it descends, the bar's energy is already in
the spring before anything happens.  That is why the release is so much faster
than gravity alone would give: the bar sweeps 150 degrees in about 4 frames,
an angular acceleration far above what its own weight could produce.

The tell is the timescale.  A gravity-driven bar of this length would take
roughly sqrt(2L/g) ~ 0.5 s to come over; this one does it in ~0.17 s, so an
additional stored-energy source must be acting.

NOTE: geometry and physics only - VQA questions are written in a later pass.

Run: blender --background --python scene99.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 99
SCENE_NAME = "Scene_099_TheMousetrap"
SCENE_TITLE = "The Mousetrap"
GROUP = "Causal Chains (Rube Goldberg)"

BASE_L, BASE_W, BASE_H = 5.0, 3.0, 0.3
PIVOT = (-1.4, 0.0, BASE_H)
BAR_L = 3.2

A_SET = -2.6                       # bar cocked, laid back over the base
A_FIRED = -0.05                    # bar slammed over to the far side

TRIGGER_FRAME = 10
SNAP_START, SNAP_END = 12, 16      # ~4 frames: far faster than gravity alone

BALL_R = 0.34
BALL_X = 1.15
BALL_Z = BASE_H + BALL_R

FLY_END = 38
END_FRAME = 44

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "launch",
    "ground_size": 110.0,
    "bodies": [
        {"name": "Base", "shape": "cube", "size": (BASE_L, BASE_W, BASE_H),
         "pos": (0.0, 0.0, BASE_H / 2.0), "role": "scenery_light"},
        # The coil the energy is stored in.
        {"name": "Coil", "shape": "cylinder", "size": (0.3, 0.7),
         "pos": PIVOT, "rot": (math.pi / 2.0, 0.0, 0.0), "role": "scenery"},
        # The amber trigger: moves first, and only a little.
        {"name": "Trigger", "shape": "cube", "size": (0.6, 0.18, 0.5),
         "pos": (1.9, 0.0, BASE_H + 0.25), "role": "third",
         "segments": [
             {"kind": "hold", "start": 1, "end": TRIGGER_FRAME,
              "from": (1.9, 0.0, BASE_H + 0.25)},
             {"kind": "accel", "start": TRIGGER_FRAME, "end": TRIGGER_FRAME + 2,
              "from": (1.9, 0.0, BASE_H + 0.25),
              "to": (1.9, -0.7, BASE_H + 0.25)},
             {"kind": "hold", "start": TRIGGER_FRAME + 2, "end": END_FRAME,
              "from": (1.9, -0.7, BASE_H + 0.25)}]},
        # The primary: struck by the bar and thrown clear.
        {"name": "Ball", "shape": "sphere", "size": BALL_R,
         "pos": (BALL_X, 0.0, BALL_Z), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": SNAP_END - 1,
              "from": (BALL_X, 0.0, BALL_Z)},
             # Launched by the bar: a fast, flat parabola.
             {"kind": "fall", "start": SNAP_END - 1, "end": FLY_END,
              "from": (BALL_X, 0.0, BALL_Z), "v0": (6.2, 0.0, 5.4),
              "ground_z": BALL_R, "restitution": 0.22, "mu": 0.7}]},
    ],
    "pivots": [
        # The orange snap bar: 150 degrees in four frames.
        {"name": "BarPivot", "pos": PIVOT,
         "swing": {"start": SNAP_START, "end": SNAP_END,
                   "a0": A_SET, "a1": A_FIRED, "axis": "y", "smooth": False},
         "bodies": [{"name": "SnapBar", "shape": "cube",
                     "size": (0.16, 1.9, BAR_L),
                     "local": (0.0, 0.0, BAR_L / 2.0), "role": "counterpart"}]},
    ],
    "camera": {"pos": (1.0, -17.0, 6.0), "target": (1.4, 0.0, 1.2),
               "margin": 1.08,
               "key_points": [(-BASE_L / 2.0 - 1.0, 0.0, 0.0), (10.5, 0.0, 0.0),
                              (PIVOT[0], 0.0, PIVOT[2] + BAR_L + 0.4),
                              (BALL_X, 0.0, BALL_Z),
                              sb.shadow_point((PIVOT[0], 0.0, PIVOT[2] + BAR_L))]},
    "frame_notes": {
        "t0": "Bar cocked back under tension; blue ball resting in its path",
        "t1": "The amber trigger has been nudged aside",
        "t2": "The bar has snapped over and struck the ball",
        "t3": "The ball is arcing away; the bar rests against the far side"},
    "meta": {"primary_object": "Ball", "counterpart_object": "SnapBar",
             "energy_source": "stored spring energy, not gravity",
             "sweep_rad": abs(A_FIRED - A_SET),
             "snap_frames": [SNAP_START, SNAP_END],
             "snap_time_s": sb.t_of(SNAP_END) - sb.t_of(SNAP_START),
             "gravity_only_time_s": math.sqrt(2 * BAR_L / sb.G),
             "note": "the snap is ~3x faster than a gravity-driven fall of the "
                     "same bar, which is the evidence for stored energy"},
}


def main():
    arch.run(dict(SPEC))


if __name__ == "__main__":
    main()
