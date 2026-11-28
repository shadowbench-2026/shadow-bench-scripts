"""
Scene 067 - Tripod vs Bipod: Stability
======================================
Two otherwise identical tables stand side by side. One has three legs and stays
up; the other has two and falls over sideways.

Physics: what holds a body up is its BASE OF SUPPORT - the convex hull of its
contact points - and the dimension of that hull is decisive.

    three legs -> the hull is a TRIANGLE, an area. The centre of mass projects
                  inside it, so gravity is balanced in every direction.
    two legs   -> the hull is a LINE SEGMENT. It has no width at all
                  perpendicular to itself, so the centre of mass cannot project
                  inside it in that direction, and there is nothing to resist a
                  torque about that line.

The bipod therefore has no stable configuration to begin with (C6): it is not
pushed over, it simply has no equilibrium to hold, which is why no wind or
external force is needed (C8). It rotates about the line through its two feet -
sideways, perpendicular to them (C3) - following the rigid-body law

    th'' = (3g / 2H) * sin(th)

Add a third leg out of line with the other two and the hull becomes an area:
stable (C7). This is exactly why camera stands have three legs (C9).

Run: blender --background --python scene67.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "067"
SCENE_NAME = "Scene_067_TripodVsBipod"

# --- Geometry -----------------------------------------------------------------
TOP_R = 1.0
TOP_T = 0.16
LEG_H = 1.6
LEG_T = 0.14
LEG_R = 0.72              # leg foot radius from the table axis

BIPOD_X = -2.6            # two legs, falls
TRIPOD_X = 2.6            # three legs, stands

SEED = 0.04
K_TIP = 3.0 * sb.G / (2.0 * (LEG_H + TOP_T))
COM_H = LEG_H * 0.62

# A falling round table comes to rest on the RIM of its top, not flat at 90 deg.
# The lowest point of the tilted top is (H*cos th - R*sin th); setting that to
# zero gives the resting angle. Clamping at 90 deg instead drove the top half
# way through the floor.
TOP_CENTRE_H = LEG_H + TOP_T / 2.0
REST_TILT = math.atan2(TOP_CENTRE_H, TOP_R)

END_FRAME = 56
ALL_FRAMES = range(1, END_FRAME + 1)

# The bipod's two feet lie along X, so it topples about that line: sideways,
# in +Y. Rotating about the world X axis is what that means here.


def tip_angle(t):
    th, _ = sb.integrate(
        lambda _t, y: (y[1], K_TIP * math.sin(y[0])), (SEED, 0.0), t)
    return min(th, REST_TILT)


def table(name, x, leg_angles, colour, dark, animate):
    """A round top on `leg_angles` legs, rigged so it moves as one body."""
    bpy.ops.object.empty_add(location=(x, 0.0, 0.0))
    rig = bpy.context.active_object
    rig.name = name + "Rig"

    top = sb.cylinder(name, TOP_R, TOP_T, (0.0, 0.0, LEG_H + TOP_T / 2.0),
                      colour, verts=36)
    top.parent = rig
    for i, a in enumerate(leg_angles):
        leg = sb.cube("%s_Leg_%d" % (name, i), (LEG_T, LEG_T, LEG_H),
                      (LEG_R * math.cos(a), LEG_R * math.sin(a), LEG_H / 2.0),
                      dark)
        leg.parent = rig

    if animate:
        # The rig origin sits on the floor midway between the two feet, so it
        # already lies ON the line the bipod topples about. A plain X rotation
        # of the rig is therefore exactly rotation about that line - no
        # translation is needed, and adding one would slide the feet.
        rig.location = (x, 0.0, 0.0)
        sb.anim_rotation(rig, ALL_FRAMES,
                         lambda f: (tip_angle(sb.t_of(f)), 0.0, 0.0))
        rig.location = (x, 0.0, 0.0)
    else:
        rig.location = (x, 0.0, 0.0)
    return rig, top


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Bipod: both feet on the X axis, so the base of support is a line.
    bipod_rig, bipod_top = table("Bipod", BIPOD_X, (0.0, math.pi),
                                 sb.PRIMARY, sb.PRIMARY_ALT, animate=True)

    # Tripod: three feet at 120 degrees, so the base of support is a triangle.
    tripod_rig, tripod_top = table(
        "Tripod", TRIPOD_X,
        (math.pi / 2.0, math.pi / 2.0 + 2.0 * math.pi / 3.0,
         math.pi / 2.0 + 4.0 * math.pi / 3.0),
        sb.COUNTERPART, sb.COUNTERPART_DARK, animate=False)

    sb.add_camera((0.0, -12.0, 5.0), (0.0, 0.0, 1.2), lens=40.0)

    return {"BipodTop": bipod_top, "TripodTop": tripod_top}


VQA = {'meta_info': {'scene_id': '067', 'title': 'Tripod vs Bipod: Stability'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Which table falls over?',
                    'answer': 'The blue table (2 legs).',
                    'rationale': 'It lacks a 2D base of support.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Does the orange table move significantly?',
                    'answer': 'No, it remains standing.',
                    'rationale': 'Three legs form a stable triangle base.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'Which way does the blue table fall?',
                    'answer': 'To the side (perpendicular to its legs).',
                    'rationale': 'That is the axis of instability.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Does the blue table break?',
                    'answer': 'No, it stays intact.',
                    'rationale': 'Rigid body simulation.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'How many legs does the stable table have?',
                    'answer': 'Three.',
                    'rationale': 'Visible count.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'Why is the blue table unstable?',
                    'answer': 'Its base of support is a line, not an area.',
                    'rationale': 'Geometric stability condition.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If we added a third leg to the blue table, would it '
                                'stand?',
                    'answer': 'Yes.',
                    'rationale': 'It would become a tripod.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Is there wind blowing the table over?',
                    'answer': 'No, gravity acts on the existing instability.',
                    'rationale': 'The fall is consistent with gravitational torque on an '
                                 'unbalanced object.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'Why are camera stands usually tripods?',
                    'answer': 'For stability on uneven ground.',
                    'rationale': '3 points always define a plane.',
                    'capability_source': 'C9. World Knowledge Grounding',
                    'capability': 'Epistemic Judgment'}]}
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
            "title": "Tripod vs Bipod: Stability",
            "primary_object": "BipodTop",
            "bipod_legs": 2,
            "tripod_legs": 3,
            "bipod_base_of_support": "line segment (zero width)",
            "tripod_base_of_support": "triangle (an area)",
            "stable_table_leg_count": 3,
            "bipod_falls": True,
            "tripod_falls": False,
            "fall_direction": "sideways, perpendicular to the line of its legs",
            "external_force_applied": False,
            "final_bipod_tilt_deg": round(math.degrees(
                tip_angle(sb.t_of(END_FRAME))), 3),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
