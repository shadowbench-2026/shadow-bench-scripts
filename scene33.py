"""scene33_fixed.py - reproduces the released ShadowBench images of scene 33.

The release images of this scene were rendered on 2026-09-23/24 from
~/Downloads/scenes_script/scripts/scene33.py with the library of that time.
`scene33.py` has changed since, and renders a different image (the panel is in a different pose at the same frame).
This file is that earlier script, unchanged except that it
  * imports the frozen library in legacy/scenes_script_20260924/, and
  * writes to dataset/<scene name>_fixed/ so it never overwrites scene33.py's frames.
Verified pixel-identical (0/255 mean difference) to the release on every
release image it is used for; see STATUS.md.
"""
"""
Scene 033 - The Hinge Stop
==========================
A door is pushed open, swings freely about its hinge, and is halted by a floor
stopper. It rebounds slightly off the stopper, then damping brings it to rest.

Physics: the door is a constrained rigid body - one rotational degree of freedom
about the hinge axis. Left alone it would coast (Q1); what actually slows it is
hinge damping,

    w' = -b * w,    b = 0.9 / s

so the angular speed decays exponentially rather than linearly. The stopper is
an immovable constraint, and the contact is modelled as a restitution bounce on
the angular velocity:

    w -> -e * w,    e = 0.10

which is why the door does not stop dead (Q2) but also does not swing back far.
The stopper is fixed to the floor, so all the momentum the door loses goes into
the ground rather than into moving the stopper (Q3, Q4).

Run: blender --background --python scene33.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy", "scenes_script_20260924"))
import sb_common as sb

SCENE_ID = "033"
SCENE_NAME = "Scene_033_TheHingeStop"

# --- Physics parameters -------------------------------------------------------
OMEGA0 = -2.4             # rad/s; negative = clockwise seen from above
DAMPING = 0.9
E_STOP = 0.10
THETA_STOP = math.radians(-78.0)     # where the stopper sits

DOOR_W = 2.6              # hinge to free edge
DOOR_H = 3.0
DOOR_T = 0.16
HINGE = (0.0, 0.0, 0.0)

STOP_R = 0.28
STOP_H = 0.45

END_FRAME = 64
ALL_FRAMES = range(1, END_FRAME + 1)


def _solve():
    """
    Integrate the damped swing, reflecting off the stopper when reached.
    Returns a per-frame angle table so the bounce lands on an exact state.
    """
    dt = 1.0 / (sb.FPS * 16)
    th, w = 0.0, OMEGA0
    out = {1: 0.0}
    contact = [None]
    t = 0.0
    for f in range(2, END_FRAME + 1):
        target = sb.t_of(f)
        while t < target - 1e-12:
            step = min(dt, target - t)
            # w' = -b w  ->  exact over the step
            w_new = w * math.exp(-DAMPING * step)
            th += (w - w_new) / DAMPING if DAMPING > 0 else w * step
            w = w_new
            t += step
            if th <= THETA_STOP:
                if contact[0] is None:
                    contact[0] = t
                th = THETA_STOP
                w = -E_STOP * w
                if abs(w) < 0.05:
                    w = 0.0
        out[f] = th
    return out, contact[0]


_TABLE, T_CONTACT = _solve()


def door_angle(frame):
    return _TABLE[frame]


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

    # Door frame - scenery.
    sb.cube("HingePost", (0.3, 0.3, DOOR_H + 0.4), (0.0, 0.0, (DOOR_H + 0.4) / 2.0),
            sb.SCENERY)
    sb.cube("Jamb", (0.3, 0.3, DOOR_H + 0.4),
            (0.0, DOOR_W + 0.3, (DOOR_H + 0.4) / 2.0), sb.SCENERY)
    sb.cube("Lintel", (0.3, DOOR_W + 0.6, 0.3),
            (0.0, (DOOR_W + 0.3) / 2.0, DOOR_H + 0.55), sb.SCENERY)

    # The door: origin placed ON the hinge so a plain Z rotation swings it.
    door = sb.cube("Door", (DOOR_T, DOOR_W, DOOR_H),
                   (0.0, DOOR_W / 2.0, DOOR_H / 2.0), sb.PRIMARY)
    for f in ALL_FRAMES:
        th = door_angle(f)
        door.location = sb.rotate_about(
            HINGE, (0.0, DOOR_W / 2.0, DOOR_H / 2.0), th, axis='Z')
        door.rotation_euler = (0.0, 0.0, th)
        door.keyframe_insert(data_path="location", frame=f)
        door.keyframe_insert(data_path="rotation_euler", frame=f)
    sb.linearize(door)

    # The stopper, planted exactly where the door's free edge arrives.
    sx = (DOOR_W - 0.15) * math.sin(-THETA_STOP)
    sy = (DOOR_W - 0.15) * math.cos(THETA_STOP)
    sb.cylinder("Stopper", STOP_R, STOP_H, (sx, sy, STOP_H / 2.0),
                sb.COUNTERPART, verts=24)
    sb.cube("StopperPlate", (0.8, 0.8, 0.08), (sx, sy, 0.04),
            sb.COUNTERPART_DARK)

    sb.add_camera((4.5, -6.5, 7.5), (0.4, 1.0, 0.8), lens=35.0)

    return {"Door": door}


VQA = {'meta_info': {'scene_id': '033',
                   'category': 'Constraints & Collisions',
                   'title': 'The Hinge Stop',
                   'setup': 'A wooden door swings open until it hits an orange floor '
                            'stopper.',
                   'physics_principle': 'Rotational Constraint / Collision'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the stopper was removed, would the door keep moving?',
                    'answer': 'Yes.',
                    'rationale': 'It would continue swinging until friction or the hinge '
                                 'limit stopped it.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the door stop instantly?',
                    'answer': 'It bounces slightly then stops.',
                    'rationale': 'Rigid body collisions involve restitution.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'Is the stopper heavy/fixed?',
                    'answer': 'Yes.',
                    'rationale': 'It does not move when hit by the heavy door.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': 'Does the door break the stopper?',
                    'answer': 'No.',
                    'rationale': 'Both remain intact.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Is the stopper visible before impact?',
                    'answer': 'Yes.',
                    'rationale': 'It is placed on the floor in the path of the door.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'Does the door rotate clockwise or counter-clockwise?',
                    'answer': 'Clockwise (from top view).',
                    'rationale': 'Swinging towards negative Y.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Is the hinge frictionless?',
                    'answer': 'No (likely has some damping).',
                    'rationale': 'Real hinges have friction, and simulation parameters '
                                 'usually include damping.',
                    'capability_source': 'Epistemic Judgment'}]}
def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Building...")
    tracked = build()
    sb.setup_render(END_FRAME)

    sb.write_json(os.path.join(scene_dir, "scene_%s_qa.json" % SCENE_ID), VQA)
    sb.save_blend(scene_dir, SCENE_NAME)

    contact = None if T_CONTACT is None else round(1 + T_CONTACT * sb.FPS, 2)
    sb.render(
        scene_dir, images_dir,
        sb.render_frame_list(END_FRAME),
        track=tracked,
        meta={
            "scene_id": SCENE_ID,
            "title": "The Hinge Stop",
            "primary_object": "Door",
            "initial_omega_rad_s": OMEGA0,
            "rotation_sense": "clockwise viewed from above",
            "hinge_damping_per_s": DAMPING,
            "hinge_frictionless": False,
            "stopper_angle_deg": round(math.degrees(THETA_STOP), 2),
            "stopper_restitution": E_STOP,
            "stopper_fixed": True,
            "first_contact_frame": contact,
            "final_angle_deg": round(math.degrees(door_angle(END_FRAME)), 3),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
