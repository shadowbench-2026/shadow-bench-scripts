"""scene64_fixed.py - reproduces the released ShadowBench images of scene 64.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene64.py with the library of that time.
`scene64.py` has changed since, and renders a different image (the block is oriented differently at the same frame).
This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene64.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
"""
Scene 064 - Top-Heavy: Inverted Pyramid
=======================================
A square pyramid stood on its point. It cannot hold: it tips and falls.

Physics: stability is a race between two lengths - how wide the base of support
is, and how high the centre of mass sits above it. The body stays up only while
the centre of mass projects inside the base, so the angle it can tolerate is

    th_crit = atan( (base/2) / com_height )

Inverted, the base is a 0.5 m square and the centre of mass of a pyramid sits a
quarter of the way up from its base - but here that quarter is measured from the
POINT, putting it high and far from a tiny footprint. th_crit works out at only
a few degrees, so any disturbance at all commits it (C6).

Past that it rotates about the base edge as a rigid body,

    th'' = (3g / 2H) * sin(th)

which starts near zero and grows with sin(th): the fall begins slowly and
accelerates (C5). It rotates rather than slides (C3) because friction at the
tiny contact patch is ample - the failure is geometric, not frictional. Stand it
on its wide face and th_crit becomes large: stable (C7).

Run: blender --background --python scene64.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_common as sb

SCENE_ID = "064"
SCENE_NAME = "Scene_064_TopHeavyInstability"

# --- Geometry -----------------------------------------------------------------
TOP_W = 2.4               # wide end, uppermost
BASE_W = 0.5              # narrow end, on the floor
HEIGHT = 2.8
SEED = 0.05               # rad, breaks the unstable equilibrium

# Centre of mass of a frustum-like solid, measured up from the narrow base.
COM_H = HEIGHT * 0.62
TH_CRIT = math.atan2(BASE_W / 2.0, COM_H)
K_TIP = 3.0 * sb.G / (2.0 * HEIGHT)

END_FRAME = 56
ALL_FRAMES = range(1, END_FRAME + 1)

PIVOT = (BASE_W / 2.0, 0.0, 0.0)     # the downhill base edge
CENTRE0 = (0.0, 0.0, COM_H)


def tip_angle(t):
    th, _ = sb.integrate(
        lambda _t, y: (y[1], K_TIP * math.sin(y[0])), (SEED, 0.0), t)
    return min(th, math.pi / 2.0)


def body_state(frame):
    th = tip_angle(sb.t_of(frame))
    return sb.rotate_about(PIVOT, CENTRE0, th, axis='Y'), (0.0, th, 0.0)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Inverted pyramid: a cube whose BOTTOM face is pulled in to a small square
    # and whose top is widened, so the solid is genuinely top-heavy rather than
    # a box standing in for one.
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    body = bpy.context.active_object
    body.name = "InvertedPyramid"
    for v in body.data.vertices:
        upper = v.co.z > 0.0
        w = TOP_W if upper else BASE_W
        v.co.x *= w
        v.co.y *= w
        v.co.z = (v.co.z + 0.5) * HEIGHT - COM_H
    body.data.materials.append(sb.material("Pyramid_mat", sb.PRIMARY, 0.5))

    for i, x in enumerate(range(-4, 5, 2)):
        sb.cube("Tick_%d" % i, (0.08, 3.0, 0.02), (float(x), 2.6, 0.01),
                sb.SCENERY)

    for f in ALL_FRAMES:
        loc, rot = body_state(f)
        body.location = loc
        body.rotation_euler = rot
        body.keyframe_insert(data_path="location", frame=f)
        body.keyframe_insert(data_path="rotation_euler", frame=f)
    sb.linearize(body)

    sb.add_camera((0.5, -11.0, 4.0), (0.8, 0.0, 1.3), lens=40.0)

    return {"InvertedPyramid": body}


VQA = {'meta_info': {'scene_id': '064', 'title': 'Top-Heavy: Inverted Pyramid'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Does the object remain standing upright?',
                    'answer': 'No, it topples over.',
                    'rationale': 'It is in a state of unstable equilibrium.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Which part of the pyramid is wider, the top or the '
                                'bottom?',
                    'answer': 'The top.',
                    'rationale': 'It is an inverted pyramid, balancing on its point.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'Does the pyramid slide or rotate as it falls?',
                    'answer': 'It rotates (tips) around the pivot point.',
                    'rationale': 'The contact point acts as a pivot while gravity pulls '
                                 'the CoM down.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Does the pyramid shatter when it hits the floor?',
                    'answer': 'No.',
                    'rationale': 'It is a solid rigid body.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Does the fall happen instantly or slowly?',
                    'answer': 'It starts slowly and accelerates.',
                    'rationale': 'Angular acceleration increases as the center of mass '
                                 'moves further from the vertical axis.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'Why is this object so unstable?',
                    'answer': 'High center of mass and small base of support.',
                    'rationale': 'The definition of top-heavy instability.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the pyramid was placed on its wide base, would it '
                                'fall?',
                    'answer': 'No.',
                    'rationale': 'That would be a state of stable equilibrium.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Is the floor slanted?',
                    'answer': 'No, it appears flat.',
                    'rationale': "The fall is due to the object's geometry, not the "
                                 'terrain.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What shape is this object?',
                    'answer': 'Inverted square pyramid.',
                    'rationale': 'Geometric classification.',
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
            "title": "Top-Heavy: Inverted Pyramid",
            "primary_object": "InvertedPyramid",
            "top_width_m": TOP_W,
            "base_width_m": BASE_W,
            "wider_end": "top",
            "height_m": HEIGHT,
            "com_height_m": round(COM_H, 4),
            "critical_angle_deg": round(math.degrees(TH_CRIT), 3),
            "topples": True,
            "motion": "rotation about the base edge, not sliding",
            "floor_level": True,
            "final_tilt_deg": round(math.degrees(
                tip_angle(sb.t_of(END_FRAME))), 3),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
