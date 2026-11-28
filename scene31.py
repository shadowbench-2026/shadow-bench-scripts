"""
Scene 031 - The Pulley
======================
A heavy block and a light block hang from the two ends of a rope over a pulley.
The heavy side falls, the light side rises.

Physics: a classic Atwood machine. One inextensible rope means the two blocks
share a single speed at every instant (Q2), and the system accelerates at

    a = (m1 - m2) * g / (m1 + m2) = (5 - 2)*9.81 / 7 = 4.204 m/s^2

which is well under g - the light block's weight is being lifted out of the
heavy block's budget. The rope tension is what holds the light block up (Q4):

    T = 2*m1*m2*g / (m1 + m2) = 28.03 N

Cut the rope and the tension vanishes, so the light block simply falls (Q1).

Both rope runs are drawn as real links between the pulley and each block, and
the pulley's rotation is tied to the rope travel (phi = d / r) rather than
animated to taste.

Run: blender --background --python scene31.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "031"
SCENE_NAME = "Scene_031_ThePulley"

# --- Physics parameters -------------------------------------------------------
M_HEAVY = 5.0
M_LIGHT = 2.0
ACCEL = (M_HEAVY - M_LIGHT) * sb.G / (M_HEAVY + M_LIGHT)
TENSION = 2.0 * M_HEAVY * M_LIGHT * sb.G / (M_HEAVY + M_LIGHT)

PULLEY_Z = 6.2
PULLEY_R = 0.55
HEAVY_X = -1.15
LIGHT_X = 1.15
BLOCK = 0.8

HEAVY_Z0 = 4.0
LIGHT_Z0 = 1.0
DROP = HEAVY_Z0 - BLOCK / 2.0            # heavy block travels this far
T_LAND = math.sqrt(2.0 * DROP / ACCEL)

END_FRAME = 52
ALL_FRAMES = range(1, END_FRAME + 1)


def travel(t):
    if t >= T_LAND:
        return DROP
    return 0.5 * ACCEL * t * t


def heavy_pos(frame):
    return (HEAVY_X, 0.0, HEAVY_Z0 - travel(sb.t_of(frame)))


def light_pos(frame):
    return (LIGHT_X, 0.0, LIGHT_Z0 + travel(sb.t_of(frame)))


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Gantry and pulley - scenery.
    sb.cube("Mast", (0.32, 0.32, PULLEY_Z), (-3.2, 0.5, PULLEY_Z / 2.0),
            sb.SCENERY)
    sb.cube("Arm", (6.6, 0.3, 0.3), (0.0, 0.5, PULLEY_Z + 0.3), sb.SCENERY)

    pulley = sb.cylinder("Pulley", PULLEY_R, 0.24, (0.0, 0.0, PULLEY_Z),
                         sb.SCENERY_LIGHT, verts=40)
    pulley.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    # Rope travel and pulley rotation are the same quantity: phi = d / r.
    sb.anim_rotation(pulley, ALL_FRAMES,
                     lambda f: (math.pi / 2.0,
                                -travel(sb.t_of(f)) / PULLEY_R, 0.0))

    for name, xs, pos_fn in (("RopeHeavy", HEAVY_X, heavy_pos),
                             ("RopeLight", LIGHT_X, light_pos)):
        rope = sb.cylinder(name, 0.05, 1.0, (0, 0, 0), sb.SCENERY, verts=10)
        sb.anim_segment(rope, ALL_FRAMES,
                        lambda f, x=xs: (x, 0.0, PULLEY_Z), pos_fn,
                        unit_length=1.0)

    heavy = sb.cube("HeavyBlock", (BLOCK,) * 3, heavy_pos(1), sb.COUNTERPART)
    sb.anim_location(heavy, ALL_FRAMES, heavy_pos)

    light = sb.cube("LightBlock", (BLOCK * 0.8,) * 3, light_pos(1), sb.PRIMARY)
    sb.anim_location(light, ALL_FRAMES, light_pos)

    sb.add_camera((0.0, -14.0, 4.0), (0.0, 0.0, 3.2), lens=40.0)

    return {"LightBlock": light, "HeavyBlock": heavy}


VQA = {'meta_info': {'scene_id': '031',
                   'category': 'Mechanisms & Machines',
                   'title': 'The Pulley',
                   'setup': 'A heavy orange block pulls a light blue block up via a pulley '
                            'system.',
                   'physics_principle': 'Atwood Machine / Mechanical Advantage'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the rope was cut, what would happen to the blue block?',
                    'answer': 'It would fall down.',
                    'rationale': 'Gravity would pull it down; currently, the tension from '
                                 'the orange block pulls it up.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the blue block move up at the same speed the orange '
                                'block moves down?',
                    'answer': 'Yes.',
                    'rationale': 'They are connected by a rigid (inextensible) rope.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Which block is heavier?',
                    'answer': 'The Orange Block.',
                    'rationale': 'It pulls the system in its direction (down) against the '
                                 'weight of the blue block.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'What holds the blue block up?',
                    'answer': 'Tension in the rope.',
                    'rationale': 'The visible connection to the pulley system.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Do the blocks disappear?',
                    'answer': 'No.',
                    'rationale': 'They remain visible throughout the lift.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Which direction does the pulley rotate?',
                    'answer': 'Clockwise (from right view) / Feed towards Blue.',
                    'rationale': 'Consistent with the motion of the rope.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Is this a motor-driven lift?',
                    'answer': 'No (likely gravity-driven).',
                    'rationale': 'The motion is consistent with a counterweight system '
                                 '(Atwood machine).',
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
            "title": "The Pulley",
            "primary_object": "LightBlock",
            "mass_heavy_kg": M_HEAVY,
            "mass_light_kg": M_LIGHT,
            "acceleration_mps2": round(ACCEL, 4),
            "rope_tension_N": round(TENSION, 4),
            "speeds_equal": True,
            "rope_inextensible": True,
            "heavy_lands_frame": round(1 + T_LAND * sb.FPS, 2),
            "gravity_driven": True,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
