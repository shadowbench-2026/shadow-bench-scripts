"""
Scene 036 - The Gear Interaction
================================
A large driver gear turns a small driven gear. They mesh, so their rim speeds
must match - and that single constraint fixes everything the questions ask.

Physics: no slip at the mesh means equal tangential speed at the pitch circles,

    w1 * R1 = w2 * R2   ->   w2 = w1 * (R1 / R2) = 2 * w1

so the smaller gear turns twice as fast (Q2). The contact also reverses the
sense: the driver's rim pushes the driven gear's rim the opposite way round, so
the two counter-rotate (Q1).

Tooth counts are proportional to radius (20 and 10), which is what makes the
mesh geometrically consistent rather than merely decorative - the ratio is the
same whether you read it off the radii or count teeth. The driven gear is
phase-offset by half a tooth pitch so a gap faces a tooth at the mesh instead
of tooth colliding with tooth.

The gears lie flat so their teeth throw readable shadows onto the light discs.

Run: blender --background --python scene36.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "036"
SCENE_NAME = "Scene_036_TheGearInteraction"

# --- Geometry -----------------------------------------------------------------
R1 = 2.0                  # driver (orange)
R2 = 1.0                  # driven (blue, the primary)
N1, N2 = 20, 10           # teeth, proportional to radius
TOOTH = 0.26
DISC_T = 0.3
DISC_TOP = DISC_T

OMEGA1 = -1.2             # rad/s, clockwise seen from above
OMEGA2 = -OMEGA1 * R1 / R2

CENTRE2 = (R1 + R2, 0.0)
PHASE2 = math.pi / N2     # half a tooth pitch, so the mesh interleaves

END_FRAME = 60
ALL_FRAMES = range(1, END_FRAME + 1)


def build_gear(name, radius, n_teeth, centre, colour, tooth_colour):
    """
    Build the gear about the ORIGIN, then move its rig to `centre`.

    Building the parts at world `centre` and parenting them to a rig that also
    sits at `centre` would double the offset: Blender leaves the parent-inverse
    at identity, so the child's world transform becomes rig @ local and the
    gear lands at 2*centre.
    """
    bpy.ops.object.empty_add(location=(0.0, 0.0, 0.0))
    rig = bpy.context.active_object
    rig.name = name + "Rig"

    disc = sb.cylinder(name, radius, DISC_T, (0.0, 0.0, DISC_T / 2.0),
                       colour, verts=64)
    disc.parent = rig

    for i in range(n_teeth):
        a = 2.0 * math.pi * i / n_teeth
        t = sb.cube("%s_Tooth_%02d" % (name, i), (TOOTH, TOOTH * 1.5, DISC_T),
                    (radius * math.cos(a), radius * math.sin(a), DISC_T / 2.0),
                    tooth_colour)
        t.rotation_euler = (0.0, 0.0, a)
        t.parent = rig

    rig.location = (centre[0], centre[1], 0.0)
    return rig, disc


def build():
    sb.reset()
    sb.add_sun(elevation_deg=60.0)
    sb.add_ground(size=200.0)

    rig1, disc1 = build_gear("GearDriver", R1, N1, (0.0, 0.0),
                             sb.COUNTERPART, sb.COUNTERPART_DARK)
    # The driven gear is the primary, so its disc is light: that is the surface
    # its own teeth cast shadows onto.
    rig2, disc2 = build_gear("GearDriven", R2, N2, CENTRE2,
                             sb.SURFACE, sb.PRIMARY)

    loc1, loc2 = tuple(rig1.location), tuple(rig2.location)
    sb.anim_rotation(rig1, ALL_FRAMES,
                     lambda f: (0.0, 0.0, OMEGA1 * sb.t_of(f)))
    sb.anim_rotation(rig2, ALL_FRAMES,
                     lambda f: (0.0, 0.0, PHASE2 + OMEGA2 * sb.t_of(f)))
    rig1.location, rig2.location = loc1, loc2

    # Axles - scenery.
    for cx, cy in ((0.0, 0.0), CENTRE2):
        sb.cylinder("Axle_%d" % int(cx * 10), 0.16, DISC_T + 0.5,
                    (cx, cy, (DISC_T + 0.5) / 2.0), sb.SCENERY, verts=16)

    sb.add_camera((1.5, -9.0, 9.0), (1.5, 0.0, 0.2), lens=40.0)

    return {"GearDriven": disc2, "GearDriver": disc1}


VQA = {'meta_info': {'scene_id': '036',
                   'category': 'Mechanisms & Machines',
                   'title': 'The Gear Interaction',
                   'setup': 'A large orange gear turns a smaller blue gear.',
                   'physics_principle': 'Gear Ratio / Torque Transmission'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the orange gear turns clockwise, which way does the '
                                'blue gear turn?',
                    'answer': 'Counter-clockwise.',
                    'rationale': 'Meshed external gears always rotate in opposite '
                                 'directions.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Which gear rotates faster?',
                    'answer': 'The blue gear.',
                    'rationale': 'It has a smaller radius and fewer teeth (2:1 ratio), so '
                                 'it must spin twice as fast.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Are the teeth rigid?',
                    'answer': 'Yes.',
                    'rationale': 'They push against each other without deforming.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Do the gears slip?',
                    'answer': 'No.',
                    'rationale': 'The interlocking teeth prevent slippage.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Do the teeth disappear when meshing?',
                    'answer': 'No.',
                    'rationale': 'They remain visible as they pass through the contact '
                                 'point.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Where is the contact point?',
                    'answer': 'Between the two gears (center of the screen).',
                    'rationale': 'This is where the forces are transferred.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Is the blue gear powered by a motor?',
                    'answer': 'No.',
                    'rationale': 'It moves only because the orange gear pushes it (causal '
                                 'relationship).',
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
            "title": "The Gear Interaction",
            "primary_object": "GearDriven",
            "driver_radius_m": R1,
            "driven_radius_m": R2,
            "driver_teeth": N1,
            "driven_teeth": N2,
            "gear_ratio": R1 / R2,
            "driver_omega_rad_s": OMEGA1,
            "driven_omega_rad_s": OMEGA2,
            "counter_rotating": True,
            "rim_speed_match_mps": round(abs(OMEGA1) * R1, 6),
            "slip": False,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
