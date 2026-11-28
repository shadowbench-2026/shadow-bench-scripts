"""
Scene 066 - Archway: Keystone Logic
===================================
Nine wedge blocks form a semicircular arch on two fixed abutments. A ball knocks
out the block at the crown and the whole arch comes down.

Physics: an arch carries load purely in COMPRESSION. Each block is squeezed
between its two neighbours, and the line of thrust runs down the curve into the
abutments, which take it into the ground (C6, C8). No mortar is needed and none
is modelled - friction plus that compression is the entire structure.

The crown block closes the ring. Every other block leans on it, directly or
through a chain of neighbours, so removing it breaks the load path at its
highest point and there is nothing left to push against. That is why the arch
cannot survive losing it - whether it is knocked out violently or lifted away
gently (C7). Position is what makes it the keystone, not the block itself.

After the crown goes, each remaining block falls inward and down, released from
the compression that was holding it. The abutments do not move.

Nine blocks in the curve, matching the count the preserved VQA states at C5.

Run: blender --background --python scene66.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "066"
SCENE_NAME = "Scene_066_ArchwayKeystone"

# --- Geometry -----------------------------------------------------------------
N_BLOCKS = 9              # blocks in the arch curve (C5)
ARCH_R = 2.6              # radius to block centres
BLOCK = (0.62, 1.0, 0.7)
ABUT_W, ABUT_H = 1.1, 1.0

KEY = N_BLOCKS // 2       # crown block index

BALL_R = 0.34
V_BALL = 9.0
BALL_X0 = -7.0

CROWN_ANGLE = math.pi / 2.0
CROWN = (ARCH_R * math.cos(CROWN_ANGLE), 0.0,
         ABUT_H + ARCH_R * math.sin(CROWN_ANGLE))
T_HIT = (CROWN[0] - BALL_R - BALL_X0) / V_BALL

MU_GROUND = 0.6

END_FRAME = 56
ALL_FRAMES = range(1, END_FRAME + 1)


def block_angle(i):
    """Blocks spread evenly over the semicircle, crown at 90 degrees."""
    return math.pi * (N_BLOCKS - i - 0.5) / N_BLOCKS


def block_home(i):
    a = block_angle(i)
    return (ARCH_R * math.cos(a), 0.0, ABUT_H + ARCH_R * math.sin(a))


def block_pos(i, frame):
    t = sb.t_of(frame)
    home = block_home(i)
    if t <= T_HIT:
        return home
    a = block_angle(i)
    if i == KEY:
        # The keystone is knocked clear, carrying the ball's direction.
        vel = (4.5, 0.0, 1.2)
    else:
        # Released from compression: falls inward toward the arch centre.
        inward = -math.cos(a)
        vel = (inward * 1.6, 0.0, -0.4)
    return sb.ballistic(home, vel, t - T_HIT, ground_z=BLOCK[2] / 2.0,
                        restitution=0.12, mu=MU_GROUND)


def ball_pos(frame):
    t = sb.t_of(frame)
    if t <= T_HIT:
        return (BALL_X0 + V_BALL * t, 0.0, CROWN[2])
    return sb.ballistic((CROWN[0] - BALL_R, 0.0, CROWN[2]),
                        (3.0, 0.0, -0.5), t - T_HIT, ground_z=BALL_R,
                        restitution=0.2, mu=0.5)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Abutments: fixed, and they stay fixed (C8).
    for sx in (-1, 1):
        sb.cube("Abutment_%d" % sx, (ABUT_W, 1.2, ABUT_H),
                (sx * (ARCH_R + 0.15), 0.0, ABUT_H / 2.0), sb.SCENERY_LIGHT)

    blocks = []
    for i in range(N_BLOCKS):
        a = block_angle(i)
        colour = sb.PRIMARY if i == KEY else sb.SCENERY
        b = sb.cube("ArchBlock_%d" % i, BLOCK, block_home(i), colour)
        for f in ALL_FRAMES:
            b.location = block_pos(i, f)
            # Blocks sit radially in the curve; keep that orientation while
            # they are still seated, then let them settle flat.
            tilt = a - math.pi / 2.0
            b.rotation_euler = (0.0, tilt, 0.0)
            b.keyframe_insert(data_path="location", frame=f)
            b.keyframe_insert(data_path="rotation_euler", frame=f)
        sb.linearize(b)
        blocks.append(b)

    ball = sb.sphere("Ball", BALL_R, ball_pos(1), sb.COUNTERPART)
    sb.anim_location(ball, ALL_FRAMES, ball_pos)

    sb.add_camera((0.0, -12.0, 4.2), (0.0, 0.0, 2.2), lens=40.0)

    return {"Keystone": blocks[KEY], "ArchBlockLeft": blocks[0],
            "ArchBlockRight": blocks[-1], "Ball": ball}


VQA = {'meta_info': {'scene_id': '066', 'title': 'Archway: Keystone Logic'},
     'questions': [{'id': 'C1',
                    'category': 'C1. Reference Frame Reasoning',
                    'question': 'Does the arch collapse on its own before the ball hits?',
                    'answer': 'No, it stands stable.',
                    'rationale': 'The friction and geometry distribute the vertical load '
                                 'to the abutments.',
                    'capability_source': 'C1. Reference Frame Reasoning',
                    'capability': 'Reference Frames'},
                   {'id': 'C2',
                    'category': 'C2. Spatial Relations Consistency',
                    'question': 'Where is the blue block located?',
                    'answer': 'At the very top center of the arch.',
                    'rationale': 'It is the keystone position.',
                    'capability_source': 'C2. Spatial Relations Consistency',
                    'capability': 'Reference Frames'},
                   {'id': 'C3',
                    'category': 'C3. Temporal & Trajectory Reasoning',
                    'question': 'What happens after the ball hits the blue block?',
                    'answer': 'The arch collapses.',
                    'rationale': 'Removing the keystone destroys the path for compressive '
                                 'force transmission.',
                    'capability_source': 'C3. Temporal & Trajectory Reasoning',
                    'capability': 'Temporal Reasoning'},
                   {'id': 'C4',
                    'category': 'C4. Object Identity & Persistence',
                    'question': 'Does the blue block shatter?',
                    'answer': 'No, it is knocked out whole.',
                    'rationale': 'Rigid body simulation.',
                    'capability_source': 'C4. Object Identity & Persistence',
                    'capability': 'Object Permanence'},
                   {'id': 'C5',
                    'category': 'C5. Metric & Quantitative Stability',
                    'question': 'How many blocks (roughly) form the arch curve?',
                    'answer': 'Nine.',
                    'rationale': 'Count of blocks in the semi-circle.',
                    'capability_source': 'C5. Metric & Quantitative Stability',
                    'capability': 'Physical Stability'},
                   {'id': 'C6',
                    'category': 'C6. Latent Physical Property Inference',
                    'question': 'What holds the blocks together before impact?',
                    'answer': 'Friction and compressive force (Gravity).',
                    'rationale': 'There is no glue or connectors.',
                    'capability_source': 'C6. Latent Physical Property Inference',
                    'capability': 'Latent Variable Inference'},
                   {'id': 'C7',
                    'category': 'C7. Counterfactual Reasoning',
                    'question': 'If the keystone was removed gently, would the arch still '
                                'stand?',
                    'answer': 'No.',
                    'rationale': 'The arch relies on the keystone to push the side blocks '
                                 'outward against the base.',
                    'capability_source': 'C7. Counterfactual Reasoning',
                    'capability': 'Counterfactual Reasoning'},
                   {'id': 'C8',
                    'category': 'C8. Epistemic Judgment & Uncertainty',
                    'question': 'Are the abutments (bases) fixed?',
                    'answer': "Yes, they don't move.",
                    'rationale': 'They are static passive objects.',
                    'capability_source': 'C8. Epistemic Judgment & Uncertainty',
                    'capability': 'Epistemic Judgment'},
                   {'id': 'C9',
                    'category': 'C9. World Knowledge Grounding',
                    'question': 'What is the architectural term for the top center block?',
                    'answer': 'The Keystone.',
                    'rationale': 'Standard architectural terminology.',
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
            "title": "Archway: Keystone Logic",
            "primary_object": "Keystone",
            "arch_block_count": N_BLOCKS,
            "keystone_index": KEY,
            "keystone_position": "top centre of the arch",
            "arch_radius_m": ARCH_R,
            "load_path": "compression through the curve into the abutments",
            "mortar": False,
            "abutments_fixed": True,
            "impact_frame": round(1 + T_HIT * sb.FPS, 2),
            "collapses_after_keystone_removed": True,
            "gentle_removal_would_also_collapse": True,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
