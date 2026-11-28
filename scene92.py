"""
Scene 092 - The Sorting Machine                     Group 5: Causal Chains
===============================================================================
Balls of two sizes land on a slotted grid.  The small amber ones drop straight
through the gaps; the large blue one is too wide and stays on top.

Physics: pure geometric selection.  A ball passes a slot of width w only if
its diameter is smaller than w:
    small: d = 0.40 m  <  w = 0.52 m   -> falls through
    large: d = 0.92 m  >  w = 0.52 m   -> retained
Nothing about mass, speed or material is involved, which is the point: the
sieve sorts on one dimension alone.  Both sizes arrive the same way and at the
same speed, so size is the only variable that differs.

NOTE: geometry and physics only - VQA questions are written in a later pass.

Run: blender --background --python scene92.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 92
SCENE_NAME = "Scene_092_TheSortingMachine"
SCENE_TITLE = "The Sorting Machine"
GROUP = "Causal Chains (Rube Goldberg)"

GRID_Z = 1.9
BAR_T = 0.18
SLOT_W = 0.52
PITCH = BAR_T + SLOT_W

SMALL_R = 0.20
BIG_R = 0.46

DROP_Z = 5.2
END_FRAME = 40

BARS = [-3.5 + i * PITCH for i in range(11)]
# Small balls are aimed at slot centres; the big one lands across two bars.
SLOTS = [(BARS[i] + BARS[i + 1]) / 2.0 for i in (1, 3, 5, 7)]


def _small(i, x):
    t0 = 4 + i * 3
    return {"name": "Small%d" % i, "shape": "sphere", "size": SMALL_R,
            "pos": (x, 0.0, DROP_Z), "role": "third",
            "segments": [
                {"kind": "hold", "start": 1, "end": t0,
                 "from": (x, 0.0, DROP_Z)},
                # Straight through the slot to the floor: the grid never
                # touches it.
                {"kind": "fall", "start": t0, "end": t0 + 18,
                 "from": (x, 0.0, DROP_Z), "v0": (0.0, 0.0, 0.0),
                 "ground_z": SMALL_R, "restitution": 0.20, "mu": 0.8}]}


SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "sort",
    "ground_size": 90.0,
    "bodies": [
        {"name": "LegL", "shape": "cube", "size": (0.22, 0.22, GRID_Z),
         "pos": (-3.7, 0.0, GRID_Z / 2.0), "role": "scenery"},
        {"name": "LegR", "shape": "cube", "size": (0.22, 0.22, GRID_Z),
         "pos": (3.7, 0.0, GRID_Z / 2.0), "role": "scenery"},
    ] + [
        {"name": "Bar%d" % i, "shape": "cube", "size": (BAR_T, 2.4, 0.16),
         "pos": (x, 0.0, GRID_Z), "role": "scenery_light"}
        for i, x in enumerate(BARS)
    ] + [
        _small(i, x) for i, x in enumerate(SLOTS)
    ] + [
        # The primary: too wide for the slots, so it is retained on top.
        {"name": "BigBall", "shape": "sphere", "size": BIG_R,
         "pos": (0.9, 0.0, DROP_Z), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": 16, "from": (0.9, 0.0, DROP_Z)},
             {"kind": "fall", "start": 16, "end": 30,
              "from": (0.9, 0.0, DROP_Z), "v0": (0.0, 0.0, 0.0),
              # Stops ON the grid: its resting height is the bar top plus its
              # own radius, which is what "too big to pass" looks like.
              "ground_z": GRID_Z + 0.08 + BIG_R,
              "restitution": 0.15, "mu": 0.9},
             {"kind": "hold", "start": 30, "end": END_FRAME,
              "from": (0.9, 0.0, GRID_Z + 0.08 + BIG_R)}]},
    ],
    "camera": {"pos": (0.0, -13.5, 5.2), "target": (0.0, 0.0, 1.5),
               "margin": 1.10,
               "key_points": [(-4.2, 0.0, DROP_Z), (4.2, 0.0, 0.0),
                              (0.9, 0.0, GRID_Z + BIG_R + 0.4),
                              (0.0, 0.0, 0.0),
                              sb.shadow_point((0.9, 0.0, GRID_Z + BIG_R))]},
    "frame_notes": {
        "t0": "Grid empty; balls of both sizes waiting above",
        "t1": "Small amber balls dropping through the slots",
        "t2": "Blue ball landing on the grid, unable to pass",
        "t3": "Small balls on the floor below; blue ball retained on the grid"},
    "meta": {"primary_object": "BigBall", "slot_width_m": SLOT_W,
             "small_diameter_m": 2 * SMALL_R, "big_diameter_m": 2 * BIG_R,
             "selection_criterion": "diameter vs slot width only",
             "passes": "small", "retained": "large"},
}


def main():
    arch.run(dict(SPEC))


if __name__ == "__main__":
    main()
