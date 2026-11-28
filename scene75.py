"""
Scene 075 - Counterweight                      Group 4: Stability & Equilibrium
===============================================================================
A crane lifts the blue load on a cable.  An orange counterweight sits on the
short arm behind the mast.  The crane never tips, because the counterweight's
moment about the mast balances the load's.

Physics: moments about the mast base.
    load moment    = W_load * 3.8 m
    counter moment = W_counter * 3.0 m
Balance needs W_counter / W_load = 3.8 / 3.0 = 1.27, so the counterweight is
the heavier body despite its shorter arm.  Note the load's moment does NOT
change as it rises: the moment arm is the HORIZONTAL distance, which is fixed
by the jib, so lifting changes nothing about the crane's stability.

Legibility: the cable shortens visibly as the load climbs, and the load's
ground shadow stays at a constant horizontal position throughout - the direct
visual proof that the moment arm is unchanged.

Run: blender --background --python scene75.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 75
SCENE_NAME = "Scene_075_Counterweight"
SCENE_TITLE = "Counterweight"
GROUP = "Stability & Equilibrium"

LOAD_X = 3.8
COUNTER_X = -3.0
JIB_Z = 6.1
JIB_BOTTOM = JIB_Z - 0.175
LOAD_SIZE = 1.1
LOAD_Z0 = LOAD_SIZE / 2.0
LOAD_Z1 = 4.3
LIFT_START, LIFT_END = 8, 30
END_FRAME = 36


def _rope_len(load_z):
    return JIB_BOTTOM - (load_z + LOAD_SIZE / 2.0)


def _rope_mid(load_z):
    return (JIB_BOTTOM + load_z + LOAD_SIZE / 2.0) / 2.0


SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "lift",
    "ground_size": 90.0,
    "bodies": [
        {"name": "Mast", "shape": "cube", "size": (0.55, 0.55, JIB_Z),
         "pos": (0.0, 0.0, JIB_Z / 2.0), "role": "scenery"},
        {"name": "Jib", "shape": "cube", "size": (9.2, 0.42, 0.35),
         "pos": (0.5, 0.0, JIB_Z), "role": "scenery"},
        {"name": "Counterweight", "shape": "cube", "size": (1.5, 1.15, 1.15),
         "pos": (COUNTER_X, 0.0, JIB_Z - 0.75), "role": "counterpart"},
        # The cable: a unit-depth cylinder stretched by its Z scale.
        {"name": "Cable", "shape": "cylinder", "size": (0.05, 1.0),
         "pos": (LOAD_X, 0.0, _rope_mid(LOAD_Z0)), "role": "scenery",
         "segments": [
             {"kind": "hold", "start": 1, "end": LIFT_START,
              "from": (LOAD_X, 0.0, _rope_mid(LOAD_Z0))},
             {"kind": "ease", "start": LIFT_START, "end": LIFT_END,
              "from": (LOAD_X, 0.0, _rope_mid(LOAD_Z0)),
              "to": (LOAD_X, 0.0, _rope_mid(LOAD_Z1))},
             {"kind": "hold", "start": LIFT_END, "end": END_FRAME,
              "from": (LOAD_X, 0.0, _rope_mid(LOAD_Z1))}],
         "scale_segments": [
             {"kind": "hold", "start": 1, "end": LIFT_START,
              "from": (1.0, 1.0, _rope_len(LOAD_Z0))},
             {"kind": "ease", "start": LIFT_START, "end": LIFT_END,
              "from": (1.0, 1.0, _rope_len(LOAD_Z0)),
              "to": (1.0, 1.0, _rope_len(LOAD_Z1))},
             {"kind": "hold", "start": LIFT_END, "end": END_FRAME,
              "from": (1.0, 1.0, _rope_len(LOAD_Z1))}]},
        # The primary: the blue load.
        {"name": "Load", "shape": "cube", "size": (LOAD_SIZE,) * 3,
         "pos": (LOAD_X, 0.0, LOAD_Z0), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": LIFT_START,
              "from": (LOAD_X, 0.0, LOAD_Z0)},
             {"kind": "ease", "start": LIFT_START, "end": LIFT_END,
              "from": (LOAD_X, 0.0, LOAD_Z0), "to": (LOAD_X, 0.0, LOAD_Z1)},
             {"kind": "hold", "start": LIFT_END, "end": END_FRAME,
              "from": (LOAD_X, 0.0, LOAD_Z1)}]},
    ],
    "camera": {"pos": (1.5, -21.0, 5.0), "target": (0.5, 0.0, 3.0),
               "margin": 1.12,
               "key_points": [(-4.5, 0.0, JIB_Z), (5.3, 0.0, JIB_Z),
                              (LOAD_X, 0.0, LOAD_Z0), (0.0, 0.0, 0.0),
                              sb.shadow_point((LOAD_X, 0.0, LOAD_Z1)),
                              sb.shadow_point((0.0, 0.0, JIB_Z))]},
    "frame_notes": {
        "t0": "Blue load on the ground, cable slack-free, crane balanced",
        "t1": "The load has started to rise; the cable is shortening",
        "t2": "The load is well clear of the ground; the crane has not tilted",
        "t3": "The load is near the jib; the crane is still perfectly upright"},
    "meta": {"primary_object": "Load", "counterpart_object": "Counterweight",
             "load_moment_arm_m": abs(LOAD_X),
             "counter_moment_arm_m": abs(COUNTER_X),
             "required_mass_ratio": abs(LOAD_X) / abs(COUNTER_X),
             "lift_frames": [LIFT_START, LIFT_END]},
}

QUESTIONS = [
    ("The camera is fixed throughout. What does the blue load's rising image "
     "tell you?",
     ["The camera is descending", "The load is genuinely rising in the world frame",
      "The crane is sinking into the ground", "Nothing can be determined"],
     "B",
     "With a static camera and a static ground line, the load's changing height "
     "in the image is real vertical motion."),

    ("How does the load's HORIZONTAL distance from the mast change as it rises?",
     ["It decreases as the load climbs", "It increases as the load climbs",
      "It stays constant, fixed by the jib", "It oscillates"],
     "C",
     "The cable hangs vertically from a fixed point on the jib, so the horizontal "
     "offset is set by the jib geometry and does not change during the lift."),

    ("What is the order of events?",
     ["The load rises, then the cable shortens",
      "The cable shortens and the load rises together",
      "The counterweight moves, then the load rises",
      "The load rises before anything else moves"],
     "B",
     "The cable is what lifts the load, so its shortening and the load's rise are "
     "the same event seen two ways."),

    ("Is the blue body near the jib at the end the same one that sat on the ground?",
     ["Yes, the same load throughout", "No, it was exchanged mid-lift",
      "No, the original stayed on the ground", "It cannot be determined"],
     "A",
     "The load is continuously visible, attached to the cable, on one smooth "
     "upward path."),

    ("Does the crane become more likely to tip over as the load rises?",
     ["Yes, because the load gets higher",
      "Yes, because the cable gets shorter",
      "No, because the moment arm is horizontal and never changes",
      "No, because the load gets lighter as it rises"],
     "C",
     "A moment is force times PERPENDICULAR distance. Raising the load does not "
     "change its horizontal distance from the mast, so the overturning moment is "
     "identical at every height."),

    ("What can be inferred about the orange counterweight's mass?",
     ["It must be lighter than the load",
      "It must be heavier than the load, since it sits on a shorter arm",
      "It must equal the load's mass exactly",
      "Its mass is irrelevant to balance"],
     "B",
     "Balance requires mass times arm to match on both sides. The counterweight's "
     "arm is shorter, so its mass must be correspondingly greater."),

    ("If the counterweight were removed just as the load left the ground, what "
     "would happen?",
     ["Nothing; the mast alone holds it",
      "The load would fall", "The crane would topple toward the load",
      "The crane would topple away from the load"],
     "C",
     "Without the balancing moment the load's moment is unopposed, so the crane "
     "rotates about its base in the direction of the load."),

    ("Can the actual weight of the load be determined from these frames?",
     ["Yes, from how fast it rises", "Yes, from the cable thickness",
      "Yes, from the length of its shadow",
      "No; no force, mass or deflection is observable"],
     "D",
     "Nothing in the frames measures force. The lift rate is set by the winch, not "
     "by the load's weight, and no member visibly deflects."),

    ("Why do tower cranes carry a counterweight on the short arm?",
     ["To make the crane heavier and harder to move",
      "To balance the load's moment about the mast, so the base is not overturned",
      "To make the jib stiffer", "To keep the cable under tension"],
     "B",
     "The counterweight supplies an opposing moment about the mast, keeping the "
     "resultant force within the base and preventing overturning."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
