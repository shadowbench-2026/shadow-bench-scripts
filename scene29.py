"""scene29_fixed.py - reproduces the released ShadowBench images of scene 29.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene29.py with the library of that time.
`scene29.py` has changed since, and its render differs from the release by
6.5/255 on average at worst. This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene29.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
"""
Scene 029 - The Topple
======================
A tall tower and a short block sit on a floor that tilts slowly. The tower goes
over; the block does not.

Physics: a body tips when its centre of mass passes outside its base of support,
which happens at the critical angle

    th_crit = atan( (base/2) / (height/2) ) = atan(base / height)

    tower :  base 0.8, height 3.2  ->  th_crit = 14.0 deg
    block :  base 1.6, height 0.7  ->  th_crit = 66.4 deg

Slenderness alone decides the order, and it decides it long before either body
is anywhere near falling over on its own. Friction is set high so neither slides
first - sliding would begin at atan(mu), and with mu = 0.8 that is 38.7 deg, well
past the tower's tipping angle. The floor only reaches 53 deg by the end of the
clip, so the block never gets near its own 66 deg tipping point.

Past the critical angle the tower rotates about its downhill base edge. The
driving angle is the lean of the pivot-to-centre-of-mass line from the TRUE
vertical, not from the floor - gravity does not care how the floor is oriented:

    psi  = (floor tilt - th_crit) + tip
    tip'' = (3g / (2*sqrt(b^2 + h^2))) * sin(psi)

Getting this wrong is subtle and silent. Measured from the floor normal instead,
the centre of mass appears to RISE as the body starts over (it swings up across
the pivot before it falls), the sine term stays near zero and the tower never
topples at all. Because the floor keeps tilting, psi grows on its own and no
artificial seed angle is needed to break the equilibrium.

Run: blender --background --python scene29.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_common as sb

SCENE_ID = "029"
SCENE_NAME = "Scene_029_TheTopple"

# --- Geometry -----------------------------------------------------------------
TILT_RATE = math.radians(18.0)    # rad/s, floor tilts about the Y axis
MU_FLOOR = 0.8

TOWER_B, TOWER_H = 0.8, 3.2
BLOCK_B, BLOCK_H = 1.6, 0.7
TOWER_X = -1.8
BLOCK_X = 1.8

TH_TOWER = math.atan2(TOWER_B, TOWER_H)
TH_BLOCK = math.atan2(BLOCK_B, BLOCK_H)
T_TOWER = TH_TOWER / TILT_RATE
T_BLOCK = TH_BLOCK / TILT_RATE

# The platform pivots on a raised column. Tilting it about the world origin
# instead would swing the downhill half below the ground plane and carry the
# tower out of frame entirely - correct numbers, unusable footage.
FLOOR_L = 7.0
PIVOT_Z = 3.5
PIVOT = (0.0, 0.0, PIVOT_Z)
END_FRAME = 72
ALL_FRAMES = range(1, END_FRAME + 1)


def floor_angle(t):
    """Positive value; applied as -Y rotation so the downslope is -X."""
    return TILT_RATE * t


def tip_angle(t, t_crit, base, height):
    """
    Extra rotation of a body about its own downhill base edge, driven by the
    lean of its centre of mass from the true vertical.
    """
    if t <= t_crit:
        return 0.0
    diag = math.sqrt(base * base + height * height)
    k = 3.0 * sb.G / (2.0 * diag)
    th, _ = sb.integrate(
        lambda tau, y: (y[1], k * math.sin(TILT_RATE * tau + y[0])),
        (0.0, 0.0), t - t_crit)
    # A quarter turn about the base edge lays the body flat on the floor.
    return min(th, math.pi / 2.0)


def body_state(frame, x0, base, height, t_crit):
    t = sb.t_of(frame)
    phi = floor_angle(t)
    tip = tip_angle(t, t_crit, base, height)

    # Downhill base edge, in the floor's own (untilted) coordinates.
    edge_local = (x0 - base / 2.0, 0.0, PIVOT_Z)
    centre_local = (x0, 0.0, PIVOT_Z + height / 2.0)
    # Tip about that edge first, in floor coordinates.
    centre_local = sb.rotate_about(edge_local, centre_local, -tip, axis='Y')
    # Then carry everything round with the floor.
    centre_world = sb.rotate_about(PIVOT, centre_local, -phi, axis='Y')
    return centre_world, (0.0, -phi - tip, 0.0)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=300.0)

    # The tilting floor: shadow receiver, so light.
    sb.cube("PivotColumn", (0.9, 1.6, PIVOT_Z), (0.0, 0.0, PIVOT_Z / 2.0),
            sb.SCENERY)
    floor = sb.cube("TiltFloor", (FLOOR_L, 4.4, 0.24),
                    (0.0, 0.0, PIVOT_Z - 0.12), sb.SURFACE)
    for f in ALL_FRAMES:
        phi = floor_angle(sb.t_of(f))
        floor.location = sb.rotate_about(PIVOT, (0.0, 0.0, PIVOT_Z - 0.12),
                                         -phi, axis='Y')
        floor.rotation_euler = (0.0, -phi, 0.0)
        floor.keyframe_insert(data_path="location", frame=f)
        floor.keyframe_insert(data_path="rotation_euler", frame=f)
    sb.linearize(floor)

    tower = sb.cube("Tower", (TOWER_B, TOWER_B, TOWER_H),
                    (TOWER_X, 0.0, PIVOT_Z + TOWER_H / 2.0), sb.PRIMARY)
    block = sb.cube("Block", (BLOCK_B, BLOCK_B, BLOCK_H),
                    (BLOCK_X, 0.0, PIVOT_Z + BLOCK_H / 2.0), sb.COUNTERPART)

    for obj, x0, base, height, tc in (
            (tower, TOWER_X, TOWER_B, TOWER_H, T_TOWER),
            (block, BLOCK_X, BLOCK_B, BLOCK_H, T_BLOCK)):
        for f in ALL_FRAMES:
            loc, rot = body_state(f, x0, base, height, tc)
            obj.location = loc
            obj.rotation_euler = rot
            obj.keyframe_insert(data_path="location", frame=f)
            obj.keyframe_insert(data_path="rotation_euler", frame=f)
        sb.linearize(obj)

    sb.add_camera((0.0, -15.0, 7.5), (0.0, 0.0, 4.2), lens=40.0)

    return {"Tower": tower, "Block": block}


VQA = {'meta_info': {'scene_id': '029',
                   'category': 'Equilibrium & Stability',
                   'title': 'The Topple',
                   'setup': 'A tall blue tower and a short orange block sit on a floor '
                            'that slowly tilts.',
                   'physics_principle': 'Center of Mass / Toppling Stability'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the floor tilted faster, would the result change?',
                    'answer': 'The order would stay the same, but toppling might happen '
                              'sooner due to inertia.',
                    'rationale': 'The geometric stability factor (height/width ratio) '
                                 'remains the dominant variable.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Which object falls first?',
                    'answer': 'The Tall Tower.',
                    'rationale': 'It has a higher center of mass, so its critical toppling '
                                 'angle is much smaller.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is friction high or low?',
                    'answer': 'High.',
                    'rationale': 'The objects topple instead of simply sliding down the '
                                 'ramp.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the short block topple?',
                    'answer': 'No (or much later).',
                    'rationale': 'Its wide base and low COM make it very stable.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Do the objects remain visible?',
                    'answer': 'Yes.',
                    'rationale': 'They stay on the platform within the frame.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Which direction do they fall?',
                    'answer': 'Downslope (Negative X).',
                    'rationale': 'Gravity pulls them in the direction of the tilt.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Why is the tall tower unstable?',
                    'answer': 'Its Center of Mass passes outside its base of support at a '
                              'shallow angle.',
                    'rationale': 'Stability is defined by the relationship between COM '
                                 'height and base width.',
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
            "title": "The Topple",
            "primary_object": "Tower",
            "tilt_rate_deg_s": round(math.degrees(TILT_RATE), 4),
            "mu_floor": MU_FLOOR,
            "slide_angle_deg": round(math.degrees(math.atan(MU_FLOOR)), 3),
            "tower_critical_angle_deg": round(math.degrees(TH_TOWER), 3),
            "block_critical_angle_deg": round(math.degrees(TH_BLOCK), 3),
            "tower_topples_frame": round(1 + T_TOWER * sb.FPS, 2),
            "block_topples_frame": round(1 + T_BLOCK * sb.FPS, 2),
            "block_topples_within_clip": bool(T_BLOCK <= sb.t_of(END_FRAME)),
            "fall_direction": "downslope (-X)",
            "platform_pivot_height_m": PIVOT_Z,
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
