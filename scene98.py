"""
Scene 098 - The Guillotine                          Group 5: Causal Chains
===============================================================================
A heavy blue blade is held at the top of two guide rails by a cord.  The cord
is cut and the blade falls, guided straight down, until it strikes the block
at the bottom.

Physics: identical in cause to Scene 083 (cut cord, free fall) but with one
important difference - the blade is CONSTRAINED by rails.  The rails remove
every degree of freedom except vertical translation, so the blade cannot
rotate or drift sideways however it was hanging.  Its fall is therefore
strictly one-dimensional:
    z(t) = z_top - g t^2 / 2
and the impact speed follows from the drop height alone, v = sqrt(2 g h),
independent of the blade's mass.

The contrast worth noting: guides do not make the blade fall faster, they only
stop it going anywhere else.

NOTE: geometry and physics only - VQA questions are written in a later pass.

Run: blender --background --python scene98.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 98
SCENE_NAME = "Scene_098_TheGuillotine"
SCENE_TITLE = "The Guillotine"
GROUP = "Causal Chains (Rube Goldberg)"

RAIL_H = 6.4
RAIL_X = 1.35
BLADE_T = 0.28
BLADE_W = 2.4
BLADE_H = 0.7

BLOCK_TOP = 1.0
BLADE_TOP_Z = 5.6
BLADE_REST_Z = BLOCK_TOP + BLADE_H / 2.0
DROP_H = BLADE_TOP_Z - BLADE_REST_Z

CORD_TOP = RAIL_H - 0.2
CORD_BOT = BLADE_TOP_Z + BLADE_H / 2.0

CUT = 12
LAND = 26
END_FRAME = 36

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "cut_release",
    "ground_size": 90.0,
    "bodies": [
        # The rails: they remove every freedom but vertical translation.
        {"name": "RailL", "shape": "cube", "size": (0.22, 0.22, RAIL_H),
         "pos": (-RAIL_X, 0.0, RAIL_H / 2.0), "role": "scenery"},
        {"name": "RailR", "shape": "cube", "size": (0.22, 0.22, RAIL_H),
         "pos": (RAIL_X, 0.0, RAIL_H / 2.0), "role": "scenery"},
        {"name": "CrossHead", "shape": "cube", "size": (2 * RAIL_X + 0.5, 0.3, 0.26),
         "pos": (0.0, 0.0, RAIL_H), "role": "scenery"},
        # The orange block the blade comes down onto.
        {"name": "Block", "shape": "cube", "size": (2.0, 1.2, BLOCK_TOP),
         "pos": (0.0, 0.0, BLOCK_TOP / 2.0), "role": "counterpart"},
        # The cord: gone the instant it is cut.
        {"name": "Cord", "shape": "cylinder", "size": (0.05, CORD_TOP - CORD_BOT),
         "pos": (0.0, 0.0, (CORD_TOP + CORD_BOT) / 2.0), "role": "scenery_light",
         "hide_after": CUT},
        # The amber cutter that severs it.
        {"name": "Cutter", "shape": "cube", "size": (0.5, 0.22, 0.22),
         "pos": (-1.9, 0.0, (CORD_TOP + CORD_BOT) / 2.0), "role": "third",
         "segments": [
             {"kind": "hold", "start": 1, "end": 4,
              "from": (-1.9, 0.0, (CORD_TOP + CORD_BOT) / 2.0)},
             {"kind": "linear", "start": 4, "end": CUT,
              "from": (-1.9, 0.0, (CORD_TOP + CORD_BOT) / 2.0),
              "to": (-0.25, 0.0, (CORD_TOP + CORD_BOT) / 2.0)},
             {"kind": "hold", "start": CUT, "end": END_FRAME,
              "from": (-0.25, 0.0, (CORD_TOP + CORD_BOT) / 2.0)}]},
        # The primary: strictly vertical free fall between the rails.
        {"name": "Blade", "shape": "cube", "size": (BLADE_W, BLADE_T, BLADE_H),
         "pos": (0.0, 0.0, BLADE_TOP_Z), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": CUT,
              "from": (0.0, 0.0, BLADE_TOP_Z)},
             {"kind": "fall", "start": CUT, "end": LAND,
              "from": (0.0, 0.0, BLADE_TOP_Z), "v0": (0.0, 0.0, 0.0),
              "ground_z": BLADE_REST_Z, "restitution": 0.0, "mu": 1.0},
             {"kind": "hold", "start": LAND, "end": END_FRAME,
              "from": (0.0, 0.0, BLADE_REST_Z)}]},
    ],
    "camera": {"pos": (0.6, -13.0, 4.0), "target": (0.0, 0.0, 3.0),
               "margin": 1.10,
               "key_points": [(-RAIL_X - 1.0, 0.0, RAIL_H + 0.5),
                              (RAIL_X + 1.0, 0.0, 0.0), (0.0, 0.0, BLADE_TOP_Z),
                              (0.0, 0.0, 0.0),
                              sb.shadow_point((0.0, 0.0, BLADE_TOP_Z)),
                              sb.shadow_point((0.0, 0.0, RAIL_H))]},
    "frame_notes": {
        "t0": "Blue blade held at the top of the rails by the cord",
        "t1": "The cutter has reached the cord; the blade has not moved yet",
        "t2": "Cord gone; the blade is falling straight down the rails",
        "t3": "The blade has struck the orange block at the bottom"},
    "meta": {"primary_object": "Blade", "counterpart_object": "Block",
             "cut_frame": CUT, "drop_height_m": DROP_H,
             "impact_speed_mps": math.sqrt(2 * sb.G * DROP_H),
             "constraint": "rails remove all freedoms but vertical translation",
             "note": "guides do not speed the fall, they only prevent "
                     "sideways motion and rotation"},
}


def main():
    arch.run(dict(SPEC))


if __name__ == "__main__":
    main()
