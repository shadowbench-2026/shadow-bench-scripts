"""
Scene 078 - Card House                         Group 4: Stability & Equilibrium
===============================================================================
Two thin cards lean against each other in an A-frame.  Each is held up only by
the other: the contact at the apex supplies the inward force that stops either
from sliding outward.  When that contact fails, BOTH fall - and they fall
apart, in opposite directions.

Physics: each card is in equilibrium under three forces - its weight, the
normal plus friction at the floor, and the reaction from its partner at the
apex.  The pair stands only while floor friction can supply the inward
horizontal force:
    mu  >=  tan(lean) / 2   (approximately, for two symmetric cards)
Once a card slips, the apex reaction vanishes for BOTH, so the failure is
simultaneous and mutual.  Neither card is load-bearing on its own; each is the
other's support.

Legibility: the apex separating is the moment of failure, and the two ground
shadows sweeping apart make the opposite directions unmistakable.

Run: blender --background --python scene78.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 78
SCENE_NAME = "Scene_078_CardHouse"
SCENE_TITLE = "Card House"
GROUP = "Stability & Equilibrium"

CARD_H = 2.9
CARD_W = 1.7
CARD_T = 0.10
LEAN = 0.30                      # radians from vertical
FOOT = (CARD_H / 2.0) * math.sin(LEAN) + 0.05

FALL_START = 11
FALL_DUR = 16
END_FRAME = 34

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "collapse",
    "ground_size": 90.0,
    "bodies": [],
    "pivots": [
        # Left card: leans right, and falls to the LEFT when the apex fails.
        {"name": "CardLeftPivot", "pos": (-FOOT, 0.0, 0.0),
         "rest_rot": (0.0, LEAN, 0.0),
         "topple": {"start": FALL_START, "duration": FALL_DUR,
                    "final": math.pi / 2.0 - LEAN, "axis": "y", "sign": -1.0},
         "bodies": [{"name": "CardLeft", "shape": "cube",
                     "size": (CARD_T, CARD_W, CARD_H),
                     "local": (0.0, 0.0, CARD_H / 2.0), "role": "primary"}]},
        # Right card: mirror image, falls to the RIGHT.
        {"name": "CardRightPivot", "pos": (FOOT, 0.0, 0.0),
         "rest_rot": (0.0, -LEAN, 0.0),
         "topple": {"start": FALL_START, "duration": FALL_DUR,
                    "final": math.pi / 2.0 - LEAN, "axis": "y", "sign": 1.0},
         "bodies": [{"name": "CardRight", "shape": "cube",
                     "size": (CARD_T, CARD_W, CARD_H),
                     "local": (0.0, 0.0, CARD_H / 2.0), "role": "counterpart"}]},
    ],
    "camera": {"pos": (0.0, -12.0, 3.2), "target": (0.0, 0.0, 1.4),
               "margin": 1.14,
               "key_points": [(0.0, 0.0, CARD_H + 0.3), (0.0, 0.0, 0.0),
                              (-CARD_H - 0.6, 0.0, 0.0), (CARD_H + 0.6, 0.0, 0.0),
                              sb.shadow_point((0.0, 0.0, CARD_H))]},
    "frame_notes": {
        "t0": "Blue and orange cards leaning together, meeting at the apex",
        "t1": "The apex contact has broken and both cards start to move",
        "t2": "Both are rotating outward, away from each other",
        "t3": "Both lie flat on the ground, pointing in opposite directions"},
    "meta": {"primary_object": "CardLeft", "counterpart_object": "CardRight",
             "lean_rad": LEAN, "required_friction_approx": math.tan(LEAN) / 2.0,
             "failure": "mutual - neither card stands without the other",
             "fall_start_frame": FALL_START},
}

QUESTIONS = [
    ("The ground and camera are fixed. What does the cards' changing lean show?",
     ["A camera roll", "Genuine rotation of both cards",
      "The ground tilting", "Nothing determinable"],
     "B",
     "With a static camera and static ground, the changing angles are real "
     "rotation of the cards."),

    ("At the start, what is holding the blue card up?",
     ["The ground alone", "The orange card pressing back at the apex, together "
      "with friction at its foot",
      "A hidden support behind it", "It is glued upright"],
     "B",
     "Each card leans past its own base and would slide out; the inward reaction "
     "from its partner at the apex is what prevents that."),

    ("In what order do the two cards begin to move?",
     ["The blue card first, then the orange", "The orange first, then the blue",
      "Both begin at the same moment", "Only one of them ever moves"],
     "C",
     "The apex contact serves both cards, so when it fails both lose their "
     "support simultaneously."),

    ("Is the blue card lying on the ground at the end the same one that leaned "
     "at the start?",
     ["Yes, the same card", "No, they swapped places",
      "No, it slid out of frame and another appeared", "It cannot be determined"],
     "A",
     "Each card rotates continuously about its own foot and stays visible "
     "throughout."),

    ("Which direction does each card fall?",
     ["Both fall the same way", "They fall outward, away from each other",
      "They fall inward, toward each other", "They fall straight down without "
      "rotating"],
     "B",
     "Each card was leaning inward against the other. With the apex reaction "
     "gone, each continues past vertical in the direction it already leaned, "
     "which is outward."),

    ("What does the simultaneous collapse reveal about the structure?",
     ["One card was load-bearing and the other decorative",
      "The two cards were mutually dependent, each the other's support",
      "The cards were attached to each other",
      "The ground gave way beneath them"],
     "B",
     "Simultaneous failure of both is the signature of mutual support: remove "
     "either and the other has nothing to lean on."),

    ("If a third card had been laid flat across the apex, what would most likely "
     "have happened?",
     ["The pair would have collapsed sooner from the extra weight",
      "The added downward load would press the feet outward harder, but a "
      "correctly placed card also ties the apex and can make the pair steadier",
      "Nothing would change at all",
      "The cards would have risen"],
     "B",
     "A capping card both adds vertical load and constrains the apex; this is "
     "why real card houses are built in tiers rather than as a single A-frame."),

    ("Can you tell from the frames what actually triggered the collapse?",
     ["Yes, a visible push", "Yes, the ground moved",
      "No; the frames show the failure but not its cause",
      "Yes, the cards became heavier"],
     "C",
     "Nothing visible touches the cards. The trigger - a slip, a draught, a "
     "vibration - is not observable in the sequence."),

    ("Why are card houses so sensitive compared with ordinary stacked blocks?",
     ["Cards are made of paper",
      "Their support depends on friction and on leaning contacts that carry no "
      "redundancy, so a single slip removes support from several members at once",
      "Cards are too light to stay still",
      "Cards have no shadows"],
     "B",
     "Each element is held by contacts that are themselves held by other "
     "elements; the structure has no redundant load path, so a local failure "
     "propagates immediately."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
