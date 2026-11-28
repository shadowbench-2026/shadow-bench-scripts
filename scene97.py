"""
Scene 097 - The Balance Trigger                     Group 5: Causal Chains
===============================================================================
Amber weights are added one at a time to the near pan of a balance beam.  The
beam holds level until the load crosses the tipping point, then rotates, and
the blue marble rolls off the far pan.

Physics: a lever in moment balance.  The beam is level while
    m_near * d  ==  m_far * d
and rotates the moment the near side exceeds the far side.  Because the two
arms are equal, the threshold is simply "near mass > far mass", so the tip is
a sharp switch rather than a gradual lean: the beam is either balanced or it
is running to its stop.

Once the beam tilts past the marble's angle of repose, the marble can no
longer stay put and rolls off the low end, then falls to the ground.

NOTE: geometry and physics only - VQA questions are written in a later pass.

Run: blender --background --python scene97.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 97
SCENE_NAME = "Scene_097_TheBalanceTrigger"
SCENE_TITLE = "The Balance Trigger"
GROUP = "Causal Chains (Rube Goldberg)"

FULCRUM_Z = 2.5
ARM = 2.6
TILT = 0.34                        # radians the beam runs to at its stop

NEAR_X, FAR_X = -ARM, ARM
MARBLE_R = 0.28
MARBLE_Z = FULCRUM_Z + 0.2 + MARBLE_R

N_WEIGHTS = 3
ADD_FRAMES = [4, 11, 18]
TIP_START, TIP_END = 20, 26
ROLL_END = 34
LAND = 42
END_FRAME = 48

# Where the far pan ends up once the beam has tilted: it rises.
FAR_END_Z = FULCRUM_Z + ARM * math.sin(TILT)
ROLL_OFF = (FAR_X + 1.5, 0.0, FAR_END_Z + 0.4)


def _weight(i):
    t0 = ADD_FRAMES[i]
    z0 = 6.6
    x = NEAR_X + (-0.3 + 0.3 * i)
    return {"name": "Weight%d" % i, "shape": "cube", "size": (0.4, 0.4, 0.4),
            "pos": (x, 0.0, z0), "role": "third",
            "segments": [
                {"kind": "hold", "start": 1, "end": t0, "from": (x, 0.0, z0)},
                {"kind": "fall", "start": t0, "end": t0 + 6,
                 "from": (x, 0.0, z0), "v0": (0.0, 0.0, 0.0),
                 "ground_z": FULCRUM_Z + 0.45, "restitution": 0.0, "mu": 1.0},
                # Then it rides the pan down with the beam.
                {"kind": "ease", "start": TIP_START, "end": TIP_END,
                 "from": (x, 0.0, FULCRUM_Z + 0.45),
                 "to": (x, 0.0, FULCRUM_Z - ARM * math.sin(TILT) + 0.45)},
                {"kind": "hold", "start": TIP_END, "end": END_FRAME,
                 "from": (x, 0.0, FULCRUM_Z - ARM * math.sin(TILT) + 0.45)}]}


SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        {"name": "Column", "shape": "cube", "size": (0.5, 0.5, FULCRUM_Z),
         "pos": (0.0, 0.0, FULCRUM_Z / 2.0), "role": "scenery"},
        # The primary: rides the far pan up, then rolls off and falls.
        {"name": "Marble", "shape": "sphere", "size": MARBLE_R,
         "pos": (FAR_X, 0.0, MARBLE_Z), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": TIP_START,
              "from": (FAR_X, 0.0, MARBLE_Z)},
             # Carried up by the rising pan.
             {"kind": "ease", "start": TIP_START, "end": TIP_END,
              "from": (FAR_X, 0.0, MARBLE_Z),
              "to": (FAR_X, 0.0, MARBLE_Z + ARM * math.sin(TILT))},
             # Past the angle of repose it runs off the high end.
             {"kind": "accel", "start": TIP_END, "end": ROLL_END,
              "from": (FAR_X, 0.0, MARBLE_Z + ARM * math.sin(TILT)),
              "to": ROLL_OFF},
             {"kind": "fall", "start": ROLL_END, "end": LAND,
              "from": ROLL_OFF, "v0": (2.2, 0.0, 0.0),
              "ground_z": MARBLE_R, "restitution": 0.25, "mu": 0.7}]},
    ] + [_weight(i) for i in range(N_WEIGHTS)],
    "pivots": [
        # The orange beam, rotating about the fulcrum.
        {"name": "BeamPivot", "pos": (0.0, 0.0, FULCRUM_Z),
         "swing": {"start": TIP_START, "end": TIP_END,
                   "a0": 0.0, "a1": TILT, "axis": "y", "smooth": True},
         "bodies": [
             {"name": "Beam", "shape": "cube", "size": (2 * ARM + 0.6, 0.35, 0.2),
              "local": (0.0, 0.0, 0.0), "role": "counterpart"},
             {"name": "PanNear", "shape": "cube", "size": (1.2, 1.0, 0.14),
              "local": (NEAR_X, 0.0, 0.17), "role": "counterpart"},
             {"name": "PanFar", "shape": "cube", "size": (1.2, 1.0, 0.14),
              "local": (FAR_X, 0.0, 0.17), "role": "counterpart"},
         ]},
    ],
    "camera": {"pos": (0.0, -14.5, 4.6), "target": (0.0, 0.0, 2.2),
               "margin": 1.10,
               "key_points": [(NEAR_X - 1.4, 0.0, 6.8), (FAR_X + 2.6, 0.0, 0.0),
                              (0.0, 0.0, 0.0), (FAR_X, 0.0, FAR_END_Z + 0.8),
                              sb.shadow_point((0.0, 0.0, FULCRUM_Z))]},
    "frame_notes": {
        "t0": "Beam level; blue marble resting on the far pan",
        "t1": "Amber weights landing on the near pan; the beam is still level",
        "t2": "The threshold is crossed: the beam tips and the far pan rises",
        "t3": "The marble has rolled off and landed on the ground"},
    "meta": {"primary_object": "Marble", "counterpart_object": "Beam",
             "arm_length_m": ARM, "arms": "equal, so threshold is a mass "
                                          "comparison",
             "tilt_rad": TILT, "tip_frames": [TIP_START, TIP_END],
             "chain": ["weights added", "near side outweighs far",
                       "beam tips", "marble passes angle of repose",
                       "marble rolls off and falls"]},
}


def main():
    arch.run(dict(SPEC))


if __name__ == "__main__":
    main()
