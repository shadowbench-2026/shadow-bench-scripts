"""
Scene 076 - Tightrope                          Group 4: Stability & Equilibrium
===============================================================================
A blue body balances on a thin wire strung between two posts.  It carries a
long balance pole whose amber end-weights hang BELOW the wire.  Nudged, it
rocks and settles back upright instead of falling off.

Physics: the system is a pendulum, not an inverted pendulum.  Because the
combined centre of mass sits below the pivot (the wire), gravity supplies a
RESTORING torque, so the equilibrium is stable and disturbances decay:
    th'' = -(g/L) sin(th) - b th'      ->  oscillation that damps to zero
Remove the pole and the centre of mass rises above the wire, the sign of the
torque flips, and the equilibrium becomes unstable.

Legibility: the pole's shadow sweeps across the light ground as the system
rocks, so the tilt is readable even where the wire itself is sub-pixel thin.

Run: blender --background --python scene76.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 76
SCENE_NAME = "Scene_076_Tightrope"
SCENE_TITLE = "Tightrope"
GROUP = "Stability & Equilibrium"

WIRE_Z = 3.6
SPAN = 9.0
POLE_HALF = 2.5
WEIGHT_DROP = -0.95          # end-weights hang below the wire: CoM under pivot
END_FRAME = 40

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "balance",
    "ground_size": 90.0,
    "bodies": [
        {"name": "PostL", "shape": "cylinder", "size": (0.18, WIRE_Z),
         "pos": (-SPAN / 2.0, 0.0, WIRE_Z / 2.0), "role": "scenery"},
        {"name": "PostR", "shape": "cylinder", "size": (0.18, WIRE_Z),
         "pos": (SPAN / 2.0, 0.0, WIRE_Z / 2.0), "role": "scenery"},
        {"name": "Wire", "shape": "cylinder", "size": (0.035, SPAN),
         "pos": (0.0, 0.0, WIRE_Z), "rot": (0.0, math.pi / 2.0, 0.0),
         "role": "scenery_light"},
    ],
    "pivots": [
        {"name": "BalanceRig", "pos": (0.0, 0.0, WIRE_Z),
         # Damped nonlinear pendulum: it rocks, then settles upright.
         "damped": {"theta0": 0.34, "length": 1.15, "damping": 1.05,
                    "axis": "x", "start": 4},
         "bodies": [
             {"name": "Walker", "shape": "cube", "size": (0.45, 0.45, 0.95),
              "local": (0.0, 0.0, 0.48), "role": "primary"},
             {"name": "Pole", "shape": "cylinder", "size": (0.055, 2 * POLE_HALF),
              "local": (0.0, 0.0, -0.45), "rot": (math.pi / 2.0, 0.0, 0.0),
              "role": "scenery"},
             {"name": "WeightL", "shape": "cube", "size": (0.34, 0.34, 0.34),
              "local": (0.0, -POLE_HALF, WEIGHT_DROP), "role": "third"},
             {"name": "WeightR", "shape": "cube", "size": (0.34, 0.34, 0.34),
              "local": (0.0, POLE_HALF, WEIGHT_DROP), "role": "third"},
         ]},
    ],
    "camera": {"pos": (1.2, -14.0, 4.4), "target": (0.0, 0.0, 2.5),
               "margin": 1.12,
               "key_points": [(-SPAN / 2.0, 0.0, WIRE_Z), (SPAN / 2.0, 0.0, WIRE_Z),
                              (0.0, 0.0, WIRE_Z + 1.1), (0.0, 0.0, 0.0),
                              (0.0, -POLE_HALF, WIRE_Z - 1.4),
                              sb.shadow_point((0.0, 0.0, WIRE_Z + 1.0))]},
    "frame_notes": {
        "t0": "Blue walker upright on the wire, balance pole level",
        "t1": "The system has been disturbed and is tilted to one side",
        "t2": "It has swung back through upright toward the other side",
        "t3": "The oscillation has decayed; the walker is upright again"},
    "meta": {"primary_object": "Walker", "counterpart_object": "Pole",
             "equilibrium": "stable (centre of mass below the wire)",
             "weight_offset_below_wire_m": abs(WEIGHT_DROP),
             "initial_tilt_rad": 0.34, "damping": 1.05},
}

QUESTIONS = [
    ("The wire and posts never move. What does the walker's changing tilt show?",
     ["The camera is rolling", "The walker is really rocking about the wire",
      "The posts are bending", "Nothing can be concluded"],
     "B",
     "Fixed posts and a fixed camera mean the changing tilt is genuine rotation "
     "of the walker about the wire."),

    ("Where do the amber end-weights sit relative to the wire?",
     ["Above the wire", "Exactly level with the wire",
      "Below the wire", "They move from above to below"],
     "C",
     "The pole hangs the weights beneath the wire, which places the combined "
     "centre of mass below the pivot."),

    ("How does the size of the rocking change over the sequence?",
     ["It grows until the walker falls", "It stays the same forever",
      "It shrinks until the walker is upright again", "It stops instantly"],
     "C",
     "Damping removes energy each cycle, so the amplitude decays toward the "
     "upright equilibrium."),

    ("Is the blue body upright at the end the same one that was tilted earlier?",
     ["Yes, the same walker throughout", "No, it was replaced",
      "No, it fell and a new one appeared", "It cannot be determined"],
     "A",
     "The walker stays attached to the pole and is continuously visible through "
     "every frame of the oscillation."),

    ("Is this equilibrium stable or unstable?",
     ["Unstable: any disturbance grows",
      "Stable: disturbances decay and it returns upright",
      "Neutral: it stays wherever it is put",
      "It cannot be determined from the frames"],
     "B",
     "The walker returns to upright after being displaced, which is the defining "
     "behaviour of a stable equilibrium."),

    ("What does the long pole with hanging weights actually do?",
     ["It adds weight so the walker presses harder on the wire",
      "It lowers the centre of mass below the wire and raises the rotational "
      "inertia, making the balance self-correcting and slow",
      "It pushes air downward for lift",
      "It grips the wire to prevent rotation"],
     "B",
     "Lowering the centre of mass below the pivot makes gravity restoring rather "
     "than overturning, and the large inertia slows the response to a "
     "correctable rate."),

    ("If the pole and its weights were removed while the walker was upright, what "
     "would most likely happen?",
     ["Nothing would change",
      "It would rock faster but still recover",
      "The smallest disturbance would tip it off the wire",
      "It would rise off the wire"],
     "C",
     "Without the pole the centre of mass is above the wire. Gravity's torque "
     "then amplifies any tilt instead of opposing it."),

    ("Can the walker's mass be determined from these frames?",
     ["Yes, from how far the wire sags", "Yes, from the rocking period",
      "No; the period depends on geometry, not on mass",
      "Yes, from the shadow's darkness"],
     "C",
     "A pendulum's period depends on the effective length and gravity, not on "
     "mass, and the wire shows no measurable sag."),

    ("Why do tightrope walkers carry a long pole?",
     ["To look balanced to the audience",
      "To increase rotational inertia and lower the centre of mass, making tilts "
      "slower and easier to correct",
      "To push against the air for support",
      "To make themselves lighter"],
     "B",
     "A heavy pole with its mass far from the body greatly increases the moment "
     "of inertia, so any tilt develops slowly enough to be corrected, and drooping "
     "ends lower the centre of mass toward or below the wire."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
