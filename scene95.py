"""
Scene 095 - The Trap Trigger                        Group 5: Causal Chains
===============================================================================
The blue ball rolls into a cage.  Crossing the threshold trips a plate, and
the orange door swings shut behind it.  The ball then rebounds off the far
wall and is contained.

Physics: a threshold trigger.  The door's motion is not caused by the ball
touching the door - the ball never touches it.  It is caused by the ball
passing a specific POSITION, at which the trip plate is depressed.  The door
then swings on a hinge, so every point of it moves on a circular arc while the
hinge line itself stays fixed.

Once shut, the ball's rebound off the far wall carries it back toward the
opening, but the door is already across it, so the ball stays inside.

NOTE: geometry and physics only - VQA questions are written in a later pass.

Run: blender --background --python scene95.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 95
SCENE_NAME = "Scene_095_TheTrapTrigger"
SCENE_TITLE = "The Trap Trigger"
GROUP = "Causal Chains (Rube Goldberg)"

BALL_R = 0.36
CAGE_X0, CAGE_X1 = 0.0, 4.6        # opening at x=0, far wall at x=4.6
CAGE_Y = 1.5
CAGE_H = 2.2
PLATE_X = 0.9                      # the trip position

START = (-6.4, 0.0, BALL_R)
DEEP = (3.6, 0.0, BALL_R)
REST = (2.0, 0.0, BALL_R)

ROLL_START = 4
TRIP = 16
DOOR_SHUT = 24
HIT_WALL = 26
END_FRAME = 44

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        # Cage: far wall plus two sides, open at x=0 until the door shuts.
        {"name": "CageBack", "shape": "cube", "size": (0.2, 2 * CAGE_Y, CAGE_H),
         "pos": (CAGE_X1, 0.0, CAGE_H / 2.0), "role": "scenery"},
        {"name": "CageNear", "shape": "cube", "size": (CAGE_X1, 0.18, CAGE_H),
         "pos": (CAGE_X1 / 2.0, -CAGE_Y, CAGE_H / 2.0), "role": "scenery_light"},
        {"name": "CageFar", "shape": "cube", "size": (CAGE_X1, 0.18, CAGE_H),
         "pos": (CAGE_X1 / 2.0, CAGE_Y, CAGE_H / 2.0), "role": "scenery_light"},
        # The trip plate: depressed as the ball crosses it.
        {"name": "TripPlate", "shape": "cube", "size": (0.7, 1.8, 0.12),
         "pos": (PLATE_X, 0.0, 0.06), "role": "scenery",
         "segments": [
             {"kind": "hold", "start": 1, "end": TRIP,
              "from": (PLATE_X, 0.0, 0.06)},
             {"kind": "decel", "start": TRIP, "end": TRIP + 3,
              "from": (PLATE_X, 0.0, 0.06), "to": (PLATE_X, 0.0, 0.02)},
             {"kind": "hold", "start": TRIP + 3, "end": END_FRAME,
              "from": (PLATE_X, 0.0, 0.02)}]},
        # The primary: in, off the back wall, then contained.
        {"name": "Ball", "shape": "sphere", "size": BALL_R, "pos": START,
         "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": ROLL_START, "from": START},
             {"kind": "linear", "start": ROLL_START, "end": HIT_WALL,
              "from": START, "to": DEEP},
             # Rebound back toward the opening, which is now blocked.
             {"kind": "decel", "start": HIT_WALL, "end": 38,
              "from": DEEP, "to": REST},
             {"kind": "hold", "start": 38, "end": END_FRAME, "from": REST}]},
    ],
    "pivots": [
        # The orange door: hinged at the near side of the opening, so every
        # point sweeps an arc while the hinge line stays put.
        {"name": "DoorHinge", "pos": (CAGE_X0, -CAGE_Y, 0.0),
         "swing": {"start": TRIP, "end": DOOR_SHUT,
                   "a0": -math.pi / 2.0, "a1": 0.0, "axis": "z", "smooth": False},
         "bodies": [{"name": "Door", "shape": "cube",
                     "size": (0.16, 2 * CAGE_Y, CAGE_H),
                     "local": (0.0, CAGE_Y, CAGE_H / 2.0),
                     "role": "counterpart"}]},
    ],
    "camera": {"pos": (-0.4, -13.0, 8.0), "target": (0.4, 0.0, 0.8),
               "margin": 1.10,
               "key_points": [START, (CAGE_X1 + 1.0, 0.0, CAGE_H),
                              (CAGE_X0, 0.0, CAGE_H), (0.0, -CAGE_Y - 1.0, 0.0),
                              sb.shadow_point((CAGE_X1, 0.0, CAGE_H)),
                              sb.shadow_point((CAGE_X0, 0.0, CAGE_H))]},
    "frame_notes": {
        "t0": "Blue ball outside; the cage door stands open",
        "t1": "Ball crossing the trip plate just inside the opening",
        "t2": "Door swinging shut behind the ball as it runs toward the back wall",
        "t3": "Door closed; the ball has rebounded and is contained inside"},
    "meta": {"primary_object": "Ball", "counterpart_object": "Door",
             "trigger": "position, not contact with the door",
             "trip_x": PLATE_X, "trip_frame": TRIP, "shut_frame": DOOR_SHUT,
             "door_motion": "rotation about a fixed hinge line",
             "chain": ["ball enters", "trip plate depressed", "door swings shut",
                       "ball rebounds", "ball contained"]},
}


def main():
    arch.run(dict(SPEC))


if __name__ == "__main__":
    main()
