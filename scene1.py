"""
Scene 001 - Inertia Drop                          Group 1: Relative Motion
===========================================================================
A cart rolls at CONSTANT velocity carrying a blue block on an outrigger arm.
The block is released mid-run.  Nothing acts on it horizontally, so it keeps
the cart's forward velocity and stays exactly abreast of the cart all the way
down to the ground.

Physics: Newton's First Law.  After release the only force is gravity (-Z):
    x(t) = x_release + v * t          (horizontal velocity unchanged)
    z(t) = z_release - g * t^2 / 2

What must be legible in the frames:
  * the block hangs on the camera side of the mast (-Y), so it is never
    occluded by the cart it is measured against;
  * block and cart shadows stay vertically aligned on the light ground,
    which is the visual proof that the horizontal gap never changes.

Run: blender --background --python scene1.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = 1
SCENE_NAME = "Scene_001_InertiaDrop"
SCENE_TITLE = "Inertia Drop"
GROUP = "Relative Motion & Reference Frames"

# --- Physics parameters ------------------------------------------------------
V_CART = 6.0            # m/s, constant for the whole run
X0 = -9.0               # cart centre at frame 1
ARM_X = 0.0             # block hangs on the cart centre-line, so
                        # "abreast" is literally true and readable
MAST_X = -1.8           # mast stands at the rear of the deck: the block falls
                        # 1.8 m clear of it, so the two never overlap on screen
MAST_Y = 0.85           # and behind the block in depth as well
BLOCK_Y = -2.6          # lands clear in FRONT of the deck, never overlapping it
HOLD_Z = 4.1            # block centre height while carried
BLOCK_SIZE = 0.7
GROUND_Z = BLOCK_SIZE / 2.0

RELEASE_FRAME = 8
END_FRAME = 33
ALL_FRAMES = range(1, END_FRAME + 1)
T_RELEASE = sb.t_of(RELEASE_FRAME)


def cart_x(frame):
    return X0 + V_CART * sb.t_of(frame)


def block_pos(frame):
    if frame <= RELEASE_FRAME:
        return (cart_x(frame) + ARM_X, BLOCK_Y, HOLD_Z)
    p0 = (cart_x(RELEASE_FRAME) + ARM_X, BLOCK_Y, HOLD_Z)
    return sb.ballistic(p0, (V_CART, 0.0, 0.0), sb.t_of(frame) - T_RELEASE,
                        ground_z=GROUND_Z, restitution=0.0, mu=1.0)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=120.0)

    # --- Cart: one empty drives deck, mast and arm together ------------------
    import bpy
    bpy.ops.object.empty_add(location=(0, 0, 0))
    cart = bpy.context.active_object
    cart.name = "CartRig"

    # The deck is the orange counterpart: every question measures the block
    # against it.  Mast and arm are hueless scenery - they only hold the block.
    deck = sb.cube("CartDeck", (4.0, 2.0, 0.4), (X0, 0.0, 0.4), sb.COUNTERPART)
    mast = sb.cube("CartMast", (0.22, 0.22, 4.8), (X0 + MAST_X, MAST_Y, 2.4), sb.SCENERY)
    # L-shaped outrigger: back along X from the mast, then out along -Y, so the
    # block is carried over open ground on the cart's centre-line.
    arm_x = sb.cube("CartArmX", (abs(MAST_X), 0.20, 0.18),
                    (X0 + (MAST_X + ARM_X) / 2.0, MAST_Y, 4.62), sb.SCENERY)
    arm_y = sb.cube("CartArmY", (0.20, MAST_Y - BLOCK_Y, 0.18),
                    (X0 + ARM_X, (MAST_Y + BLOCK_Y) / 2.0, 4.62), sb.SCENERY)
    for part in (deck, mast, arm_x, arm_y):
        part.parent = cart
    sb.anim_location(cart, ALL_FRAMES, lambda f: (cart_x(f) - X0, 0.0, 0.0))

    # --- The primary: the one blue object in the scene ----------------------
    block = sb.cube("Block", (BLOCK_SIZE,) * 3, (X0 + ARM_X, BLOCK_Y, HOLD_Z),
                    sb.PRIMARY)
    sb.anim_location(block, ALL_FRAMES, block_pos)

    # --- Camera: perpendicular to the motion, so the constant horizontal gap
    # between block and cart is measurable straight off the image ------------
    key_points = []
    for f in (1, RELEASE_FRAME, END_FRAME):
        bp = block_pos(f)
        key_points.append(bp)
        key_points.append(sb.shadow_point(bp))
        key_points.append((cart_x(f), 0.0, 4.8))
    camera = sb.add_camera((-5.0, -26.0, 5.5), (-5.0, -1.0, 2.0), lens=45.0)
    sb.frame_points(camera, key_points, margin=1.10)
    return {"block": block, "deck": deck}


FRAME_NOTES = {
    "t0": "Cart rolling at constant velocity, blue block held on the outrigger",
    "t1": "Block released; it is still level with the cart",
    "t2": "Block falling, still directly abreast of the cart",
    "t3": "Block has landed, still abreast of the cart",
}

VQA_QUESTIONS = [
    sb.q("C1_reference_frame_reasoning",
         "While the block falls it appears to drift backward relative to the moving "
         "cart's frame. What actually causes that appearance?",
         {"A": "A backward horizontal force acts on the block after release",
          "B": "Air resistance pushes the block backward",
          "C": "Nothing does; the block does not drift backward relative to the cart",
          "D": "Gravity pulls the block diagonally backward"},
         "C",
         "The cart moves at constant velocity, so the cart frame is inertial. The "
         "block keeps the same horizontal velocity and stays abreast of the cart."),
    sb.q("C2_spatial_relations_consistency",
         "How does the horizontal alignment between the block and the cart change "
         "from release to landing?",
         {"A": "The block gradually moves ahead of the cart",
          "B": "The block gradually falls behind the cart",
          "C": "The block stays horizontally aligned with the cart",
          "D": "The alignment cannot be determined from the frames"},
         "C",
         "Block and cart share the same constant horizontal velocity, so their "
         "horizontal separation is fixed. Their ground shadows stay aligned."),
    sb.q("C3_temporal_trajectory_reasoning",
         "In the ground (world) frame, what shape is the block's path after release?",
         {"A": "A straight vertical line",
          "B": "A straight diagonal line",
          "C": "A curved parabolic path",
          "D": "A zigzag path"},
         "C",
         "Constant horizontal velocity plus constant downward acceleration gives a "
         "parabola."),
    sb.q("C4_object_identity_persistence",
         "Is the block that lands on the ground the same one released from the cart?",
         {"A": "Yes, it is the same block",
          "B": "No, it is swapped for another block in mid-air",
          "C": "No, the original block disappears and a new one falls",
          "D": "It cannot be determined from the frames"},
         "A",
         "The block is visible in every frame on a continuous trajectory, with no "
         "disappearance or substitution."),
    sb.q("C5_metric_quantitative_stability",
         "What happens to the horizontal distance between the block and the cart "
         "during the fall?",
         {"A": "It increases steadily",
          "B": "It decreases steadily",
          "C": "It stays constant",
          "D": "It changes unpredictably"},
         "C",
         "Equal horizontal velocities mean the horizontal gap is constant."),
    sb.q("C6_latent_physical_property_inference",
         "What can be inferred about horizontal forces on the block after release?",
         {"A": "A forward horizontal force acts on the block",
          "B": "A backward horizontal force acts on the block",
          "C": "No horizontal force acts on the block",
          "D": "The direction of the force cannot be determined"},
         "C",
         "Unchanging horizontal velocity implies zero net horizontal force."),
    sb.q("C7_counterfactual_reasoning",
         "If the cart had been accelerating forward instead of moving at constant "
         "velocity, where would the block land relative to the cart?",
         {"A": "Ahead of the cart",
          "B": "Behind the cart",
          "C": "At the same horizontal position as the cart",
          "D": "Directly below its release point in the camera frame"},
         "B",
         "The block keeps only the velocity it had at release, while the cart keeps "
         "gaining speed, so the cart ends up ahead."),
    sb.q("C8_epistemic_judgment_uncertainty",
         "From the frames alone, what can be concluded about the block's mass?",
         {"A": "The block is heavy",
          "B": "The block is light",
          "C": "The block has the same mass as the cart",
          "D": "The mass cannot be determined"},
         "D",
         "In free fall all masses follow the same trajectory, so the motion carries "
         "no information about mass."),
    sb.q("C9_world_knowledge_grounding",
         "Why does the block not fall straight down relative to the ground?",
         {"A": "Gravity pulls it diagonally",
          "B": "Air resistance pushes it sideways",
          "C": "It keeps the cart's horizontal velocity because of inertia",
          "D": "The ground pulls it forward"},
         "C",
         "Gravity acts only vertically; the horizontal motion it already had "
         "persists because no horizontal force acts on it."),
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
                    "cart_velocity_mps": V_CART, "cart_acceleration_mps2": 0.0,
                    "release_frame": RELEASE_FRAME, "gravity_mps2": sb.G})
    sb.log("Done.")


if __name__ == "__main__":
    main()
