"""
Scene 090 - The Catapult                            Group 5: Causal Chains
===============================================================================
A loaded arm is released, swings up against its stop, and throws the blue
projectile clear across the frame.  (The original scene 90 placed a ball beside
a ramp and animated nothing at all; this is a working replacement.)

Physics: two stages with different laws, which is the point of the scene.
  1. WHILE ON THE ARM the projectile is constrained to a circle of radius R
     about the pivot, so it moves on an arc, not a parabola.
  2. AT RELEASE the constraint disappears and it becomes a free projectile,
     leaving along the TANGENT to that arc with speed v = omega * R:
         x(t) = x_r + vx t,     z(t) = z_r + vz t - g t^2 / 2
     Range is maximised near a 45 degree launch, which is why the arm's stop
     is set so the arm is passing through roughly that angle at release.
The visible signature is the corner in the path: curved while attached,
parabolic afterwards.

Run: blender --background --python scene90.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 90
SCENE_NAME = "Scene_090_TheCatapult"
SCENE_TITLE = "The Catapult"
GROUP = "Causal Chains (Rube Goldberg)"

PIVOT = (-5.0, 0.0, 1.25)
ARM_R = 2.7
BALL_R = 0.34

A_LOAD = -1.15                     # arm drawn back, below horizontal
A_REL = 0.80                       # arm at release, past vertical-ish
SWING_START, RELEASE = 6, 14

OMEGA = (A_REL - A_LOAD) / (sb.t_of(RELEASE) - sb.t_of(SWING_START))
V_SPEED = OMEGA * ARM_R

# Position on the arc at release: angle measured from straight up.
REL_POS = (PIVOT[0] + ARM_R * math.sin(A_REL), 0.0,
           PIVOT[2] + ARM_R * math.cos(A_REL))
# Tangent direction at that angle (perpendicular to the arm, in the swing sense).
V0 = (V_SPEED * math.cos(A_REL), 0.0, -V_SPEED * math.sin(A_REL))
# The swing carries the arm up and forward, so flip to the forward-and-up sense.
V0 = (abs(V0[0]), 0.0, abs(V0[2]) + V_SPEED * 0.55)

LAND = 42
END_FRAME = 48


def _arc(frame):
    u = sb.clamp((frame - SWING_START) / float(RELEASE - SWING_START), 0.0, 1.0)
    ang = sb.lerp(A_LOAD, A_REL, u)
    return (PIVOT[0] + ARM_R * math.sin(ang), 0.0, PIVOT[2] + ARM_R * math.cos(ang))


SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "launch",
    "ground_size": 120.0,
    "bodies": [
        {"name": "BaseL", "shape": "cube", "size": (0.4, 0.4, 1.4),
         "pos": (PIVOT[0] - 0.7, 0.55, 0.7), "role": "scenery"},
        {"name": "BaseR", "shape": "cube", "size": (0.4, 0.4, 1.4),
         "pos": (PIVOT[0] - 0.7, -0.55, 0.7), "role": "scenery"},
        {"name": "Bed", "shape": "cube", "size": (2.6, 1.6, 0.3),
         "pos": (PIVOT[0] - 0.7, 0.0, 0.15), "role": "scenery"},
        # The stop the arm slams against: this is what ends the acceleration
        # and defines the release angle.
        {"name": "Stop", "shape": "cube", "size": (0.3, 1.5, 0.55),
         "pos": (PIVOT[0] + 1.25, 0.0, 2.55), "role": "scenery"},
        # The primary: on an ARC while held, then a parabola.
        {"name": "Projectile", "shape": "sphere", "size": BALL_R,
         "pos": _arc(1), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": SWING_START, "from": _arc(1)},
             # Constrained to the arm: circular, not parabolic.
             {"kind": "swing", "start": SWING_START, "end": RELEASE,
              "pivot": PIVOT, "radius": ARM_R,
              "a0": A_LOAD, "a1": A_REL, "plane": "xz"},
             # Free flight from the tangent point.
             {"kind": "fall", "start": RELEASE, "end": LAND,
              "from": REL_POS, "v0": V0, "ground_z": BALL_R,
              "restitution": 0.12, "mu": 0.7}]},
    ],
    "pivots": [
        # The orange throwing arm, rotating about the same pivot.
        {"name": "ArmPivot", "pos": PIVOT,
         "swing": {"start": SWING_START, "end": RELEASE,
                   "a0": -A_LOAD, "a1": -A_REL, "axis": "y", "smooth": False},
         "bodies": [{"name": "Arm", "shape": "cube",
                     "size": (0.22, 0.34, ARM_R + 0.4),
                     "local": (0.0, 0.0, (ARM_R + 0.4) / 2.0 - 0.2),
                     "role": "counterpart"}]},
    ],
    "camera": {"pos": (1.0, -21.0, 11.0), "target": (1.5, 0.0, 1.4),
               "margin": 1.08,
               "key_points": [(PIVOT[0] - 1.6, 0.0, 0.0), (11.5, 0.0, 0.0),
                              (PIVOT[0], 0.0, PIVOT[2] + ARM_R + 0.6),
                              REL_POS, sb.shadow_point(REL_POS)]},
    "frame_notes": {
        "t0": "Arm drawn back with the blue projectile loaded on its end",
        "t1": "Arm swinging up; the projectile is travelling along a circular arc",
        "t2": "Just after release: the projectile is climbing on a free parabola",
        "t3": "The projectile has landed far from the catapult"},
    "meta": {"primary_object": "Projectile", "counterpart_object": "Arm",
             "arm_radius_m": ARM_R, "release_angle_rad": A_REL,
             "angular_speed_rad_s": OMEGA, "launch_speed_mps": V_SPEED,
             "release_frame": RELEASE,
             "path": "circular arc while constrained, parabola after release"},
}

QUESTIONS = [
    ("The catapult base and camera are both fixed. What does the projectile's "
     "travel represent?",
     ["A camera pan", "Real motion of the projectile",
      "The ground sliding backwards", "Nothing determinable"],
     "B",
     "Its position changes against a fixed base and ground line, so the motion "
     "is genuine."),

    ("What is the shape of the projectile's path WHILE it is still on the arm?",
     ["A straight line", "A circular arc centred on the pivot",
      "A parabola", "A vertical drop"],
     "B",
     "While attached it is constrained to a fixed radius from the pivot, so it "
     "must move on a circle."),

    ("How does the path change at the moment of release?",
     ["It stays circular all the way to the ground",
      "It changes from a circular arc to a parabola",
      "It becomes a straight vertical line",
      "It reverses direction"],
     "B",
     "Releasing removes the constraint. The projectile leaves along the tangent "
     "and thereafter follows free-projectile motion."),

    ("Is the projectile that lands the same one that was loaded on the arm?",
     ["Yes, the same projectile", "No, it was swapped at release",
      "No, the loaded one stayed on the arm", "It cannot be determined"],
     "A",
     "It is continuously visible along one path from the arm to the landing "
     "point."),

    ("What happens to the arm after the projectile leaves it?",
     ["It continues forward with the projectile",
      "It stops against the frame while the projectile flies on",
      "It swings back to its loaded position",
      "It falls off the base"],
     "B",
     "The arm is halted by its stop. That abrupt difference between arm and "
     "projectile is exactly what separates them."),

    ("What determines the projectile's launch speed?",
     ["Its mass", "The arm's angular speed multiplied by the arm's length",
      "The height of the base", "The colour of the arm"],
     "B",
     "For a body on a rotating arm, tangential speed is v = omega * R, so a "
     "faster swing or a longer arm both increase it."),

    ("If the arm had been stopped much EARLIER in its swing, where would the "
     "projectile have gone?",
     ["Further, because it would be released sooner",
      "On a steeper, higher path, landing shorter",
      "Exactly the same place",
      "Straight down"],
     "B",
     "An earlier stop releases the projectile at a steeper tangent, so more of "
     "its speed goes into height and less into range."),

    ("Can the projectile's mass be determined from these frames?",
     ["Yes, from how far it flew", "Yes, from how fast the arm swung",
      "No; the flight path is mass-independent and the arm's drive is not shown",
      "Yes, from the size of its shadow"],
     "C",
     "Projectile motion does not depend on mass, and nothing in the frames "
     "reveals the force that drove the arm."),

    ("Why does a catapult use a long arm?",
     ["To make it heavier",
      "Because tangential speed grows with radius, so a longer arm launches "
      "faster for the same rotation rate",
      "To keep the projectile closer to the ground",
      "To slow the projectile down"],
     "B",
     "Launch speed is omega times R, so extending the arm multiplies the speed "
     "obtained from the same angular motion."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
