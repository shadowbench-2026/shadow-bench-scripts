"""
Scene 088 - The Switch                              Group 5: Causal Chains
===============================================================================
A blue ball rolls toward a fork in the track.  A grey diverter blade sits in
one position, and the ball is sent down the LEFT branch.  Nothing about the
ball changes - its path is decided entirely by the state of something else.

Physics: the diverter is a fixed constraint, not a force.  It does no work on
the ball beyond a brief normal impulse perpendicular to the track, so the
ball's speed through the junction is essentially unchanged while its direction
is not.  This separates two things the questions probe apart:
  * what carries the ball along (its own momentum), and
  * what decides WHERE it goes (the diverter's state).
The orange branch gate on the right branch stays shut the whole time, so the
unused path is visibly available but not taken.

Run: blender --background --python scene88.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 88
SCENE_NAME = "Scene_088_TheSwitch"
SCENE_TITLE = "The Switch"
GROUP = "Causal Chains (Rube Goldberg)"

BALL_R = 0.34
TRACK_Z = 0.55
RUN_Z = TRACK_Z + BALL_R

START = (-7.0, 0.0, RUN_Z)
JUNCTION = (-0.4, 0.0, RUN_Z)
LEFT_END = (5.4, -2.6, RUN_Z)        # the branch actually taken
RIGHT_END = (5.4, 2.6, RUN_Z)        # the branch left unused

ROLL_START, AT_JUNCTION, ARRIVE = 4, 18, 36
END_FRAME = 42

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        # Approach rail.
        {"name": "RailIn", "shape": "cube", "size": (7.4, 1.3, TRACK_Z),
         "pos": (-3.9, 0.0, TRACK_Z / 2.0), "role": "scenery_light"},
        # The two branches, angled away from the junction.
        {"name": "RailLeft", "shape": "cube", "size": (6.6, 1.2, TRACK_Z),
         "pos": (2.6, -1.5, TRACK_Z / 2.0), "rot": (0.0, 0.0, -0.40),
         "role": "scenery_light"},
        {"name": "RailRight", "shape": "cube", "size": (6.6, 1.2, TRACK_Z),
         "pos": (2.6, 1.5, TRACK_Z / 2.0), "rot": (0.0, 0.0, 0.40),
         "role": "scenery_light"},
        # The diverter: a fixed blade that sends the ball left.
        {"name": "Diverter", "shape": "cube", "size": (1.5, 0.16, 0.7),
         "pos": (0.35, 0.42, TRACK_Z + 0.35), "rot": (0.0, 0.0, 0.40),
         "role": "scenery"},
        # The orange gate closing the unused branch.
        {"name": "BranchGate", "shape": "cube", "size": (0.18, 1.3, 0.8),
         "pos": (1.5, 2.0, TRACK_Z + 0.4), "rot": (0.0, 0.0, 0.40),
         "role": "counterpart"},
        {"name": "Ball", "shape": "sphere", "size": BALL_R, "pos": START,
         "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": ROLL_START, "from": START},
             # Steady approach: the diverter does no work along the track.
             {"kind": "linear", "start": ROLL_START, "end": AT_JUNCTION,
              "from": START, "to": JUNCTION},
             # Deflected, but not slowed.
             {"kind": "linear", "start": AT_JUNCTION, "end": ARRIVE,
              "from": JUNCTION, "to": LEFT_END},
             {"kind": "hold", "start": ARRIVE, "end": END_FRAME,
              "from": LEFT_END}]},
    ],
    "camera": {"pos": (-0.5, -13.0, 9.5), "target": (-0.5, 0.0, 0.6),
               "margin": 1.10,
               "key_points": [START, LEFT_END, RIGHT_END, JUNCTION,
                              (-7.8, 0.0, 0.0), (6.2, 0.0, 0.0),
                              sb.shadow_point((0.35, 0.42, TRACK_Z + 0.7))]},
    "frame_notes": {
        "t0": "Blue ball at the start of the approach rail; both branches ahead",
        "t1": "Ball rolling steadily toward the junction",
        "t2": "Ball at the junction, being turned onto the left branch",
        "t3": "Ball at the end of the left branch; the right branch is untouched"},
    "meta": {"primary_object": "Ball", "counterpart_object": "BranchGate",
             "diverter_state": "set to the LEFT branch",
             "branch_taken": "left", "branch_unused": "right",
             "speed_change_at_junction": "negligible; the constraint acts "
                                         "perpendicular to the motion",
             "junction_frame": AT_JUNCTION},
}

QUESTIONS = [
    ("The track and camera are fixed. What does the ball's changing position "
     "represent?",
     ["A camera move", "Real motion of the ball along the track",
      "The track sliding beneath a still ball", "Nothing determinable"],
     "B",
     "With fixed rails and a fixed camera, the ball's displacement is genuine "
     "motion."),

    ("Which branch does the ball take, and what decides that?",
     ["The right branch, decided by the ball's spin",
      "The left branch, decided by the position of the diverter",
      "The right branch, decided by its speed",
      "It takes both branches in turn"],
     "B",
     "The ball's own properties are unchanged; the diverter's state is what "
     "selects the outgoing path."),

    ("How does the ball's speed change as it passes the junction?",
     ["It stops and restarts", "It roughly keeps its speed while changing "
      "direction",
      "It speeds up sharply", "It slows to a crawl"],
     "B",
     "The diverter pushes perpendicular to the motion, so it redirects the "
     "ball without doing much work on it."),

    ("Is the ball on the left branch the same one that started on the approach "
     "rail?",
     ["Yes, the same ball", "No, a second ball continued from the junction",
      "No, the original went down the right branch", "It cannot be determined"],
     "A",
     "The ball follows one continuous path from start to finish with no "
     "substitution."),

    ("What happens on the right branch during the sequence?",
     ["A second ball travels along it",
      "Nothing; it stays empty and its gate stays shut",
      "It collapses", "It carries the ball back"],
     "B",
     "The unused branch is visibly present and unused, which is what makes the "
     "diverter's role evident."),

    ("What can be inferred about the diverter's role?",
     ["It supplies the energy that moves the ball",
      "It selects the ball's route without providing its motion",
      "It slows the ball to a stop",
      "It has no effect on the outcome"],
     "B",
     "The ball arrives already moving under its own momentum; the diverter only "
     "determines which way that momentum is directed."),

    ("If the diverter had been set to the other position, what would have "
     "happened?",
     ["The ball would have stopped at the junction",
      "The ball would have taken the right branch instead",
      "The ball would have reversed direction",
      "Nothing would have changed"],
     "B",
     "The ball's approach is identical either way; flipping the selector sends "
     "the same momentum down the other path."),

    ("From these frames, can you tell what set the diverter to this position?",
     ["Yes, a lever is visibly pulled", "Yes, the ball pushed it earlier",
      "No; the diverter is already in position when the sequence begins",
      "Yes, the gate moved it"],
     "C",
     "The diverter never moves during the frames, so whatever set it happened "
     "before the sequence shown."),

    ("In a railway switch, what determines which track a train takes?",
     ["The train's speed", "The train's weight",
      "The position of the movable rails at the junction",
      "The direction of the wind"],
     "C",
     "The junction's configuration selects the route; the train supplies only "
     "its own motion, exactly as the ball does here."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
