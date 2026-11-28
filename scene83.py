"""
Scene 083 - Burn -> String -> Drop                  Group 5: Causal Chains
===============================================================================
A blue weight hangs from a cord on a gantry.  An amber flame travels up the
cord.  When it reaches the top, the cord parts and the weight drops.

Physics: while the cord is intact it carries a tension exactly equal to the
weight, so the net force is zero and the weight is motionless.  Severing the
cord removes the only upward force, and from that instant the weight is in
free fall:
    z(t) = z_cut - g t^2 / 2
The flame's steady climb is the visible countdown: the event time is set by
where the flame is, not by anything about the weight.

This is the cleanest chain in the group, because the cause (cord gone) and the
effect (fall begins) are separated by a single frame, and the weight is
perfectly still right up to that frame.

Run: blender --background --python scene83.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 83
SCENE_NAME = "Scene_083_BurnStringDrop"
SCENE_TITLE = "Burn -> String -> Drop"
GROUP = "Causal Chains (Rube Goldberg)"

ARM_Z = 5.6
WEIGHT_SIZE = 0.85
HANG_Z = 2.3
GROUND_Z = WEIGHT_SIZE / 2.0
CORD_TOP = ARM_Z - 0.12
CORD_BOT = HANG_Z + WEIGHT_SIZE / 2.0
CORD_MID = (CORD_TOP + CORD_BOT) / 2.0
CORD_LEN = CORD_TOP - CORD_BOT

FLAME_START, CUT = 4, 22
LAND = 34
END_FRAME = 40

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "cut_release",
    "ground_size": 90.0,
    "bodies": [
        {"name": "Post", "shape": "cube", "size": (0.4, 0.4, ARM_Z),
         "pos": (-2.6, 0.0, ARM_Z / 2.0), "role": "scenery"},
        {"name": "Arm", "shape": "cube", "size": (3.0, 0.32, 0.24),
         "pos": (-1.2, 0.0, ARM_Z), "role": "scenery"},
        # The cord: present until CUT, then gone.
        {"name": "Cord", "shape": "cylinder", "size": (0.045, CORD_LEN),
         "pos": (0.0, 0.0, CORD_MID), "role": "scenery_light",
         "hide_after": CUT},
        # The flame climbs the cord and vanishes when the cord parts.
        {"name": "Flame", "shape": "sphere", "size": 0.17,
         "pos": (0.0, 0.0, CORD_BOT), "role": "third",
         "hide_after": CUT,
         "segments": [
             {"kind": "hold", "start": 1, "end": FLAME_START,
              "from": (0.0, 0.0, CORD_BOT)},
             {"kind": "linear", "start": FLAME_START, "end": CUT,
              "from": (0.0, 0.0, CORD_BOT), "to": (0.0, 0.0, CORD_TOP)}]},
        # The primary: motionless while supported, free-falling after.
        {"name": "Weight", "shape": "cube", "size": (WEIGHT_SIZE,) * 3,
         "pos": (0.0, 0.0, HANG_Z), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": CUT,
              "from": (0.0, 0.0, HANG_Z)},
             {"kind": "fall", "start": CUT, "end": LAND,
              "from": (0.0, 0.0, HANG_Z), "v0": (0.0, 0.0, 0.0),
              "ground_z": GROUND_Z, "restitution": 0.0, "mu": 1.0},
             {"kind": "hold", "start": LAND, "end": END_FRAME,
              "from": (0.0, 0.0, GROUND_Z)}]},
    ],
    "camera": {"pos": (1.0, -13.0, 3.6), "target": (-0.6, 0.0, 2.4),
               "margin": 1.10,
               "key_points": [(-3.2, 0.0, ARM_Z + 0.4), (0.7, 0.0, ARM_Z),
                              (0.0, 0.0, HANG_Z), (0.0, 0.0, 0.0),
                              sb.shadow_point((0.0, 0.0, HANG_Z)),
                              sb.shadow_point((-2.6, 0.0, ARM_Z))]},
    "frame_notes": {
        "t0": "Blue weight hanging still; flame at the bottom of the cord",
        "t1": "Flame partway up the cord; the weight has not moved at all",
        "t2": "The cord has parted and the weight is falling",
        "t3": "The weight has landed on the ground beneath where it hung"},
    "meta": {"primary_object": "Weight", "counterpart_object": "Cord",
             "chain": ["flame climbs cord", "cord parts", "tension lost",
                       "weight free-falls", "weight lands"],
             "cut_frame": CUT, "drop_height_m": HANG_Z - GROUND_Z,
             "gravity_mps2": sb.G},
}

QUESTIONS = [
    ("The gantry and camera are fixed. Before the cord parts, is the weight "
     "moving?",
     ["Yes, it descends slowly", "Yes, it swings gently",
      "No, it is completely stationary", "It cannot be determined"],
     "C",
     "Its position against the fixed gantry is unchanged frame to frame, so it "
     "is in equilibrium: tension exactly balances its weight."),

    ("Where is the flame at the moment the weight begins to fall?",
     ["At the bottom of the cord", "Halfway up the cord",
      "At the top, where the cord is attached", "Already gone from the scene"],
     "C",
     "The fall begins exactly when the flame reaches the attachment and the "
     "cord parts."),

    ("How does the weight's downward speed change after the cord parts?",
     ["It falls at a constant speed", "It speeds up steadily as it falls",
      "It slows as it approaches the ground", "It falls in sudden jerks"],
     "B",
     "With the cord gone, gravity is the only force, so the weight accelerates "
     "uniformly at g."),

    ("Is the weight on the ground the same one that hung from the cord?",
     ["Yes, the same weight", "No, it was replaced in mid-air",
      "No, the hanging one is still up there", "It cannot be determined"],
     "A",
     "The weight is continuously visible on one straight downward path from the "
     "hanging position to the ground."),

    ("Where does the weight land relative to where it hung?",
     ["Well to one side", "Directly below its hanging position",
      "Further from the post", "Closer to the post"],
     "B",
     "It had no sideways velocity when released, and gravity acts only "
     "vertically, so it falls straight down."),

    ("What does the weight's stillness before the cut tell you about the cord?",
     ["The cord was slack", "The cord carried a tension equal to the weight",
      "The cord was pushing the weight up harder than gravity pulled it down",
      "The cord carried no force at all"],
     "B",
     "Zero acceleration means zero net force, so the upward tension must have "
     "exactly matched the downward weight."),

    ("If the flame had gone out halfway up the cord, what would have happened?",
     ["The weight would have fallen anyway, just later",
      "The weight would have stayed hanging indefinitely",
      "The weight would have risen",
      "The cord would have parted at the bottom instead"],
     "B",
     "The fall requires the cord to part. With the cord intact the equilibrium "
     "is unchanged and nothing happens."),

    ("From these frames, can the weight's mass be determined?",
     ["Yes, from how fast it fell", "Yes, from how far it fell",
      "No; all masses fall identically under gravity",
      "Yes, from the thickness of the cord"],
     "C",
     "Free-fall acceleration is independent of mass, so the trajectory reveals "
     "nothing about how heavy the weight is."),

    ("Why does cutting a supporting cord cause an immediate fall rather than a "
     "gradual sink?",
     ["The cord was slowing the weight down",
      "Removing the cord removes the entire upward force at once, leaving "
      "gravity unopposed",
      "The weight becomes heavier when unsupported",
      "Air resistance disappears"],
     "B",
     "Support is all-or-nothing here: the tension vanishes the instant the cord "
     "parts, so the full weight acts as an unbalanced force from that moment."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
