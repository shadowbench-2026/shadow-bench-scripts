"""scene27_fixed.py - reproduces the released ShadowBench images of scene 27.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene27.py with the library of that time.
`scene27.py` has changed since, and its render differs from the release by
2.3/255 on average at worst. This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene27.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
"""
Scene 027 - The Pendulum
========================
A bob on a rigid string is released from 65 degrees, swings down through its
lowest point and knocks over a pillar.

Physics: the bob is solved as a TRUE large-angle pendulum,

    th'' = -(g/L) sin(th)

not the small-angle th'' = -(g/L) th. At 65 degrees the small-angle form is
about 8% fast, which would put the impact on the wrong frame. sb.pendulum_angle
integrates the real equation with fixed-step RK4.

Speed comes from energy conservation, so it peaks exactly at the bottom of the
arc - which is where the pillar is placed, and which is what Q2 asks:

    v(th) = sqrt( 2*g*L*(cos th - cos th0) )   ->  max at th = 0

The impact transfers angular momentum to the pillar, which then topples as a
uniform rod hinged at its base edge, th'' = (3g/2H) sin(th). The bob rebounds
with a reduced swing rather than stopping dead.

Run: blender --background --python scene27.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_common as sb

SCENE_ID = "027"
SCENE_NAME = "Scene_027_ThePendulum"

# --- Physics parameters -------------------------------------------------------
L_STRING = 4.0
THETA0 = math.radians(65.0)
BOB_R = 0.42
PIVOT_Z = 5.2
PIVOT = (0.0, 0.0, PIVOT_Z)

PILLAR_W = 0.55
PILLAR_H = 2.4
BOB_REBOUND = 0.35        # fraction of angular speed retained
PILLAR_KICK = 2.2         # rad/s imparted to the pillar at impact

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)

BOB_BOTTOM_Z = PIVOT_Z - L_STRING


def _find_impact():
    """First time the bob reaches the bottom of its arc (th crosses 0)."""
    step = 1.0 / (sb.FPS * 8)
    t = step
    while t < 4.0:
        th, _ = sb.pendulum_angle(L_STRING, THETA0, t)
        if th <= 0.0:
            return t
        t += step
    return 1.0


T_IMPACT = _find_impact()
_, W_IMPACT = sb.pendulum_angle(L_STRING, THETA0, T_IMPACT)
V_IMPACT = abs(W_IMPACT) * L_STRING


def bob_angle(t):
    if t <= T_IMPACT:
        return sb.pendulum_angle(L_STRING, THETA0, t)[0]
    # Rebound: restart the pendulum from the bottom with reversed, reduced w.
    th, _ = sb.pendulum_angle(L_STRING, 0.0, t - T_IMPACT,
                              omega0=-BOB_REBOUND * W_IMPACT)
    return th


def bob_pos(frame):
    th = bob_angle(sb.t_of(frame))
    return (PIVOT[0] + L_STRING * math.sin(th), 0.0,
            PIVOT_Z - L_STRING * math.cos(th))


def pillar_angle(t):
    if t <= T_IMPACT:
        return 0.0
    th, _ = sb.integrate(
        lambda _t, y: (y[1], (3.0 * sb.G / (2.0 * PILLAR_H)) * math.sin(y[0])),
        (0.02, PILLAR_KICK), t - T_IMPACT)
    return min(th, math.pi / 2.0)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Gantry holding the pivot - scenery.
    sb.cube("GantryPost", (0.3, 0.3, PIVOT_Z), (-3.4, 0.0, PIVOT_Z / 2.0),
            sb.SCENERY)
    sb.cube("GantryArm", (7.0, 0.28, 0.28), (-0.1, 0.0, PIVOT_Z + 0.14),
            sb.SCENERY)

    string = sb.cylinder("String", 0.04, 1.0, (0, 0, 0), sb.SCENERY, verts=10)
    sb.anim_segment(string, ALL_FRAMES, lambda f: PIVOT, bob_pos,
                    unit_length=1.0)

    bob = sb.sphere("Bob", BOB_R, bob_pos(1), sb.PRIMARY)
    sb.anim_location(bob, ALL_FRAMES, bob_pos)

    # Pillar: hinged at its downstream base edge so the bob knocks it over.
    base_x = BOB_R + PILLAR_W / 2.0
    hinge = (base_x + PILLAR_W / 2.0, 0.0, 0.0)
    pillar = sb.cube("Pillar", (PILLAR_W, PILLAR_W, PILLAR_H),
                     (base_x, 0.0, PILLAR_H / 2.0), sb.COUNTERPART)
    for f in ALL_FRAMES:
        th = pillar_angle(sb.t_of(f))
        pillar.location = sb.rotate_about(hinge, (base_x, 0.0, PILLAR_H / 2.0),
                                          th, axis='Y')
        pillar.rotation_euler = (0.0, th, 0.0)
        pillar.keyframe_insert(data_path="location", frame=f)
        pillar.keyframe_insert(data_path="rotation_euler", frame=f)
    sb.linearize(pillar)

    sb.add_camera((0.5, -14.0, 5.0), (0.3, 0.0, 2.4), lens=40.0)

    return {"Bob": bob, "Pillar": pillar}


VQA = {'meta_info': {'scene_id': '027',
                   'category': 'Circular Motion & Gravity',
                   'title': 'The Pendulum',
                   'setup': 'A blue bob on a string swings down to hit an orange pillar.',
                   'physics_principle': 'Pendulum Motion / Energy Conversion'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the string vanished, where would the ball go?',
                    'answer': 'Straight down.',
                    'rationale': 'Without tension, it falls vertically due to gravity.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'When is the ball fastest?',
                    'answer': 'At the lowest point (impact).',
                    'rationale': 'Max PE -> Max KE conversion.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the string elastic?',
                    'answer': 'No.',
                    'rationale': 'It maintains a fixed radius.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the target fall?',
                    'answer': 'Yes.',
                    'rationale': 'Impact momentum knocks it over.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Is the string always visible?',
                    'answer': 'Yes.',
                    'rationale': 'It connects the pivot and bob throughout.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'What is the path shape?',
                    'answer': 'Circular arc.',
                    'rationale': 'Constrained by the pivot.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Is air resistance significant?',
                    'answer': 'No.',
                    'rationale': 'Motion is smooth and high-energy.',
                    'capability_source': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    small_angle_quarter = 0.5 * math.pi * math.sqrt(L_STRING / sb.G)
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "The Pendulum",
            "primary_object": "Bob",
            "string_length_m": L_STRING,
            "release_angle_deg": round(math.degrees(THETA0), 2),
            "impact_time_s": round(T_IMPACT, 4),
            "impact_frame": round(1 + T_IMPACT * sb.FPS, 2),
            "impact_speed_mps": round(V_IMPACT, 4),
            "impact_speed_from_energy_mps": round(
                math.sqrt(2 * sb.G * L_STRING * (1 - math.cos(THETA0))), 4),
            "small_angle_quarter_period_s": round(small_angle_quarter, 4),
            "note": "solved large-angle; the small-angle value is listed only for contrast",
            "string_inextensible": True,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
