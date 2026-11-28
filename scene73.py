"""
Scene 073 - Wind Topple                        Group 4: Stability & Equilibrium
===============================================================================
On perfectly LEVEL ground, a tall blue-capped tower topples sideways with
nothing visible touching it.  Two slender hueless posts nearby go over the same
way a few frames later, while the short wide orange block never moves.

The cause is an invisible horizontal force - wind.  The evidence for it is
entirely indirect:
  * the ground is level (the orange block sits square, and its shadow shows no
    slope), so gravity alone cannot produce an overturning torque;
  * every tall object rotates in the SAME direction, which rules out a local
    nudge and indicates a directional field acting over the whole scene;
  * the short wide object is unaffected, exactly as a wind load should behave,
    since overturning torque scales with exposed height.

Physics: a horizontal force F applied at height h overturns a body when
    F * h  >  W * (b / 2)
with W the weight and b the base width.  Tall and narrow fails first; short
and wide survives the same wind.

Run: blender --background --python scene73.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb_common as sb

SCENE_ID = 73
SCENE_NAME = "Scene_073_WindTopple"
SCENE_TITLE = "Wind Topple"
GROUP = "Stability & Equilibrium"

BLOCK_W = 0.55                 # tower footprint along the wind direction
BLOCK_D = 0.95
BLOCK_H = 0.52
N_BLOCKS = 5
TOWER_X = -1.0

POST_H = 2.4
POST_R = 0.14

REF_W, REF_D, REF_H = 1.9, 1.3, 0.62
REF_X = 3.4

TIP_START = 9
TIP_DURATION = 17
END_FRAME = 34
ALL_FRAMES = range(1, END_FRAME + 1)
# Wind blows toward -X, so everything tall rotates the same way, about its
# own downwind base edge.
WIND_SIGN = -1.0


def tip_angle(frame, start, duration):
    span = sb.t_of(start + duration) - sb.t_of(start)
    return WIND_SIGN * sb.topple_angle(sb.t_of(frame), sb.t_of(start), span,
                                       final=math.pi / 2.0)


def build():
    import bpy
    sb.reset()
    sb.add_sun()
    sb.add_ground(size=90.0)

    # --- The tower: pivot on its DOWNWIND base edge (-X side) ---------------
    pivot_x = TOWER_X - BLOCK_W / 2.0
    pivot = bpy.data.objects.new("TowerPivot", None)
    bpy.context.collection.objects.link(pivot)
    pivot.location = (pivot_x, 0.0, 0.0)
    for i in range(N_BLOCKS):
        is_top = (i == N_BLOCKS - 1)
        block = sb.cube("TopBlock" if is_top else "Tower%d" % i,
                        (BLOCK_W, BLOCK_D, BLOCK_H), (0.0, 0.0, 0.0),
                        sb.PRIMARY if is_top else
                        (sb.SCENERY if i % 2 else sb.SCENERY_LIGHT))
        block.parent = pivot
        block.location = (BLOCK_W / 2.0, 0.0, (i + 0.5) * BLOCK_H)
    sb.anim_rotation(pivot, ALL_FRAMES,
                     lambda f: (0.0, -tip_angle(f, TIP_START, TIP_DURATION), 0.0))

    # --- Two slender posts: same wind, same direction, slightly later -------
    for idx, (px, py, delay) in enumerate(((0.9, 2.2, 4), (-2.6, -1.9, 7))):
        ppivot = bpy.data.objects.new("PostPivot%d" % idx, None)
        bpy.context.collection.objects.link(ppivot)
        ppivot.location = (px - POST_R, py, 0.0)
        post = sb.cylinder("Post%d" % idx, POST_R, POST_H, (0.0, 0.0, 0.0),
                           sb.SCENERY)
        post.parent = ppivot
        post.location = (POST_R, 0.0, POST_H / 2.0)
        sb.anim_rotation(ppivot, ALL_FRAMES,
                         lambda f, d=delay: (0.0, -tip_angle(f, TIP_START + d,
                                                             TIP_DURATION), 0.0))

    # --- Orange reference: short, wide, unmoved by the same wind ------------
    sb.cube("StableBlock", (REF_W, REF_D, REF_H), (REF_X, 0.0, REF_H / 2.0),
            sb.COUNTERPART)

    tower_top = N_BLOCKS * BLOCK_H
    key = [(TOWER_X, 0.0, tower_top), (TOWER_X - tower_top, 0.0, 0.0),
           (REF_X + REF_W, 0.0, REF_H), (-3.6, 0.0, 0.0),
           sb.shadow_point((TOWER_X, 0.0, tower_top))]
    camera = sb.add_camera((0.5, -14.0, 4.6), (0.4, 0.0, 1.2), lens=45.0)
    sb.frame_points(camera, key, margin=1.12)


FRAME_NOTES = {
    "t0": "Tall blue-capped tower, two slim posts and a wide orange block, all upright",
    "t1": "The tower begins to rotate; nothing is touching it",
    "t2": "The posts follow, rotating the same way; the orange block is unmoved",
    "t3": "All tall objects lie in the same direction; the orange block still stands",
}

VQA_QUESTIONS = [
    sb.q("C1_reference_frame_reasoning",
         "The camera and the ground are both fixed. What does the tower's changing "
         "outline mean?",
         {"A": "The tower is genuinely rotating in the world frame",
          "B": "Only the camera is rotating",
          "C": "The ground is tilting beneath the tower",
          "D": "Nothing can be concluded"},
         "A",
         "With a static camera and a static level ground, a changing outline can "
         "only be real motion of the object itself."),
    sb.q("C2_spatial_relations_consistency",
         "How do the toppling directions of the tower and the two posts compare?",
         {"A": "They all fall in the same direction",
          "B": "They fall in opposite directions",
          "C": "They fall toward a common centre point",
          "D": "They fall in random, unrelated directions"},
         "A",
         "A shared direction indicates a uniform directional influence across the "
         "scene rather than separate local disturbances."),
    sb.q("C3_temporal_trajectory_reasoning",
         "What is the order of events?",
         {"A": "The posts fall first, then the tower",
          "B": "The tower starts first, and the posts follow",
          "C": "Everything falls at exactly the same instant",
          "D": "The orange block falls first"},
         "B",
         "The tower begins rotating several frames before either post."),
    sb.q("C4_object_identity_persistence",
         "The blue block is at the top of the tower at first, and near the ground at "
         "the end. What happened to it?",
         {"A": "It stayed attached and was carried down by the falling tower",
          "B": "It was replaced by a different block",
          "C": "It detached and fell on its own",
          "D": "It cannot be determined"},
         "A",
         "The blue block keeps a fixed position within the tower throughout, tracing "
         "a single arc about the tower's base edge."),
    sb.q("C5_metric_quantitative_stability",
         "Why does the wide orange block remain standing while the tall objects fall?",
         {"A": "It is shielded by the tower",
          "B": "Its base is wide and its exposed height small, so the overturning "
               "torque never exceeds its restoring torque",
          "C": "It is made of a different material",
          "D": "It is fixed to the ground"},
         "B",
         "Overturning needs F*h to exceed W*b/2. Large b and small h make that "
         "condition very hard to satisfy."),
    sb.q("C6_latent_physical_property_inference",
         "What is the most likely cause of the toppling, given that nothing visibly "
         "touches the objects?",
         {"A": "The ground is sloped",
          "B": "The objects became heavier",
          "C": "A horizontal force such as wind acts across the whole scene",
          "D": "Gravity reversed direction"},
         "C",
         "Level ground rules out gravity-driven tipping, and a common fall direction "
         "for every tall object indicates a uniform horizontal force field."),
    sb.q("C7_counterfactual_reasoning",
         "If the same invisible force acted but the tower had been built half as "
         "tall on the same base, what would most likely have happened?",
         {"A": "It would have toppled sooner",
          "B": "It would have been more likely to stay standing",
          "C": "It would have toppled in the opposite direction",
          "D": "Its behaviour would be unchanged"},
         "B",
         "Halving the height reduces the overturning moment arm while the restoring "
         "term is unchanged, making the tower markedly more stable."),
    sb.q("C8_epistemic_judgment_uncertainty",
         "Can the strength of the invisible force be measured from these frames?",
         {"A": "Yes, directly from the toppling speed",
          "B": "Yes, it equals the objects' weight",
          "C": "No; the frames show only that it was enough to topple tall objects "
               "and not the wide one",
          "D": "Yes, from the shadow lengths"},
         "C",
         "Without known masses or a timing reference the frames bound the force "
         "between two thresholds but do not determine its value."),
    sb.q("C9_world_knowledge_grounding",
         "Why are tall narrow structures more vulnerable to wind than squat ones?",
         {"A": "Wind speed is higher near the ground",
          "B": "Tall structures weigh less",
          "C": "A horizontal force acts through a longer lever arm and meets a "
               "shorter restoring arm",
          "D": "Tall structures are always made of weaker material"},
         "C",
         "Overturning torque grows with height while the restoring torque grows with "
         "base width, so slenderness is what makes a structure vulnerable."),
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
                    "ground": "level", "cause": "invisible horizontal force (wind)",
                    "wind_direction": "-X", "tip_start_frame": TIP_START,
                    "tower_aspect_ratio": (N_BLOCKS * BLOCK_H) / BLOCK_W,
                    "reference_aspect_ratio": REF_H / REF_W})
    sb.log("Done.")


if __name__ == "__main__":
    main()
