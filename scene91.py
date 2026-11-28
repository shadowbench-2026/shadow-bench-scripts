"""
Scene 091 - Sequential Buttons                      Group 5: Causal Chains
===============================================================================
The blue ball must press button A before button B.  It rolls along, depresses
the orange button A, carries on, and depresses the amber button B.  B does not
move until the ball reaches it - and crucially, A stays down afterwards.

Physics: the ball's motion is a single decelerating roll under friction, so it
crosses the two buttons at different times purely because they are at different
positions.  Each button is a local constraint that responds only to contact.

What the questions probe is ORDER, which the frames encode two ways:
  * temporally - A goes down in an earlier frame than B;
  * persistently - A remains down while B is being pressed, so a single late
    frame still records that A was pressed first.
The second cue is the interesting one: state that persists lets a static image
carry temporal information.

Run: blender --background --python scene91.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 91
SCENE_NAME = "Scene_091_SequentialButtons"
SCENE_TITLE = "Sequential Buttons"
GROUP = "Causal Chains (Rube Goldberg)"

BALL_R = 0.36
A_X, B_X = -1.2, 3.6
BTN_UP, BTN_DOWN = 0.34, 0.14

START = (-7.2, 0.0, BALL_R)
AT_A = (A_X, 0.0, BALL_R)
AT_B = (B_X, 0.0, BALL_R)
END_POS = (6.6, 0.0, BALL_R)

ROLL_START = 4
HIT_A, HIT_B = 16, 30
PRESS = 4
STOP = 40
END_FRAME = 46


def _button(name, x, role, hit):
    return {"name": name, "shape": "cube", "size": (0.9, 1.0, BTN_UP),
            "pos": (x, 0.0, BTN_UP / 2.0), "role": role,
            "segments": [
                {"kind": "hold", "start": 1, "end": hit,
                 "from": (x, 0.0, BTN_UP / 2.0)},
                {"kind": "decel", "start": hit, "end": hit + PRESS,
                 "from": (x, 0.0, BTN_UP / 2.0), "to": (x, 0.0, BTN_DOWN / 2.0)},
                # It STAYS down: the state persists, so a late frame still
                # records that this button was pressed.
                {"kind": "hold", "start": hit + PRESS, "end": END_FRAME,
                 "from": (x, 0.0, BTN_DOWN / 2.0)}]}


SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        {"name": "PlateA", "shape": "cube", "size": (1.2, 1.3, 0.1),
         "pos": (A_X, 0.0, 0.05), "role": "scenery"},
        {"name": "PlateB", "shape": "cube", "size": (1.2, 1.3, 0.1),
         "pos": (B_X, 0.0, 0.05), "role": "scenery"},
        _button("ButtonA", A_X, "counterpart", HIT_A),
        _button("ButtonB", B_X, "third", HIT_B),
        {"name": "Ball", "shape": "sphere", "size": BALL_R, "pos": START,
         "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": ROLL_START, "from": START},
             {"kind": "linear", "start": ROLL_START, "end": HIT_A,
              "from": START, "to": AT_A},
             {"kind": "linear", "start": HIT_A, "end": HIT_B,
              "from": AT_A, "to": AT_B},
             {"kind": "decel", "start": HIT_B, "end": STOP,
              "from": AT_B, "to": END_POS},
             {"kind": "hold", "start": STOP, "end": END_FRAME, "from": END_POS}]},
    ],
    "camera": {"pos": (-0.3, -14.0, 4.6), "target": (-0.3, 0.0, 0.5),
               "margin": 1.08,
               "key_points": [START, END_POS, (A_X, 0.0, 1.0), (B_X, 0.0, 1.0),
                              sb.shadow_point((A_X, 0.0, BTN_UP)),
                              sb.shadow_point(START)]},
    "frame_notes": {
        "t0": "Blue ball at the start; both buttons raised",
        "t1": "Ball pressing button A; button B is still up",
        "t2": "Ball pressing button B; button A remains down",
        "t3": "Ball has rolled past both; both buttons stay down"},
    "meta": {"primary_object": "Ball", "counterpart_object": "ButtonA",
             "third_object": "ButtonB",
             "required_order": ["A", "B"],
             "press_frames": {"A": HIT_A, "B": HIT_B},
             "state_persists": True,
             "chain": ["ball rolls", "presses A", "continues", "presses B"]},
}

QUESTIONS = [
    ("The plates and camera are fixed. What does the ball's changing position "
     "show?",
     ["A camera pan", "Real motion of the ball along the ground",
      "The plates sliding", "Nothing determinable"],
     "B",
     "Fixed plates and a fixed camera mean the ball's displacement is genuine."),

    ("When button B is being pressed, what is the state of button A?",
     ["Back up again", "Still down", "Halfway up", "Not visible"],
     "B",
     "Button A stays depressed after it is pressed, so its state persists while "
     "B is being pressed."),

    ("Which button is pressed first?",
     ["Button B", "Button A", "They are pressed simultaneously",
      "Neither is pressed"],
     "B",
     "The ball reaches A first along its path, so A goes down several frames "
     "before B."),

    ("Is the ball pressing button B the same one that pressed button A?",
     ["Yes, the same ball", "No, a second ball continued from A",
      "No, the first ball stopped at A", "It cannot be determined"],
     "A",
     "The ball travels continuously along one path past both buttons."),

    ("How does the ball's speed change over the sequence?",
     ["It accelerates continuously",
      "It rolls at a steady speed past the buttons, then slows to a stop",
      "It stops at each button and restarts",
      "It is fastest at the end"],
     "B",
     "It crosses both buttons at a steady rate and afterwards decelerates under "
     "friction until it halts."),

    ("What does a button remaining down tell you?",
     ["It is broken",
      "It latches, so it records that it was pressed",
      "The ball is still on top of it",
      "It will spring back later"],
     "B",
     "The button holds its depressed state after the ball has moved on, which "
     "is what makes the state a record rather than a momentary event."),

    ("If the ball had been started from the far RIGHT instead, what would have "
     "changed?",
     ["Nothing; the same order would result",
      "B would have been pressed before A, reversing the order",
      "Neither button would be pressed",
      "Both would be pressed at once"],
     "B",
     "The order follows from which button the ball meets first, which is "
     "determined entirely by its direction of travel."),

    ("Looking ONLY at the final frame, could you tell which button was pressed "
     "first?",
     ["Yes, from the ball's position and the fact that both stay down",
      "No, because both are down and the order is not recoverable from that "
      "alone",
      "Yes, button A looks more worn",
      "Yes, from the shadows"],
     "B",
     "Persistent state records THAT both were pressed, but with both latched "
     "down the final frame alone does not establish which came first."),

    ("Why do some machines require inputs in a specific order?",
     ["To use less energy",
      "Because a later step depends on a state the earlier step establishes",
      "Because buttons wear out otherwise",
      "To make them harder to operate"],
     "B",
     "Sequential interlocks exist so an action only becomes possible once the "
     "required prior condition has actually been set."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
