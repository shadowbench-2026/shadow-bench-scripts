"""
Scene 094 - The Split                               Group 5: Causal Chains
===============================================================================
One input channel divides at a wedge into two output channels.  Two balls are
sent in along the SAME line; the wedge sends the blue one left and the amber
one right, purely on which side of the apex each one passes.

Physics: a splitter is a bistable geometric constraint.  The wedge face the
ball meets applies a normal force pushing it away from the apex, so an
arbitrarily small lateral offset at the apex is amplified into a completely
different output path.  The apex is an unstable dividing line, like the ridge
of Scene 077's sphere - either side of it leads somewhere different.

NOTE: geometry and physics only - VQA questions are written in a later pass.

Run: blender --background --python scene94.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 94
SCENE_NAME = "Scene_094_TheSplit"
SCENE_TITLE = "The Split"
GROUP = "Causal Chains (Rube Goldberg)"

BALL_R = 0.32
RUN_Z = BALL_R
APEX_X = 0.6

IN_START = (-7.2, 0.0, RUN_Z)
NEAR_OFF = -0.22          # blue passes just on the near side of the apex
FAR_OFF = 0.22            # amber passes just on the far side

LEFT_END = (6.8, -3.0, RUN_Z)
RIGHT_END = (6.8, 3.0, RUN_Z)

END_FRAME = 44

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        # Single input channel.
        {"name": "InNear", "shape": "cube", "size": (7.6, 0.18, 0.7),
         "pos": (-3.4, -0.66, 0.35), "role": "scenery_light"},
        {"name": "InFar", "shape": "cube", "size": (7.6, 0.18, 0.7),
         "pos": (-3.4, 0.66, 0.35), "role": "scenery_light"},
        # The splitter: its apex is the unstable dividing line.
        {"name": "Splitter", "shape": "wedge", "size": (2.6, 1.9, 0.75),
         "pos": (APEX_X + 1.3, 0.0, 0.0), "role": "counterpart",
         "rise_along": "+x"},
        # Diverging outer walls.
        {"name": "OutNear", "shape": "cube", "size": (7.4, 0.18, 0.7),
         "pos": (3.6, -2.2, 0.35), "rot": (0.0, 0.0, -0.36),
         "role": "scenery"},
        {"name": "OutFar", "shape": "cube", "size": (7.4, 0.18, 0.7),
         "pos": (3.6, 2.2, 0.35), "rot": (0.0, 0.0, 0.36),
         "role": "scenery"},
        # The primary: passes on the near side of the apex, goes left.
        {"name": "BallBlue", "shape": "sphere", "size": BALL_R,
         "pos": IN_START, "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": 3, "from": IN_START},
             {"kind": "linear", "start": 3, "end": 16,
              "from": IN_START, "to": (APEX_X, NEAR_OFF, RUN_Z)},
             {"kind": "linear", "start": 16, "end": 32,
              "from": (APEX_X, NEAR_OFF, RUN_Z), "to": LEFT_END},
             {"kind": "hold", "start": 32, "end": END_FRAME, "from": LEFT_END}]},
        # Identical approach, opposite side of the apex, opposite outcome.
        {"name": "BallAmber", "shape": "sphere", "size": BALL_R,
         "pos": IN_START, "role": "third",
         "segments": [
             {"kind": "hold", "start": 1, "end": 15, "from": IN_START},
             {"kind": "linear", "start": 15, "end": 28,
              "from": IN_START, "to": (APEX_X, FAR_OFF, RUN_Z)},
             {"kind": "linear", "start": 28, "end": 42,
              "from": (APEX_X, FAR_OFF, RUN_Z), "to": RIGHT_END},
             {"kind": "hold", "start": 42, "end": END_FRAME, "from": RIGHT_END}]},
    ],
    "camera": {"pos": (0.0, -12.0, 12.0), "target": (0.4, 0.0, 0.3),
               "margin": 1.10,
               "key_points": [IN_START, LEFT_END, RIGHT_END,
                              (APEX_X, 0.0, 0.8), (-7.8, 0.0, 0.0),
                              (7.6, 0.0, 0.0),
                              sb.shadow_point((APEX_X, 0.0, 0.75))]},
    "frame_notes": {
        "t0": "Both balls waiting at the entrance of the single input channel",
        "t1": "Blue ball reaching the splitter apex on the near side",
        "t2": "Blue heading down the left branch; amber now at the apex",
        "t3": "Blue at the left exit, amber at the right exit"},
    "meta": {"primary_object": "BallBlue", "third_object": "BallAmber",
             "inputs": 1, "outputs": 2,
             "apex_x": APEX_X,
             "blue_offset_m": NEAR_OFF, "amber_offset_m": FAR_OFF,
             "outcome_determined_by": "which side of the apex the ball passes",
             "apex": "unstable dividing line: a tiny offset is amplified"},
}


def main():
    arch.run(dict(SPEC))


if __name__ == "__main__":
    main()
