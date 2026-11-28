"""
Scene 080 - Dynamic Stability                  Group 4: Stability & Equilibrium
===============================================================================
Two identical coins stand on their rims.  The blue one is spinning and stays
up.  The orange one is not spinning and falls flat almost at once.

Physics: a coin on its rim is statically UNSTABLE - its centre of mass is far
above a knife-edge contact, so gravity's torque grows with any tilt.  Spinning
does not remove that torque; it changes what the torque does.  With angular
momentum L along the spin axis, a torque T perpendicular to L produces
PRECESSION rather than a fall:
    d(L)/dt = T        ->  the axis sweeps around instead of toppling
The precession rate is T / L, so the faster the spin, the slower the axis
wanders and the longer the coin survives.  Friction bleeds L away, and once it
is small enough the coin falls - which is why real spinning coins always end
up flat.

The two coins are geometrically identical and start identically tilted.  Spin
is the ONLY difference, which is what makes this a clean test.

Run: blender --background --python scene80.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 80
SCENE_NAME = "Scene_080_DynamicStability"
SCENE_TITLE = "Dynamic Stability"
GROUP = "Stability & Equilibrium"

COIN_R = 0.78
COIN_T = 0.10
SPIN_X = -1.9
STILL_X = 1.9
# Standing on the rim: the disc plane is vertical, so the cylinder axis lies
# along Y.  That is a 90 degree rotation about X.
ON_RIM = (math.pi / 2.0, 0.0, 0.0)

FALL_START = 5
FALL_DUR = 13
END_FRAME = 34

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "spin",
    "ground_size": 90.0,
    "bodies": [
        # The primary: spinning, and therefore still upright at the end.
        {"name": "SpinningCoin", "shape": "cylinder", "size": (COIN_R, COIN_T),
         "pos": (SPIN_X, 0.0, COIN_R), "rot": ON_RIM, "role": "primary",
         "spin": {"axis": "z", "rate": 26.0, "start": 1}},
    ],
    "pivots": [
        # The counterpart: identical, not spinning, falls flat about its
        # contact line with the ground.
        {"name": "StillCoinPivot", "pos": (STILL_X, 0.0, 0.0),
         "topple": {"start": FALL_START, "duration": FALL_DUR,
                    "final": math.pi / 2.0, "axis": "x", "sign": 1.0},
         "bodies": [{"name": "StillCoin", "shape": "cylinder",
                     "size": (COIN_R, COIN_T), "local": (0.0, 0.0, COIN_R),
                     "rot": ON_RIM, "role": "counterpart"}]},
    ],
    "camera": {"pos": (0.0, -9.5, 2.6), "target": (0.0, 0.0, 0.7),
               "margin": 1.16,
               "key_points": [(SPIN_X, 0.0, 2 * COIN_R), (STILL_X, 0.0, 2 * COIN_R),
                              (SPIN_X - 1.4, 0.0, 0.0), (STILL_X + 1.4, 0.0, 0.0),
                              sb.shadow_point((SPIN_X, 0.0, 2 * COIN_R)),
                              sb.shadow_point((STILL_X, 0.0, 2 * COIN_R))]},
    "frame_notes": {
        "t0": "Both coins standing on their rims; the blue one is spinning",
        "t1": "The orange coin has begun to fall; the blue one is still upright",
        "t2": "The orange coin is most of the way down",
        "t3": "The orange coin lies flat; the blue coin is still standing and "
              "spinning"},
    "meta": {"primary_object": "SpinningCoin", "counterpart_object": "StillCoin",
             "spin_rate_rad_s": 26.0, "geometry": "identical coins",
             "only_difference": "angular momentum",
             "static_equilibrium": "unstable for both",
             "fall_start_frame": FALL_START},
}

QUESTIONS = [
    ("The camera is fixed and both coins start in the same pose. What is the only "
     "difference between them?",
     ["Their size", "Their mass", "One is spinning and one is not",
      "Their distance from the camera"],
     "C",
     "The coins are geometrically identical and identically placed. Spin is the "
     "sole difference, which is what isolates its effect."),

    ("At the start, where is each coin's centre of mass relative to its contact "
     "with the ground?",
     ["Directly above a knife-edge contact", "Inside a broad flat base",
      "Below the contact point", "Outside the base already"],
     "A",
     "A coin on its rim touches along a line and carries its centre of mass high "
     "above it, which is a statically unstable arrangement."),

    ("What happens over the sequence?",
     ["Both coins fall", "Both stay up",
      "The orange coin falls while the blue one stays up",
      "The blue coin falls while the orange stays up"],
     "C",
     "The non-spinning coin topples within a few frames; the spinning one is "
     "still standing at the end."),

    ("Is the orange coin lying flat at the end the same one that stood on its rim?",
     ["Yes, the same coin", "No, a different coin",
      "No, it rolled away and another appeared", "It cannot be determined"],
     "A",
     "It rotates continuously about its ground contact and stays visible in "
     "every frame."),

    ("Is the spinning coin in a STATICALLY stable position?",
     ["Yes, spinning makes it statically stable",
      "No; it is statically unstable, and spin changes the dynamics rather than "
      "the equilibrium",
      "Yes, because it has more energy",
      "The question cannot be answered from the frames"],
     "B",
     "Spin does not move the centre of mass or widen the contact. The static "
     "equilibrium is unstable either way; angular momentum only redirects the "
     "response to the toppling torque."),

    ("What does the spinning coin's survival reveal about its angular momentum?",
     ["It has none", "It is large enough that the toppling torque causes slow "
      "precession rather than a fall",
      "It points straight down", "It increases over time"],
     "B",
     "With substantial angular momentum along the spin axis, a perpendicular "
     "torque makes the axis precess at rate T/L instead of accelerating a fall."),

    ("If the blue coin's spin were suddenly stopped while it stood upright, what "
     "would happen?",
     ["It would stay upright indefinitely", "It would rise",
      "It would topple like the orange one", "It would slide sideways"],
     "C",
     "Removing the angular momentum leaves the same unstable static "
     "configuration, so it falls exactly as its twin did."),

    ("Can you tell from these frames how long the blue coin will keep spinning?",
     ["Yes, spinning objects spin forever", "Yes, exactly twice the shown duration",
      "No; it depends on friction, which is not measurable here",
      "Yes, from its shadow"],
     "C",
     "Friction drains angular momentum at a rate the frames do not reveal, so "
     "the survival time cannot be read off."),

    ("What everyday example shows the same principle?",
     ["A book resting on a table", "A bicycle, which is easy to balance when "
      "moving and falls over when stopped",
      "A rock sitting on the ground", "A rope hanging from a hook"],
     "B",
     "A moving bicycle relies on the same dynamic effect: angular momentum plus "
     "steering converts a toppling torque into a correctable path, and the "
     "stability disappears at rest."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
