"""
Scene 081 - Ball -> Ramp -> Switch                  Group 5: Causal Chains
===============================================================================
A three-link causal chain.  The blue ball is released at the top of a ramp,
accelerates down it, crosses the flat ground, and strikes an orange switch,
which is driven down.  Nothing moves until the link before it moves.

Physics:
  * on the ramp, a = g sin(A) along the slope, so the ball's speed grows and
    its motion is visibly accelerating;
  * on the flat, no driving force remains, so it travels at nearly constant
    speed (a slight friction decay);
  * the switch moves ONLY after contact, and only while contact lasts.

The chain is what the questions probe: the switch's motion has no cause of its
own, and its timing is fixed by the ball's arrival, not by anything local.

Legibility: the ball's shadow tracks it along the light ground, so contact
with the switch is unambiguous rather than a matter of apparent overlap.

Run: blender --background --python scene81.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 81
SCENE_NAME = "Scene_081_BallRampSwitch"
SCENE_TITLE = "Ball -> Ramp -> Switch"
GROUP = "Causal Chains (Rube Goldberg)"

RAMP_L, RAMP_W, RAMP_H = 6.0, 2.2, 2.6
RAMP_CX = -4.0
RAMP_HI_X = RAMP_CX - RAMP_L / 2.0        # high end (rise_along "-x")
RAMP_LO_X = RAMP_CX + RAMP_L / 2.0
SLOPE = math.atan2(RAMP_H, RAMP_L)

BALL_R = 0.38
TOP = (RAMP_HI_X + 0.45, 0.0, RAMP_H * (1.0 - 0.45 / RAMP_L) + BALL_R)
BOTTOM = (RAMP_LO_X, 0.0, BALL_R)

SWITCH_X = 5.6
SWITCH_UP = 0.30
SWITCH_DOWN = 0.13
CONTACT = (SWITCH_X - 0.55, 0.0, BALL_R)

RELEASE, REACH_BOTTOM, HIT = 4, 15, 25
PRESSED = 29
END_FRAME = 34

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        {"name": "Ramp", "shape": "wedge", "size": (RAMP_L, RAMP_W, RAMP_H),
         "pos": (RAMP_CX, 0.0, 0.0), "role": "scenery_light", "rise_along": "-x"},
        {"name": "SwitchBase", "shape": "cube", "size": (1.1, 1.3, 0.14),
         "pos": (SWITCH_X, 0.0, 0.07), "role": "scenery"},
        # Link 3: the orange switch. It moves only after the ball arrives.
        {"name": "Switch", "shape": "cube", "size": (0.85, 1.05, 0.34),
         "pos": (SWITCH_X, 0.0, SWITCH_UP), "role": "counterpart",
         "segments": [
             {"kind": "hold", "start": 1, "end": HIT,
              "from": (SWITCH_X, 0.0, SWITCH_UP)},
             {"kind": "decel", "start": HIT, "end": PRESSED,
              "from": (SWITCH_X, 0.0, SWITCH_UP),
              "to": (SWITCH_X, 0.0, SWITCH_DOWN)},
             {"kind": "hold", "start": PRESSED, "end": END_FRAME,
              "from": (SWITCH_X, 0.0, SWITCH_DOWN)}]},
        # Link 1: the blue ball, the only primary in the scene.
        {"name": "Ball", "shape": "sphere", "size": BALL_R, "pos": TOP,
         "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": RELEASE, "from": TOP},
             # Down the ramp: constant acceleration, so distance grows as t^2.
             {"kind": "accel", "start": RELEASE, "end": REACH_BOTTOM,
              "from": TOP, "to": BOTTOM},
             # Across the flat: no driving force, so near-constant speed.
             {"kind": "linear", "start": REACH_BOTTOM, "end": HIT,
              "from": BOTTOM, "to": CONTACT},
             {"kind": "hold", "start": HIT, "end": END_FRAME, "from": CONTACT}]},
    ],
    "camera": {"pos": (0.0, -16.0, 4.0), "target": (0.0, 0.0, 1.1),
               "margin": 1.08,
               "key_points": [(RAMP_HI_X - 0.6, 0.0, RAMP_H + 0.6),
                              (SWITCH_X + 1.4, 0.0, 0.0), TOP, CONTACT,
                              sb.shadow_point(TOP),
                              sb.shadow_point((SWITCH_X, 0.0, SWITCH_UP))]},
    "frame_notes": {
        "t0": "Blue ball held at the top of the ramp; orange switch raised",
        "t1": "Ball accelerating down the ramp",
        "t2": "Ball crossing the flat ground at steady speed, nearing the switch",
        "t3": "Ball in contact with the switch, which has been pushed down"},
    "meta": {"primary_object": "Ball", "counterpart_object": "Switch",
             "chain": ["ball released", "rolls down ramp", "crosses flat",
                       "strikes switch", "switch depressed"],
             "slope_rad": SLOPE, "slope_deg": math.degrees(SLOPE),
             "ramp_accel_mps2": sb.G * math.sin(SLOPE),
             "contact_frame": HIT},
}

QUESTIONS = [
    ("The camera never moves. What does the ball's travel across the frame "
     "represent?",
     ["Camera panning", "Genuine motion of the ball in the world frame",
      "The ramp sliding backwards", "Nothing determinable"],
     "B",
     "With a fixed camera and fixed ramp and switch, the ball's changing "
     "position is real motion."),

    ("Where is the ball at the moment the switch first moves?",
     ["Still on the ramp", "Halfway across the flat ground",
      "In contact with the switch", "Past the switch"],
     "C",
     "The switch starts moving exactly when the ball reaches it, which is what "
     "identifies contact as the cause."),

    ("How does the ball's speed change over the sequence?",
     ["It is constant throughout",
      "It accelerates on the ramp, then travels at roughly constant speed on "
      "the flat",
      "It is fastest at the top and slows continuously",
      "It speeds up only after leaving the ramp"],
     "B",
     "Gravity has a component along the slope, so the ball accelerates there. "
     "On level ground that driving component vanishes."),

    ("Is the ball touching the switch at the end the same one released at the top?",
     ["Yes, the same ball", "No, it was exchanged at the bottom of the ramp",
      "No, the first ball stopped and a second continued",
      "It cannot be determined"],
     "A",
     "The ball is visible in every frame along one continuous path from the "
     "ramp top to the switch."),

    ("What caused the orange switch to move?",
     ["It was spring-loaded and fired on its own",
      "The ball struck it", "The ramp tilted",
      "It began moving before the ball arrived"],
     "B",
     "The switch is stationary for the whole sequence until the instant of "
     "contact, so the ball's impact is the only available cause."),

    ("What does the ball speeding up on the ramp but not on the flat tell you?",
     ["The ball is powered and switches off at the bottom",
      "A driving force acts along the slope but not along level ground",
      "The ball gets lighter as it descends",
      "The ground is frictionless"],
     "B",
     "Gravity resolves into a component along an inclined surface but has no "
     "component along a horizontal one."),

    ("If the ball had been released only halfway up the ramp, what would most "
     "likely have happened?",
     ["The switch would have been pressed sooner",
      "The ball would have arrived later and more slowly, and might not have "
      "pressed the switch as far",
      "Nothing would have changed",
      "The ball would have rolled backwards"],
     "B",
     "Less height means less speed gained and a later arrival, so the impact "
     "would be weaker and delayed."),

    ("From these frames, can you tell what the switch actually controls?",
     ["Yes, it opens a door", "Yes, it turns on a light",
      "No; the frames show the switch being pressed but not its effect",
      "Yes, it releases the ball"],
     "C",
     "The sequence ends at the switch. Whatever it is wired to lies outside "
     "what the frames show."),

    ("In a chain of events like this, what determines when each step happens?",
     ["All steps happen simultaneously",
      "Each step happens when the step before it delivers its effect",
      "Each step happens at a fixed clock time regardless of the others",
      "The last step happens first"],
     "B",
     "In a causal chain each link is triggered by the preceding one, so the "
     "timing of every step inherits from the one before it."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
