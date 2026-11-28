"""
Scene 049 - Friction Stop
=========================
A block slides across a smooth pale floor, crosses onto a rougher darker patch,
and stops there.

Physics: the same block, the same weight, two different coefficients.

    smooth patch : a = -mu1 * g = -0.49 m/s^2   (mu1 = 0.05)
    rough patch  : a = -mu2 * g = -4.41 m/s^2   (mu2 = 0.45)

Nine times the deceleration, purely from the surface. There is no barrier and no
trick (Q7) - the block's rate of slowing simply jumps the instant it crosses the
boundary, which is what identifies the dark patch as the rougher one (Q4).

Both stopping distances follow d = v^2 / (2*mu*g), so the same entry speed would
carry the block roughly nine times further on the pale surface alone (Q3).

A note on the palette: shadow receivers in this set are normally light, but the
preserved VQA names a "dark gray" patch, so the rough section is rendered a mid
grey - dark enough to be identifiably darker, light enough that the block's
shadow is still readable on it.

Run: blender --background --python scene49.py
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "049"
SCENE_NAME = "Scene_049_FrictionStop"

# --- Physics parameters -------------------------------------------------------
V0 = 6.0
MU_SMOOTH = 0.05
MU_ROUGH = 0.45

BLOCK = 0.8
BLOCK_Z = BLOCK / 2.0
X0 = -9.0
BOUNDARY = 0.0

T_BOUNDARY = None
_disc = V0 * V0 - 2.0 * (MU_SMOOTH * sb.G) * (BOUNDARY - X0)
if _disc > 0:
    T_BOUNDARY = (V0 - (_disc ** 0.5)) / (MU_SMOOTH * sb.G)
V_AT_BOUNDARY = V0 - MU_SMOOTH * sb.G * T_BOUNDARY

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def block_pos(frame):
    t = sb.t_of(frame)
    if t <= T_BOUNDARY:
        d = V0 * t - 0.5 * (MU_SMOOTH * sb.G) * t * t
        return (X0 + d, 0.0, BLOCK_Z)
    return (sb.slide_to_stop(BOUNDARY, V_AT_BOUNDARY, MU_ROUGH,
                             t - T_BOUNDARY), 0.0, BLOCK_Z)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    # The two surfaces, raised clear of the ground plane so neither is coplanar
    # with it (a flush slab renders as its own unlit underside).
    sb.cube("SmoothFloor", (14.0, 4.0, 0.12), (X0 - 1.0 + 6.0, 0.0, 0.06),
            sb.SURFACE)
    sb.cube("RoughFloor", (10.0, 4.0, 0.12), (BOUNDARY + 5.0, 0.0, 0.06),
            sb.SCENERY_LIGHT)
    # Boundary marker, so the transition is unambiguous frame to frame.
    sb.cube("Boundary", (0.1, 4.0, 0.14), (BOUNDARY, 0.0, 0.07), sb.THIRD)

    block = sb.cube("Block", (BLOCK,) * 3, block_pos(1), sb.PRIMARY)
    sb.anim_location(block, ALL_FRAMES, block_pos)

    sb.add_camera((-2.0, -14.0, 8.0), (-2.0, 0.0, 0.4), lens=40.0)

    return {"Block": block}


VQA = {'meta_info': {'scene_id': '049',
                   'category': 'Friction',
                   'title': 'Friction Stop',
                   'setup': 'A blue block slides from a light gray floor onto a dark gray '
                            'floor.',
                   'physics_principle': 'Kinetic Friction / Energy Dissipation'},
     'questions': [{'id': 'Q1',
                    'capability': 'Latent Variable Inference',
                    'question': 'Why does the block stop moving?',
                    'answer': 'Friction from the rough dark surface slows it down.',
                    'rationale': 'The change in floor material increases the resistive '
                                 'force.',
                    'capability_source': 'Causal Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Object Permanence',
                    'question': 'Does the block stop on the light gray or dark gray '
                                'surface?',
                    'answer': 'Dark gray.',
                    'rationale': 'The deceleration occurs only after crossing the '
                                 'boundary.',
                    'capability_source': 'Observational Skills'},
                   {'id': 'Q3',
                    'capability': 'Temporal Reasoning',
                    'question': 'What would happen if the entire floor was light gray?',
                    'answer': 'The block would slide much further.',
                    'rationale': 'Lower friction would preserve kinetic energy for a '
                                 'longer duration.',
                    'capability_source': 'Prediction'},
                   {'id': 'Q4',
                    'capability': 'Latent Variable Inference',
                    'question': 'Which surface is rougher?',
                    'answer': 'The dark gray surface.',
                    'rationale': 'An object sliding on it stops quickly, indicating higher '
                                 'friction.',
                    'capability_source': 'Material Inference'},
                   {'id': 'Q5',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the block speed up or slow down when it hits the '
                                'dark patch?',
                    'answer': 'Slow down.',
                    'rationale': 'Friction acts opposite to the direction of motion.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q6',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the block was on wheels, would it stop in the same '
                                'place?',
                    'answer': 'No, it would travel further.',
                    'rationale': 'Rolling friction is significantly lower than sliding '
                                 'friction.',
                    'capability_source': 'Counterfactual'},
                   {'id': 'Q7',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is there an invisible wall stopping the block?',
                    'answer': 'No.',
                    'rationale': 'The block slows down gradually over a distance rather '
                                 'than stopping abruptly at a single point.',
                    'capability_source': 'Latent Variable Inference'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    final_x = block_pos(END_FRAME)[0]
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "Friction Stop",
            "primary_object": "Block",
            "entry_speed_mps": V0,
            "mu_smooth": MU_SMOOTH,
            "mu_rough": MU_ROUGH,
            "decel_smooth_mps2": round(MU_SMOOTH * sb.G, 4),
            "decel_rough_mps2": round(MU_ROUGH * sb.G, 4),
            "boundary_x_m": BOUNDARY,
            "boundary_frame": round(1 + T_BOUNDARY * sb.FPS, 2),
            "speed_at_boundary_mps": round(V_AT_BOUNDARY, 4),
            "stop_x_m": round(final_x, 4),
            "stops_on": "rough (darker) surface",
            "distance_if_all_smooth_m": round(
                V0 ** 2 / (2 * MU_SMOOTH * sb.G), 4),
            "barrier_present": False,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
