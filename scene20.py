"""
Scene 020 - Spiral Decay
========================
Same orbit as scene 19, now bleeding energy. The radius shrinks monotonically
and the satellite sweeps faster and faster as it falls inward, ending against
the central body.

Physics, and the reason the two effects are not independent: drag removes
ENERGY, so r decreases. Angular momentum L = m*r^2*w then forces the sweep rate
up as r falls,

    w(r) = w0 * (r0 / r)^2

so by the time the radius has dropped from 6 m to 2 m the angular rate is 9x its
starting value. The visible speed-up is therefore a consequence of the decay,
not a second independent assumption - which is what Q6 is testing.

    r(t) = r_final + (r0 - r_final) * exp(-k*t)

theta(t) is obtained by integrating w(t) numerically (no closed form), using the
fixed-step RK4 in sb_common so the result is identical on every run.

Run: blender --background --python scene20.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "020"
SCENE_NAME = "Scene_020_SpiralDecay"

# --- Physics parameters -------------------------------------------------------
R0 = 6.0
R_PLANET = 1.8
R_SAT = 0.5
R_FINAL = R_PLANET + R_SAT        # contact: surfaces touching
PLANE_Z = 3.2

OMEGA0 = 0.8                      # rad/s at r = R0
DECAY_K = 0.75                    # 1/s

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def radius(t):
    return R_FINAL + (R0 - R_FINAL) * math.exp(-DECAY_K * t)


def omega(t):
    """Angular momentum conservation: w scales as 1/r^2."""
    r = radius(t)
    return OMEGA0 * (R0 / r) ** 2


def theta(t):
    # No closed form for the integral of w(t); integrate it deterministically.
    return sb.integrate(lambda tt, y: (omega(tt),), (0.0,), t)[0]


def sat_pos(frame):
    t = sb.t_of(frame)
    r = radius(t)
    a = theta(t)
    return (r * math.cos(a), r * math.sin(a), PLANE_Z)


def build():
    sb.reset()
    sb.add_sun(elevation_deg=62.0)
    sb.add_ground(size=200.0)

    planet = sb.sphere("Planet", R_PLANET, (0, 0, PLANE_Z), sb.COUNTERPART)

    # Static radius rings at 6, 4 and 2 m, so the inward march is measurable
    # frame to frame rather than merely apparent.
    for ring_r in (6.0, 4.0, 2.0):
        n = max(16, int(ring_r * 8))
        for i in range(n):
            a = 2.0 * math.pi * i / n
            sb.cube("Ring%d_%d" % (int(ring_r * 10), i), (0.22, 0.08, 0.03),
                    (ring_r * math.cos(a), ring_r * math.sin(a), 0.015),
                    sb.SCENERY)

    sat = sb.sphere("Satellite", R_SAT, sat_pos(1), sb.PRIMARY)
    sb.anim_location(sat, ALL_FRAMES, sat_pos)

    sb.add_camera((0.0, -13.0, 15.0), (0.0, 0.0, 1.4), lens=38.0)

    return {"Satellite": sat, "Planet": planet}


VQA = {'meta_info': {'scene_id': '020',
                   'category': 'Circular Motion & Gravity',
                   'title': 'Spiral Decay',
                   'setup': 'A satellite orbits an attractor but loses altitude over time, '
                            'spiraling inward.',
                   'physics_principle': 'Orbital Decay / Friction / Conservation of '
                                        'Angular Momentum'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If there were absolutely no friction or drag, would the '
                                'object spiral in?',
                    'answer': 'No.',
                    'rationale': 'Without energy loss, the orbit would remain a stable '
                                 'ellipse or circle.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the object get closer to the center as time passes?',
                    'answer': 'Yes.',
                    'rationale': 'The radius r(t) is a strictly decreasing function.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is mechanical energy conserved in this system?',
                    'answer': 'No.',
                    'rationale': 'The shrinking orbit implies energy is being lost '
                                 '(dissipated) to the environment.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Is this a stable orbit?',
                    'answer': 'No.',
                    'rationale': 'It ends in a collision; it does not repeat.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the satellite collide with the center?',
                    'answer': 'Yes (or nearly).',
                    'rationale': 'At the end of the video, r approaches the radius of the '
                                 'central body.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Does the satellite spin faster or slower as it gets '
                                'closer?',
                    'answer': 'Faster.',
                    'rationale': 'Conservation of angular momentum dictates that as radius '
                                 'decreases, angular velocity increases.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Can we determine if this is gravity or a magnetic '
                                'attraction?',
                    'answer': 'No.',
                    'rationale': 'Both forces obey inverse-square laws and could produce '
                                 'similar kinematic spirals under drag.',
                    'capability_source': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    t_end = sb.t_of(END_FRAME)
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "Spiral Decay",
            "primary_object": "Satellite",
            "start_radius_m": R0,
            "end_radius_m": round(radius(t_end), 4),
            "contact_radius_m": round(R_FINAL, 4),
            "start_omega_rad_s": OMEGA0,
            "end_omega_rad_s": round(omega(t_end), 4),
            "omega_law": "w = w0 * (r0/r)^2  (angular momentum conserved)",
            "radius_monotonic_decreasing": True,
            "mechanical_energy_conserved": False,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
