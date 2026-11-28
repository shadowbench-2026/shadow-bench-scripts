"""
Scene 063 - The Lean: Ladder Slip
=================================
A ladder leans against a wall on a floor with too little friction to hold it.
The foot slides out, the top slides down, and it comes down faster and faster.

Physics: with both contacts frictionless the ladder has ONE degree of freedom -
its angle to the floor - because the two ends are pinned to the wall and the
floor. That constraint has a neat consequence: the centre of mass stays exactly
L/2 from the corner, so it travels on a circular arc, and energy conservation
gives the rate in closed form.

    (1/2)*I_com*w^2 + (1/2)*m*v_com^2 = m*g*(L/2)*(sin th0 - sin th)
    with I_com = m*L^2/12 and v_com = (L/2)*|th'|

        th' = -sqrt( 6*g*(sin th0 - sin th) / L )

Exact, not a stand-in. It also answers C3 directly: the right-hand side grows as
th falls, so the ladder accelerates all the way down. The base distance is
L*cos(th), which increases as th shrinks - the foot moves AWAY from the wall
(C1) while the top drops (C2).

At th = th0 the rate is exactly zero, an unstable equilibrium, so the integration
starts a hair below it. With real floor friction the ladder would simply stand
(C7).

Run: blender --background --python scene63.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "063"
SCENE_NAME = "Scene_063_LadderFrictionLean"

# --- Physics parameters -------------------------------------------------------
L = 6.0
THETA0 = math.radians(68.0)
SEED = math.radians(1.2)          # breaks the unstable equilibrium
RAIL_T = 0.16
RUNGS = 7

WALL_X = 0.0
WALL_T = 0.4
WALL_H = 6.4

END_FRAME = 34    # sized to the fall itself; it is over by ~1.4 s
ALL_FRAMES = range(1, END_FRAME + 1)


def theta(t):
    """Frictionless ladder: exact first-order rate from energy conservation."""
    def deriv(_t, y):
        th = y[0]
        drop = math.sin(THETA0) - math.sin(th)
        return (-math.sqrt(max(0.0, 6.0 * sb.G * drop / L)),)
    th = sb.integrate(deriv, (THETA0 - SEED,), t)[0]
    return max(th, 0.02)


def ends(frame):
    th = theta(sb.t_of(frame))
    top = (WALL_X, 0.0, L * math.sin(th))
    base = (WALL_X + L * math.cos(th), 0.0, 0.0)
    return top, base


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    sb.cube("Wall", (WALL_T, 5.0, WALL_H),
            (WALL_X - WALL_T / 2.0, 0.0, WALL_H / 2.0), sb.SCENERY)

    # The ladder: one rigid body. Rails and rungs are parented to a rig so it
    # cannot come apart (C4).
    bpy.ops.object.empty_add(location=(0, 0, 0))
    rig = bpy.context.active_object
    rig.name = "LadderRig"

    for sy in (-0.45, 0.45):
        rail = sb.cube("Rail_%d" % int(sy * 100), (L, RAIL_T, RAIL_T),
                       (L / 2.0, sy, 0.0), sb.PRIMARY)
        rail.parent = rig
    for i in range(1, RUNGS + 1):
        rung = sb.cube("Rung_%d" % i, (RAIL_T * 0.8, 0.9, RAIL_T * 0.8),
                       (L * i / (RUNGS + 1.0), 0.0, 0.0), sb.PRIMARY_ALT)
        rung.parent = rig

    # The rig is authored along +X from its origin. To lay it from the foot up
    # to the wall the local +X must map to (-cos th, 0, +sin th), and a Y
    # rotation sends (1,0,0) -> (cos a, 0, -sin a). That needs a = pi + th.
    # Using pi - th instead flips the vertical component and buries the ladder
    # in the floor - which the position-only checks happily passed, because the
    # tracked point is the foot and the foot was still correct.
    for f in ALL_FRAMES:
        top, base = ends(f)
        rig.location = base
        rig.rotation_euler = (0.0, math.pi + theta(sb.t_of(f)), 0.0)
        rig.keyframe_insert(data_path="location", frame=f)
        rig.keyframe_insert(data_path="rotation_euler", frame=f)
    sb.linearize(rig)

    sb.add_camera((3.4, -12.0, 4.2), (2.8, 0.0, 2.0), lens=42.0)

    return {"Ladder": rig}


VQA = {'meta_info': {'scene_id': '063', 'title': 'The Lean: Ladder Slip'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Which direction does the base of the ladder move?',
                    'answer': 'Away from the wall (backward).',
                    'rationale': 'As friction fails, the normal force pushes the base '
                                 'outward.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Does the top of the ladder go up or down?',
                    'answer': 'Down.',
                    'rationale': 'It slides down the wall surface.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'Does the ladder fall faster as time goes on?',
                    'answer': 'Yes.',
                    'rationale': 'Gravity accelerates the fall once static equilibrium is '
                                 'broken.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Does the ladder break into rungs?',
                    'answer': 'No, it remains one object.',
                    'rationale': 'It is a rigid body mesh.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Does the ladder slide immediately?',
                    'answer': 'Yes (or very quickly).',
                    'rationale': 'The friction coefficient is set below the critical '
                                 'threshold for this angle.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'Why did the ladder fall?',
                    'answer': 'Insufficient friction at the floor/wall.',
                    'rationale': 'The angle was too shallow for the low-friction surface '
                                 'to support the weight.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the floor was rough rubber, would it still fall?',
                    'answer': 'Likely no.',
                    'rationale': 'Higher friction would provide enough opposing force to '
                                 'maintain equilibrium.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Is the wall sticky?',
                    'answer': 'No, the top slides down easily.',
                    'rationale': 'Visual evidence of smooth sliding.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What is the safety rule regarding ladder angles?',
                    'answer': 'The 1-to-4 rule (Base should be 1 unit out for every 4 '
                              'units of height).',
                    'rationale': 'This angle ensures stability against slipping.',
                    'capability_source': 'C9. World Knowledge Grounding',
                    'capability': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    t_end = sb.t_of(END_FRAME)
    th_end = theta(t_end)
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "The Lean: Ladder Slip",
            "primary_object": "Ladder",
            "ladder_length_m": L,
            "start_angle_deg": round(math.degrees(THETA0), 3),
            "end_angle_deg": round(math.degrees(th_end), 3),
            "rate_law": "th' = -sqrt(6*g*(sin th0 - sin th)/L)",
            "base_distance_start_m": round(L * math.cos(THETA0), 4),
            "base_distance_end_m": round(L * math.cos(th_end), 4),
            "top_height_start_m": round(L * math.sin(THETA0), 4),
            "top_height_end_m": round(L * math.sin(th_end), 4),
            "base_moves_away_from_wall": True,
            "accelerates": True,
            "floor_friction": 0.0,
            "breaks_apart": False,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
