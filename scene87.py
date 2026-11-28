"""
Scene 087 - The Loop                                Group 5: Causal Chains
===============================================================================
The blue ball is released high on a ramp, runs down, and completes a full
vertical loop before running out along the floor.

Physics: to stay on the track at the TOP of a loop of radius r, the ball needs
enough speed that gravity alone can supply the required centripetal force:
    m v_top^2 / r  >=  m g      ->      v_top >= sqrt(g r)
Energy conservation from a release height h above the loop's top gives
    v_top^2 = 2 g h      ->      h >= r / 2
so the release point must sit at least half a loop-radius above the top of the
loop - in practice higher, to cover friction.  Here the ramp is built well
above that threshold, so the ball keeps contact all the way round.

The counter-intuitive part, and what the questions probe: at the top the ball
is upside down and still pressed against the track, because the net downward
force is what BENDS its path into the circle rather than what pulls it off.

Run: blender --background --python scene87.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb
import sb_archetypes as arch

SCENE_ID = 87
SCENE_NAME = "Scene_087_TheLoop"
SCENE_TITLE = "The Loop"
GROUP = "Causal Chains (Rube Goldberg)"

LOOP_R = 1.6
LOOP_CX = 1.2
LOOP_CZ = LOOP_R + 0.35          # centre height, so the loop bottom clears the floor
BALL_R = 0.30

RAMP_L, RAMP_W, RAMP_H = 5.6, 1.6, 4.2
RAMP_CX = -4.2
RAMP_HI_X = RAMP_CX - RAMP_L / 2.0

# Minimum release height above the loop top, from v_top^2 >= g r.
LOOP_TOP_Z = LOOP_CZ + LOOP_R
MIN_RELEASE_Z = LOOP_TOP_Z + LOOP_R / 2.0

START = (RAMP_HI_X + 0.5, 0.0, RAMP_H + BALL_R)
RAMP_BOTTOM = (RAMP_CX + RAMP_L / 2.0, 0.0, BALL_R)
LOOP_ENTRY = (LOOP_CX, 0.0, LOOP_CZ - LOOP_R)

RELEASE, AT_BOTTOM, LOOP_END, RUN_END = 4, 14, 30, 42
END_FRAME = 48

SPEC = {
    "scene_id": SCENE_ID, "scene_name": SCENE_NAME, "title": SCENE_TITLE,
    "group": GROUP, "end_frame": END_FRAME, "archetype": "chain",
    "ground_size": 90.0,
    "bodies": [
        {"name": "Ramp", "shape": "wedge", "size": (RAMP_L, RAMP_W, RAMP_H),
         "pos": (RAMP_CX, 0.0, 0.0), "role": "scenery_light", "rise_along": "-x"},
        # The loop itself: an orange torus is the body the ball is measured
        # against, and it makes the circular constraint explicit.
        {"name": "LoopTrack", "shape": "torus", "size": (LOOP_R, 0.11),
         "pos": (LOOP_CX, 0.0, LOOP_CZ), "rot": (math.pi / 2.0, 0.0, 0.0),
         "role": "counterpart"},
        {"name": "LoopPost", "shape": "cube", "size": (0.22, 0.5, LOOP_CZ),
         "pos": (LOOP_CX, 0.42, LOOP_CZ / 2.0), "role": "scenery"},
        {"name": "Ball", "shape": "sphere", "size": BALL_R, "pos": START,
         "role": "primary",
         "segments": [
             {"kind": "hold", "start": 1, "end": RELEASE, "from": START},
             # Down the ramp under gravity: distance grows as t^2.
             {"kind": "accel", "start": RELEASE, "end": AT_BOTTOM,
              "from": START, "to": RAMP_BOTTOM},
             {"kind": "linear", "start": AT_BOTTOM, "end": AT_BOTTOM + 3,
              "from": RAMP_BOTTOM, "to": LOOP_ENTRY},
             # Around the loop: angle 0 is the bottom, sweeping a full circle.
             {"kind": "swing", "start": AT_BOTTOM + 3, "end": LOOP_END,
              "pivot": (LOOP_CX, 0.0, LOOP_CZ), "radius": LOOP_R - BALL_R,
              "a0": 0.0, "a1": 2.0 * math.pi, "plane": "xz"},
             # Out along the floor, slowing under friction.
             {"kind": "decel", "start": LOOP_END, "end": RUN_END,
              "from": LOOP_ENTRY, "to": (6.4, 0.0, BALL_R)},
             {"kind": "hold", "start": RUN_END, "end": END_FRAME,
              "from": (6.4, 0.0, BALL_R)}]},
    ],
    "camera": {"pos": (0.4, -15.0, 3.4), "target": (0.4, 0.0, 2.0),
               "margin": 1.08,
               "key_points": [(RAMP_HI_X - 0.6, 0.0, RAMP_H + 0.8),
                              (7.2, 0.0, 0.0), (LOOP_CX, 0.0, LOOP_TOP_Z + 0.4),
                              sb.shadow_point((LOOP_CX, 0.0, LOOP_TOP_Z)),
                              sb.shadow_point(START)]},
    "frame_notes": {
        "t0": "Blue ball held high on the ramp, above the orange loop",
        "t1": "Ball accelerating down the ramp toward the loop entry",
        "t2": "Ball at the TOP of the loop, upside down and still on the track",
        "t3": "Ball has exited the loop and is running out along the floor"},
    "meta": {"primary_object": "Ball", "counterpart_object": "LoopTrack",
             "loop_radius_m": LOOP_R, "loop_top_z": LOOP_TOP_Z,
             "release_height_m": RAMP_H + BALL_R,
             "min_release_height_m": MIN_RELEASE_Z,
             "min_top_speed_mps": math.sqrt(sb.G * LOOP_R),
             "condition": "v_top^2 >= g*r, so release must exceed r/2 above the "
                          "loop top"},
}

QUESTIONS = [
    ("The ramp, loop and camera are all fixed. What does the ball's path show?",
     ["A camera orbit", "Genuine motion of the ball along the track",
      "The loop rotating", "Nothing determinable"],
     "B",
     "Fixed scenery and a fixed camera mean the ball's changing position is "
     "real motion."),

    ("At the top of the loop, where is the ball relative to the track?",
     ["Falling away from it, inside the loop",
      "Still in contact with it, on the inside of the track",
      "Outside the loop", "It has left the track entirely"],
     "B",
     "It stays pressed against the inside of the track, which is what keeps it "
     "on the circular path."),

    ("What is the order of events?",
     ["Loop first, then ramp, then floor",
      "Down the ramp, around the loop, then out along the floor",
      "Along the floor, then up the ramp, then the loop",
      "The ball goes round the loop twice"],
     "B",
     "The ball descends the ramp, completes one full circuit, and exits along "
     "the floor."),

    ("Is the ball running along the floor the same one released on the ramp?",
     ["Yes, the same ball", "No, it was swapped inside the loop",
      "No, the original stopped at the loop entry", "It cannot be determined"],
     "A",
     "The ball is continuously visible along one path through every stage."),

    ("Why does the ball not fall off at the top of the loop?",
     ["Something holds it up against gravity",
      "It is moving fast enough that gravity is exactly what curves its path "
      "into the circle",
      "Gravity is weaker at the top of the loop",
      "The track is sticky"],
     "B",
     "At the top the required centripetal acceleration points downward, so "
     "gravity supplies it. If the speed is high enough, gravity bends the path "
     "instead of pulling the ball away."),

    ("What can be inferred about the release height?",
     ["It could have been anywhere on the ramp",
      "It had to be high enough to give the ball the minimum speed at the top",
      "It only had to be above the loop's bottom",
      "Height does not affect the outcome"],
     "B",
     "Energy conservation ties top speed to release height. Below about half a "
     "loop-radius above the top, the ball cannot maintain contact."),

    ("If the ball had been released only slightly above the top of the loop, "
     "what would most likely have happened?",
     ["It would have completed the loop more slowly",
      "It would have lost contact near the top and fallen away from the track",
      "It would have gone round twice",
      "It would have stopped at the bottom of the loop"],
     "B",
     "Too little height means too little speed at the top, so the required "
     "centripetal force falls below the ball's weight and it leaves the track."),

    ("Can the ball's mass be determined from these frames?",
     ["Yes, from how fast it goes round",
      "Yes, from the height it needed",
      "No; the loop condition and the trajectory are both mass-independent",
      "Yes, from the depth of its shadow"],
     "C",
     "Mass cancels from both the energy equation and the centripetal condition, "
     "so nothing observable depends on it."),

    ("Why is the ball slower at the top of the loop than at the bottom?",
     ["Friction is greater at the top",
      "It has traded kinetic energy for gravitational potential energy",
      "The track is narrower at the top",
      "Gravity pushes against it only at the top"],
     "B",
     "Rising converts kinetic energy into potential energy, so speed is lowest "
     "where the ball is highest."),
]


def main():
    spec = dict(SPEC)
    spec["questions"] = arch.qs(QUESTIONS)
    arch.run(spec)


if __name__ == "__main__":
    main()
