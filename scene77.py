"""
Scene 077 - Stacked Balls                      Group 4: Stability & Equilibrium
===============================================================================
A blue sphere is placed on top of a larger orange sphere.  It does not stay:
it immediately rolls off and falls to the ground.

Physics: two spheres touch at a single POINT, and the contact normal passes
through both centres.  The support polygon therefore has zero area, so the
equilibrium is not merely delicate - it is a measure-zero state.  Any lateral
offset d puts the upper centre of mass outside the contact point, producing an
overturning torque m*g*d with no restoring term at all, so the roll accelerates
away from the top.  The sphere then leaves the surface and falls freely.

Contrast with Scene 072, where a block on a slope has a finite base and only
tips once its centre of mass passes the edge.  Here there is no edge to pass.

Run: blender --background --python scene77.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 77
SCENE_NAME = "Scene_077_StackedBalls"
SCENE_TITLE = "Stacked Balls"
GROUP = "Stability & Equilibrium"

R_BIG = 1.15
R_SMALL = 0.62
CONTACT_R = R_BIG + R_SMALL          # distance between centres while touching
TOP_Z = R_BIG + CONTACT_R            # blue centre when balanced on top

ROLL_START, ROLL_END = 5, 14
A_TOP = math.pi                      # angle convention: pi is straight up
A_LEAVE = math.pi - 1.15             # where it loses contact
FALL_END = 26
END_FRAME = 32

# Position where the sphere separates from the orange ball.
LEAVE = (CONTACT_R * math.sin(A_LEAVE), 0.0,
         R_BIG - CONTACT_R * math.cos(A_LEAVE))
# Tangential speed at separation, directed away and downward.
V_LEAVE = (2.6, 0.0, -1.1)

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "fall_off",
    "ground_size": 90.0,
    "bodies": [
        {"name": "BigBall", "shape": "sphere", "size": R_BIG,
         "pos": (0.0, 0.0, R_BIG), "role": "counterpart"},
        {"name": "SmallBall", "shape": "sphere", "size": R_SMALL,
         "pos": (0.0, 0.0, TOP_Z), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": ROLL_START,
              "from": (0.0, 0.0, TOP_Z)},
             # Rolling contact: the centre stays CONTACT_R from the big centre.
             {"kind": "swing", "start": ROLL_START, "end": ROLL_END,
              "pivot": (0.0, 0.0, R_BIG), "radius": CONTACT_R,
              "a0": A_TOP, "a1": A_LEAVE, "plane": "xz"},
             # Free flight once the contact force would have to pull inward.
             {"kind": "fall", "start": ROLL_END, "end": FALL_END,
              "from": LEAVE, "v0": V_LEAVE, "ground_z": R_SMALL,
              "restitution": 0.18, "mu": 0.75},
             {"kind": "hold", "start": FALL_END, "end": END_FRAME,
              "from": (4.9, 0.0, R_SMALL)}]},
    ],
    "camera": {"pos": (1.4, -12.5, 3.4), "target": (1.2, 0.0, 1.4),
               "margin": 1.14,
               "key_points": [(0.0, 0.0, TOP_Z + 0.5), (0.0, 0.0, 0.0),
                              (5.4, 0.0, R_SMALL), (-1.8, 0.0, 0.0),
                              sb.shadow_point((0.0, 0.0, TOP_Z)),
                              sb.shadow_point(LEAVE)]},
    "frame_notes": {
        "t0": "Blue sphere resting on the very top of the orange sphere",
        "t1": "It has begun to roll off, and the roll is speeding up",
        "t2": "It has left the surface and is falling freely",
        "t3": "It has come to rest on the ground, well clear of the orange sphere"},
    "meta": {"primary_object": "SmallBall", "counterpart_object": "BigBall",
             "contact": "single point, zero-area support polygon",
             "equilibrium": "unstable", "separation_angle_rad": A_TOP - A_LEAVE,
             "roll_frames": [ROLL_START, ROLL_END]},
}

QUESTIONS = [
    ("The camera and the orange sphere both stay put. What does that make the "
     "blue sphere's motion?",
     ["An artefact of camera movement", "Real motion in the world frame",
      "A rotation of the whole scene", "Undeterminable"],
     "B",
     "A fixed camera and a stationary reference body mean the blue sphere's "
     "displacement is genuine."),

    ("How large is the contact region between the two spheres at the start?",
     ["A broad flat area", "A narrow but finite strip",
      "A single point", "They are not touching at all"],
     "C",
     "Two convex spheres meet at exactly one point, so the support polygon has "
     "zero area."),

    ("How does the blue sphere's speed change while it is still touching the "
     "orange one?",
     ["It rolls at a steady rate", "It slows as it descends",
      "It speeds up as it rolls further from the top", "It stops partway"],
     "C",
     "The overturning torque grows with the lateral offset, and there is no "
     "restoring term, so the roll accelerates."),

    ("Is the sphere resting on the ground at the end the same one that started "
     "on top?",
     ["Yes, the same sphere", "No, it was exchanged during the fall",
      "No, the original is hidden behind the orange sphere",
      "It cannot be determined"],
     "A",
     "The blue sphere is visible in every frame along one continuous path from "
     "the top to the ground."),

    ("Why can a sphere not be balanced on top of another sphere in practice?",
     ["Spheres are too heavy", "The upper sphere is too light",
      "The contact is a single point, so there is no base to keep the centre of "
      "mass inside", "The surfaces are too rough"],
     "C",
     "Stability requires the centre of mass to project inside a support area. A "
     "point contact provides no area, so no offset however small can be tolerated."),

    ("What can be inferred about the surfaces from the way the sphere rolls off "
     "smoothly rather than sticking?",
     ["Friction is high enough to prevent any sliding",
      "The surfaces are adhesive",
      "Friction is not large enough to hold it against the overturning torque",
      "The spheres are magnetic"],
     "C",
     "Friction acts along the contact tangent and cannot oppose the overturning "
     "torque about the contact point, so no amount of it would keep the sphere "
     "on top."),

    ("If the top of the orange sphere had been flattened into a small horizontal "
     "pad, what would most likely have happened?",
     ["The same immediate roll-off",
      "The blue sphere could have rested there stably",
      "The blue sphere would have rolled off faster",
      "The blue sphere would have sunk into the pad"],
     "B",
     "A flat pad gives a finite support area, so a small offset still projects "
     "inside the base and the equilibrium becomes stable."),

    ("From these frames, can you tell which sphere is more massive?",
     ["Yes, the larger one must be heavier",
      "Yes, the blue one is heavier because it fell",
      "No; nothing in the motion depends on either mass",
      "Yes, from how far the blue one bounced"],
     "C",
     "Rolling off and falling are both mass-independent, and the orange sphere "
     "never moves, so no comparison of masses is observable."),

    ("What distinguishes a stable equilibrium from an unstable one?",
     ["A stable one never moves at all",
      "In a stable one a small disturbance produces a restoring effect; in an "
      "unstable one it grows",
      "A stable one requires more mass",
      "An unstable one has more friction"],
     "B",
     "The sign of the response to a small displacement is exactly what "
     "distinguishes the two cases."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
