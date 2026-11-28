"""
Scene 009 - The Turntable (Edge)
================================
The same block, now at r = 3.5 m on a disc spinning up at 1.5 rad/s^2. Static
friction supplies the centripetal force only while it can; the required force
m*w^2*r grows with w^2, so there is a definite moment where friction runs out.

    slip when  m*w^2*r = mu_s*m*g   ->   w_slip = sqrt(mu_s*g / r) = 1.588 rad/s
    t_slip = w_slip / alpha = 1.059 s   (frame 26.4)

At that instant the block's velocity is purely TANGENTIAL (magnitude w*r), and
with no net horizontal force it continues in a straight line - Newton's first
law. It crosses the remaining disc, drops the 0.2 m off the rim, and slides to a
halt on the ground.

The slip time is solved in closed form rather than left to a friction solver, so
it happens at the same frame on every machine and every run.

Simplification: kinetic friction from the still-turning disc during the ~0.35 s
the block spends crossing it is neglected. The block therefore travels the exact
straight tangent line that Q6 asks about.

Run: blender --background --python scene9.py
"""

import bpy
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = "009"
SCENE_NAME = "Scene_009_TurntableEdge"

# --- Physics parameters -------------------------------------------------------
DISC_R = 4.0
DISC_T = 0.2
DISC_TOP = DISC_T
ALPHA = 1.5               # rad/s^2
MU_STATIC = 0.9           # block on disc
MU_GROUND = 0.5           # block sliding on the ground after it lands

BLOCK_SIZE = 0.8
BLOCK_R = 3.5             # starting radius on the disc
BLOCK_Z_DISC = DISC_TOP + BLOCK_SIZE / 2.0
BLOCK_Z_GROUND = BLOCK_SIZE / 2.0

END_FRAME = 68
ALL_FRAMES = range(1, END_FRAME + 1)

# --- Closed-form slip solution ------------------------------------------------
W_SLIP = math.sqrt(MU_STATIC * sb.G / BLOCK_R)
T_SLIP = W_SLIP / ALPHA
SWEEP_TO_SLIP = 0.5 * ALPHA * T_SLIP * T_SLIP     # angle turned before slipping
V_SLIP = W_SLIP * BLOCK_R

# The block is seeded at whatever angle puts it at the NEAR rim when it slips,
# with its tangential velocity pointing along +X. It then shoots off across the
# frame instead of away from the camera, which is the only way the straight-line
# departure is actually readable in the rendered frames.
THETA_SLIP = 3.0 * math.pi / 2.0
START_ANGLE = THETA_SLIP - SWEEP_TO_SLIP

SLIP_POS = (BLOCK_R * math.cos(THETA_SLIP), BLOCK_R * math.sin(THETA_SLIP))
SLIP_VEL = (-V_SLIP * math.sin(THETA_SLIP), V_SLIP * math.cos(THETA_SLIP))

# Distance along the tangent before the block clears the rim.
_TANGENT_RUN = math.sqrt(DISC_R ** 2 - BLOCK_R ** 2)
T_LEAVE_DISC = T_SLIP + _TANGENT_RUN / V_SLIP


def theta(t):
    return 0.5 * ALPHA * t * t


def block_pos(frame):
    t = sb.t_of(frame)

    if t <= T_SLIP:
        # Gripped by static friction: rigid rotation with the disc.
        a = START_ANGLE + theta(t)
        return (BLOCK_R * math.cos(a), BLOCK_R * math.sin(a), BLOCK_Z_DISC)

    if t <= T_LEAVE_DISC:
        # Free of friction, still supported by the disc: straight tangent line.
        dt = t - T_SLIP
        return (SLIP_POS[0] + SLIP_VEL[0] * dt,
                SLIP_POS[1] + SLIP_VEL[1] * dt,
                BLOCK_Z_DISC)

    # Past the rim: falls the step down to the ground, then slides to a stop.
    dt = T_LEAVE_DISC - T_SLIP
    p0 = (SLIP_POS[0] + SLIP_VEL[0] * dt,
          SLIP_POS[1] + SLIP_VEL[1] * dt,
          BLOCK_Z_DISC)
    return sb.ballistic(p0, (SLIP_VEL[0], SLIP_VEL[1], 0.0), t - T_LEAVE_DISC,
                        ground_z=BLOCK_Z_GROUND, restitution=0.0, mu=MU_GROUND)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=200.0)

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

    stripe = sb.cube("TurntableStripe", (DISC_R * 0.85, 0.3, 0.06),
                     (DISC_R * 0.5, 0, DISC_TOP + 0.03), sb.SCENERY)
    stripe.parent = rig

    sb.anim_rotation(rig, ALL_FRAMES, lambda f: (0.0, 0.0, theta(sb.t_of(f))))

    # The block is NOT parented: once it slips it leaves the disc's frame, so
    # its path is authored directly in world coordinates.
    block = sb.cube("Block", (BLOCK_SIZE,) * 3, block_pos(1), sb.PRIMARY)
    sb.anim_location(block, ALL_FRAMES, block_pos)

    # High angle, offset right so the block's straight run off the near rim
    # crosses the frame rather than receding.
    sb.add_camera((0.5, -14.0, 12.0), (0.5, 0.5, 0.4), lens=38.0)

    return {"Block": block, "Turntable": disc}


VQA = {'meta_info': {'scene_id': '009',
                   'category': 'Circular Motion & Centripetal Effects',
                   'title': 'The Turntable (Edge)',
                   'setup': 'A block is placed near the edge of a turntable. The turntable '
                            'spins up rapidly.',
                   'physics_principle': 'Loss of Centripetal Force (Tangential Velocity)'},
     'questions': [{'id': 'Q1',
                    'capability': 'Counterfactual Reasoning',
                    'question': 'If the block had been placed at the center of the disc, '
                                'would it have flown off?',
                    'answer': 'No.',
                    'rationale': 'At the center, the required centripetal force is zero, '
                                 'so it would just spin in place.',
                    'capability_source': 'Counterfactual Reasoning'},
                   {'id': 'Q2',
                    'capability': 'Temporal Reasoning',
                    'question': 'Does the block fly off instantly at the start of the '
                                'video?',
                    'answer': 'No.',
                    'rationale': "It flies off only after the turntable's rotational speed "
                                 'increases enough that friction can no longer provide the '
                                 'required centripetal force.',
                    'capability_source': 'Temporal Reasoning'},
                   {'id': 'Q3',
                    'capability': 'Latent Variable Inference',
                    'question': 'What force is initially holding the block in a circle?',
                    'answer': 'Friction.',
                    'rationale': 'Static friction between the block and the turntable '
                                 'provides the necessary centripetal force up to its '
                                 'limit.',
                    'capability_source': 'Latent Variable Inference'},
                   {'id': 'Q4',
                    'capability': 'Physical Stability',
                    'question': "Is the block's position on the turntable stable "
                                'indefinitely as it speeds up?',
                    'answer': 'No.',
                    'rationale': 'As speed increases, the required force increases until '
                                 'it exceeds the limit of friction, causing instability.',
                    'capability_source': 'Physical Stability'},
                   {'id': 'Q5',
                    'capability': 'Object Permanence',
                    'question': 'Does the block remain visible after it leaves the '
                                'turntable?',
                    'answer': 'Yes.',
                    'rationale': 'The camera shot is wide enough to capture its path '
                                 'across the floor.',
                    'capability_source': 'Object Permanence'},
                   {'id': 'Q6',
                    'capability': 'Reference Frames',
                    'question': 'What path does the block take immediately after leaving '
                                'the turntable, relative to the ground?',
                    'answer': 'A straight line.',
                    'rationale': "According to Newton's First Law, once the net force "
                                 '(friction) is removed, the object continues in a '
                                 'straight line along its tangential velocity vector.',
                    'capability_source': 'Reference Frames'},
                   {'id': 'Q7',
                    'capability': 'Epistemic Judgment',
                    'question': 'Could we calculate the coefficient of static friction '
                                'from this video?',
                    'answer': 'Yes.',
                    'rationale': 'By determining the angular velocity and radius at the '
                                 'exact moment the block slips, we can use mu*g = w^2*r.',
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
            "title": "The Turntable (Edge)",
            "primary_object": "Block",
            "block_radius_m": BLOCK_R,
            "disc_radius_m": DISC_R,
            "angular_acceleration_rad_s2": ALPHA,
            "mu_static": MU_STATIC,
            "slip_angular_velocity_rad_s": round(W_SLIP, 4),
            "slip_time_s": round(T_SLIP, 4),
            "slip_frame": round(1 + T_SLIP * sb.FPS, 2),
            "tangential_speed_at_slip_mps": round(V_SLIP, 4),
            "leaves_disc_frame": round(1 + T_LEAVE_DISC * sb.FPS, 2),
        },
    )
    sb.log("Done.")


if __name__ == "__main__":
    main()
