"""
Scene 086 - Magnet -> Pull -> Release               Group 5: Causal Chains
===============================================================================
A purple magnet slides toward an orange latch.  With no contact ever made, the
latch snaps sideways, and the blue ball it was holding rolls free.

Physics: a magnetic force acts at a distance and falls off steeply with
separation, roughly as 1/r^4 for a dipole and a small piece of iron.  The
latch therefore does nothing at all for most of the magnet's approach and then
moves abruptly once the force exceeds the friction holding it - a threshold
effect, not a gradual one.  The gap between magnet and latch at the moment of
release is the key observable: it is clearly non-zero, so no contact force can
account for the motion.

This is the group's "action at a distance" link, and the counterpart to Scene
085's invisible airstream: there, a medium carried the force; here there is no
medium at all.

Run: blender --background --python scene86.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 86
SCENE_NAME = "Scene_086_MagnetPullRelease"
SCENE_TITLE = "Magnet -> Pull -> Release"
GROUP = "Causal Chains (Rube Goldberg)"

RAIL_Z = 1.15                     # top of the channel the ball sits in
BALL_R = 0.40
BALL_X0 = -0.6

LATCH_X = 0.35
LATCH_Y0 = 0.0
LATCH_Y1 = -1.35                  # it snaps toward the magnet's side

MAG_X = 0.35
MAG_Y0 = -5.2
MAG_Y1 = -2.15                    # still a clear gap when the latch releases

APPROACH_START, RELEASE = 4, 20
ROLL_END = 34
END_FRAME = 40

BALL_REST = (5.6, 0.0, BALL_R)

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        # A shallow channel holding the ball, ending in a ramp down to the floor.
        {"name": "Cradle", "shape": "cube", "size": (2.6, 1.5, 0.75),
         "pos": (-1.1, 0.0, 0.375), "role": "scenery_light"},
        {"name": "Ramp", "shape": "wedge", "size": (3.2, 1.5, 0.75),
         "pos": (1.8, 0.0, 0.0), "role": "scenery_light", "rise_along": "-x"},
        # The orange latch: it holds the ball until it snaps aside.
        {"name": "Latch", "shape": "cube", "size": (0.22, 1.2, 0.85),
         "pos": (LATCH_X, LATCH_Y0, RAIL_Z - 0.2), "role": "counterpart",
         "segments": [
             {"kind": "hold", "start": 1, "end": RELEASE,
              "from": (LATCH_X, LATCH_Y0, RAIL_Z - 0.2)},
             # Snaps: the force crosses a threshold rather than easing in.
             {"kind": "accel", "start": RELEASE, "end": RELEASE + 4,
              "from": (LATCH_X, LATCH_Y0, RAIL_Z - 0.2),
              "to": (LATCH_X, LATCH_Y1, RAIL_Z - 0.2)},
             {"kind": "hold", "start": RELEASE + 4, "end": END_FRAME,
              "from": (LATCH_X, LATCH_Y1, RAIL_Z - 0.2)}]},
        # The purple magnet: the fourth palette slot, because a question names it.
        {"name": "Magnet", "shape": "cube", "size": (0.7, 0.9, 0.5),
         "pos": (MAG_X, MAG_Y0, 0.25), "role": "fourth",
         "segments": [
             {"kind": "hold", "start": 1, "end": APPROACH_START,
              "from": (MAG_X, MAG_Y0, 0.25)},
             {"kind": "linear", "start": APPROACH_START, "end": RELEASE,
              "from": (MAG_X, MAG_Y0, 0.25), "to": (MAG_X, MAG_Y1, 0.25)},
             {"kind": "hold", "start": RELEASE, "end": END_FRAME,
              "from": (MAG_X, MAG_Y1, 0.25)}]},
        # The primary: held, then released, then rolling away.
        {"name": "Ball", "shape": "sphere", "size": BALL_R,
         "pos": (BALL_X0, 0.0, RAIL_Z + BALL_R), "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": RELEASE,
              "from": (BALL_X0, 0.0, RAIL_Z + BALL_R)},
             # Down the ramp, gaining speed.
             {"kind": "accel", "start": RELEASE, "end": RELEASE + 10,
              "from": (BALL_X0, 0.0, RAIL_Z + BALL_R), "to": (3.4, 0.0, BALL_R)},
             # Across the floor, losing it again to friction.
             {"kind": "decel", "start": RELEASE + 10, "end": ROLL_END,
              "from": (3.4, 0.0, BALL_R), "to": BALL_REST},
             {"kind": "hold", "start": ROLL_END, "end": END_FRAME,
              "from": BALL_REST}]},
    ],
    "camera": {"pos": (0.6, -13.5, 6.4), "target": (0.9, -0.8, 0.8),
               "margin": 1.10,
               "key_points": [(-2.6, 0.0, RAIL_Z + 1.0), (6.6, 0.0, 0.0),
                              (MAG_X, MAG_Y0, 0.25), (LATCH_X, LATCH_Y1, RAIL_Z),
                              sb.shadow_point((BALL_X0, 0.0, RAIL_Z + BALL_R))]},
    "frame_notes": {
        "t0": "Blue ball held in the cradle by the orange latch; magnet far away",
        "t1": "The magnet has slid closer; the latch has not moved at all",
        "t2": "The latch has snapped aside, with a clear gap to the magnet, and "
              "the ball is rolling",
        "t3": "The ball has rolled clear and come to rest on the floor"},
    "meta": {"primary_object": "Ball", "counterpart_object": "Latch",
             "third_object": "Magnet",
             "chain": ["magnet approaches", "attraction exceeds friction",
                       "latch snaps aside", "ball released", "ball rolls away"],
             "gap_at_release_m": abs(MAG_Y1 - LATCH_Y1),
             "contact_made": False, "release_frame": RELEASE},
}

QUESTIONS = [
    ("The cradle and camera are fixed. What moves during the sequence?",
     ["Only the magnet", "Only the ball",
      "The magnet, then the latch, then the ball", "Nothing really moves"],
     "C",
     "Against the fixed cradle, three separate bodies move in a definite order."),

    ("At the instant the latch snaps aside, where is the magnet?",
     ["Touching the latch", "Still at a clear distance from the latch",
      "Behind the ball", "Out of the frame"],
     "B",
     "A visible gap remains between magnet and latch when the latch moves, which "
     "is the whole point of the scene."),

    ("What is the correct order of events?",
     ["Ball rolls, latch moves, magnet approaches",
      "Magnet approaches, latch snaps, ball rolls",
      "Latch snaps, magnet approaches, ball rolls",
      "All three happen simultaneously"],
     "B",
     "Each stage begins only after the previous one has had its effect."),

    ("Is the ball resting on the floor the same one that was held in the cradle?",
     ["Yes, the same ball", "No, it was exchanged on the ramp",
      "No, the held ball is still in the cradle", "It cannot be determined"],
     "A",
     "The ball is continuously visible along one path from the cradle to its "
     "resting place."),

    ("How does the latch move once it starts?",
     ["Slowly and steadily from the first frame of the magnet's approach",
      "It stays still, then moves abruptly",
      "It oscillates back and forth",
      "It moves away from the magnet"],
     "B",
     "Nothing happens until the attraction exceeds the friction holding the "
     "latch; past that threshold it snaps."),

    ("What kind of force acts on the latch?",
     ["A contact push from the magnet",
      "A non-contact attraction that grows rapidly as the separation shrinks",
      "Gravity pulling it sideways",
      "Air pressure from the magnet's motion"],
     "B",
     "No contact is ever made, and the effect appears only at close range, which "
     "is the signature of a steeply distance-dependent field force."),

    ("If the magnet had stopped twice as far from the latch, what would most "
     "likely have happened?",
     ["The latch would have snapped anyway, just later",
      "The latch would have stayed put and the ball would never be released",
      "The latch would have moved the other way",
      "The ball would have rolled without the latch moving"],
     "B",
     "Magnetic attraction falls off very steeply with distance. At twice the "
     "separation the force would be far below the threshold needed."),

    ("From the frames alone, can you tell WHY the latch moved?",
     ["Yes, a magnetic field is clearly visible",
      "Yes, a wire connects the magnet to the latch",
      "No; the frames show a non-contact influence but not its nature",
      "Yes, the shadow reveals the field"],
     "C",
     "The frames establish that something acted across a gap. Magnetism is the "
     "natural reading, but nothing visible distinguishes it from another "
     "non-contact cause."),

    ("What does 'action at a distance' mean?",
     ["One object touches another very lightly",
      "An object influences another without physical contact between them",
      "Objects interact only when very far apart",
      "The effect is delayed by a long time"],
     "B",
     "Forces such as magnetism, electrostatics and gravity act through a field "
     "and need no contact or intervening medium."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
