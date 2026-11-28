"""scene65_fixed.py - reproduces the released ShadowBench images of scene 65.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene65.py with the library of that time.
`scene65.py` has changed since, and its render differs from the release by
9.6/255 on average at worst. This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene65.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
"""
Scene 065 - Bottom-Heavy: Stable Equilibrium
============================================
A wide cone with its mass low down is knocked off vertical. It rocks, the rocking
dies away, and it settles back upright.

Physics: this is the exact counterpart of scene 64, and the same inequality
decides it the other way. With a wide base and a low centre of mass the critical
angle is large:

    th_crit = atan( (base_radius) / com_height ) = atan(1.3 / 0.85) = 56.8 deg

Tilt it less than that and the centre of mass stays inside the base, so gravity
produces a RESTORING torque rather than a toppling one - the definition of
stable equilibrium (C6). Tilt it beyond, as C7 asks at 90 degrees, and the same
torque flips sign and it would stay down.

The rocking is a damped oscillation about upright,

    th(t) = th0 * exp(-b*t) * cos(w*t)

so the amplitude decreases monotonically (C3) and the cone ends where it began.
Energy leaves through the contact each time it rocks; without that loss it would
oscillate forever.

Run: blender --background --python scene65.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_common as sb

SCENE_ID = "065"
SCENE_NAME = "Scene_065_BottomHeavyStability"

# --- Geometry -----------------------------------------------------------------
BASE_R = 1.3
HEIGHT = 2.6
COM_H = HEIGHT * 0.33     # a solid cone's centre of mass sits a quarter up,
                          # kept low here by the wide base
TH_CRIT = math.atan2(BASE_R, COM_H)

THETA0 = math.radians(26.0)      # initial knock, well inside th_crit
DAMPING = 1.15                   # 1/s
FREQ = 4.2                       # rad/s

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def rock(t):
    """Damped oscillation about upright: a linearised rocking model."""
    return THETA0 * math.exp(-DAMPING * t) * math.cos(FREQ * t)


def body_state(frame):
    th = rock(sb.t_of(frame))
    # Rocks about whichever base rim is down, so the contact edge is the pivot.
    pivot = (math.copysign(BASE_R, th), 0.0, 0.0)
    centre = sb.rotate_about(pivot, (0.0, 0.0, COM_H), th, axis='Y')
    return centre, (0.0, th, 0.0)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    bpy.ops.mesh.primitive_cone_add(radius1=BASE_R, radius2=0.0, depth=HEIGHT,
                                    vertices=48, location=(0, 0, 0))
    cone = bpy.context.active_object
    cone.name = "Cone"
    # Shift the mesh so the object origin sits at the centre of mass, which is
    # what body_state rotates about.
    for v in cone.data.vertices:
        v.co.z += HEIGHT / 2.0 - COM_H
    cone.data.materials.append(sb.material("Cone_mat", sb.PRIMARY, 0.5))

    # Upright reference, so "returns to upright" is checkable per frame.
    sb.cube("PlumbRef", (0.06, 0.06, HEIGHT + 0.6),
            (-2.6, 0.0, (HEIGHT + 0.6) / 2.0), sb.THIRD)

    for f in ALL_FRAMES:
        loc, rot = body_state(f)
        cone.location = loc
        cone.rotation_euler = rot
        cone.keyframe_insert(data_path="location", frame=f)
        cone.keyframe_insert(data_path="rotation_euler", frame=f)
    sb.linearize(cone)

    sb.add_camera((0.0, -10.0, 3.4), (0.0, 0.0, 1.2), lens=40.0)

    return {"Cone": cone}


VQA = {'meta_info': {'scene_id': '065', 'title': 'Bottom-Heavy: Stable Equilibrium'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Does the cone tip over completely onto its side?',
                    'answer': 'No, it returns to upright.',
                    'rationale': 'The center of mass generates a restoring torque when '
                                 'tilted.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'What happens immediately after the simulation starts?',
                    'answer': 'The cone rocks back and forth.',
                    'rationale': 'It starts with a tilt and oscillates to regain '
                                 'equilibrium.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'Does the rocking motion increase or decrease over time?',
                    'answer': 'Decrease.',
                    'rationale': 'Damping and friction dissipate energy until it stops.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Is the object a pyramid or a cone?',
                    'answer': 'Cone.',
                    'rationale': 'It has a circular base.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Does the cone slide across the floor?',
                    'answer': 'Minimally, mostly rotation.',
                    'rationale': 'Friction is sufficient to act as a pivot for the '
                                 'rocking.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'Why is this object stable?',
                    'answer': 'Low center of mass and wide base.',
                    'rationale': 'The vertical projection of the CoM stays within the base '
                                 'area even when tilted.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If we tilted it 90 degrees, would it return to upright?',
                    'answer': 'No.',
                    'rationale': 'At 90 degrees, the CoM would likely be outside the base '
                                 'pivot point, causing it to lay flat.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Is the cone hollow?',
                    'answer': 'No evidence suggests it is hollow; movement suggests '
                              'uniform density.',
                    'rationale': 'Standard rigid body behavior.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What is the opposite of this stability state?',
                    'answer': 'Unstable equilibrium (like balancing on the tip).',
                    'rationale': 'Physics terminology contrast.',
                    'capability_source': 'C9. World Knowledge Grounding',
                    'capability': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    amps = [abs(rock(sb.t_of(f))) for f in ALL_FRAMES]
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "Bottom-Heavy: Stable Equilibrium",
            "primary_object": "Cone",
            "shape": "cone",
            "base_radius_m": BASE_R,
            "height_m": HEIGHT,
            "com_height_m": round(COM_H, 4),
            "critical_angle_deg": round(math.degrees(TH_CRIT), 3),
            "initial_tilt_deg": round(math.degrees(THETA0), 3),
            "within_critical_angle": bool(THETA0 < TH_CRIT),
            "damping_per_s": DAMPING,
            "rocking_decays": True,
            "final_tilt_deg": round(math.degrees(rock(sb.t_of(END_FRAME))), 4),
            "returns_upright": bool(amps[-1] < math.radians(1.0)),
            "equilibrium_type": "stable",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
