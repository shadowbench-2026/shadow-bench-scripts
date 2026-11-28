"""
Scene 084 - Water -> Bucket -> Lift                 Group 5: Causal Chains
===============================================================================
Amber droplets fall into an orange bucket hanging on one side of a pulley.
Once enough have collected, the bucket descends and the blue load on the other
side of the same cord rises by exactly the same distance.

Physics: the cord is inextensible and runs over a pulley, so the two ends are
CONSTRAINED:
    z_bucket + z_load = constant      ->      v_load = -v_bucket
The system stays at rest while the bucket side is lighter, and moves once the
accumulated water tips the balance.  Note the load rises without anything
touching it: the cord and the constraint do all the work, and the cause is on
the far side of the pulley.

Legibility: the two ends move in opposite directions by equal amounts, which
is readable directly from their heights against the fixed frame, and both
shadows sweep the light ground in opposite senses.

Run: blender --background --python scene84.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 84
SCENE_NAME = "Scene_084_WaterBucketLift"
SCENE_TITLE = "Water -> Bucket -> Lift"
GROUP = "Causal Chains (Rube Goldberg)"

PULLEY_Z = 6.2
BUCKET_X, LOAD_X = -2.1, 2.1
TRAVEL = 2.3                       # equal and opposite, by the cord constraint

BUCKET_Z0 = 3.6
BUCKET_Z1 = BUCKET_Z0 - TRAVEL
LOAD_Z0 = 1.4
LOAD_Z1 = LOAD_Z0 + TRAVEL

FILL_START, FILL_END = 3, 20       # droplets arriving
MOVE_START, MOVE_END = 20, 34      # the constraint plays out
END_FRAME = 40

DROP_TOP = 7.4


def _drop(i, n):
    """One droplet, staggered so a steady stream arrives at the bucket."""
    t0 = FILL_START + int(round(i * (FILL_END - FILL_START) / float(n)))
    t1 = t0 + 5
    return {"name": "Drop%d" % i, "shape": "sphere", "size": 0.15,
            "pos": (BUCKET_X, 0.0, DROP_TOP), "role": "third",
            "hide_after": t1,
            "segments": [
                {"kind": "hold", "start": 1, "end": t0,
                 "from": (BUCKET_X, 0.0, DROP_TOP)},
                {"kind": "fall", "start": t0, "end": t1,
                 "from": (BUCKET_X, 0.0, DROP_TOP), "v0": (0.0, 0.0, 0.0),
                 "ground_z": BUCKET_Z0 + 0.35, "restitution": 0.0, "mu": 1.0}]}


SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        {"name": "Tower", "shape": "cube", "size": (0.45, 0.45, PULLEY_Z),
         "pos": (0.0, 0.9, PULLEY_Z / 2.0), "role": "scenery"},
        {"name": "Pulley", "shape": "cylinder", "size": (0.55, 0.22),
         "pos": (0.0, 0.0, PULLEY_Z), "rot": (1.5708, 0.0, 0.0),
         "role": "scenery"},
        {"name": "Beam", "shape": "cube", "size": (4.6, 0.2, 0.18),
         "pos": (0.0, 0.0, PULLEY_Z + 0.42), "role": "scenery"},
        # Orange bucket: the side that is being loaded.
        {"name": "Bucket", "shape": "cube", "size": (1.1, 1.1, 0.8),
         "pos": (BUCKET_X, 0.0, BUCKET_Z0), "role": "counterpart",
         "segments": [
             {"kind": "hold", "start": 1, "end": MOVE_START,
              "from": (BUCKET_X, 0.0, BUCKET_Z0)},
             {"kind": "ease", "start": MOVE_START, "end": MOVE_END,
              "from": (BUCKET_X, 0.0, BUCKET_Z0), "to": (BUCKET_X, 0.0, BUCKET_Z1)},
             {"kind": "hold", "start": MOVE_END, "end": END_FRAME,
              "from": (BUCKET_X, 0.0, BUCKET_Z1)}]},
        # The primary: the blue load, raised purely by the constraint.
        {"name": "Load", "shape": "cube", "size": (0.95, 0.95, 0.95),
         "pos": (LOAD_X, 0.0, LOAD_Z0), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": MOVE_START,
              "from": (LOAD_X, 0.0, LOAD_Z0)},
             {"kind": "ease", "start": MOVE_START, "end": MOVE_END,
              "from": (LOAD_X, 0.0, LOAD_Z0), "to": (LOAD_X, 0.0, LOAD_Z1)},
             {"kind": "hold", "start": MOVE_END, "end": END_FRAME,
              "from": (LOAD_X, 0.0, LOAD_Z1)}]},
    ] + [_drop(i, 7) for i in range(7)],
    "camera": {"pos": (0.0, -16.0, 4.4), "target": (0.0, 0.0, 3.2),
               "margin": 1.10,
               "key_points": [(-3.2, 0.0, PULLEY_Z + 0.8), (3.2, 0.0, PULLEY_Z),
                              (BUCKET_X, 0.0, BUCKET_Z1 - 0.5),
                              (LOAD_X, 0.0, LOAD_Z1 + 0.5), (0.0, 0.0, 0.0),
                              sb.shadow_point((LOAD_X, 0.0, LOAD_Z1))]},
    "frame_notes": {
        "t0": "Bucket high, blue load low; droplets beginning to fall",
        "t1": "Droplets arriving in the bucket; nothing has moved yet",
        "t2": "The bucket is descending and the load is rising",
        "t3": "Bucket low, blue load high; they have swapped heights"},
    "meta": {"primary_object": "Load", "counterpart_object": "Bucket",
             "chain": ["droplets fall", "bucket gains weight", "balance tips",
                       "bucket descends", "cord constraint raises load"],
             "constraint": "z_bucket + z_load = constant",
             "travel_m": TRAVEL, "move_frames": [MOVE_START, MOVE_END]},
}

QUESTIONS = [
    ("The tower and pulley never move. What do the changing heights of the "
     "bucket and load show?",
     ["A camera tilt", "Real vertical motion of both bodies",
      "The tower sinking", "Nothing determinable"],
     "B",
     "Both change height against a fixed tower and ground line, so the motion "
     "is genuine."),

    ("How do the bucket and the blue load move relative to each other?",
     ["Both rise together", "Both fall together",
      "One rises exactly as much as the other falls",
      "They move independently by different amounts"],
     "C",
     "They are joined by an inextensible cord over a pulley, so their "
     "displacements are equal and opposite."),

    ("What is the order of events?",
     ["The load rises, then the droplets fall",
      "Droplets collect first, and only then does anything move",
      "Everything moves at once from the first frame",
      "The bucket descends before any droplet arrives"],
     "B",
     "The system stays still while droplets accumulate, and motion begins only "
     "once enough weight has collected to tip the balance."),

    ("Is the blue load at the top the same object that started at the bottom?",
     ["Yes, the same load", "No, a second load was raised instead",
      "No, it was swapped behind the tower", "It cannot be determined"],
     "A",
     "The load is continuously visible on one straight upward path."),

    ("What raises the blue load?",
     ["Something pushes it from below",
      "The cord, pulled by the descending bucket on the other side of the pulley",
      "It becomes lighter than air", "The pulley lifts it directly"],
     "B",
     "Nothing touches the load. The cord transmits the descending bucket's pull "
     "over the pulley, which is what raises it."),

    ("What can be inferred about the weights once motion begins?",
     ["The bucket side has become heavier than the load side",
      "The two sides are exactly equal",
      "The load side has become heavier",
      "Weight is irrelevant to a pulley"],
     "A",
     "A system at rest that starts moving in the bucket's favour must have had "
     "its balance tipped by the added water."),

    ("If the droplets had stopped falling after only one or two, what would "
     "most likely have happened?",
     ["The load would have risen more slowly",
      "The system would have stayed still, with the load never rising",
      "The bucket would have risen instead",
      "The load would have risen the same amount"],
     "B",
     "Motion requires the bucket side to become the heavier one. Below that "
     "threshold the system simply remains in equilibrium."),

    ("Can you tell from these frames how much the blue load weighs?",
     ["Yes, from how fast it rises", "Yes, from how high it goes",
      "No; only that the filled bucket came to outweigh it",
      "Yes, from the cord's thickness"],
     "C",
     "The frames establish an inequality between the two sides once motion "
     "starts, but no absolute force or mass is measurable."),

    ("What is the purpose of a pulley in a system like this?",
     ["To reduce the weight of the load",
      "To change the direction of the cord's pull, so a downward force on one "
      "side produces an upward force on the other",
      "To generate energy",
      "To make the cord longer"],
     "B",
     "A simple fixed pulley redirects tension without changing its magnitude, "
     "which is what lets a falling body raise another."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
