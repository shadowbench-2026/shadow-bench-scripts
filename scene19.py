"""
Scene 019 - Circular Orbit
==========================
A satellite holds a perfectly circular orbit around a central body at constant
speed. Speed is constant; velocity is not, because its direction turns
continuously - which is exactly the distinction Q2 and Q7 probe.

    r      = 6 m, constant
    period = 2 s  ->  w = pi rad/s
    speed  = w*r = 18.85 m/s, constant
    acceleration = w^2*r, always pointing at the centre

The orbit plane is held above the ground so both bodies cast shadows. The
satellite's shadow traces the same circle on the ground, at constant radius -
an independent, purely visual confirmation that the orbit does not decay. That
is the shadow-side contrast with scene 20, where the shadow spirals inward.

Run: blender --background --python scene19.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "019"
SCENE_NAME = "Scene_019_CircularOrbit"

# --- Physics parameters -------------------------------------------------------
R_ORBIT = 6.0
PERIOD = 2.0
OMEGA = 2.0 * math.pi / PERIOD
PLANE_Z = 3.2             # orbit plane height above the ground

R_PLANET = 1.8
R_SAT = 0.55

END_FRAME = 56            # ~1.15 revolutions, enough to show the path repeat
ALL_FRAMES = range(1, END_FRAME + 1)

SPEED = OMEGA * R_ORBIT


def sat_pos(frame):
    a = OMEGA * sb.t_of(frame)
    return (R_ORBIT * math.cos(a), R_ORBIT * math.sin(a), PLANE_Z)


def build():
    sb.reset()
    sb.add_sun(elevation_deg=62.0)
    sb.add_ground(size=200.0)

    # Central body - the counterpart the satellite is measured against.
    planet = sb.sphere("Planet", R_PLANET, (0, 0, PLANE_Z), sb.COUNTERPART)

    # A thin static ring marking the orbit radius, so "constant r" is checkable
    # against something rather than only remembered between frames.
    for i in range(48):
        a = 2.0 * math.pi * i / 48.0
        sb.cube("RingMark_%d" % i, (0.28, 0.1, 0.03),
                (R_ORBIT * math.cos(a), R_ORBIT * math.sin(a), 0.015),
                sb.SCENERY)

    sat = sb.sphere("Satellite", R_SAT, sat_pos(1), sb.PRIMARY)
    sb.anim_location(sat, ALL_FRAMES, sat_pos)

    # High angle: from here the satellite never passes behind the planet.
    sb.add_camera((0.0, -13.0, 15.0), (0.0, 0.0, 1.4), lens=38.0)

    return {"Satellite": sat, "Planet": planet}


VQA = {'meta_info': {'scene_id': '019',
                   'category': 'Circular Motion & Gravity',
                   'title': 'Circular Orbit',
                   'setup': 'A blue satellite orbits a central orange planet in a perfect '
                            'circle.',
                   'physics_principle': 'Centripetal Force / Uniform Circular Motion'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the planet suddenly disappeared, how would the '
                                'satellite move?',
                    'answer': 'In a straight line (tangentially).',
                    'rationale': 'Without the centripetal force (gravity) pulling it '
                                 'inward, inertia would carry it along the tangent of the '
                                 'circle.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the satellite speed up or slow down?',
                    'answer': 'Neither (Constant speed).',
                    'rationale': 'In uniform circular motion, speed is constant, only the '
                                 'direction of velocity changes.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'What is the direction of the net force acting on the '
                                'satellite?',
                    'answer': 'Inward (Towards the planet).',
                    'rationale': 'Centripetal force always points toward the center of '
                                 'rotation.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Is the orbit stable?',
                    'answer': 'Yes.',
                    'rationale': 'It repeats the same path consistently without spiraling '
                                 'in or out.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the satellite disappear behind the planet?',
                    'answer': 'No.',
                    'rationale': 'From this top-down perspective, the satellite is always '
                                 'visible.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'What shape does the path trace?',
                    'answer': 'A Circle.',
                    'rationale': 'The distance from the center remains constant.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Is the velocity vector constant?',
                    'answer': 'No.',
                    'rationale': 'Velocity is a vector (speed + direction). Since the '
                                 'direction is constantly changing, the velocity is not '
                                 'constant.',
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
            "title": "Circular Orbit",
            "primary_object": "Satellite",
            "orbit_radius_m": R_ORBIT,
            "period_s": PERIOD,
            "omega_rad_s": round(OMEGA, 6),
            "speed_mps": round(SPEED, 4),
            "speed_constant": True,
            "velocity_constant": False,
            "centripetal_acceleration_mps2": round(OMEGA ** 2 * R_ORBIT, 4),
            "revolutions": round(OMEGA * sb.t_of(END_FRAME) / (2 * math.pi), 4),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
