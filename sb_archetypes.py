"""Scene archetypes for ShadowBench.

Hand-writing 200 bespoke scenes is not tractable, and it is not necessary:
most scenes are one of a small number of physical patterns with different
bodies, timings and geometry.  This module provides those patterns, each
built once on top of sb_common and verified once, so every scene that uses
them inherits correct physics, the colour contract and readable framing.

A scene supplies a SPEC: the bodies, a timeline of motion segments for each,
and the points the camera must keep in frame.  The archetype does the rest.

Motion segments are evaluated per frame, so the keyframes carry the physics
directly rather than letting Bezier interpolation invent it.
"""

import math

import bpy

import sb_common as sb

# Which palette slot a body occupies.  Exactly one PRIMARY per scene.
ROLE_COLOR = {
    "primary": sb.PRIMARY,
    "counterpart": sb.COUNTERPART,
    "counterpart_dark": sb.COUNTERPART_DARK,
    "third": sb.THIRD,
    "fourth": sb.FOURTH,
    "scenery": sb.SCENERY,
    "scenery_light": sb.SCENERY_LIGHT,
    "receiver": sb.RECEIVER,
}


# =============================================================================
# Body creation
# =============================================================================

def make_body(spec):
    """Create one body from a spec dict.

    Keys: name, shape (cube|sphere|cylinder|cone|wedge), size, pos, role,
          rot (optional).
    """
    name = spec["name"]
    role = spec.get("role", "scenery")
    color = ROLE_COLOR[role]
    shape = spec.get("shape", "cube")
    pos = tuple(spec.get("pos", (0.0, 0.0, 0.0)))
    rot = tuple(spec.get("rot", (0.0, 0.0, 0.0)))
    size = spec.get("size", (1.0, 1.0, 1.0))

    if shape == "cube":
        obj = sb.cube(name, size, pos, color, rotation=rot)
    elif shape == "sphere":
        obj = sb.sphere(name, size if isinstance(size, float) else size[0], pos, color)
    elif shape == "cylinder":
        obj = sb.cylinder(name, size[0], size[1], pos, color, rotation=rot)
    elif shape == "cone":
        obj = sb.cone(name, size[0], size[1], pos, color, rotation=rot)
    elif shape == "torus":
        # size = (major_radius, minor_radius); used for loops, hoops, rings.
        bpy.ops.mesh.primitive_torus_add(location=pos, rotation=rot,
                                         major_radius=size[0],
                                         minor_radius=size[1],
                                         major_segments=64, minor_segments=16)
        obj = bpy.context.object
        bpy.ops.object.shade_smooth()
        obj = sb._finish(obj, name, color)
    elif shape == "wedge":
        obj = sb.wedge(name, size[0], size[1], size[2], pos, color,
                       rise_along=spec.get("rise_along", "+x"))
    else:
        raise ValueError("unknown shape %r" % shape)
    return obj


# =============================================================================
# Motion timeline
# =============================================================================

def _seg_value(seg, frame):
    """Position produced by one motion segment at `frame`."""
    kind = seg["kind"]
    a = tuple(seg.get("from", (0.0, 0.0, 0.0)))
    f0, f1 = seg["start"], seg["end"]
    span = max(f1 - f0, 1e-9)
    u = sb.clamp((frame - f0) / float(span), 0.0, 1.0)

    if kind == "hold":
        return a
    if kind == "linear":
        return sb.lerp3(a, tuple(seg["to"]), u)
    if kind == "ease":
        return sb.lerp3(a, tuple(seg["to"]), sb.ease(u))
    if kind == "accel":
        # Constant-acceleration travel from a to `to`, starting at rest.
        return sb.lerp3(a, tuple(seg["to"]), u * u)
    if kind == "decel":
        return sb.lerp3(a, tuple(seg["to"]), 1.0 - (1.0 - u) * (1.0 - u))
    if kind == "fall":
        # True free fall, optionally with horizontal launch velocity.
        dt = sb.t_of(frame) - sb.t_of(f0)
        return sb.ballistic(a, tuple(seg.get("v0", (0.0, 0.0, 0.0))), max(dt, 0.0),
                            ground_z=seg.get("ground_z"),
                            restitution=seg.get("restitution", 0.0),
                            mu=seg.get("mu", 1.0))
    if kind == "arc":
        # Parabolic hop from a to `to` with a specified apex rise.
        b = tuple(seg["to"])
        rise = seg.get("rise", 1.0)
        x = sb.lerp(a[0], b[0], u)
        y = sb.lerp(a[1], b[1], u)
        z = sb.lerp(a[2], b[2], u) + rise * 4.0 * u * (1.0 - u)
        return (x, y, z)
    if kind == "swing":
        # Circular motion about a pivot, from angle a0 to a1.
        pivot = tuple(seg["pivot"])
        radius = seg["radius"]
        ang = sb.lerp(seg["a0"], seg["a1"], sb.ease(u) if seg.get("smooth") else u)
        plane = seg.get("plane", "xz")
        if plane == "xz":
            return (pivot[0] + radius * math.sin(ang), pivot[1],
                    pivot[2] - radius * math.cos(ang))
        return (pivot[0] + radius * math.sin(ang),
                pivot[1] - radius * math.cos(ang), pivot[2])
    if kind == "orbit":
        return sb.circular(tuple(seg["centre"]), seg["radius"],
                           seg["omega"], sb.t_of(frame) - sb.t_of(f0),
                           phase=seg.get("phase", 0.0),
                           plane=seg.get("plane", "xy"))
    raise ValueError("unknown motion kind %r" % kind)


def position_at(segments, frame):
    """Evaluate a timeline: the last segment that has started wins, and a
    finished segment holds its end value until the next one begins."""
    current = None
    for seg in segments:
        if frame >= seg["start"]:
            current = seg
    if current is None:
        first = segments[0]
        return _seg_value(first, first["start"])
    return _seg_value(current, min(frame, current["end"])
                      if current.get("clamp", True) else frame)


def animate_body(obj, segments, all_frames):
    sb.anim_location(obj, all_frames, lambda f: position_at(segments, f))


def animate_spin(obj, all_frames, axis, rate, start=1, stop=None,
                 base=(0.0, 0.0, 0.0)):
    """Spin at `rate` rad/s from `start`, freezing at `stop` if given.

    `base` is the body's resting orientation, preserved on the other two axes
    (a coin standing on its rim, for instance, must keep its 90 deg tilt)."""
    idx = {"x": 0, "y": 1, "z": 2}[axis]

    def rot(frame):
        f = frame if stop is None else min(frame, stop)
        ang = rate * (sb.t_of(f) - sb.t_of(start)) if f >= start else 0.0
        out = list(base)
        out[idx] = out[idx] + ang
        return tuple(out)
    sb.anim_rotation(obj, all_frames, rot)


def animate_topple(pivot, all_frames, start, duration, final=math.pi / 2.0,
                   axis="y", sign=1.0, base=(0.0, 0.0, 0.0)):
    """Tip over about a pivot, starting from the resting orientation `base`
    (a leaning card keeps its lean until it begins to fall)."""
    idx = {"x": 0, "y": 1, "z": 2}[axis]
    span = sb.t_of(start + duration) - sb.t_of(start)

    def rot(frame):
        ang = sign * sb.topple_angle(sb.t_of(frame), sb.t_of(start), span, final)
        out = list(base)
        out[idx] = out[idx] + ang
        return tuple(out)
    sb.anim_rotation(pivot, all_frames, rot)


# =============================================================================
# Scene assembly
# =============================================================================

def build_scene(spec):
    """Build a whole scene from a spec and return the created objects."""
    sb.reset()
    sb.add_sun(elevation_deg=spec.get("sun_elevation", sb.SUN_ELEVATION),
               azimuth_deg=spec.get("sun_azimuth", sb.SUN_AZIMUTH))
    sb.add_ground(size=spec.get("ground_size", 90.0))

    all_frames = range(1, spec["end_frame"] + 1)
    objects = {}

    for body in spec["bodies"]:
        obj = make_body(body)
        objects[body["name"]] = obj
        if body.get("segments"):
            animate_body(obj, body["segments"], all_frames)
        if body.get("hide_after") is not None:
            # A cut rope, a burnt fuse, a body that leaves the scene.
            sb.anim_hide(obj, all_frames,
                         lambda f, k=body["hide_after"]: f >= k)
        if body.get("show_after") is not None:
            sb.anim_hide(obj, all_frames,
                         lambda f, k=body["show_after"]: f < k)
        if body.get("scale_segments"):
            sb.anim_scale(obj, all_frames,
                          lambda f, sg=body["scale_segments"]: position_at(sg, f))
        if body.get("spin"):
            s = body["spin"]
            animate_spin(obj, all_frames, s.get("axis", "y"), s["rate"],
                         s.get("start", 1), s.get("stop"),
                         base=tuple(body.get("rot", (0.0, 0.0, 0.0))))

    # Groups that rotate rigidly about a pivot (towers, doors, levers, blades).
    for grp in spec.get("pivots", []):
        pivot = bpy.data.objects.new(grp["name"], None)
        bpy.context.collection.objects.link(pivot)
        pivot.location = tuple(grp["pos"])
        pivot.rotation_euler = tuple(grp.get("rest_rot", (0.0, 0.0, 0.0)))
        for child in grp["bodies"]:
            obj = make_body(child)
            objects[child["name"]] = obj
            obj.parent = pivot
            obj.location = tuple(child.get("local", child.get("pos", (0, 0, 0))))
        if grp.get("segments"):
            # A rig that TRANSLATES as one body (a boat, a cart, a lift).
            # Children keep their local offsets, so multi-part objects need
            # their motion written once rather than once per part.
            animate_body(pivot, grp["segments"], all_frames)
        if "topple" in grp:
            t = grp["topple"]
            animate_topple(pivot, all_frames, t["start"], t["duration"],
                           final=t.get("final", math.pi / 2.0),
                           axis=t.get("axis", "y"), sign=t.get("sign", 1.0),
                           base=tuple(grp.get("rest_rot", (0.0, 0.0, 0.0))))
        elif "swing" in grp:
            sw = grp["swing"]
            idx = {"x": 0, "y": 1, "z": 2}[sw.get("axis", "y")]

            def rot(frame, sw=sw, idx=idx):
                u = sb.clamp((frame - sw["start"]) /
                             float(max(sw["end"] - sw["start"], 1e-9)), 0.0, 1.0)
                ang = sb.lerp(sw["a0"], sw["a1"], sb.ease(u) if sw.get("smooth", True) else u)
                out = [0.0, 0.0, 0.0]
                out[idx] = ang
                return tuple(out)
            sb.anim_rotation(pivot, all_frames, rot)
        elif "damped" in grp:
            d = grp["damped"]
            idx = {"x": 0, "y": 1, "z": 2}[d.get("axis", "y")]

            def rot(frame, d=d, idx=idx):
                t = max(0.0, sb.t_of(frame) - sb.t_of(d.get("start", 1)))
                ang = sb.pendulum_angle(d["length"], d["theta0"], t,
                                        damping=d.get("damping", 1.2))[0]
                out = [0.0, 0.0, 0.0]
                out[idx] = ang
                return tuple(out)
            sb.anim_rotation(pivot, all_frames, rot)
        objects[grp["name"]] = pivot

    cam = spec["camera"]
    camera = sb.add_camera(tuple(cam["pos"]), tuple(cam["target"]),
                           lens=cam.get("lens", 45.0))
    sb.frame_points(camera, [tuple(p) for p in cam["key_points"]],
                    margin=cam.get("margin", 1.14))
    return objects


def qs(rows):
    """Compact form for a scene's nine questions.

    `rows` is nine tuples in capability order C1..C9:
        (question, [optA, optB, optC, optD], answer_letter, explanation)
    The options are written so the correct one is NOT always in the same slot;
    sb.q validates coverage, duplicate options and that the answer exists.
    """
    if len(rows) != len(sb.CAPABILITIES):
        raise ValueError("expected %d questions, got %d"
                         % (len(sb.CAPABILITIES), len(rows)))
    out = []
    for (key, _), row in zip(sb.CAPABILITIES, rows):
        question, options, answer, explanation = row
        if len(options) != 4:
            raise ValueError("%s: need exactly 4 options" % key)
        mapped = dict(zip("ABCD", options))
        out.append(sb.q(key, question, mapped, answer, explanation))
    return out


def run(spec):
    """Build, validate, write QA, render.  The single entry point a scene uses."""
    scene_dir, images_dir = sb.init(spec["scene_id"], spec["scene_name"])
    sb.log("Scene %03d - %s" % (spec["scene_id"], spec["title"]))
    build_scene(spec)
    sb.setup_render(spec["end_frame"])
    sb.check_scene(expect_primary=spec.get("expect_primary", 1))

    # Questions are optional: a scene may be authored for its geometry and
    # physics alone, with the VQA pairs written in a later pass.
    if spec.get("questions"):
        sb.write_vqa(scene_dir, spec["scene_id"],
                     sb.build_vqa(spec["scene_id"], spec["title"], spec["group"],
                                  spec["frame_notes"], spec["questions"]))
    sb.save_blend(scene_dir, spec["scene_name"])
    meta = {"scene_id": spec["scene_id"], "title": spec["title"],
            "group": spec["group"], "archetype": spec.get("archetype", "custom")}
    meta.update(spec.get("meta", {}))
    sb.render(scene_dir, images_dir, sb.render_frame_list(spec["end_frame"]),
              meta=meta)
    sb.log("Done.")
