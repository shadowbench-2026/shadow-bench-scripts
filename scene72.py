"""
Scene 072 - Uneven Ground                      Group 4: Stability & Equilibrium
===============================================================================
Two bodies stand on the same sloping wedge.  The tall stack, capped by the
blue primary block, has a centre of mass whose vertical projection falls
OUTSIDE its downhill base edge, so it topples.  The short, wide orange block
beside it keeps its centre of mass well inside its base, so it stays put.

Physics: a body on a slope of angle A tips when  tan(A) > (b/2) / h, where b
is the base width along the slope and h the centre-of-mass height above it.
    slope        atan(2.6 / 13.0) = 11.31 deg   ->  tan = 0.200
    tall stack   (0.9 / 2) / 1.16 = 0.388  >  0.200   -> stable on the slope
    ...so the stack is given a base narrow enough to fail:
    tall stack   (0.42 / 2) / 1.16 = 0.181  <  0.200  -> TOPPLES
    orange block (1.8 / 2) / 0.35 = 2.571   >  0.200  -> STAYS
Both sit on the same surface with the same friction, so the slope together
with the geometry is the entire explanation.

Legibility: the wedge is a true triangular prism resting on the ground, so the
slope is unmistakable and no part of it sinks below the receiver plane.

Run: blender --background --python scene72.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = 72
SCENE_NAME = "Scene_072_UnevenGround"
SCENE_TITLE = "Uneven Ground"
GROUP = "Stability & Equilibrium"

# --- Wedge -------------------------------------------------------------------
RAMP_LEN = 13.0
RAMP_WID = 6.0
RAMP_RISE = 2.6                       # rises toward +X
SLOPE = sb.slope_angle(RAMP_LEN, RAMP_RISE)
RAMP_X0 = -RAMP_LEN / 2.0             # x of the low end

# --- Tall stack (topples) ----------------------------------------------------
BLOCK_W = 0.42                        # narrow base along the slope
BLOCK_D = 0.95                        # deep enough to read as a stack, not a post
BLOCK_H = 0.58
N_BLOCKS = 4
STACK_S = 7.4                         # distance from the low end, along X
COM_H = N_BLOCKS * BLOCK_H / 2.0

# --- Orange reference (stays) ------------------------------------------------
REF_W, REF_D, REF_H = 1.8, 1.4, 0.7
REF_S = 10.6

TIP_START = 10
TIP_DURATION = 18
END_FRAME = 34
ALL_FRAMES = range(1, END_FRAME + 1)


def surface_z(x):
    """Height of the wedge's sloping face directly above world x."""
    return (x - RAMP_X0) * math.tan(SLOPE)


def tip_angle(frame):
    """Rotation about the downhill base edge; accelerates as it goes over."""
    span = sb.t_of(TIP_START + TIP_DURATION) - sb.t_of(TIP_START)
    return -sb.topple_angle(sb.t_of(frame), sb.t_of(TIP_START), span,
                            final=math.pi / 2.0 - SLOPE)


def build():
    import bpy
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=90.0)

    sb.wedge("Ramp", RAMP_LEN, RAMP_WID, RAMP_RISE, (0.0, 0.0, 0.0),
             sb.SCENERY_LIGHT)

    # Pivot empty at the DOWNHILL base edge of the tall stack, lying on the
    # slope surface and tilted to match it.
    pivot_x = RAMP_X0 + STACK_S - BLOCK_W / 2.0
    pivot = bpy.data.objects.new("TipPivot", None)
    bpy.context.collection.objects.link(pivot)
    pivot.location = (pivot_x, 0.0, surface_z(pivot_x))
    pivot.rotation_euler = (0.0, -SLOPE, 0.0)

    # Tall stack: three hueless blocks plus the BLUE primary on top, so the
    # capping block's arc is the single clearest cue that the stack went over.
    for i in range(N_BLOCKS):
        is_top = (i == N_BLOCKS - 1)
        block = sb.cube("TopBlock" if is_top else "Stack%d" % i,
                        (BLOCK_W, BLOCK_D, BLOCK_H), (0.0, 0.0, 0.0),
                        sb.PRIMARY if is_top else
                        (sb.SCENERY if i % 2 else sb.SCENERY_LIGHT))
        block.parent = pivot
        # Local frame of the pivot: back up the slope by half a width, and up
        # by however many blocks sit below this one.
        block.location = (BLOCK_W / 2.0, 0.0, (i + 0.5) * BLOCK_H)

    sb.anim_rotation(pivot, ALL_FRAMES,
                     lambda f: (0.0, -SLOPE + tip_angle(f), 0.0))

    # Orange reference: same slope, same friction, but short and wide.
    ref_x = RAMP_X0 + REF_S
    ref = sb.cube("StableBlock", (REF_W, REF_D, REF_H), (0.0, 0.0, 0.0),
                  sb.COUNTERPART)
    ref.rotation_euler = (0.0, -SLOPE, 0.0)
    ref.location = (ref_x - (REF_H / 2.0) * math.sin(SLOPE),
                    0.0,
                    surface_z(ref_x) + (REF_H / 2.0) * math.cos(SLOPE))

    stack_top = surface_z(RAMP_X0 + STACK_S) + N_BLOCKS * BLOCK_H
    key = [(RAMP_X0 + STACK_S, 0.0, stack_top),
           (RAMP_X0 + STACK_S - 2.8, 0.0, surface_z(RAMP_X0 + STACK_S - 2.8)),
           (ref_x + REF_W, 0.0, surface_z(ref_x) + REF_H),
           (RAMP_X0 + 0.5, 0.0, 0.0),
           sb.shadow_point((RAMP_X0 + STACK_S, 0.0, stack_top))]
    camera = sb.add_camera((-1.5, -15.0, 6.0), (0.5, 0.0, 2.0), lens=45.0)
    sb.frame_points(camera, key, margin=1.12)


FRAME_NOTES = {
    "t0": "Tall blue-capped stack and short orange block, both upright on the slope",
    "t1": "The tall stack begins to rotate about its downhill base edge",
    "t2": "The stack is past its tipping point and accelerating over",
    "t3": "The stack lies on the slope; the orange block has not moved at all",
}

VQA_QUESTIONS = [
    sb.q("C1_reference_frame_reasoning",
         "Both objects are placed square to the sloping surface. Relative to TRUE "
         "vertical, how do they start out?",
         {"A": "Both start tilted by the slope angle",
          "B": "Both start perfectly upright",
          "C": "Only the orange block starts tilted",
          "D": "Only the blue-capped stack starts tilted"},
         "A",
         "Sitting square on a slope means both lean from true vertical by exactly "
         "the slope angle."),
    sb.q("C2_spatial_relations_consistency",
         "At the instant the tall stack starts to move, where is its centre of mass "
         "relative to its base?",
         {"A": "Directly above the middle of its base",
          "B": "Beyond its downhill base edge",
          "C": "Beyond its uphill base edge",
          "D": "Below the base"},
         "B",
         "Tipping begins exactly when the centre of mass passes outside the "
         "downhill edge, so gravity's torque rotates the body over."),
    sb.q("C3_temporal_trajectory_reasoning",
         "How does the tall stack's rate of rotation change as it falls?",
         {"A": "It rotates at a constant rate",
          "B": "It starts fast and slows down",
          "C": "It starts slow and speeds up",
          "D": "It rotates, stops, then rotates again"},
         "C",
         "The overturning torque grows as the stack leans further, so angular speed "
         "increases throughout the fall."),
    sb.q("C4_object_identity_persistence",
         "The blue block caps the stack at the start and lies near the slope at the "
         "end. Is it the same block?",
         {"A": "Yes, it is carried down by the toppling stack",
          "B": "No, a different block has been substituted",
          "C": "No, the blue block was removed and redrawn lower",
          "D": "It cannot be determined"},
         "A",
         "The blue block stays rigidly attached to the stack and traces one "
         "continuous arc about the pivot edge."),
    sb.q("C5_metric_quantitative_stability",
         "Why does the orange block stay put on the very same slope?",
         {"A": "It is heavier",
          "B": "It is wide and low, so its centre of mass stays inside its base",
          "C": "There is more friction beneath it",
          "D": "It is fixed to the ramp"},
         "B",
         "Tipping depends on base width over centre-of-mass height. The orange "
         "block's ratio far exceeds the slope's tangent, so it cannot tip."),
    sb.q("C6_latent_physical_property_inference",
         "What single geometric property best distinguishes the body that fell from "
         "the one that did not?",
         {"A": "Its colour",
          "B": "Its total mass",
          "C": "Its ratio of height to base width",
          "D": "Its distance from the camera"},
         "C",
         "Toppling on a slope is set by aspect ratio: tall and narrow tips, short "
         "and wide does not. Mass cancels out of the condition entirely."),
    sb.q("C7_counterfactual_reasoning",
         "If the same tall stack had been built on level ground instead, what would "
         "have happened?",
         {"A": "It would have toppled the same way",
          "B": "It would have stayed standing",
          "C": "It would have slid without toppling",
          "D": "It would have toppled uphill"},
         "B",
         "On level ground the centre of mass projects inside the base, so there is "
         "no overturning torque and the stack stands."),
    sb.q("C8_epistemic_judgment_uncertainty",
         "From these frames, can the coefficient of friction between the stack and "
         "the slope be determined?",
         {"A": "Yes, it is zero because the stack moved",
          "B": "Yes, it is very high",
          "C": "No; the stack tipped rather than slid, so friction is not revealed",
          "D": "Yes, it equals the tangent of the slope angle"},
         "C",
         "The failure mode was toppling, not sliding. Friction was enough to prevent "
         "sliding, but its actual value is unobservable here."),
    sb.q("C9_world_knowledge_grounding",
         "In which direction does a body on a slope topple?",
         {"A": "Downhill, the way the slope descends",
          "B": "Uphill",
          "C": "Sideways, across the slope",
          "D": "In an unpredictable direction"},
         "A",
         "Gravity's torque about the downhill base edge drives the rotation downhill."),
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
                    "slope_deg": math.degrees(SLOPE),
                    "slope_tangent": math.tan(SLOPE),
                    "stack_tip_ratio": (BLOCK_W / 2.0) / COM_H,
                    "reference_tip_ratio": (REF_W / 2.0) / (REF_H / 2.0),
                    "tip_start_frame": TIP_START})
    sb.log("Done.")


if __name__ == "__main__":
    main()
