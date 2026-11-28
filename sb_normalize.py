"""Post-build normalisation for the self-contained scenes (101-200).

Scenes 1-100 are built on sb_common and get the benchmark's colour, lighting
and shadow settings by construction.  Scenes 101-200 predate that library:
each one builds its own world, floor, lights and materials.  Rewriting a
hundred bespoke scripts by hand is not sensible, and it is not necessary -
their GEOMETRY and PHYSICS are their own, but everything that must be uniform
across the benchmark can be corrected after the scene is built.

`apply()` is called once per built scene, immediately before rendering.  It
fixes, in order:

  1. WORLD - 84 of these scenes set the background to pure white at full
     strength.  In a shadow benchmark that is fatal: uniform ambient light
     from every direction fills the shadows in and leaves almost nothing to
     reason about.  Replaced with the benchmark's dark, low-strength world.

  2. LIGHTS - their ad-hoc lamps are removed and replaced with the standard
     key sun plus the shadowless camera-side fill, so every scene in the set
     encodes the same light direction.

  3. RECEIVERS - large horizontal planes are the shadow receivers.  Theirs are
     mid-grey (0.5), which halves shadow contrast; they are set to the light
     desaturated RECEIVER value.

  4. PALETTE - materials are snapped to the nearest benchmark slot, so the
     blue primary, orange counterpart and hueless scenery are consistent.

  5. SHADOWS - EEVEE shadows are switched on explicitly, with sample counts
     high enough for a clean edge.

  6. PHYSICS CACHE - 65 of these scenes drive Blender's rigid-body solver.
     A cache that is not baked renders every frame in its unsimulated state,
     so the point cache is baked before any frame is written.
"""

import math
import re

import bpy

import sb_common as sb
import sb_palette

# Hue slots a material can be snapped to.  Greys are matched separately,
# because a desaturated colour has no meaningful hue to compare.
_HUE_SLOTS = [
    (sb.PRIMARY, 0.60),        # blue
    (sb.COUNTERPART, 0.045),   # orange
    (sb.THIRD, 0.09),          # amber
    (sb.FOURTH, 0.79),         # purple
]


def _rgb_to_hsv(r, g, b):
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d < 1e-6:
        h = 0.0
    elif mx == r:
        h = ((g - b) / d % 6.0) / 6.0
    elif mx == g:
        h = ((b - r) / d + 2.0) / 6.0
    else:
        h = ((r - g) / d + 4.0) / 6.0
    s = 0.0 if mx < 1e-6 else d / mx
    return h, s, mx


def fix_world(strength=sb.WORLD_STRENGTH):
    """Kill the white-out. This is the single biggest shadow fix here."""
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.05, 0.05, 0.06, 1.0)
        bg.inputs["Strength"].default_value = strength


def fix_lights():
    """Remove the scene's own lamps and install the benchmark's standard pair."""
    for obj in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(obj, do_unlink=True)
    sb.add_sun()          # key + automatic shadowless fill


def fix_receivers(min_area=20.0, max_thickness=2.0, add_fallback=True,
                  protect=()):
    """Lighten whatever the shadows actually land on.

    A receiver is not always a thin plane: scene 140's floor is a cylinder
    0.5 m deep, scene others use slabs, so thickness alone cannot be the test.
    The criteria here are a large XY footprint, a modest thickness, and a
    position near the bottom of the scene.

    If a scene genuinely has no receiver, a ground plane is added - otherwise
    the shadows have nowhere to fall and the scene is useless for this
    benchmark.
    """
    # A body that carries a colour role is never a receiver, however flat it
    # is. Scene 165's melting object is a wide slab sitting on a hot plate:
    # both passed the geometric test, both were repainted as floors, and the
    # scene ended up with no subject at all.
    protect = set(protect)
    all_meshes = [o for o in bpy.data.objects
                  if o.type == "MESH" and len(o.data.vertices) > 0]
    if not all_meshes:
        return []
    # Candidates exclude the roled bodies, but the scene's floor level is
    # measured from everything - otherwise a scene whose only meshes carry
    # roles (165: a melting block on a hot plate) has nothing to measure.
    meshes = [o for o in all_meshes
              if not any(m and m.name in protect for m in o.data.materials)]

    floor_info = []
    for obj in all_meshes:
        zs = [(obj.matrix_world @ v.co).z for v in obj.data.vertices]
        floor_info.append(min(zs))
    scene_floor = min(floor_info)

    info = []
    for obj in meshes:
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        zs = [p.z for p in pts]
        w = max(p.x for p in pts) - min(p.x for p in pts)
        d = max(p.y for p in pts) - min(p.y for p in pts)
        info.append({"obj": obj, "area": w * d, "thick": max(zs) - min(zs),
                     "bottom": min(zs)})

    fixed = []
    for x in info:
        if x["area"] < min_area or x["thick"] > max_thickness:
            continue
        if x["bottom"] > scene_floor + 1.5:      # not near the bottom
            continue
        obj = x["obj"]
        mat = sb.material(obj.name + "_Receiver", sb.RECEIVER, roughness=0.9)
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        fixed.append(obj.name)

    if not fixed and add_fallback:
        ground = sb.add_ground(size=120.0)
        ground.location = (0.0, 0.0, scene_floor - 0.02)
        fixed.append(ground.name + " (added)")
    return fixed


def fix_palette(sat_threshold=0.18):
    """Snap every material to the nearest benchmark colour slot."""
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if not bsdf:
            continue
        r, g, b = bsdf.inputs["Base Color"].default_value[:3]
        h, s, v = _rgb_to_hsv(r, g, b)
        if s < sat_threshold:
            # Hueless: a light one is a receiver/surface, a dark one is scenery.
            target = sb.SCENERY_LIGHT if v > 0.62 else sb.SCENERY
        else:
            best, bestd = None, 1e9
            for colour, hue in _HUE_SLOTS:
                d = min(abs(h - hue), 1.0 - abs(h - hue))
                if d < bestd:
                    best, bestd = colour, d
            target = best
        bsdf.inputs["Base Color"].default_value = target
        mat.diffuse_color = target


class PaletteError(BaseException):
    """Raised when a scene's colour roles do not come out right.

    Derived from BaseException deliberately. Every scene in 101-200 wraps its
    main block in `try: ... except Exception`, so an AssertionError here was
    caught by the scene itself and the run carried on to render a scene with
    no blue subject at all - which is exactly how scenes 130 and 165 passed a
    sweep that was supposed to be checking this.
    """


def _group(name):
    """Strip a trailing `_12` or `.003` so one entry covers a whole swarm."""
    n = re.sub(r"\.\d+$", "", name)
    n = re.sub(r"[_\-]?\d+$", "", n)
    return n or name


_ROLE_RGBA = {
    "primary": sb.PRIMARY,
    "counterpart": sb.COUNTERPART,
    "third": sb.THIRD,
    "fourth": sb.FOURTH,
    "scenery": sb.SCENERY,
    "scenery_light": sb.SCENERY_LIGHT,
    "receiver": sb.RECEIVER,
}


def apply_roles(scene_id, strict=True):
    """Paint this scene's materials by the roles written down in sb_palette.

    This replaces `fix_palette()` for 101-200. Hue cannot tell you which body
    a scene is ABOUT, so the assignment is a per-scene fact and is looked up,
    not guessed. Anything not named in the map becomes hueless scenery, which
    can never accidentally create a second primary.
    """
    roles = sb_palette.ROLES.get(scene_id, {})
    if roles is None:                      # deliberate colours; leave them
        return {"skipped": True, "primary_groups": []}
    keep = set(sb_palette.KEEP.get(scene_id, []))

    primaries, painted, protect = set(), 0, set()
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        grp = _group(mat.name)
        if grp in keep or mat.name in keep:
            continue
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if not bsdf:
            continue
        role = roles.get(grp, "scenery")
        rgba = _ROLE_RGBA.get(role)
        if rgba is None:
            continue
        # Preserve alpha: the glass containers in 101-120 are transparent and
        # an opaque cup would hide the very thing the scene is about.
        alpha = bsdf.inputs["Alpha"].default_value
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Alpha"].default_value = alpha
        mat.diffuse_color = rgba
        painted += 1
        if role in ("primary", "counterpart", "third", "fourth"):
            protect.add(mat.name)
        if role == "primary":
            primaries.add(grp)

    if strict and len(primaries) != 1:
        raise PaletteError(
            "scene %s: expected exactly 1 primary group, found %d: %s"
            % (scene_id, len(primaries), sorted(primaries)))
    return {"skipped": False, "painted": painted,
            "primary_groups": sorted(primaries), "protect": sorted(protect)}


def frame_on(camera, points, margin=1.18, lens=None):
    """Aim and pull back `camera` so every point AND ITS SHADOW is in frame.

    Almost every scene in 181-200 arrived with the same two framing faults: a
    TRACK_TO constraint aimed at the subject, and a default 50 mm lens. The
    constraint pins the subject to the centre of frame, so the motion the
    scene exists to show - a ball climbing, a cube teleporting - reads as the
    subject sitting still while the room moves. The lens then covers about
    +/-5.4 m at 15 m, which is narrower than these scenes need.

    The subtler fault is that framing was always computed from where the
    BODIES go and never from where their SHADOWS go. With the key sun at
    elevation 36, a body at height h throws its shadow 1.38*h away: a sphere
    at 8 m puts its shadow 11 m off to the side. Scene after scene framed the
    body perfectly and cut the shadow off at the edge - in a shadow
    benchmark. This adds the ground shadow of every supplied point before
    fitting, so that cannot happen.
    """
    if lens is not None:
        camera.data.lens = lens
    pts = [tuple(p) for p in points]
    pts += [sb.shadow_point(p) for p in points]
    sb.frame_points(camera, pts, margin=margin)
    return camera


def fix_render_settings(resolution=512):
    """Every scene in the benchmark renders at the same size."""
    r = bpy.context.scene.render
    r.resolution_x = resolution
    r.resolution_y = resolution
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"
    r.film_transparent = False


def fix_shadows(samples=48):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    ee = scene.eevee
    ee.use_shadows = True
    ee.taa_render_samples = samples
    for attr, value in (("shadow_ray_count", 4), ("shadow_step_count", 8),
                        ("shadow_resolution_scale", 1.0), ("use_raytracing", True)):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, value)
            except (TypeError, ValueError):
                pass
    # NOT every light: the camera-side fill is shadowless BY DESIGN. Turning
    # its shadows on gave every object in 101-200 a SECOND shadow thrown from
    # the opposite side - in a shadow benchmark, the one thing that must not
    # happen. add_fill() names its lamp "FillSun"; leave that one alone.
    for obj in bpy.data.objects:
        if obj.type != "LIGHT":
            continue
        obj.data.use_shadow = not obj.name.startswith("Fill")
    try:
        scene.view_settings.view_transform = "Standard"
    except TypeError:
        pass


def bake_physics():
    """Bake the rigid-body cache. Without this every frame renders in its
    unsimulated state, so a simulated scene shows nothing happening."""
    # Gating on rigidbody_world was wrong: ptcache.bake_all bakes CLOTH and
    # SOFT BODY caches as well, and scene 172 is a soft-body jello with no
    # rigid bodies at all. It returned early, nothing was baked, and the
    # jello never wobbled - a scene in which literally nothing happened.
    scene = bpy.context.scene
    has_sim = bool(scene.rigidbody_world)
    if not has_sim:
        for obj in bpy.data.objects:
            if any(m.type in {"CLOTH", "SOFT_BODY", "FLUID", "DYNAMIC_PAINT"}
                   for m in getattr(obj, "modifiers", ())):
                has_sim = True
                break
    if not has_sim:
        return False
    try:
        bpy.ops.ptcache.bake_all(bake=True)
        return True
    except RuntimeError:
        return False


def apply(palette=False, verbose=True, lights=True, scene_id=None):
    """Run the whole normalisation. Call once, after build, before render.

    `lights=False` keeps the scene's own lamps.  Scene 191's whole premise is
    an animated point light synced to a shadow that moves the WRONG way;
    deleting that lamp and dropping in the standard static sun erases the
    anomaly the scene exists to test.  Scenes whose lighting IS the phenomenon
    must opt out.

    `palette` defaults to OFF.  Snapping every material to a benchmark slot
    sounds right but cannot work automatically: which body is the single blue
    PRIMARY is a per-scene fact, and a hue-based guess happily paints three
    identical shell-game cups blue at once, breaking the one-primary rule and
    destroying the distinction between the objects.  Colour normalisation for
    101-200 therefore needs a per-scene decision; everything else here is
    unambiguous and safe to apply blind.
    """
    fix_world()
    if lights:
        fix_lights()
    # Roles are painted BEFORE the receivers are lightened. fix_receivers()
    # decides geometrically which surfaces the shadows actually land on and
    # gives them their own `*_Receiver` material; running it second means that
    # decision is final, instead of being repainted as unmapped scenery.
    roles = None
    if scene_id is not None:
        roles = apply_roles(int(scene_id))
    elif palette:
        fix_palette()
    receivers = fix_receivers(protect=(roles or {}).get("protect", ()))
    fix_render_settings()
    fix_shadows()
    baked = bake_physics()
    if verbose:
        print("[normalize] world+lights reset, %d receiver(s) lightened, "
              "roles=%s, physics_baked=%s"
              % (len(receivers), roles, baked))
    return {"receivers": receivers, "baked": baked, "roles": roles}
