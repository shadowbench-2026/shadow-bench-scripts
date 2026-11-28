"""
Scene 051 - Momentum Trap: Wedge Redirection
============================================
A ball rolls into a ramp and is thrown into the air. Its speed was horizontal
before and is mostly vertical after, without anything pushing it upward except
the slope it ran over.

Physics: the ramp is an inclined plane, and the only force it can apply is its
NORMAL force - perpendicular to its own face, which for a tilted face has an
upward component. The ball runs up the slope, losing speed to gravity along the
way, and leaves the lip along the slope direction:

    v_top = sqrt( v0^2 - 2*g*sin(th)*L )
    launch direction = (cos th, 0, sin th)

With v0 = 8 m/s up a 30 deg, 2.4 m ramp that gives 6.36 m/s at the lip, so the
vertical component is 3.18 m/s and the ball clears the ramp's own height (Q/C5).
Make the face vertical instead and sin(th) -> 0 in the launch direction: no
upward component at all, and the ball simply bounces back horizontally (C7).

Run: blender --background --python scene51.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "051"
SCENE_NAME = "Scene_051_MomentumTrapWedge"

# --- Physics parameters -------------------------------------------------------
V0 = 8.0
RAMP_DEG = 30.0
TH = math.radians(RAMP_DEG)
RAMP_L = 2.4              # along the slope
BALL_R = 0.38

RAMP_FOOT_X = 0.0
RAMP_H = RAMP_L * math.sin(TH)
RAMP_RUN = RAMP_L * math.cos(TH)
LIP = (RAMP_FOOT_X + RAMP_RUN, 0.0, RAMP_H + BALL_R)

X0 = -8.0
T_FOOT = (RAMP_FOOT_X - X0) / V0

A_SLOPE = sb.G * math.sin(TH)
V_LIP = math.sqrt(max(0.0, V0 * V0 - 2.0 * A_SLOPE * RAMP_L))
T_SLOPE = (V0 - V_LIP) / A_SLOPE
T_LIP = T_FOOT + T_SLOPE
V_LAUNCH = (V_LIP * math.cos(TH), 0.0, V_LIP * math.sin(TH))

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def ball_pos(frame):
    t = sb.t_of(frame)
    if t <= T_FOOT:
        return (X0 + V0 * t, 0.0, BALL_R)
    if t <= T_LIP:
        # Climbing the slope, decelerating at g*sin(theta).
        dt = t - T_FOOT
        s = V0 * dt - 0.5 * A_SLOPE * dt * dt
        return (RAMP_FOOT_X + s * math.cos(TH), 0.0,
                s * math.sin(TH) + BALL_R)
    return sb.ballistic(LIP, V_LAUNCH, t - T_LIP, ground_z=BALL_R,
                        restitution=0.3, mu=0.25)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # The wedge: the counterpart body the ball is redirected by.
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    wedge = bpy.context.active_object
    wedge.name = "Wedge"
    verts = wedge.data.vertices
    # Collapse the top face back to the rear edge to make a right triangle
    # prism: a true inclined plane rather than a box standing in for one.
    for v in verts:
        v.co.x = v.co.x * RAMP_RUN + RAMP_RUN / 2.0
        v.co.y = v.co.y * 2.0
        v.co.z = (v.co.z + 0.5) * RAMP_H
        if v.co.z > RAMP_H * 0.5:
            v.co.x = RAMP_RUN
    wedge.location = (RAMP_FOOT_X, 0.0, 0.0)
    wedge.data.materials.append(sb.material("Wedge_mat", sb.COUNTERPART, 0.5))

    for i, x in enumerate(range(-9, 12, 3)):
        sb.cube("Tick_%d" % i, (0.1, 0.6, 0.04), (float(x), 2.2, 0.02),
                sb.SCENERY)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.PRIMARY)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    sb.add_camera((0.0, -13.0, 5.0), (0.5, 0.0, 1.2), lens=40.0)

    return {"Ball": ball, "Wedge": wedge}


VQA = {'meta_info': {'scene_id': '051', 'title': 'Momentum Trap: Wedge Redirection'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Where is the ball located relative to the orange wedge at '
                                'the start?',
                    'answer': 'To the left.',
                    'rationale': 'Ball starts at negative X, wedge is at positive X.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Is the ball moving toward or away from the camera '
                                'initially?',
                    'answer': 'Across the field of view (left to right).',
                    'rationale': 'Movement is along the X-axis; camera is on the Y-axis.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'What happens after the ball makes contact with the orange '
                                'slope?',
                    'answer': 'It launches upward into the air.',
                    'rationale': 'Momentum is redirected by the inclined plane.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Does the ball shatter upon impact?',
                    'answer': 'No.',
                    'rationale': 'Rigid body simulation preserves mesh topology.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'Does the ball fly higher than the wedge itself?',
                    'answer': 'Yes.',
                    'rationale': 'Initial velocity provides enough energy to clear the '
                                 'obstacle height.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'What force causes the ball to move upward?',
                    'answer': 'The normal force from the wedge.',
                    'rationale': 'Contact with the slope creates a perpendicular reaction '
                                 'force.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the wedge were a vertical wall, what would the ball '
                                'do?',
                    'answer': 'Bounce horizontally backward.',
                    'rationale': 'A vertical surface has no upward slope component.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Is the ball powered by a motor?',
                    'answer': 'No, it is a projectile.',
                    'rationale': 'It follows a ballistic trajectory after release.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What simple machine is the orange object?',
                    'answer': 'An inclined plane.',
                    'rationale': 'A flat surface tilted at an angle.',
                    'capability_source': 'C9. World Knowledge Grounding',
                    'capability': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    apex = LIP[2] + V_LAUNCH[2] ** 2 / (2 * sb.G)
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "Momentum Trap: Wedge Redirection",
            "primary_object": "Ball",
            "entry_speed_mps": V0,
            "ramp_angle_deg": RAMP_DEG,
            "ramp_length_m": RAMP_L,
            "ramp_height_m": round(RAMP_H, 4),
            "speed_at_lip_mps": round(V_LIP, 4),
            "launch_velocity_mps": [round(v, 4) for v in V_LAUNCH],
            "apex_height_m": round(apex, 4),
            "clears_ramp_height": bool(apex > RAMP_H),
            "lift_source": "normal force of the inclined plane",
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
