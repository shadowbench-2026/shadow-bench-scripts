"""
Scene 074 - Earthquake                         Group 4: Stability & Equilibrium
===============================================================================
A gray table shakes horizontally.  The tall blue-capped stack standing on it
topples; the short wide orange block riding the same table does not.

Physics: in the shaking table's own (non-inertial) frame every object feels a
pseudo-force  -m*a(t)  with
    x_table(t) = A * sin(2*pi*f*t)        a(t) = -A*(2*pi*f)^2 * sin(2*pi*f*t)
The peak horizontal acceleration is  a_max = A*(2*pi*f)^2.  A body tips when
    a_max / g  >  (b / 2) / h
    tall stack :  (0.50/2) / 1.04 = 0.240
    orange block: (1.90/2) / 0.31 = 3.065
With A = 0.30 m and f = 2.2 Hz, a_max/g = 5.73 - far above the stack's
threshold and far below the orange block's, so exactly one of them fails.

Legibility: the table edge gives a fixed visual ruler against the still
ground, so the shaking itself is readable, and the two bodies' shadows sweep
together on the table top while only one of them rotates.

Run: blender --background --python scene74.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = 74
SCENE_NAME = "Scene_074_Earthquake"
SCENE_TITLE = "Earthquake"
GROUP = "Stability & Equilibrium"

# --- Shaking table -----------------------------------------------------------
TABLE_W, TABLE_D, TABLE_T = 9.0, 5.0, 0.35
TABLE_Z = 1.6                      # top surface height
AMPLITUDE = 0.30                   # m
FREQ = 2.2                         # Hz
A_MAX = AMPLITUDE * (2.0 * math.pi * FREQ) ** 2

# --- Tall stack (topples) ----------------------------------------------------
BLOCK_W, BLOCK_D, BLOCK_H = 0.50, 0.90, 0.52
N_BLOCKS = 4
STACK_X = -2.1
COM_H = N_BLOCKS * BLOCK_H / 2.0

# --- Orange reference (survives) ---------------------------------------------
REF_W, REF_D, REF_H = 1.9, 1.3, 0.62
REF_X = 2.4

TIP_START = 12
TIP_DURATION = 16
END_FRAME = 36
ALL_FRAMES = range(1, END_FRAME + 1)


def table_x(frame):
    return AMPLITUDE * math.sin(2.0 * math.pi * FREQ * sb.t_of(frame))


def tip_angle(frame):
    span = sb.t_of(TIP_START + TIP_DURATION) - sb.t_of(TIP_START)
    return sb.topple_angle(sb.t_of(frame), sb.t_of(TIP_START), span,
                           final=math.pi / 2.0)


def build():
    import bpy
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=90.0)

    # Everything that rides the quake hangs off this one empty.
    rig = bpy.data.objects.new("TableRig", None)
    bpy.context.collection.objects.link(rig)
    sb.anim_location(rig, ALL_FRAMES, lambda f: (table_x(f), 0.0, 0.0))

    top = sb.cube("TableTop", (TABLE_W, TABLE_D, TABLE_T),
                  (0.0, 0.0, TABLE_Z - TABLE_T / 2.0), sb.SCENERY_LIGHT)
    top.parent = rig
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg = sb.cube("Leg%d%d" % (sx, sy), (0.32, 0.32, TABLE_Z - TABLE_T),
                          (sx * (TABLE_W / 2.0 - 0.5), sy * (TABLE_D / 2.0 - 0.5),
                           (TABLE_Z - TABLE_T) / 2.0), sb.SCENERY)
            leg.parent = rig

    # --- Tall stack: pivot on the base edge, riding the table ---------------
    pivot = bpy.data.objects.new("StackPivot", None)
    bpy.context.collection.objects.link(pivot)
    pivot.parent = rig
    pivot.location = (STACK_X + BLOCK_W / 2.0, 0.0, TABLE_Z)
    for i in range(N_BLOCKS):
        is_top = (i == N_BLOCKS - 1)
        block = sb.cube("TopBlock" if is_top else "Stack%d" % i,
                        (BLOCK_W, BLOCK_D, BLOCK_H), (0.0, 0.0, 0.0),
                        sb.PRIMARY if is_top else
                        (sb.SCENERY if i % 2 else sb.SCENERY_LIGHT))
        block.parent = pivot
        block.location = (-BLOCK_W / 2.0, 0.0, (i + 0.5) * BLOCK_H)
    sb.anim_rotation(pivot, ALL_FRAMES, lambda f: (0.0, tip_angle(f), 0.0))

    # --- Orange reference: rides the same table, never tips -----------------
    ref = sb.cube("StableBlock", (REF_W, REF_D, REF_H),
                  (REF_X, 0.0, TABLE_Z + REF_H / 2.0), sb.COUNTERPART)
    ref.parent = rig

    stack_top = TABLE_Z + N_BLOCKS * BLOCK_H
    key = [(STACK_X, 0.0, stack_top), (STACK_X + stack_top, 0.0, TABLE_Z),
           (-TABLE_W / 2.0, 0.0, 0.0), (TABLE_W / 2.0, 0.0, TABLE_Z + REF_H),
           sb.shadow_point((STACK_X, 0.0, stack_top))]
    camera = sb.add_camera((0.0, -15.0, 5.2), (0.0, 0.0, 1.9), lens=45.0)
    sb.frame_points(camera, key, margin=1.12)


FRAME_NOTES = {
    "t0": "Tall blue-capped stack and wide orange block at rest on the table",
    "t1": "The table has shifted sideways; both objects ride with it",
    "t2": "The tall stack begins to rotate while the orange block still rides flat",
    "t3": "The stack has fallen on the table; the orange block is still upright",
}

VQA_QUESTIONS = [
    sb.q("C1_reference_frame_reasoning",
         "In the shaking table's own frame, what makes the objects want to tip?",
         {"A": "Gravity changes direction",
          "B": "A pseudo-force opposite the table's acceleration acts on each body",
          "C": "The objects become lighter",
          "D": "Nothing; they should stay perfectly still"},
         "B",
         "An accelerating frame is non-inertial: each body of mass m feels -m*a, and "
         "that horizontal pseudo-force supplies the overturning torque."),
    sb.q("C2_spatial_relations_consistency",
         "How does the orange block's position relative to the table change?",
         {"A": "It slides steadily toward one end",
          "B": "It stays fixed on the table and moves with it",
          "C": "It drifts off the edge",
          "D": "It rotates in place"},
         "B",
         "Friction is enough to carry the orange block with the table, so it keeps "
         "its place on the surface while the table itself translates."),
    sb.q("C3_temporal_trajectory_reasoning",
         "What kind of motion does the table itself perform?",
         {"A": "Steady travel in one direction",
          "B": "A single sudden jolt and then rest",
          "C": "Repeated back-and-forth oscillation",
          "D": "It stays still the whole time"},
         "C",
         "The table's displacement is sinusoidal, so it repeatedly reverses "
         "direction throughout the sequence."),
    sb.q("C4_object_identity_persistence",
         "Is the blue block seen lying down at the end the same block that capped "
         "the stack at the start?",
         {"A": "Yes, the same block",
          "B": "No, it was substituted",
          "C": "No, the original left the frame",
          "D": "It cannot be determined"},
         "A",
         "The blue block is continuously visible and keeps its place in the stack "
         "throughout the topple."),
    sb.q("C5_metric_quantitative_stability",
         "Both objects experience exactly the same table acceleration. Why does only "
         "one fall?",
         {"A": "The fallen one is heavier",
          "B": "The fallen one is taller and narrower, so it tips at a much lower "
               "acceleration",
          "C": "The fallen one sits closer to the table edge",
          "D": "The surviving one has a smoother underside"},
         "B",
         "The tipping threshold is (b/2)/h and is independent of mass. The stack's "
         "threshold is roughly 0.24 g while the orange block's is over 3 g."),
    sb.q("C6_latent_physical_property_inference",
         "What does the orange block riding the table without sliding tell you?",
         {"A": "There is enough friction between block and table",
          "B": "The block is magnetic",
          "C": "The table is frictionless",
          "D": "The block is bolted down"},
         "A",
         "Moving with the surface rather than slipping across it means static "
         "friction was sufficient to supply the needed acceleration."),
    sb.q("C7_counterfactual_reasoning",
         "If the shaking had the same frequency but a much smaller amplitude, what "
         "would most likely happen to the tall stack?",
         {"A": "It would topple even sooner",
          "B": "It would remain standing",
          "C": "It would slide off the table instead",
          "D": "It would topple the other way"},
         "B",
         "Peak acceleration scales with amplitude. Reducing it below the stack's "
         "0.24 g threshold removes the overturning condition entirely."),
    sb.q("C8_epistemic_judgment_uncertainty",
         "From these frames alone, can you tell what is driving the table?",
         {"A": "Yes, a motor is visible beneath it",
          "B": "Yes, it is clearly a real earthquake",
          "C": "No; the frames show the motion but not its source",
          "D": "Yes, the shadows reveal the mechanism"},
         "C",
         "The oscillation is directly observable, but nothing in the frames "
         "identifies what produces it."),
    sb.q("C9_world_knowledge_grounding",
         "Why do earthquakes topple tall slender structures more readily than low "
         "wide ones?",
         {"A": "Tall structures are closer to the source of shaking",
          "B": "Ground acceleration is stronger at greater height",
          "C": "Their tipping threshold (base width over centre-of-mass height) is "
               "much smaller",
          "D": "Tall structures are always lighter"},
         "C",
         "The horizontal acceleration needed to overturn a body is set by its base "
         "width divided by its centre-of-mass height, so slender bodies fail first."),
]


def main():
    scene_dir, images_dir = sb.init(SCENE_ID, SCENE_NAME)
    sb.log("Scene %03d - %s" % (SCENE_ID, SCENE_TITLE))
    build()
    sb.setup_render(END_FRAME)
    sb.check_scene(expect_primary=1)

    sb.write_vqa(scene_dir, SCENE_ID,
                 sb.build_vqa(SCENE_ID, SCENE_TITLE, GROUP, FRAME_NOTES, VQA_QUESTIONS))
    sb.save_blend(scene_dir, SCENE_NAME)
    sb.render(scene_dir, images_dir, sb.render_frame_list(END_FRAME),
              meta={"scene_id": SCENE_ID, "title": SCENE_TITLE, "group": GROUP,
                    "primary_object": "TopBlock", "counterpart_object": "StableBlock",
                    "amplitude_m": AMPLITUDE, "frequency_hz": FREQ,
                    "peak_accel_mps2": A_MAX, "peak_accel_over_g": A_MAX / sb.G,
                    "stack_tip_threshold_g": (BLOCK_W / 2.0) / COM_H,
                    "reference_tip_threshold_g": (REF_W / 2.0) / (REF_H / 2.0),
                    "tip_start_frame": TIP_START})
    sb.log("Done.")


if __name__ == "__main__":
    main()
