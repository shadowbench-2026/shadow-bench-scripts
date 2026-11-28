"""scene26_fixed.py - reproduces the released ShadowBench images of scene 26.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene26.py with the library of that time.
`scene26.py` has changed since, and its render differs from the release by
4.0/255 on average at worst. This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene26.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
"""
Scene 026 - The Bridge
======================
A plank spans two supports. The right support is driven away; the moment it
loses contact the plank is held at one point only, with its centre of mass
overhanging to the right, so gravity puts a net clockwise torque on it and it
pivots off the left support.

Physics: while both supports touch, the centre of mass lies BETWEEN the contact
points and the plank is in static equilibrium. That is the whole stability
condition, and it fails the instant the right contact goes away.

Rotation about the left support's inner top edge, for a uniform plank:

    I_pivot = m*(L^2/12 + d^2)        d = pivot-to-centre distance
    th''    = m*g*d*cos(th) / I_pivot = g*d*cos(th) / (L^2/12 + d^2)

integrated with the fixed-step RK4 in sb_common. The cos(th) term matters: the
torque falls off as the plank swings down, so this is not constant angular
acceleration.

Run: blender --background --python scene26.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_common as sb

SCENE_ID = "026"
SCENE_NAME = "Scene_026_TheBridge"

# --- Geometry -----------------------------------------------------------------
PLANK_L = 6.0
PLANK_W = 1.6
PLANK_T = 0.3
SUP_W = 1.0
SUP_H = 2.2
SUP_LEFT_X = -2.0
SUP_RIGHT_X0 = 2.0
V_SUPPORT = 2.2           # the right support is driven out at this speed

PLANK_Z = SUP_H + PLANK_T / 2.0
PIVOT = (SUP_LEFT_X + SUP_W / 2.0, 0.0, SUP_H)   # inner top edge of left support
D_PIVOT = 0.0 - PIVOT[0]                          # centre of mass overhang

# Contact is lost once the support's near face clears the plank's right end.
_PLANK_RIGHT = PLANK_L / 2.0
T_RELEASE = ((_PLANK_RIGHT + SUP_W / 2.0) - SUP_RIGHT_X0) / V_SUPPORT

# Stop when the plank's far end reaches the ground.
_MAX_ANGLE = math.asin(min(1.0, SUP_H / (PLANK_L / 2.0 + D_PIVOT)))

END_FRAME = 56
ALL_FRAMES = range(1, END_FRAME + 1)


def plank_angle(t):
    if t <= T_RELEASE:
        return 0.0
    th, _ = sb.integrate(
        lambda _t, y: (y[1],
                       sb.G * D_PIVOT * math.cos(y[0]) /
                       (PLANK_L ** 2 / 12.0 + D_PIVOT ** 2)),
        (0.0, 0.0), t - T_RELEASE)
    return min(th, _MAX_ANGLE)


def plank_state(frame):
    th = plank_angle(sb.t_of(frame))
    centre = sb.rotate_about(PIVOT, (0.0, 0.0, PLANK_Z), th, axis='Y')
    return centre, (0.0, th, 0.0)


def support_x(frame):
    return SUP_RIGHT_X0 + V_SUPPORT * sb.t_of(frame)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Supports are scenery - the questions are about the plank, not about them.
    sb.cube("SupportLeft", (SUP_W, PLANK_W + 0.4, SUP_H),
            (SUP_LEFT_X, 0.0, SUP_H / 2.0), sb.SCENERY)
    right = sb.cube("SupportRight", (SUP_W, PLANK_W + 0.4, SUP_H),
                    (SUP_RIGHT_X0, 0.0, SUP_H / 2.0), sb.SCENERY_LIGHT)
    sb.anim_location(right, ALL_FRAMES,
                     lambda f: (support_x(f), 0.0, SUP_H / 2.0))

    plank = sb.cube("Plank", (PLANK_L, PLANK_W, PLANK_T),
                    (0.0, 0.0, PLANK_Z), sb.PRIMARY)
    for f in ALL_FRAMES:
        loc, rot = plank_state(f)
        plank.location = loc
        plank.rotation_euler = rot
        plank.keyframe_insert(data_path="location", frame=f)
        plank.keyframe_insert(data_path="rotation_euler", frame=f)
    sb.linearize(plank)

    sb.add_camera((0.0, -14.0, 6.5), (0.5, 0.0, 1.3), lens=40.0)

    return {"Plank": plank, "SupportRight": right}


VQA = {'meta_info': {'scene_id': '026',
                   'category': 'Equilibrium & Stability',
                   'title': 'The Bridge',
                   'setup': 'A blue plank rests on two gray supports. The right support '
                            'moves away.',
                   'physics_principle': 'Static vs Dynamic Stability / Torque'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the left support moved instead, which way would the '
                                'plank fall?',
                    'answer': 'To the left (counter-clockwise).',
                    'rationale': 'The torque would be unbalanced on the left side.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'When does the bridge start to fall?',
                    'answer': 'When the right support passes the center of mass (or clears '
                              'the edge).',
                    'rationale': 'As soon as the support is gone, gravity exerts a net '
                                 'torque.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the plank attached to the left support?',
                    'answer': 'No.',
                    'rationale': 'It slides/pivots and eventually falls off completely; no '
                                 'hinge is visible.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Is the bridge stable initially?',
                    'answer': 'Yes.',
                    'rationale': 'Its center of mass is supported on both sides.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the plank break?',
                    'answer': 'No.',
                    'rationale': 'It falls as a rigid body.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'What is the pivot point during the fall?',
                    'answer': 'The edge of the Left Support.',
                    'rationale': 'It rotates around the remaining contact point.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Why does it fall clockwise?',
                    'answer': 'The center of mass is to the right of the pivot point.',
                    'rationale': 'With the right support gone, the weight creates a '
                                 'clockwise torque.',
                    'capability_source': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "The Bridge",
            "primary_object": "Plank",
            "plank_length_m": PLANK_L,
            "pivot_x_m": round(PIVOT[0], 4),
            "centre_of_mass_x_m": 0.0,
            "com_overhang_m": round(D_PIVOT, 4),
            "fall_direction": "clockwise (COM lies right of the pivot)",
            "support_release_frame": round(1 + T_RELEASE * sb.FPS, 2),
            "initially_stable": True,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
