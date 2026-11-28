"""
Scene 071 - Tensegrity (Fake)                  Group 4: Stability & Equilibrium
===============================================================================
A blue platform appears to float above an orange pedestal, joined only by
slack-looking cords.  It is not floating: a single thin strut at the BACK
carries the whole load in compression.

The giveaway is the shadow.  The strut is nearly edge-on to the camera and
easy to miss, but the sun throws its shadow across the light ground, where the
unbroken line from pedestal to platform is plainly visible.  An amber test
weight is then dropped onto the platform and nothing moves, confirming a rigid
load path rather than a balancing trick.

Physics: static equilibrium.  The strut is in compression carrying the
platform weight plus the dropped weight; the cords carry nothing.  A genuinely
unsupported platform would accelerate downward at g.

Run: blender --background --python scene71.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = 71
SCENE_NAME = "Scene_071_TensegrityFake"
SCENE_TITLE = "Tensegrity (Fake)"
GROUP = "Stability & Equilibrium"

# --- Geometry ----------------------------------------------------------------
BASE_TOP = 0.5                  # top face of the orange pedestal
PLATFORM_Z = 3.0                # centre height of the blue platform
PLATFORM_T = 0.30               # platform thickness
PLATFORM_BOTTOM = PLATFORM_Z - PLATFORM_T / 2.0
STRUT_Y = 0.80                  # the strut hides at the back of the gap
STRUT_W = 0.14

WEIGHT_SIZE = 0.6
WEIGHT_REST_Z = PLATFORM_Z + PLATFORM_T / 2.0 + WEIGHT_SIZE / 2.0
WEIGHT_START_Z = 6.4
DROP_FRAME = 8
END_FRAME = 36
ALL_FRAMES = range(1, END_FRAME + 1)
T_DROP = sb.t_of(DROP_FRAME)


def weight_pos(frame):
    """Free fall onto the platform, then rest.  The platform never moves."""
    if frame <= DROP_FRAME:
        return (-0.6, -0.5, WEIGHT_START_Z)
    return sb.ballistic((-0.6, -0.5, WEIGHT_START_Z), (0.0, 0.0, 0.0),
                        sb.t_of(frame) - T_DROP,
                        ground_z=WEIGHT_REST_Z, restitution=0.0, mu=1.0)


def build():
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=80.0)

    # Orange pedestal: the body the platform is measured against.
    sb.cube("Pedestal", (2.6, 2.2, BASE_TOP), (0.0, 0.0, BASE_TOP / 2.0),
            sb.COUNTERPART)

    # The real load path: one slim compression strut at the back.  Hueless
    # scenery, because the question is about the platform, not the strut.
    strut_h = PLATFORM_BOTTOM - BASE_TOP
    sb.cube("HiddenStrut", (STRUT_W, STRUT_W, strut_h),
            (0.0, STRUT_Y, BASE_TOP + strut_h / 2.0), sb.SCENERY)

    # Decorative cords at the front corners; they look like the tensegrity
    # tension members but carry no load.
    for i, x in enumerate((-1.05, 1.05)):
        sb.cylinder("Cord%d" % i, 0.035, strut_h,
                    (x, -0.75, BASE_TOP + strut_h / 2.0), sb.SCENERY_LIGHT)

    # The primary: the apparently floating blue platform.
    sb.cube("FloatingPlatform", (3.2, 2.2, PLATFORM_T), (0.0, 0.0, PLATFORM_Z),
            sb.PRIMARY)

    # Amber test weight, dropped to prove the platform is rigidly supported.
    weight = sb.cube("TestWeight", (WEIGHT_SIZE,) * 3,
                     (-0.6, -0.5, WEIGHT_START_Z), sb.THIRD)
    sb.anim_location(weight, ALL_FRAMES, weight_pos)

    key = [(0.0, 0.0, 0.0), (0.0, 0.0, PLATFORM_Z + 0.6),
           (-0.6, -0.5, WEIGHT_START_Z),
           sb.shadow_point((0.0, STRUT_Y, PLATFORM_BOTTOM)),
           sb.shadow_point((1.6, 0.0, PLATFORM_Z))]
    camera = sb.add_camera((-4.5, -13.0, 6.2), (0.0, 0.0, 1.9), lens=45.0)
    sb.frame_points(camera, key, margin=1.16)


FRAME_NOTES = {
    "t0": "Blue platform apparently floating above the orange pedestal",
    "t1": "Amber test weight released above the platform",
    "t2": "Weight falling toward the platform",
    "t3": "Weight resting on the platform; the platform has not moved at all",
}

VQA_QUESTIONS = [
    sb.q("C1_reference_frame_reasoning",
         "The camera does not move in this sequence. What does that tell you about "
         "the blue platform's stillness?",
         {"A": "Nothing; the platform could still be moving with the camera",
          "B": "The platform is genuinely stationary in the world frame",
          "C": "The platform must be falling at constant speed",
          "D": "The platform is rotating about the camera axis"},
         "B",
         "With a fixed camera and a fixed ground, an object whose image does not "
         "change is stationary in the world frame."),
    sb.q("C2_spatial_relations_consistency",
         "What does the shadow cast on the ground show between the pedestal and the "
         "blue platform?",
         {"A": "A clear gap, proving nothing connects them",
          "B": "An unbroken shadow line, revealing a solid strut bridging the gap",
          "C": "Two separate shadows that never touch",
          "D": "No shadow is cast by either object"},
         "B",
         "The rear strut is nearly edge-on to the camera but casts a continuous "
         "shadow, which reveals the hidden load path."),
    sb.q("C3_temporal_trajectory_reasoning",
         "How does the blue platform's height change over the sequence?",
         {"A": "It sinks steadily under the added weight",
          "B": "It drops sharply when the weight lands",
          "C": "It stays exactly constant throughout",
          "D": "It rises slightly as the weight approaches"},
         "C",
         "The platform is rigidly supported, so adding the weight produces no "
         "visible displacement."),
    sb.q("C4_object_identity_persistence",
         "Is the amber weight resting on the platform the same one that was released?",
         {"A": "Yes, it is the same weight",
          "B": "No, it is replaced in mid-air",
          "C": "No, the original disappears behind the platform",
          "D": "It cannot be determined"},
         "A",
         "The weight is continuously visible on a single falling trajectory."),
    sb.q("C5_metric_quantitative_stability",
         "Is this structure a true tensegrity, held only by tension members?",
         {"A": "Yes, the cords alone carry the load",
          "B": "No, a rigid compression strut carries the load",
          "C": "Yes, it is balanced by magnetism",
          "D": "It cannot be decided from the frames"},
         "B",
         "The shadow shows a continuous rigid strut, and the platform does not "
         "deflect when loaded, so the load path is compression, not tension."),
    sb.q("C6_latent_physical_property_inference",
         "What does the platform's complete lack of movement when the weight lands "
         "imply about its support?",
         {"A": "The support is stiff and rigid",
          "B": "The support is a soft spring",
          "C": "There is no support at all",
          "D": "The support is a loose rope"},
         "A",
         "A soft or slack support would visibly deflect or swing on impact; zero "
         "deflection indicates a stiff compression member."),
    sb.q("C7_counterfactual_reasoning",
         "If the rear strut were removed just before the weight landed, what would "
         "happen to the blue platform?",
         {"A": "It would stay in place, held by the cords",
          "B": "It would rise",
          "C": "It would fall to the pedestal under gravity",
          "D": "It would stay up but tilt slowly"},
         "C",
         "The cords carry no load, so removing the only compression member leaves "
         "gravity unopposed and the platform falls."),
    sb.q("C8_epistemic_judgment_uncertainty",
         "Judging only from a single frame taken before the weight was released, "
         "could you tell whether the platform was supported?",
         {"A": "Yes, from the platform's colour",
          "B": "Yes, from the shadow on the ground",
          "C": "No, a single frame is never sufficient",
          "D": "No, because the strut is invisible from every angle"},
         "B",
         "The shadow encodes the strut even in one static frame, which is the point "
         "of the scene: indirect evidence resolves the ambiguity."),
    sb.q("C9_world_knowledge_grounding",
         "Why can an object not simply hang in mid-air with nothing supporting it?",
         {"A": "Because air pressure pushes it down",
          "B": "Because unbalanced gravity would accelerate it downward",
          "C": "Because objects are attracted to the nearest surface",
          "D": "Because shadows exert force on objects"},
         "B",
         "An unsupported body has a net downward force and must accelerate at g; "
         "remaining still requires an upward force from a support."),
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
                    "primary_object": "FloatingPlatform",
                    "counterpart_object": "Pedestal",
                    "hidden_support": "HiddenStrut", "drop_frame": DROP_FRAME,
                    "platform_displacement_m": 0.0})
    sb.log("Done.")


if __name__ == "__main__":
    main()
