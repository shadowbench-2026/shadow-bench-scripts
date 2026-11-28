"""
Scene 085 - Fan -> Sail -> Boat                     Group 5: Causal Chains
===============================================================================
A fan spins up, its airstream pushes an orange sail, and the blue boat carrying
that sail accelerates away along the ground.  The air itself is invisible: the
only evidence for it is that the boat gains speed exactly while the fan spins
and coasts to a stop once the fan halts.

Physics: a sail of area A in a stream of speed v feels a roughly constant
thrust while the stream lasts, so the boat undergoes constant acceleration and
its displacement grows as t^2.  When the fan stops, thrust ends and the boat
decelerates under friction alone:
    fan running : x(t) = x0 + a t^2 / 2       (speeding up)
    fan stopped : velocity decays to zero     (coasting)
The two regimes look plainly different across the frames, which is what lets a
viewer infer an invisible driving force and then infer its removal.

Run: blender --background --python scene85.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 85
SCENE_NAME = "Scene_085_FanSailBoat"
SCENE_TITLE = "Fan -> Sail -> Boat"
GROUP = "Causal Chains (Rube Goldberg)"

FAN_X = -7.6
HULL_L, HULL_W, HULL_H = 2.0, 1.1, 0.42
MAST_H = 2.0
SAIL_H = 1.5

X0 = -4.4
X_FAN_OFF = 1.6           # where the boat has reached when the fan stops
X_STOP = 4.4              # where friction finally brings it to rest

FAN_ON, FAN_OFF = 5, 24
COAST_END = 36
END_FRAME = 42

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        {"name": "FanPost", "shape": "cube", "size": (0.4, 0.4, 1.9),
         "pos": (FAN_X, 0.0, 0.95), "role": "scenery"},
        {"name": "FanHub", "shape": "cylinder", "size": (0.22, 0.3),
         "pos": (FAN_X + 0.25, 0.0, 1.9), "rot": (0.0, math.pi / 2.0, 0.0),
         "role": "scenery"},
        # The blades spin ONLY between FAN_ON and FAN_OFF. That is the sole
        # visible evidence that a stream exists at all.
        {"name": "FanBlades", "shape": "cube", "size": (0.08, 2.1, 0.45),
         "pos": (FAN_X + 0.42, 0.0, 1.9), "role": "scenery",
         "spin": {"axis": "x", "rate": 30.0, "start": FAN_ON, "stop": FAN_OFF}},
    ],
    "pivots": [
        # The boat is one rigid rig, so its motion is written once.
        {"name": "BoatRig", "pos": (X0, 0.0, 0.0),
         "segments": [
             {"kind": "hold", "start": 1, "end": FAN_ON, "from": (X0, 0.0, 0.0)},
             # Driven by the stream: constant thrust, distance grows as t^2.
             {"kind": "accel", "start": FAN_ON, "end": FAN_OFF,
              "from": (X0, 0.0, 0.0), "to": (X_FAN_OFF, 0.0, 0.0)},
             # Thrust gone: friction alone, decelerating to rest.
             {"kind": "decel", "start": FAN_OFF, "end": COAST_END,
              "from": (X_FAN_OFF, 0.0, 0.0), "to": (X_STOP, 0.0, 0.0)},
             {"kind": "hold", "start": COAST_END, "end": END_FRAME,
              "from": (X_STOP, 0.0, 0.0)}],
         "bodies": [
             {"name": "Hull", "shape": "cube", "size": (HULL_L, HULL_W, HULL_H),
              "local": (0.0, 0.0, HULL_H / 2.0), "role": "primary"},
             {"name": "Mast", "shape": "cylinder", "size": (0.07, MAST_H),
              "local": (0.0, 0.0, HULL_H + MAST_H / 2.0), "role": "scenery"},
             {"name": "Sail", "shape": "cube", "size": (0.12, 1.4, SAIL_H),
              "local": (0.0, 0.0, HULL_H + MAST_H * 0.62), "role": "counterpart"},
         ]},
    ],
    "camera": {"pos": (-1.0, -16.0, 4.0), "target": (-1.0, 0.0, 1.2),
               "margin": 1.08,
               "key_points": [(FAN_X - 0.8, 0.0, 2.4), (X_STOP + 1.6, 0.0, 0.0),
                              (X0, 0.0, HULL_H + MAST_H),
                              sb.shadow_point((X0, 0.0, HULL_H + MAST_H)),
                              sb.shadow_point((X_STOP, 0.0, HULL_H + MAST_H))]},
    "frame_notes": {
        "t0": "Fan still, boat at rest with its orange sail upright",
        "t1": "Fan spinning; the boat has begun to move away from it",
        "t2": "Boat moving quickly, still gaining speed while the fan runs",
        "t3": "Fan stopped; the boat has coasted to a halt further along"},
    "meta": {"primary_object": "Hull", "counterpart_object": "Sail",
             "chain": ["fan spins up", "airstream strikes sail",
                       "boat accelerates", "fan stops", "boat coasts to rest"],
             "driven_frames": [FAN_ON, FAN_OFF],
             "coast_frames": [FAN_OFF, COAST_END],
             "driving_agent": "invisible airstream"},
}

QUESTIONS = [
    ("The ground and camera are fixed. What does the boat's travel represent?",
     ["A camera pan", "Real motion of the boat across the ground",
      "The fan moving toward the boat", "Nothing determinable"],
     "B",
     "The boat's position changes against fixed ground and a fixed fan, so the "
     "motion is genuine."),

    ("Which way does the boat move relative to the fan?",
     ["Toward the fan", "Away from the fan",
      "Sideways across the fan's axis", "It does not move"],
     "B",
     "The stream pushes the sail in the direction the air travels, driving the "
     "boat away from the source."),

    ("How does the boat's speed change across the sequence?",
     ["It is constant once it starts",
      "It increases while the fan spins, then decreases after the fan stops",
      "It decreases throughout", "It increases throughout"],
     "B",
     "Thrust while the fan runs produces acceleration; once thrust ends only "
     "friction acts, so the boat slows."),

    ("Is the boat at rest at the end the same one that started near the fan?",
     ["Yes, the same boat", "No, a second boat replaced it",
      "No, the original left the frame", "It cannot be determined"],
     "A",
     "Hull, mast and sail move together continuously along one path."),

    ("What is visibly touching the boat while it accelerates?",
     ["The fan blades", "A rod from the post", "Nothing visible at all",
      "The ground pushes it forward"],
     "C",
     "The fan never reaches the boat. The force is carried by moving air, which "
     "is not visible in the frames."),

    ("What can be inferred about the cause of the motion?",
     ["The boat has a hidden motor",
      "An invisible airstream from the fan pushes the sail",
      "The ground is sloped downhill",
      "The sail is magnetically attracted"],
     "B",
     "The boat gains speed only while the fan spins and stops gaining the moment "
     "it halts, which ties the driving force to the fan through the air."),

    ("If the sail had been removed but the fan still run, what would most likely "
     "have happened?",
     ["The boat would have accelerated just as much",
      "The boat would have moved far less, having little area for the stream to "
      "push against",
      "The boat would have moved toward the fan",
      "The boat would have accelerated faster"],
     "B",
     "Thrust depends on the area intercepting the stream, so removing the sail "
     "removes nearly all of the force."),

    ("Can the speed of the airstream be determined from these frames?",
     ["Yes, from the boat's acceleration alone",
      "Yes, from the fan's rotation rate",
      "No; that needs the boat's mass and the sail's drag properties as well",
      "Yes, from the sail's shadow"],
     "C",
     "Acceleration fixes force divided by mass. Without the mass and a drag "
     "coefficient the wind speed cannot be recovered."),

    ("Why does the boat keep moving after the fan stops?",
     ["The air keeps pushing for a while",
      "Inertia: it retains its velocity until friction removes it",
      "The sail stores energy", "The ground pulls it along"],
     "B",
     "A moving body continues at constant velocity unless acted on. Here only "
     "friction acts, so it coasts and gradually slows."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
