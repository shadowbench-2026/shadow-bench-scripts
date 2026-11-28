"""
Scene 089 - The Delay                               Group 5: Causal Chains
===============================================================================
Amber grains trickle from an upper hopper into a lower pan.  Nothing else
happens for a long time.  Then the pan, now heavy enough, sinks and its lever
releases the blue weight, which drops.

Physics: this is a chain with a deliberate TIME CONSTANT built into it.  The
pan tips when the accumulated mass exceeds a threshold set by the lever's
counterweight:
    m_grain(t) = rate * t        ->        release when rate * t >= m_threshold
so the delay is m_threshold / rate, and it is set by the metering of the flow,
not by anything about the weight that eventually falls.  Once the release
happens the weight is in ordinary free fall.

The point for the questions: a long, featureless interval separates cause from
effect, and the only thing that changes during it is the amount of accumulated
material.  Nothing is "waiting" - the state is changing continuously.

Run: blender --background --python scene89.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 89
SCENE_NAME = "Scene_089_TheDelay"
SCENE_TITLE = "The Delay"
GROUP = "Causal Chains (Rube Goldberg)"

HOPPER_Z = 5.4
PAN_X = -2.3
PAN_Z0 = 2.5
PAN_DROP = 0.95
PAN_Z1 = PAN_Z0 - PAN_DROP

WEIGHT_SIZE = 0.8
WEIGHT_X = 2.6
WEIGHT_HANG_Z = 3.1
WEIGHT_GROUND_Z = WEIGHT_SIZE / 2.0

N_GRAINS = 10
FLOW_START, FLOW_END = 3, 26
TIP_START, TIP_END = 26, 31
RELEASE = 31
LAND = 43
END_FRAME = 48


def _grain(i):
    """One grain, released on a steady cadence: the metering of the flow is
    what sets the delay, so the spacing must be even."""
    t0 = FLOW_START + int(round(i * (FLOW_END - FLOW_START) / float(N_GRAINS)))
    t1 = t0 + 5
    x = PAN_X + (-0.28 + 0.062 * i)
    return {"name": "Grain%d" % i, "shape": "sphere", "size": 0.13,
            "pos": (x, 0.0, HOPPER_Z - 0.5), "role": "third",
            "hide_after": t1,
            "segments": [
                {"kind": "hold", "start": 1, "end": t0,
                 "from": (x, 0.0, HOPPER_Z - 0.5)},
                {"kind": "fall", "start": t0, "end": t1,
                 "from": (x, 0.0, HOPPER_Z - 0.5), "v0": (0.0, 0.0, 0.0),
                 "ground_z": PAN_Z0 + 0.22, "restitution": 0.0, "mu": 1.0}]}


SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        {"name": "Frame", "shape": "cube", "size": (0.42, 0.42, 6.0),
         "pos": (0.0, 1.0, 3.0), "role": "scenery"},
        {"name": "Beam", "shape": "cube", "size": (6.4, 0.24, 0.22),
         "pos": (0.0, 1.0, 5.9), "role": "scenery"},
        {"name": "Hopper", "shape": "cone", "size": (0.85, 1.1),
         "pos": (PAN_X, 0.0, HOPPER_Z), "rot": (3.14159, 0.0, 0.0),
         "role": "scenery"},
        # The orange pan: it sinks once enough grain has landed in it.
        {"name": "Pan", "shape": "cube", "size": (1.5, 1.3, 0.35),
         "pos": (PAN_X, 0.0, PAN_Z0), "role": "counterpart",
         "segments": [
             {"kind": "hold", "start": 1, "end": TIP_START,
              "from": (PAN_X, 0.0, PAN_Z0)},
             {"kind": "accel", "start": TIP_START, "end": TIP_END,
              "from": (PAN_X, 0.0, PAN_Z0), "to": (PAN_X, 0.0, PAN_Z1)},
             {"kind": "hold", "start": TIP_END, "end": END_FRAME,
              "from": (PAN_X, 0.0, PAN_Z1)}]},
        # The catch that the sinking pan pulls clear of the weight.
        {"name": "Catch", "shape": "cube", "size": (0.9, 0.3, 0.16),
         "pos": (WEIGHT_X - 0.45, 0.0, WEIGHT_HANG_Z + 0.5), "role": "scenery",
         "segments": [
             {"kind": "hold", "start": 1, "end": TIP_START,
              "from": (WEIGHT_X - 0.45, 0.0, WEIGHT_HANG_Z + 0.5)},
             {"kind": "accel", "start": TIP_START, "end": RELEASE,
              "from": (WEIGHT_X - 0.45, 0.0, WEIGHT_HANG_Z + 0.5),
              "to": (WEIGHT_X - 1.5, 0.0, WEIGHT_HANG_Z + 0.5)},
             {"kind": "hold", "start": RELEASE, "end": END_FRAME,
              "from": (WEIGHT_X - 1.5, 0.0, WEIGHT_HANG_Z + 0.5)}]},
        # The primary: perfectly still for most of the sequence, then falling.
        {"name": "Weight", "shape": "cube", "size": (WEIGHT_SIZE,) * 3,
         "pos": (WEIGHT_X, 0.0, WEIGHT_HANG_Z), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": RELEASE,
              "from": (WEIGHT_X, 0.0, WEIGHT_HANG_Z)},
             {"kind": "fall", "start": RELEASE, "end": LAND,
              "from": (WEIGHT_X, 0.0, WEIGHT_HANG_Z), "v0": (0.0, 0.0, 0.0),
              "ground_z": WEIGHT_GROUND_Z, "restitution": 0.0, "mu": 1.0},
             {"kind": "hold", "start": LAND, "end": END_FRAME,
              "from": (WEIGHT_X, 0.0, WEIGHT_GROUND_Z)}]},
    ] + [_grain(i) for i in range(N_GRAINS)],
    "camera": {"pos": (0.2, -15.5, 4.2), "target": (0.0, 0.0, 3.0),
               "margin": 1.10,
               "key_points": [(-3.6, 0.0, HOPPER_Z + 0.8), (3.8, 0.0, 5.9),
                              (PAN_X, 0.0, PAN_Z1 - 0.4),
                              (WEIGHT_X, 0.0, 0.0), (0.0, 0.0, 0.0),
                              sb.shadow_point((WEIGHT_X, 0.0, WEIGHT_HANG_Z))]},
    "frame_notes": {
        "t0": "Grains starting to fall; pan high, blue weight held on its catch",
        "t1": "Grains still accumulating; nothing else has moved at all",
        "t2": "The pan has sunk and pulled the catch clear; the weight is falling",
        "t3": "The weight has landed on the ground below where it hung"},
    "meta": {"primary_object": "Weight", "counterpart_object": "Pan",
             "chain": ["grains meter into pan", "accumulated mass crosses "
                       "threshold", "pan sinks", "catch withdraws",
                       "weight free-falls"],
             "delay_frames": RELEASE - FLOW_START,
             "delay_set_by": "flow rate and release threshold, not by the weight",
             "release_frame": RELEASE},
}

QUESTIONS = [
    ("For most of the sequence the blue weight does not move at all. What does "
     "that tell you?",
     ["It is not connected to anything",
      "It is held in equilibrium, with its support balancing gravity",
      "It is falling too slowly to see",
      "The camera is tracking it"],
     "B",
     "No change in position against the fixed frame means zero net force: the "
     "catch supplies an upward force equal to the weight."),

    ("What is changing during the long interval before the weight falls?",
     ["Nothing at all", "The amount of grain collected in the pan",
      "The height of the weight", "The position of the frame"],
     "B",
     "The delay is not empty. Grain accumulates continuously, which is the "
     "state change that eventually crosses the release threshold."),

    ("What is the order of events?",
     ["The weight falls, then the pan sinks, then grains flow",
      "Grains accumulate, the pan sinks, the catch withdraws, the weight falls",
      "The catch withdraws first, then grains flow",
      "Everything happens together at the end"],
     "B",
     "Each link waits on the one before it, with the metered flow supplying the "
     "delay at the front of the chain."),

    ("Is the weight on the ground the same one that hung from the catch?",
     ["Yes, the same weight", "No, it was replaced mid-fall",
      "No, the hanging one is still in place", "It cannot be determined"],
     "A",
     "It is continuously visible on one straight downward path."),

    ("What sets the length of the delay?",
     ["The mass of the blue weight",
      "The rate of grain flow and the amount needed to tip the pan",
      "The height the weight will fall",
      "The stiffness of the catch"],
     "B",
     "The delay is the threshold mass divided by the flow rate. The falling "
     "weight plays no part in determining when it is released."),

    ("What can be inferred about the pan just before it sinks?",
     ["It was empty", "It had collected enough grain to overcome the holding "
      "force",
      "It had become lighter", "It was being pushed down by hand"],
     "B",
     "A body that is stationary and then accelerates must have had its force "
     "balance broken, and the only thing changing was the accumulated grain."),

    ("If the grains had flowed twice as fast, what would have changed?",
     ["The weight would have fallen from a greater height",
      "The weight would have been released sooner, but would fall exactly the "
      "same way",
      "The weight would have fallen faster",
      "Nothing would have changed"],
     "B",
     "A faster flow reaches the threshold sooner, shortening the delay. The "
     "fall itself is unaffected, since free fall does not depend on when it "
     "started."),

    ("From these frames, can you tell how much grain is needed to trigger the "
     "release?",
     ["Yes, exactly ten grains",
      "Yes, it is written on the pan",
      "No; only that the threshold was reached somewhere near the end of the "
      "flow",
      "Yes, from the pan's shadow"],
     "C",
     "The frames bracket the threshold between the last grain that did nothing "
     "and the one that triggered it, but do not measure it."),

    ("Why do mechanisms like sand timers use a metered flow?",
     ["Because sand is heavy",
      "Because a steady flow converts elapsed time into an accumulated amount, "
      "giving a repeatable delay",
      "Because sand cannot be compressed",
      "To make the mechanism quieter"],
     "B",
     "A constant rate makes accumulated quantity a proxy for elapsed time, so a "
     "fixed threshold produces a reliable, tunable delay."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
