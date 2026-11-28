"""
Scene 002 - Acceleration Drop                     Group 1: Relative Motion
===========================================================================
The same rig as Scene 001, with one change: the cart ACCELERATES.  The blue
block is released mid-run and keeps only the velocity it had at that instant,
while the cart keeps gaining speed.  The block therefore falls steadily
BEHIND the cart - the direct contrast with Scene 001.

Physics: after release the block is a free projectile with
    v_release = a * t_release           (the cart's speed at that instant)
    x_block(t) = x_release + v_release * t
while the cart continues as
    x_cart(t)  = x0 + a * t^2 / 2
The gap grows as (a/2)(t - t_release)^2, i.e. quadratically.

Legibility: the mast is 1.8 m behind the block's fall line, so the two never
overlap on screen, and the widening gap is readable from the ground shadows.

Run: blender --background --python scene2.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = 2
SCENE_NAME = "Scene_002_AccelerationDrop"
SCENE_TITLE = "Acceleration Drop"
GROUP = "Relative Motion & Reference Frames"

# --- Physics parameters ------------------------------------------------------
A_CART = 5.0            # m/s^2, constant acceleration from rest
X0 = -10.0
ARM_X = 0.0
MAST_X = -1.8
MAST_Y = 0.85
BLOCK_Y = -2.6
HOLD_Z = 4.1
BLOCK_SIZE = 0.7
GROUND_Z = BLOCK_SIZE / 2.0

RELEASE_FRAME = 8
END_FRAME = 33
ALL_FRAMES = range(1, END_FRAME + 1)
T_RELEASE = sb.t_of(RELEASE_FRAME)
V_RELEASE = A_CART * T_RELEASE          # the block's frozen horizontal speed


def cart_x(frame):
    t = sb.t_of(frame)
    return X0 + 0.5 * A_CART * t * t


def block_pos(frame):
    if frame <= RELEASE_FRAME:
        return (cart_x(frame) + ARM_X, BLOCK_Y, HOLD_Z)
    p0 = (cart_x(RELEASE_FRAME) + ARM_X, BLOCK_Y, HOLD_Z)
    return sb.ballistic(p0, (V_RELEASE, 0.0, 0.0), sb.t_of(frame) - T_RELEASE,
                        ground_z=GROUND_Z, restitution=0.0, mu=1.0)


def build():
    import bpy
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=120.0)

    bpy.ops.object.empty_add(location=(0, 0, 0))
    cart = bpy.context.active_object
    cart.name = "CartRig"

    deck = sb.cube("CartDeck", (4.0, 2.0, 0.4), (X0, 0.0, 0.4), sb.COUNTERPART)
    mast = sb.cube("CartMast", (0.22, 0.22, 4.8), (X0 + MAST_X, MAST_Y, 2.4), sb.SCENERY)
    arm_x = sb.cube("CartArmX", (abs(MAST_X), 0.20, 0.18),
                    (X0 + (MAST_X + ARM_X) / 2.0, MAST_Y, 4.62), sb.SCENERY)
    arm_y = sb.cube("CartArmY", (0.20, MAST_Y - BLOCK_Y, 0.18),
                    (X0 + ARM_X, (MAST_Y + BLOCK_Y) / 2.0, 4.62), sb.SCENERY)
    for part in (deck, mast, arm_x, arm_y):
        part.parent = cart
    sb.anim_location(cart, ALL_FRAMES, lambda f: (cart_x(f) - X0, 0.0, 0.0))

    block = sb.cube("Block", (BLOCK_SIZE,) * 3, (X0 + ARM_X, BLOCK_Y, HOLD_Z),
                    sb.PRIMARY)
    sb.anim_location(block, ALL_FRAMES, block_pos)

    key_points = []
    for f in (1, RELEASE_FRAME, END_FRAME):
        bp = block_pos(f)
        key_points.append(bp)
        key_points.append(sb.shadow_point(bp))
        key_points.append((cart_x(f), 0.0, 4.8))
    camera = sb.add_camera((-6.0, -26.0, 5.5), (-6.0, -1.0, 2.0), lens=45.0)
    sb.frame_points(camera, key_points, margin=1.10)
    return {"block": block, "deck": deck}


FRAME_NOTES = {
    "t0": "Cart accelerating from rest, blue block held on the outrigger",
    "t1": "Block released; it is still level with the cart",
    "t2": "Block falling while the cart pulls ahead",
    "t3": "Block has landed clearly behind the cart",
}

VQA_QUESTIONS = [
    sb.q("C1_reference_frame_reasoning",
         "In the accelerating cart's own frame, how does the released block appear "
         "to move horizontally?",
         {"A": "It stays directly alongside the cart",
          "B": "It appears to accelerate backward",
          "C": "It appears to accelerate forward",
          "D": "It appears to move backward at a constant speed"},
         "B",
         "The cart frame is non-inertial. In it the block appears pushed backward "
         "by a pseudo-force of magnitude m*a, so it accelerates rearward."),
    sb.q("C2_spatial_relations_consistency",
         "How does the horizontal gap between the block and the cart change after "
         "release?",
         {"A": "It stays constant",
          "B": "It grows, and grows faster as time passes",
          "C": "It grows at a steady rate",
          "D": "It shrinks"},
         "B",
         "The gap is (a/2)(t - t_release)^2, which is quadratic, so it widens at an "
         "increasing rate."),
    sb.q("C3_temporal_trajectory_reasoning",
         "In the ground frame, what is the block's path after release?",
         {"A": "A parabola",
          "B": "A straight vertical drop",
          "C": "An accelerating forward curve that outruns the cart",
          "D": "A backward-curving arc"},
         "A",
         "Constant horizontal velocity with constant downward acceleration is a "
         "parabola, exactly as in the constant-velocity case."),
    sb.q("C4_object_identity_persistence",
         "Is the block that lands the same object that was released?",
         {"A": "Yes, it is the same block",
          "B": "No, it is swapped in mid-air",
          "C": "No, the block vanishes and another appears",
          "D": "It cannot be determined"},
         "A",
         "The block follows one continuous visible trajectory throughout."),
    sb.q("C5_metric_quantitative_stability",
         "Compared with Scene 001, where the cart moved at constant velocity, where "
         "does the block land relative to the cart here?",
         {"A": "At the same place, still abreast of the cart",
          "B": "Further ahead of the cart",
          "C": "Behind the cart",
          "D": "The landing point does not depend on the cart's motion"},
         "C",
         "The cart keeps accelerating after release while the block does not, so "
         "the cart ends up ahead and the block lands behind it."),
    sb.q("C6_latent_physical_property_inference",
         "What does the growing gap reveal about the cart after the release?",
         {"A": "The cart is still being driven forward, so it keeps speeding up",
          "B": "The cart is slowing down",
          "C": "The cart is moving at constant speed",
          "D": "Nothing can be inferred about the cart"},
         "A",
         "A gap that widens quadratically means the cart's velocity keeps "
         "increasing, so a forward driving force still acts on it."),
    sb.q("C7_counterfactual_reasoning",
         "If the cart had stopped accelerating at the exact instant of release, "
         "where would the block have landed relative to the cart?",
         {"A": "Behind the cart, as it does here",
          "B": "Still directly abreast of the cart",
          "C": "Ahead of the cart",
          "D": "It would not have landed at all"},
         "B",
         "Both would then share the same constant horizontal velocity, reproducing "
         "the Scene 001 result of zero relative horizontal motion."),
    sb.q("C8_epistemic_judgment_uncertainty",
         "From the frames alone, can the block's mass be determined?",
         {"A": "Yes, it is heavy because it falls quickly",
          "B": "Yes, it is light because it lags behind",
          "C": "Yes, it equals the cart's mass",
          "D": "No, the trajectory is independent of mass"},
         "D",
         "Projectile motion under gravity is mass-independent, so the frames carry "
         "no information about mass."),
    sb.q("C9_world_knowledge_grounding",
         "Why does the block fail to keep up with the cart?",
         {"A": "Air resistance slows the block",
          "B": "Gravity has a backward component",
          "C": "Nothing pushes the block forward once released, so its horizontal "
               "speed is fixed while the cart's keeps rising",
          "D": "The block becomes heavier as it falls"},
         "C",
         "Once released the block has no horizontal force on it, so it keeps a "
         "constant horizontal speed while the driven cart continues to accelerate."),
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
                    "primary_object": "Block", "counterpart_object": "CartDeck",
                    "cart_acceleration_mps2": A_CART,
                    "release_frame": RELEASE_FRAME,
                    "release_velocity_mps": V_RELEASE, "gravity_mps2": sb.G})
    sb.log("Done.")


if __name__ == "__main__":
    main()
