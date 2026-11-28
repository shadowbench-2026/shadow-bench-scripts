"""
Scene 093 - The Funnel                              Group 5: Causal Chains
===============================================================================
Two balls enter from opposite sides on separate angled chutes.  Both are
steered into a single narrow channel and leave along the SAME line, one behind
the other.

Physics: converging constraints.  Each chute applies a normal force
perpendicular to its own surface, which removes the sideways component of the
ball's velocity without doing much work along the direction of travel.  Many
input paths therefore collapse to one output path, and the ordering at the
exit is set by arrival time, not by which side a ball came from.

The amber ball is released first and so leads; the blue primary follows it out.

NOTE: geometry and physics only - VQA questions are written in a later pass.

Run: blender --background --python scene93.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 93
SCENE_NAME = "Scene_093_TheFunnel"
SCENE_TITLE = "The Funnel"
GROUP = "Causal Chains (Rube Goldberg)"

BALL_R = 0.32
RUN_Z = BALL_R
THROAT = (1.0, 0.0, RUN_Z)          # where both paths merge
EXIT = (7.0, 0.0, RUN_Z)

A_START = (-6.4, -3.1, RUN_Z)       # amber, from the near side
B_START = (-6.4, 3.1, RUN_Z)        # blue, from the far side

END_FRAME = 44

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        # Converging walls: each removes one sideways velocity component.
        {"name": "WallNear", "shape": "cube", "size": (8.6, 0.18, 0.7),
         "pos": (-2.4, -2.3, 0.35), "rot": (0.0, 0.0, 0.36),
         "role": "scenery_light"},
        {"name": "WallFar", "shape": "cube", "size": (8.6, 0.18, 0.7),
         "pos": (-2.4, 2.3, 0.35), "rot": (0.0, 0.0, -0.36),
         "role": "scenery_light"},
        # The single throat both paths must pass through.
        {"name": "ThroatNear", "shape": "cube", "size": (6.4, 0.18, 0.7),
         "pos": (4.2, -0.62, 0.35), "role": "scenery"},
        {"name": "ThroatFar", "shape": "cube", "size": (6.4, 0.18, 0.7),
         "pos": (4.2, 0.62, 0.35), "role": "scenery"},
        # Amber leads: released first, so it exits first.
        {"name": "BallAmber", "shape": "sphere", "size": BALL_R,
         "pos": A_START, "role": "third",
         "segments": [
             {"kind": "hold", "start": 1, "end": 3, "from": A_START},
             {"kind": "linear", "start": 3, "end": 18,
              "from": A_START, "to": (THROAT[0], 0.0, RUN_Z)},
             {"kind": "linear", "start": 18, "end": 32,
              "from": (THROAT[0], 0.0, RUN_Z), "to": EXIT},
             {"kind": "hold", "start": 32, "end": END_FRAME, "from": EXIT}]},
        # The primary follows it out along the very same line.
        {"name": "BallBlue", "shape": "sphere", "size": BALL_R,
         "pos": B_START, "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": 11, "from": B_START},
             {"kind": "linear", "start": 11, "end": 26,
              "from": B_START, "to": (THROAT[0], 0.0, RUN_Z)},
             {"kind": "linear", "start": 26, "end": 40,
              "from": (THROAT[0], 0.0, RUN_Z), "to": (EXIT[0] - 1.5, 0.0, RUN_Z)},
             {"kind": "hold", "start": 40, "end": END_FRAME,
              "from": (EXIT[0] - 1.5, 0.0, RUN_Z)}]},
    ],
    "camera": {"pos": (0.0, -12.0, 11.5), "target": (0.4, 0.0, 0.3),
               "margin": 1.10,
               "key_points": [A_START, B_START, EXIT, THROAT,
                              (-7.2, 0.0, 0.0), (7.8, 0.0, 0.0),
                              sb.shadow_point((0.0, 0.0, 0.7))]},
    "frame_notes": {
        "t0": "Amber and blue balls waiting on separate converging chutes",
        "t1": "Amber running down its chute toward the throat",
        "t2": "Both balls now in the single channel, one behind the other",
        "t3": "Both have left along the same line, amber leading"},
    "meta": {"primary_object": "BallBlue", "third_object": "BallAmber",
             "inputs": 2, "outputs": 1,
             "merge_point": THROAT,
             "exit_order": ["amber", "blue"],
             "order_determined_by": "arrival time, not entry side"},
}


def main():
    arch.run(dict(SPEC))


if __name__ == "__main__":
    main()
