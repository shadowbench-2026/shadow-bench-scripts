"""
Scene 079 - The Wedge                          Group 4: Stability & Equilibrium
===============================================================================
An orange wedge is driven horizontally under the end of a heavy blue slab.
The slab's free end rises as the wedge advances, pivoting about its far edge,
and stays propped when the wedge stops.

Physics: the wedge is an inclined plane used as a force multiplier.  For a
wedge of slope angle A, a horizontal input force F produces a vertical output
of roughly F / tan(A), ignoring friction.  Here
    tan(A) = 0.92 / 2.4 = 0.383   ->   mechanical advantage ~ 2.6
The slab's lift is purely geometric: the free end rises to exactly the wedge's
thickness at the point of contact, so the slab's angle is set by how far the
wedge has been driven in, not by how hard it was pushed.

The wedge is also SELF-LOCKING: tan(A) = 0.383 sits below the coefficient of
friction for ordinary dry materials, so the slab's weight cannot squeeze the
wedge back out, which is why the load stays up after the driving stops.

Run: blender --background --python scene79.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 79
SCENE_NAME = "Scene_079_TheWedge"
SCENE_TITLE = "The Wedge"
GROUP = "Stability & Equilibrium"

SLAB_L = 5.0
SLAB_W = 2.0
SLAB_T = 0.40
PIVOT_X = 3.0                  # the slab's far edge: it never leaves the ground
FREE_X = PIVOT_X - SLAB_L      # the end that gets lifted

WEDGE_L = 2.4
WEDGE_W = 1.8
WEDGE_H = 0.92
WEDGE_ANGLE = math.atan2(WEDGE_H, WEDGE_L)

WEDGE_X0 = -7.0
WEDGE_X1 = -2.35               # driven home, thick end under the slab
DRIVE_START, DRIVE_END = 6, 26
LIFT_ANGLE = math.asin(WEDGE_H / SLAB_L)
END_FRAME = 34

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "lift",
    "ground_size": 90.0,
    "bodies": [
        {"name": "Wedge", "shape": "wedge", "size": (WEDGE_L, WEDGE_W, WEDGE_H),
         "pos": (WEDGE_X0, 0.0, 0.0), "role": "counterpart", "rise_along": "+x",
         "segments": [
             {"kind": "hold", "start": 1, "end": DRIVE_START,
              "from": (WEDGE_X0, 0.0, 0.0)},
             {"kind": "linear", "start": DRIVE_START, "end": DRIVE_END,
              "from": (WEDGE_X0, 0.0, 0.0), "to": (WEDGE_X1, 0.0, 0.0)},
             {"kind": "hold", "start": DRIVE_END, "end": END_FRAME,
              "from": (WEDGE_X1, 0.0, 0.0)}]},
        # A hueless stop block the slab's far edge bears against.
        {"name": "Kerb", "shape": "cube", "size": (0.5, SLAB_W + 0.4, 0.22),
         "pos": (PIVOT_X + 0.45, 0.0, 0.11), "role": "scenery"},
    ],
    "pivots": [
        {"name": "SlabPivot", "pos": (PIVOT_X, 0.0, SLAB_T / 2.0),
         "swing": {"start": DRIVE_START, "end": DRIVE_END,
                   "a0": 0.0, "a1": LIFT_ANGLE, "axis": "y", "smooth": False},
         "bodies": [{"name": "Slab", "shape": "cube",
                     "size": (SLAB_L, SLAB_W, SLAB_T),
                     "local": (-SLAB_L / 2.0, 0.0, 0.0), "role": "primary"}]},
    ],
    "camera": {"pos": (-1.0, -13.5, 3.0), "target": (-0.5, 0.0, 0.7),
               "margin": 1.04,
               "key_points": [(WEDGE_X0 - 0.8, 0.0, 0.0), (PIVOT_X + 1.2, 0.0, 0.0),
                              (FREE_X, 0.0, WEDGE_H + SLAB_T),
                              (0.0, 0.0, 1.6),
                              sb.shadow_point((FREE_X, 0.0, WEDGE_H + SLAB_T))]},
    "frame_notes": {
        "t0": "Blue slab flat on the ground; orange wedge waiting clear of it",
        "t1": "The wedge has reached the slab and started to enter beneath it",
        "t2": "The wedge is driving in; the slab's near end is visibly raised",
        "t3": "The wedge is home; the slab stays propped without further pushing"},
    "meta": {"primary_object": "Slab", "counterpart_object": "Wedge",
             "wedge_angle_rad": WEDGE_ANGLE,
             "wedge_angle_deg": math.degrees(WEDGE_ANGLE),
             "mechanical_advantage": 1.0 / math.tan(WEDGE_ANGLE),
             "lift_height_m": WEDGE_H, "slab_tilt_rad": LIFT_ANGLE,
             "self_locking": True},
}

QUESTIONS = [
    ("The camera is fixed. In the world frame, what moves?",
     ["Only the wedge", "Only the slab",
      "The wedge moves horizontally and the slab's near end rises",
      "Neither actually moves"],
     "C",
     "Against the fixed ground line the wedge clearly translates and the slab's "
     "free end clearly gains height."),

    ("Which part of the blue slab stays in contact with the ground throughout?",
     ["The near end, closest to the wedge", "The far end, away from the wedge",
      "The middle", "None of it; the whole slab lifts"],
     "B",
     "The far edge acts as the pivot. The slab rotates about it rather than "
     "translating, so that edge never leaves the ground."),

    ("What is the relationship between the wedge's advance and the slab's rise?",
     ["The slab rises first, then the wedge moves",
      "They happen together: the slab rises as the wedge advances",
      "The slab rises only after the wedge stops",
      "The slab rises before the wedge reaches it"],
     "B",
     "The slab rests on the wedge's sloping face, so its height is set "
     "continuously by how far the wedge has entered."),

    ("Is the blue slab at the end the same object as at the start?",
     ["Yes, the same slab, rotated", "No, a thicker slab replaced it",
      "No, it was lifted away and returned", "It cannot be determined"],
     "A",
     "The slab keeps its dimensions and pivots continuously about its far edge."),

    ("How high does the slab's free end finish?",
     ["Twice the wedge's thickness", "Equal to the wedge's maximum thickness",
      "Half the wedge's thickness", "It depends on how hard the wedge was pushed"],
     "B",
     "The lift is geometric. The free end rests on the wedge surface, so it ends "
     "at exactly the wedge thickness under the contact point, regardless of "
     "the driving force."),

    ("Why does the slab stay raised once the wedge stops moving?",
     ["The slab has become lighter",
      "The wedge's slope is shallow enough that friction prevents it being "
      "squeezed back out",
      "The slab is now balanced on its centre of mass",
      "The ground grips the slab"],
     "B",
     "A wedge is self-locking when its slope angle is below the friction angle: "
     "the load's weight cannot drive it back out, so the lift holds."),

    ("If the wedge had a much steeper slope but were driven the same distance, "
     "what would change?",
     ["The slab would rise higher, and a larger horizontal force would be needed",
      "The slab would rise less",
      "Nothing would change",
      "The slab would not rise at all"],
     "A",
     "A steeper wedge gives more lift per unit of advance but reduces the "
     "mechanical advantage, so it demands more force - and above the friction "
     "angle it would also stop being self-locking."),

    ("Can the slab's weight be determined from these frames?",
     ["Yes, from how slowly it rises", "Yes, from the wedge's speed",
      "No; the motion is geometric and reveals no force",
      "Yes, from how deep the wedge sinks"],
     "C",
     "The slab's height follows from the wedge's position alone. Nothing in the "
     "frames measures force, and neither body visibly deforms."),

    ("Why is a wedge classified as a simple machine?",
     ["It has moving parts", "It stores energy",
      "It converts a long, small horizontal force into a short, large vertical "
      "one", "It reduces the weight of the load"],
     "C",
     "A wedge trades distance for force: a large horizontal travel produces a "
     "small vertical lift with a proportionally larger force."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
