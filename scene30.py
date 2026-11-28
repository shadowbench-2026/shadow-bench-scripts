"""
Scene 030 - Seesaw Launch
=========================
A heavy mass is dropped onto one end of a seesaw and launches a light mass off
the other.

Physics, in two exact steps.

1. The heavy mass free-falls onto the plank:
       v1 = sqrt(2*g*h)

2. The strike is resolved by conservation of ANGULAR MOMENTUM about the fulcrum.
   Taking the plank as light and both masses as sharing one angular velocity
   immediately after the strike:

       w = m1*v1*a1 / (m1*a1^2 + m2*a2^2)
       v2 = w * a2

   With m1 = 8, m2 = 1 and equal arms that gives v2 = 0.89*v1. Run it again with
   m1 = m2 and v2 collapses to 0.5*v1 - a quarter of the launch height. That is
   Q1's answer, and it is a computed consequence of the mass ratio rather than
   an assertion.

3. The launched mass is then a plain projectile, v2^2/(2g) high (Q6).

Energy is NOT fully transferred (Q7): the heavy mass retains angular motion and
rides the plank down. The meta block records the transferred fraction.

Run: blender --background --python scene30.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "030"
SCENE_NAME = "Scene_030_SeesawLaunch"

# --- Physics parameters -------------------------------------------------------
M_HEAVY = 8.0
M_LIGHT = 1.0
ARM = 2.0                 # both arms, fulcrum at the centre
DROP_H = 3.0

PLANK_L = ARM * 2.0 + 0.6
PLANK_T = 0.2
PIVOT_H = 0.75
PIVOT = (0.0, 0.0, PIVOT_H)

HEAVY_S = 0.9
LIGHT_S = 0.55
PLANK_TOP = PIVOT_H + PLANK_T / 2.0

V1 = math.sqrt(2.0 * sb.G * DROP_H)
OMEGA = (M_HEAVY * V1 * ARM) / (M_HEAVY * ARM ** 2 + M_LIGHT * ARM ** 2)
V2 = OMEGA * ARM
LAUNCH_H = V2 ** 2 / (2.0 * sb.G)

T_DROP = V1 / sb.G        # heavy mass reaches the plank
HEAVY_START_Z = PLANK_TOP + HEAVY_S / 2.0 + DROP_H

# The plank rotates until its heavy end reaches the ground.
MAX_TILT = math.asin(min(1.0, PIVOT_H / ARM))
T_SETTLE = T_DROP + MAX_TILT / OMEGA

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def plank_tilt(t):
    """Positive tilt drops the -X (heavy) end."""
    if t <= T_DROP:
        return 0.0
    return -min(MAX_TILT, OMEGA * (t - T_DROP))


def heavy_pos(frame):
    t = sb.t_of(frame)
    if t <= T_DROP:
        return (-ARM, 0.0, HEAVY_START_Z - 0.5 * sb.G * t * t)
    # Rides the plank end down.
    tilt = plank_tilt(t)
    seat = sb.rotate_about(PIVOT, (-ARM, 0.0, PLANK_TOP + HEAVY_S / 2.0),
                           tilt, axis='Y')
    return seat


def light_pos(frame):
    t = sb.t_of(frame)
    rest = (ARM, 0.0, PLANK_TOP + LIGHT_S / 2.0)
    if t <= T_DROP:
        return rest
    return sb.ballistic(rest, (0.0, 0.0, V2), t - T_DROP,
                        ground_z=LIGHT_S / 2.0, restitution=0.3, mu=0.5)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Fulcrum - scenery.
    sb.cube("Fulcrum", (0.7, 1.4, PIVOT_H), (0.0, 0.0, PIVOT_H / 2.0),
            sb.SCENERY)

    plank = sb.cube("Plank", (PLANK_L, 1.3, PLANK_T),
                    (0.0, 0.0, PIVOT_H), sb.SCENERY_LIGHT)
    sb.anim_rotation(plank, ALL_FRAMES,
                     lambda f: (0.0, plank_tilt(sb.t_of(f)), 0.0))

    heavy = sb.cube("HeavyMass", (HEAVY_S,) * 3,
                    (-ARM, 0.0, HEAVY_START_Z), sb.COUNTERPART)
    sb.anim_location(heavy, ALL_FRAMES, heavy_pos)

    light = sb.cube("LightMass", (LIGHT_S,) * 3,
                    (ARM, 0.0, PLANK_TOP + LIGHT_S / 2.0), sb.PRIMARY)
    sb.anim_location(light, ALL_FRAMES, light_pos)

    sb.add_camera((0.5, -13.0, 5.0), (0.5, 0.0, 2.4), lens=40.0)

    return {"LightMass": light, "HeavyMass": heavy}


VQA = {'meta_info': {'scene_id': '030',
                   'category': 'Mechanisms & Machines',
                   'title': 'Seesaw Launch',
                   'setup': 'A heavy orange mass is dropped onto one end of a seesaw to '
                            'launch a light orange mass from the other end.',
                   'physics_principle': 'Torque / Lever Principle / Energy Transfer'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the falling mass was the same weight as the '
                                'projectile, would the launch be as high?',
                    'answer': 'No.',
                    'rationale': 'A smaller force would create less torque, resulting in a '
                                 'lower launch velocity for the projectile.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'When does the blue projectile have the highest upward '
                                'velocity?',
                    'answer': 'Immediately after the orange mass strikes the plank.',
                    'rationale': 'This is the moment of maximum energy transfer from the '
                                 "plank's rotation to the projectile.",
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the orange mass significantly heavier than the blue '
                                'mass?',
                    'answer': 'Yes.',
                    'rationale': 'The forceful impact violently launches the blue mass '
                                 'high into the air, implying a large difference in '
                                 'mass/force.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'What happens to the heavy orange mass after impact?',
                    'answer': 'It stays on the ground/plank.',
                    'rationale': 'It transfers most of its kinetic energy to the plank '
                                 "system and doesn't bounce significantly due to its high "
                                 'mass and low restitution.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the blue mass disappear after launch?',
                    'answer': 'No.',
                    'rationale': 'It follows a visible projectile trajectory through the '
                                 'air.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Describe the path of the blue mass after launch.',
                    'answer': 'A parabolic arc (projectile motion).',
                    'rationale': 'Once launched, it is influenced primarily by gravity and '
                                 'its initial velocity.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': "Is 100% of the falling block's energy transferred to the "
                                'launch?',
                    'answer': 'No.',
                    'rationale': 'Energy is lost to sound, heat during the collision, and '
                                 'the rotational kinetic energy of the plank itself.',
                    'capability_source': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    # Counterfactual: the same drop with equal masses.
    w_equal = (M_LIGHT * V1 * ARM) / (M_LIGHT * ARM ** 2 + M_LIGHT * ARM ** 2)
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "Seesaw Launch",
            "primary_object": "LightMass",
            "mass_heavy_kg": M_HEAVY,
            "mass_light_kg": M_LIGHT,
            "mass_ratio": M_HEAVY / M_LIGHT,
            "drop_height_m": DROP_H,
            "impact_speed_mps": round(V1, 4),
            "launch_speed_mps": round(V2, 4),
            "launch_height_m": round(LAUNCH_H, 4),
            "launch_frame": round(1 + T_DROP * sb.FPS, 2),
            "equal_mass_launch_speed_mps": round(w_equal * ARM, 4),
            "equal_mass_launch_height_m": round((w_equal * ARM) ** 2 / (2 * sb.G), 4),
            "energy_transferred_fraction": round(
                (M_LIGHT * V2 ** 2) / (M_HEAVY * V1 ** 2), 4),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
