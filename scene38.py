"""
Scene 038 - The Piston
======================
A rotating crank drives a piston through a connecting rod. The piston runs in a
straight guide and knocks a block clear.

Physics: the exact slider-crank displacement, no approximation.

    x(th) = r*cos(th) + sqrt( L^2 - r^2 sin^2(th) )

The piston's speed is NOT constant even though the crank turns at a constant
rate (Q1) - it is zero at both dead centres and peaks in between, which is the
whole character of the mechanism. The connecting rod is what converts rotation
into that straight-line motion (Q4).

The block is struck while the piston is moving near its fastest, so it takes the
piston's speed at contact and then slides off under friction. Nothing connects
them, so when the crank comes back round the piston simply retreats and leaves
the block where it is (Q5).

Run: blender --background --python scene38.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "038"
SCENE_NAME = "Scene_038_ThePiston"

# --- Geometry -----------------------------------------------------------------
CRANK_R = 0.9
ROD_L = 3.2
OMEGA = 3.0
AXIS_Z = 1.5

PISTON_L = 1.0
PISTON_H = 1.0
BLOCK = 0.7
MU_BLOCK = 0.35

# Contact is arranged on the fast part of the out-stroke, not at dead centre.
TH_CONTACT = 4.3


def piston_x(th):
    return CRANK_R * math.cos(th) + math.sqrt(
        ROD_L ** 2 - (CRANK_R * math.sin(th)) ** 2)


def piston_v(th):
    """d/dt of piston_x, by the chain rule."""
    s, c = math.sin(th), math.cos(th)
    root = math.sqrt(ROD_L ** 2 - (CRANK_R * s) ** 2)
    return OMEGA * (-CRANK_R * s - (CRANK_R ** 2 * s * c) / root)


T_CONTACT = TH_CONTACT / OMEGA
PISTON_FRONT_AT_CONTACT = piston_x(TH_CONTACT) + PISTON_L / 2.0
BLOCK_X0 = PISTON_FRONT_AT_CONTACT + BLOCK / 2.0
V_BLOCK = abs(piston_v(TH_CONTACT))

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def crank_pin(frame):
    th = OMEGA * sb.t_of(frame)
    return (CRANK_R * math.cos(th), 0.0, AXIS_Z + CRANK_R * math.sin(th))


def piston_pos(frame):
    return (piston_x(OMEGA * sb.t_of(frame)), 0.0, AXIS_Z)


def block_pos(frame):
    t = sb.t_of(frame)
    if t <= T_CONTACT:
        return (BLOCK_X0, 0.0, BLOCK / 2.0)
    return (sb.slide_to_stop(BLOCK_X0, V_BLOCK, MU_BLOCK, t - T_CONTACT),
            0.0, BLOCK / 2.0)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Crank disc and its pin - the driver.
    crank = sb.cylinder("Crank", CRANK_R + 0.3, 0.3, (0.0, 0.45, AXIS_Z),
                        sb.COUNTERPART, verts=48)
    crank.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    sb.anim_rotation(crank, ALL_FRAMES,
                     lambda f: (math.pi / 2.0, -OMEGA * sb.t_of(f), 0.0))
    sb.cube("CrankPost", (0.35, 0.35, AXIS_Z), (0.0, 0.45, AXIS_Z / 2.0),
            sb.SCENERY)

    # Connecting rod, drawn between the crank pin and the piston on every frame.
    rod = sb.cylinder("ConnectingRod", 0.13, 1.0, (0, 0, 0), sb.THIRD, verts=14)
    sb.anim_segment(rod, ALL_FRAMES, crank_pin, piston_pos, unit_length=1.0)

    # Piston guide - scenery.
    for z in (AXIS_Z - PISTON_H / 2.0 - 0.16, AXIS_Z + PISTON_H / 2.0 + 0.16):
        sb.cube("Guide_%d" % int(z * 100), (3.4, 1.3, 0.16),
                (ROD_L + 0.2, 0.0, z), sb.SCENERY)

    piston = sb.cube("Piston", (PISTON_L, 1.0, PISTON_H), piston_pos(1),
                     sb.PRIMARY)
    sb.anim_location(piston, ALL_FRAMES, piston_pos)

    block = sb.cube("Block", (BLOCK,) * 3, block_pos(1), sb.FOURTH)
    sb.anim_location(block, ALL_FRAMES, block_pos)

    sb.add_camera((2.6, -11.0, 5.0), (2.6, 0.0, 1.2), lens=40.0)

    return {"Piston": piston, "Block": block}


VQA = {'meta_info': {'scene_id': '038',
                   'category': 'Mechanisms & Machines',
                   'title': 'The Piston',
                   'setup': 'An orange rotating crank pushes a blue piston via an amber '
                            'rod, which then hits a purple block.',
                   'physics_principle': 'Crank-Slider Mechanism / Rotary to Linear '
                                        'Conversion'},
     'questions': [{'id': 'Q1',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the piston speed stay constant?',
                    'answer': 'No.',
                    'rationale': 'In a crank-slider mechanism, the linear velocity varies '
                                 'sinusoidally (approx), being zero at the ends and max in '
                                 'the middle.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Latent Variable Inference',
                    'question': 'What happens to the purple block?',
                    'answer': 'It gets pushed away.',
                    'rationale': 'The piston extends and transfers kinetic energy to the '
                                 'block via collision.',
                    'capability_source': 'Causal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Can the blue piston rotate?',
                    'answer': 'No.',
                    'rationale': 'It is constrained to linear motion along the track.',
                    'capability_source': 'Constraints'},
                   {'id': 'Q4',
                    'capability': 'Latent Variable Inference',
                    'question': 'What converts the rotation to linear motion?',
                    'answer': 'The connecting rod (amber).',
                    'rationale': 'It bridges the rotating crank and the sliding piston.',
                    'capability_source': 'Mechanical Logic'},
                   {'id': 'Q5',
                    'capability': 'Temporal Reasoning',
                    'question': 'Will the piston pull the purple block back?',
                    'answer': 'No.',
                    'rationale': 'The piston is not attached to the block; it can only '
                                 'push, not pull.',
                    'capability_source': 'Prediction'},
                   {'id': 'Q6',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the crank motorized?',
                    'answer': 'Yes (conceptually).',
                    'rationale': 'It rotates continuously without an visible external '
                                 'force, implying a motor drive.',
                    'capability_source': 'Latent Variable Inference'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    speeds = [abs(piston_v(OMEGA * sb.t_of(f))) for f in ALL_FRAMES]
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "The Piston",
            "primary_object": "Piston",
            "crank_radius_m": CRANK_R,
            "rod_length_m": ROD_L,
            "crank_omega_rad_s": OMEGA,
            "displacement_law": "x = r cos(th) + sqrt(L^2 - r^2 sin^2 th)",
            "piston_speed_min_mps": round(min(speeds), 4),
            "piston_speed_max_mps": round(max(speeds), 4),
            "piston_speed_constant": False,
            "piston_can_rotate": False,
            "contact_frame": round(1 + T_CONTACT * sb.FPS, 2),
            "block_launch_speed_mps": round(V_BLOCK, 4),
            "piston_retracts_without_block": True,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
