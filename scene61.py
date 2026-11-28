"""scene61_fixed.py - reproduces the released ShadowBench images of scene 61.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene61.py with the library of that time.
`scene61.py` has changed since, and its render differs from the release by
3.7/255 on average at worst. This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene61.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
"""
Scene 061 - Center of Mass: Hanging Object
==========================================
An L-shaped object hangs from a pivot at the top of its vertical bar. It does
not hang plumb: it settles at a tilt, and swings about that tilt like a
pendulum.

Physics: a suspended body comes to rest with its CENTRE OF MASS directly below
the pivot - not with any particular edge vertical. The horizontal leg puts mass
off to one side, which moves the centre of mass off the bar's own axis:

    com_x = 0.3375 m,  com_z = -2.0625 m   (uniform bars, densities by length)
    equilibrium tilt = atan(com_x / |com_z|) = 9.29 deg

so the bar must lean that far for the centre of mass to swing under the pivot
(C1, C5, C6). Delete the leg and com_x goes to zero: it would hang plumb (C7).

Released from bar-vertical it is 9.29 deg away from equilibrium, so it swings -
as a PHYSICAL pendulum about the pivot, not a point mass:

    th'' = -(m*g*d / I_pivot) * sin(th - th_eq),   I_pivot = 27.1 kg m^2

Damping brings it to rest at the tilt rather than oscillating forever (C3).

Run: blender --background --python scene61.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_common as sb

SCENE_ID = "061"
SCENE_NAME = "Scene_061_CenterOfMassLShaped"

# --- Geometry (uniform bars; mass proportional to length) --------------------
BAR_L = 3.0               # vertical bar, hangs down from the pivot
LEG_L = 1.8               # horizontal leg, extends +X at the bottom
THICK = 0.32
PIVOT = (0.0, 0.0, 5.0)

M_BAR = BAR_L
M_LEG = LEG_L
M_TOT = M_BAR + M_LEG

COM_X = M_LEG * (LEG_L / 2.0) / M_TOT
COM_Z = (M_BAR * (-BAR_L / 2.0) + M_LEG * (-BAR_L)) / M_TOT
D_COM = math.hypot(COM_X, COM_Z)
THETA_EQ = math.atan2(COM_X, -COM_Z)

# Moment of inertia about the pivot: bar as a rod about its end, plus the leg
# via the parallel-axis theorem.
I_BAR = M_BAR * BAR_L ** 2 / 3.0
_D_LEG = math.hypot(LEG_L / 2.0, BAR_L)
I_LEG = M_LEG * LEG_L ** 2 / 12.0 + M_LEG * _D_LEG ** 2
I_PIVOT = I_BAR + I_LEG

K = M_TOT * sb.G * D_COM / I_PIVOT
DAMPING = 1.0   # sized so the swing reaches equilibrium inside the clip

END_FRAME = 72
ALL_FRAMES = range(1, END_FRAME + 1)


def tilt(t):
    """Physical pendulum about the pivot, released from bar-vertical."""
    th, _ = sb.integrate(
        lambda _t, y: (y[1], -K * math.sin(y[0] - THETA_EQ) - DAMPING * y[1]),
        (0.0, 0.0), t)
    return th


def part_state(frame, local_centre):
    th = tilt(sb.t_of(frame))
    return sb.rotate_about(PIVOT, local_centre, th, axis='Y'), (0.0, th, 0.0)


BAR_CENTRE = (PIVOT[0], 0.0, PIVOT[2] - BAR_L / 2.0)
LEG_CENTRE = (PIVOT[0] + LEG_L / 2.0, 0.0, PIVOT[2] - BAR_L + THICK / 2.0)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Gantry - scenery.
    sb.cube("GantryPost", (0.28, 0.28, PIVOT[2] + 0.4),
            (-3.0, 0.4, (PIVOT[2] + 0.4) / 2.0), sb.SCENERY)
    sb.cube("GantryArm", (6.2, 0.24, 0.24), (0.0, 0.4, PIVOT[2] + 0.3),
            sb.SCENERY)
    sb.cylinder("PivotPin", 0.1, 0.7, PIVOT, sb.SCENERY, verts=16)
    bpy.context.active_object.rotation_euler = (math.pi / 2.0, 0.0, 0.0)

    # A plumb line dropped from the pivot: the reference the tilt is read
    # against, which is what makes C1 answerable from a single frame.
    sb.cube("PlumbLine", (0.05, 0.05, BAR_L + 0.8),
            (PIVOT[0], -0.45, PIVOT[2] - (BAR_L + 0.8) / 2.0), sb.THIRD)

    bar = sb.cube("Bar", (THICK, THICK, BAR_L), BAR_CENTRE, sb.PRIMARY)
    leg = sb.cube("Leg", (LEG_L, THICK, THICK), LEG_CENTRE, sb.PRIMARY)

    for obj, centre in ((bar, BAR_CENTRE), (leg, LEG_CENTRE)):
        for f in ALL_FRAMES:
            loc, rot = part_state(f, centre)
            obj.location = loc
            obj.rotation_euler = rot
            obj.keyframe_insert(data_path="location", frame=f)
            obj.keyframe_insert(data_path="rotation_euler", frame=f)
        sb.linearize(obj)

    sb.add_camera((0.3, -11.0, 4.2), (0.3, 0.0, 3.2), lens=40.0)

    return {"Bar": bar, "Leg": leg}


VQA = {'meta_info': {'scene_id': '061', 'title': 'Center of Mass: Hanging Object'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Does the L-shaped object hang perfectly straight up and '
                                'down?',
                    'answer': 'No, it hangs at a tilted angle.',
                    'rationale': 'The horizontal leg shifts the center of mass to the '
                                 'right, causing the object to rotate until the CoM is '
                                 'below the pivot.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Which way does the bottom of the L swing when released?',
                    'answer': 'To the left.',
                    'rationale': 'Initially the CoM is to the right of the pivot; gravity '
                                 'creates a torque pulling it counter-clockwise (swinging '
                                 'left).',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'Does the object swing back and forth?',
                    'answer': 'Yes, like a pendulum.',
                    'rationale': 'It oscillates around the equilibrium point.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Does the object break apart?',
                    'answer': 'No.',
                    'rationale': 'It is a single rigid mesh.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Where is the equilibrium position?',
                    'answer': 'Where the Center of Mass is vertically aligned with the '
                              'pivot.',
                    'rationale': 'This is the state of zero net torque.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': "Why doesn't the vertical bar hang vertical?",
                    'answer': 'Because the horizontal leg adds mass to one side, shifting '
                              'the center of mass.',
                    'rationale': 'Asymmetric mass distribution.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the horizontal leg was removed, how would it hang?',
                    'answer': 'Straight down vertically.',
                    'rationale': 'The CoM would then be on the centerline of the vertical '
                                 'bar.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Is there a motor moving the object?',
                    'answer': 'No, it moves due to gravity.',
                    'rationale': 'Damped oscillation is characteristic of passive gravity '
                                 'systems.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What determines the balancing point of an object?',
                    'answer': 'Its Center of Mass (or Center of Gravity).',
                    'rationale': 'Physics definition of balance.',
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
            "title": "Center of Mass: Hanging Object",
            "primary_object": "L-shaped body",
            "bar_length_m": BAR_L,
            "leg_length_m": LEG_L,
            "com_offset_x_m": round(COM_X, 4),
            "com_depth_z_m": round(COM_Z, 4),
            "equilibrium_tilt_deg": round(math.degrees(THETA_EQ), 4),
            "hangs_plumb": False,
            "swings_toward": "-X (bottom of the L moves left)",
            "moment_of_inertia_about_pivot": round(I_PIVOT, 4),
            "damping_per_s": DAMPING,
            "final_tilt_deg": round(math.degrees(tilt(sb.t_of(END_FRAME))), 4),
            "without_leg_would_hang_plumb": True,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
