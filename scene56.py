"""
Scene 056 - Air Hockey: Frictionless Collision
==============================================
Two pucks on a frictionless table. One is struck into the other off-centre; both
glide away afterwards and neither slows down.

Physics: with mu = 0 there is no tangential force anywhere in the scene, so
every puck holds a constant velocity except during the one instant of contact.
That is why the striker does not decelerate on its way in (C1) and why nothing
comes to rest afterwards (C3).

The collision itself is the equal-mass elastic case, resolved along the line of
centres:

    v_target  = (v . n) n
    v_striker = v - (v . n) n

so the two leave at exactly 90 degrees to each other. The striker is deflected
rather than stopped (C5), because an off-centre hit transfers only the component
along the line of centres.

Put this on concrete (C7) and a friction term would appear in every phase; the
pucks would decelerate and stop well short.

Run: blender --background --python scene56.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "056"
SCENE_NAME = "Scene_056_AirHockeyFrictionless"

# --- Physics parameters -------------------------------------------------------
PUCK_R = 0.55
PUCK_T = 0.22
SPEED = 5.0
IMPACT_B = -0.5           # target offset in -Y, so it leaves toward -Y

STRIKER_X0 = -7.0
TARGET = (0.0, IMPACT_B)

PHI = math.asin(IMPACT_B / (2.0 * PUCK_R))
NORMAL = (math.cos(PHI), math.sin(PHI))
_DX = math.sqrt(max(0.0, (2.0 * PUCK_R) ** 2 - IMPACT_B ** 2))
CONTACT_X = TARGET[0] - _DX
T_HIT = (CONTACT_X - STRIKER_X0) / SPEED

_V_DOT_N = SPEED * NORMAL[0]
V_TARGET = (_V_DOT_N * NORMAL[0], _V_DOT_N * NORMAL[1])
V_STRIKER = (SPEED - V_TARGET[0], -V_TARGET[1])

TABLE_Z = 0.12
PUCK_Z = TABLE_Z + PUCK_T / 2.0

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def striker_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (STRIKER_X0 + SPEED * t, 0.0, PUCK_Z)
    dt = t - T_HIT
    # Frictionless: constant velocity, no decay term at all.
    return (CONTACT_X + V_STRIKER[0] * dt, V_STRIKER[1] * dt, PUCK_Z)


def target_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (TARGET[0], TARGET[1], PUCK_Z)
    dt = t - T_HIT
    return (TARGET[0] + V_TARGET[0] * dt, TARGET[1] + V_TARGET[1] * dt, PUCK_Z)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    # The table: light, and raised clear of the ground so it is not coplanar.
    sb.cube("Table", (24.0, 12.0, TABLE_Z), (2.0, 0.0, TABLE_Z / 2.0),
            sb.SURFACE)
    for i, x in enumerate(range(-8, 15, 3)):
        sb.cube("Tick_%d" % i, (0.08, 11.0, 0.02), (float(x), 0.0,
                                                    TABLE_Z + 0.01), sb.SCENERY)

    striker = sb.cylinder("StrikerPuck", PUCK_R, PUCK_T, striker_pos(1),
                          sb.COUNTERPART, verts=36)
    sb.anim_location(striker, ALL_FRAMES, striker_pos)

    target = sb.cylinder("TargetPuck", PUCK_R, PUCK_T, target_pos(1),
                         sb.PRIMARY, verts=36)
    sb.anim_location(target, ALL_FRAMES, target_pos)

    sb.add_camera((1.0, -13.0, 13.0), (1.0, 0.0, 0.2), lens=38.0)

    return {"TargetPuck": target, "StrikerPuck": striker}


VQA = {'meta_info': {'scene_id': '056', 'title': 'Air Hockey: Frictionless Collision'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Does the orange puck slow down before hitting the blue '
                                'puck?',
                    'answer': 'No.',
                    'rationale': 'Zero friction and zero damping mean constant velocity '
                                 'until impact.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Where does the blue puck go after being hit?',
                    'answer': 'It moves forward and slightly to the right.',
                    'rationale': 'The orange puck hits slightly off-center to the left, '
                                 'imparting angled momentum.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'Do the pucks stop sliding after the collision?',
                    'answer': 'No, they continue gliding.',
                    'rationale': "In a frictionless environment, Newton's first law "
                                 'applies indefinitely until they hit a wall.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Are the pucks distinguishable?',
                    'answer': 'Yes, one is orange and one is blue.',
                    'rationale': 'Distinct colors identify the striker and the target.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Does the orange puck stop completely upon impact?',
                    'answer': 'No, it deflects.',
                    'rationale': 'Because the collision is not perfectly head-on (offset '
                                 'center), momentum is shared, not completely transferred.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'Why do the pucks glide so smoothly?',
                    'answer': 'The surface has zero friction (simulating an air table).',
                    'rationale': 'Lack of deceleration indicates a frictionless contact '
                                 'surface.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If this was played on concrete, what would happen?',
                    'answer': 'The pucks would slow down rapidly and likely stop short.',
                    'rationale': 'Concrete has high friction, opposing the motion.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Are the pucks magnetic?',
                    'answer': 'No visual evidence suggests magnetism.',
                    'rationale': 'Trajectories follow standard kinematic collision paths.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What real-world game does this simulate?',
                    'answer': 'Air Hockey.',
                    'rationale': 'Pucks sliding on a low-friction table with elastic '
                                 'walls.',
                    'capability_source': 'C9. World Knowledge Grounding',
                    'capability': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    dot = V_STRIKER[0] * V_TARGET[0] + V_STRIKER[1] * V_TARGET[1]
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "Air Hockey: Frictionless Collision",
            "primary_object": "TargetPuck",
            "friction": 0.0,
            "speed_in_mps": SPEED,
            "striker_v_after_mps": [round(v, 4) for v in V_STRIKER],
            "target_v_after_mps": [round(v, 4) for v in V_TARGET],
            "separation_angle_deg": round(math.degrees(math.acos(
                sb.clamp(dot / (math.hypot(*V_STRIKER) * math.hypot(*V_TARGET)),
                         -1.0, 1.0))), 3),
            "striker_stops": False,
            "pucks_keep_gliding": True,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
