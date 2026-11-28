"""
Scene 008 - The Turntable (Center)
==================================
A block sits at the exact centre of a turntable that spins up at a constant
8 rad/s^2. It never slides: at r = 0 the centripetal force needed to keep it on
its circular path is m*w^2*r = 0, no matter how fast the disc turns. Static
friction holds it trivially, so the block spins in place and its world position
stays at (0, 0) for the whole clip.

Contrast with scene 9, where the same block at r = 3.5 m is thrown off.

Modelling note: the block is parented to the turntable. That IS the physical
outcome here - static friction is never exceeded, so the block and the disc move
as one rigid body. Parenting expresses that exactly, with no solver drift.

Run: blender --background --python scene8.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "008"
SCENE_NAME = "Scene_008_TurntableCenter"

# --- Physics parameters -------------------------------------------------------
DISC_R = 3.0
DISC_T = 0.2
DISC_TOP = DISC_T
ALPHA = 8.0               # rad/s^2, constant angular acceleration
BLOCK_SIZE = 0.6
BLOCK_Z = DISC_TOP + BLOCK_SIZE / 2.0

END_FRAME = 56
ALL_FRAMES = range(1, END_FRAME + 1)


def theta(t):
    return 0.5 * ALPHA * t * t


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # A rig empty at the origin drives the disc, so nothing inherits a scale.
    bpy.ops.object.empty_add(location=(0, 0, 0))
    rig = bpy.context.active_object
    rig.name = "TurntableRig"

    # The disc top is this scene's shadow receiver, so it is light and
    # desaturated. The turntable's identity as the counterpart body is carried
    # by an orange rim around it instead of by the surface the shadow lands on.
    rim = sb.cylinder("TurntableRim", DISC_R + 0.18, DISC_T * 0.85,
                      (0, 0, DISC_T * 0.42), sb.COUNTERPART)
    rim.parent = rig

    disc = sb.cylinder("Turntable", DISC_R, DISC_T, (0, 0, DISC_T / 2.0),
                       sb.SURFACE)
    disc.parent = rig

    # Radial stripe: without it a uniform disc gives no cue that it is turning.
    stripe = sb.cube("TurntableStripe", (DISC_R * 0.8, 0.25, 0.06),
                     (DISC_R * 0.5, 0, DISC_TOP + 0.03), sb.SCENERY)
    stripe.parent = rig

    # --- The primary object, riding the disc at r = 0 ------------------------
    block = sb.cube("Block", (BLOCK_SIZE,) * 3, (0, 0, BLOCK_Z), sb.PRIMARY)
    block.parent = rig

    sb.anim_rotation(rig, ALL_FRAMES, lambda f: (0.0, 0.0, theta(sb.t_of(f))))

    # High three-quarter angle: reads the block's lack of outward drift against
    # the stripe sweeping around it.
    sb.add_camera((0.0, -9.0, 7.5), (0.0, 0.0, 0.4), lens=40.0)

    return {"Block": block, "Turntable": disc}


VQA = {'meta_info': {'scene_id': '008',
                   'category': 'Circular Motion & Centripetal Effects',
                   'title': 'The Turntable (Center)',
                   'setup': 'A block is placed at the exact center of a turntable. The '
                            'turntable spins up rapidly.',
                   'physics_principle': 'Centripetal Force (F = mw^2r)'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the block were placed at the edge of the disc instead '
                                'of the center, what would happen?',
                    'answer': 'It would fly off.',
                    'rationale': 'At the edge, the radius r is large, requiring a large '
                                 'centripetal force (F=mw^2r) that friction likely cannot '
                                 'provide.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the block slide off the disc as it speeds up?',
                    'answer': 'No.',
                    'rationale': 'At the center, the radius r is zero. The force required '
                                 'to hold the object is zero. It stays in place.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is there friction between the block and the table?',
                    'answer': 'Yes.',
                    'rationale': 'The block rotates *with* the table (spinning in place). '
                                 'If there were zero friction, the table would spin '
                                 'underneath a stationary block.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': "Is the block's position stable?",
                    'answer': 'Yes.',
                    'rationale': 'It remains at coordinate (0,0) throughout the '
                                 'simulation.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the block stay visible?',
                    'answer': 'Yes.',
                    'rationale': 'It remains in the center of the frame.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'To a camera mounted on the turntable looking at the '
                                'center, does the block appear to move?',
                    'answer': 'No.',
                    'rationale': 'Since the block spins with the table, there is no '
                                 'relative motion between them.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Can we determine the direction of rotation (clockwise vs '
                                'counter-clockwise)?',
                    'answer': 'Yes.',
                    'rationale': 'By observing the grey marker stripe on the turntable.',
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
            "title": "The Turntable (Center)",
            "primary_object": "Block",
            "block_radius_m": 0.0,
            "angular_acceleration_rad_s2": ALPHA,
            "final_angular_velocity_rad_s": round(ALPHA * sb.t_of(END_FRAME), 4),
            "total_revolutions": round(theta(sb.t_of(END_FRAME)) / (2 * math.pi), 4),
            "required_centripetal_force_N": 0.0,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
