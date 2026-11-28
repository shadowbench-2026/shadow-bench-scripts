"""Shared Blender helpers for ShadowBench (Scenes 1-200).

Every scene script imports this module and nothing else.  It fixes the three
things that must be identical across the whole benchmark:

  1. COLOUR  - one blue primary per scene, orange counterpart, amber/purple
               extras, hueless grey scenery, light desaturated receivers.
  2. LIGHT   - a single hard sun placed so the primary's shadow is long,
               unoccluded and lands on a light receiver.
  3. FRAMING - the camera is fitted to the points that carry the physics, so
               the reasoning stays legible at 512x512.

Physics helpers are analytic and real.  Nothing here silently returns a
placeholder value; an unknown name raises AttributeError as usual.

Run a scene with:  blender --background --python sceneN.py
"""

import json
import math
import os
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "dataset"
FPS = 24
G = 9.81

# --- Colour scheme (non-negotiable, see Blueprint) ---------------------------
# Exactly ONE primary-blue object per scene: the body whose shadow is studied.
PRIMARY = (0.03, 0.18, 0.85, 1.0)
PRIMARY_ALT = (0.08, 0.35, 0.95, 1.0)
# The body the primary is measured against (cart, elevator, turntable...).
COUNTERPART = (0.90, 0.28, 0.04, 1.0)
COUNTERPART_DARK = (0.72, 0.12, 0.02, 1.0)
# Third / fourth referenced objects, only when a question names them.
THIRD = (0.88, 0.52, 0.05, 1.0)
FOURTH = (0.48, 0.08, 0.68, 1.0)
# Static reference scenery: provides the frame, never reasoned about.
SCENERY = (0.48, 0.50, 0.53, 1.0)
SCENERY_LIGHT = (0.72, 0.75, 0.78, 1.0)
# Shadow receivers: light and desaturated so shadows read with high contrast.
RECEIVER = (0.82, 0.83, 0.85, 1.0)
SURFACE = RECEIVER

# Sun placement tuned so a shadow is about 1.4x the caster's height and falls
# across the frame rather than hiding behind its own caster.
SUN_ELEVATION = 36.0
SUN_AZIMUTH = 55.0
SUN_ENERGY = 4.0
SUN_ANGLE_DEG = 0.8          # small angular diameter, so a crisp shadow edge
WORLD_STRENGTH = 0.22        # low ambient, so shadows stay dark and readable

# The key sun sits behind-right, which throws shadows toward the camera where
# they read best.  That leaves the camera-facing faces backlit and nearly
# black, which would destroy the colour contract, so every scene also gets a
# dim fill from the camera side.  The fill casts NO shadow, so it brightens
# the faces without adding a second competing shadow direction.
FILL_ELEVATION = 26.0
FILL_AZIMUTH = SUN_AZIMUTH + 180.0
FILL_ENERGY = 1.5


# =============================================================================
# Scene setup
# =============================================================================

def reset():
    """Delete all objects and orphaned data so scripts are re-runnable."""
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
                       bpy.data.lights, bpy.data.curves):
        for item in list(collection):
            if getattr(item, "users", 0) == 0:
                try:
                    collection.remove(item)
                except (RuntimeError, ReferenceError):
                    pass


def material(name, color, roughness=0.55, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
    rgba = tuple(color) if len(color) == 4 else (color[0], color[1], color[2], 1.0)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _finish(obj, name, color, roughness=0.55, metallic=0.0):
    obj.name = name
    obj.data.materials.append(material(name + "_Mat", color, roughness, metallic))
    return obj


def cube(name, dimensions, location, color=PRIMARY, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=location, rotation=rotation)
    obj = bpy.context.object
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(obj, name, color)


def sphere(name, radius, location, color=PRIMARY, segments=32, ring_count=16):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=location,
                                         segments=segments, ring_count=ring_count)
    bpy.ops.object.shade_smooth()
    return _finish(bpy.context.object, name, color)


def cylinder(name, radius, depth, location, color=PRIMARY, rotation=(0, 0, 0),
             verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth,
                                        location=location, rotation=rotation,
                                        vertices=verts)
    return _finish(bpy.context.object, name, color)


def cone(name, radius, depth, location, color=PRIMARY, rotation=(0, 0, 0),
         verts=48, radius2=0.0):
    bpy.ops.mesh.primitive_cone_add(radius1=radius, radius2=radius2, depth=depth,
                                    location=location, rotation=rotation,
                                    vertices=verts)
    return _finish(bpy.context.object, name, color)


def wedge(name, length, width, height, location, color=SCENERY_LIGHT,
          rise_along="+x"):
    """A right-triangular prism: flat base on the ground, one sloping face.

    Unlike a rotated cuboid, this sits properly on the ground plane, so the
    slope surface never dips below it.  The slope rises from one end to the
    other over `length`, reaching `height`.  `location` is the centre of the
    base rectangle.

    Surface height above the base at distance d from the low end is
    d * (height / length), i.e. slope angle atan(height / length).
    """
    hl, hw = length / 2.0, width / 2.0
    # Low end at -X, high end at +X (before any mirroring).
    verts = [(-hl, -hw, 0.0), (hl, -hw, 0.0), (hl, -hw, height),
             (-hl, hw, 0.0), (hl, hw, 0.0), (hl, hw, height)]
    faces = [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)]
    if rise_along == "-x":
        verts = [(-v[0], v[1], v[2]) for v in verts]
        faces = [tuple(reversed(f)) for f in faces]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    return _finish(obj, name, color, roughness=0.9)


def slope_angle(length, height):
    return math.atan2(height, length)


def add_ground(size=60.0, color=RECEIVER):
    """The main shadow receiver.  Light and desaturated by contract."""
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    return _finish(bpy.context.object, "ShadowReceiver", color, roughness=0.9)


def add_backdrop(distance=18.0, height=14.0, width=60.0, color=SCENERY):
    """Vertical plane behind the action; catches shadows and adds depth."""
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, distance, height / 2.0),
                                     rotation=(math.pi / 2.0, 0, 0))
    obj = bpy.context.object
    obj.dimensions = (width, height, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(obj, "Backdrop", color, roughness=0.95)


def add_fill(elevation_deg=FILL_ELEVATION, azimuth_deg=FILL_AZIMUTH,
             energy=FILL_ENERGY):
    """Shadowless fill from the camera side, so front faces keep their hue."""
    e, a = math.radians(elevation_deg), math.radians(azimuth_deg)
    distance = 40.0
    location = (distance * math.cos(e) * math.cos(a),
                distance * math.cos(e) * math.sin(a),
                distance * math.sin(e))
    bpy.ops.object.light_add(type="SUN", location=location)
    fill = bpy.context.object
    fill.name = "FillSun"
    fill.rotation_euler = (Vector((0.0, 0.0, 0.0)) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    fill.data.energy = energy
    fill.data.use_shadow = False
    return fill


def add_sun(elevation_deg=SUN_ELEVATION, azimuth_deg=SUN_AZIMUTH,
            energy=SUN_ENERGY, angle_deg=SUN_ANGLE_DEG, fill=True,
            location=None):
    """Single hard key light.  Its direction is what every shadow encodes.

    Also adds the shadowless camera-side fill unless `fill=False`, so that
    every scene in the benchmark is lit identically without extra calls.
    """
    elevation = math.radians(elevation_deg)
    azimuth = math.radians(azimuth_deg)
    distance = 40.0
    if location is None:
        location = (distance * math.cos(elevation) * math.cos(azimuth),
                    distance * math.cos(elevation) * math.sin(azimuth),
                    distance * math.sin(elevation))
    bpy.ops.object.light_add(type="SUN", location=location)
    sun = bpy.context.object
    sun.name = "KeySun"
    # Aim the sun at the origin so its shadow cascade covers the action.
    sun.rotation_euler = (Vector((0.0, 0.0, 0.0)) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    data = sun.data
    data.energy = energy
    data.angle = math.radians(angle_deg)
    data.use_shadow = True
    for attr, value in (("shadow_filter_radius", 0.6),
                        ("use_shadow_jitter", True)):
        if hasattr(data, attr):
            try:
                setattr(data, attr, value)
            except (TypeError, ValueError):
                pass
    if fill:
        add_fill()
        bpy.context.view_layer.objects.active = sun
    return sun


def sun_direction(elevation_deg=SUN_ELEVATION, azimuth_deg=SUN_AZIMUTH):
    """Unit vector pointing FROM the scene TOWARD the sun."""
    e, a = math.radians(elevation_deg), math.radians(azimuth_deg)
    return Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))


def shadow_offset(height, elevation_deg=SUN_ELEVATION, azimuth_deg=SUN_AZIMUTH):
    """Ground offset of the shadow of a point at `height`.  Used to check a
    shadow lands on the receiver and is not hidden behind its own caster."""
    e, a = math.radians(elevation_deg), math.radians(azimuth_deg)
    run = height / math.tan(e)
    return (-run * math.cos(a), -run * math.sin(a))


def shadow_point(position, ground_z=0.0, elevation_deg=SUN_ELEVATION,
                 azimuth_deg=SUN_AZIMUTH):
    """Where `position` casts its shadow on the plane z = ground_z."""
    dx, dy = shadow_offset(position[2] - ground_z, elevation_deg, azimuth_deg)
    return (position[0] + dx, position[1] + dy, ground_z)


def add_camera(location, target, lens=45.0):
    data = bpy.data.cameras.new("Camera")
    data.lens = lens
    camera = bpy.data.objects.new("Camera", data)
    bpy.context.collection.objects.link(camera)
    camera.location = location
    camera.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = camera
    return camera


def frame_points(camera, points, margin=1.30, resolution=(512, 512)):
    """Pull the camera back along its own view axis until every point in
    `points` sits inside the frame with `margin` headroom.

    This is what keeps the physics legible: callers pass the positions that
    actually carry the reasoning (start, release, apex, landing, and the
    ground shadow of each) and the subject is guaranteed to fill the frame.
    """
    pts = [Vector(p) for p in points]
    if not pts:
        return camera
    centre = Vector((0.0, 0.0, 0.0))
    for p in pts:
        centre = centre + p
    centre = centre / float(len(pts))
    radius = max((p - centre).length for p in pts) or 1.0
    sensor = camera.data.sensor_width
    fov = 2.0 * math.atan(sensor / (2.0 * camera.data.lens))
    aspect = resolution[0] / float(resolution[1])
    if aspect < 1.0:
        fov = 2.0 * math.atan(math.tan(fov / 2.0) * aspect)
    distance = (radius * margin) / math.tan(fov / 2.0)
    direction = (Vector(camera.location) - centre).normalized()
    camera.location = centre + direction * distance
    camera.rotation_euler = (centre - Vector(camera.location)).to_track_quat("-Z", "Y").to_euler()
    return camera


def setup_world(strength=WORLD_STRENGTH, color=(0.05, 0.05, 0.06, 1.0)):
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = color
    bg.inputs["Strength"].default_value = strength
    return world


def setup_render(end_frame, samples=48, resolution=512):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = resolution
    scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.frame_start = 1
    scene.frame_end = end_frame
    scene.render.fps = FPS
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
    try:
        scene.view_settings.view_transform = "Standard"
    except TypeError:
        pass
    setup_world()
    return scene


# =============================================================================
# Animation
# =============================================================================

def _each_fcurve(obj):
    if not (obj.animation_data and obj.animation_data.action):
        return
    action = obj.animation_data.action
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    yield fc
    for fc in getattr(action, "fcurves", []):
        yield fc


def _set_interp(obj, kind):
    """Per-frame keys already encode the physics, so the curves must not
    re-interpolate them with Bezier easing."""
    for fc in _each_fcurve(obj):
        for kp in fc.keyframe_points:
            kp.interpolation = kind


def _linear(obj):
    _set_interp(obj, "LINEAR")


def _constant(obj):
    _set_interp(obj, "CONSTANT")


def anim_location(obj, frames, fn):
    for frame in frames:
        obj.location = fn(frame)
        obj.keyframe_insert(data_path="location", frame=frame)
    _linear(obj)


def anim_rotation(obj, frames, fn):
    for frame in frames:
        obj.rotation_euler = fn(frame)
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    _linear(obj)


def anim_scale(obj, frames, fn):
    for frame in frames:
        obj.scale = fn(frame)
        obj.keyframe_insert(data_path="scale", frame=frame)
    _linear(obj)


def anim_hide(obj, frames, fn):
    """fn(frame) -> True when the object should be invisible."""
    for frame in frames:
        hidden = bool(fn(frame))
        obj.hide_viewport = hidden
        obj.hide_render = hidden
        obj.keyframe_insert(data_path="hide_viewport", frame=frame)
        obj.keyframe_insert(data_path="hide_render", frame=frame)
    _constant(obj)


# =============================================================================
# Physics  (analytic, verified)
# =============================================================================

def t_of(frame):
    return float(frame) / FPS


def clamp(value, low, high):
    return low if value < low else (high if value > high else value)


def lerp(a, b, u):
    u = clamp(u, 0.0, 1.0)
    return a + (b - a) * u


def lerp3(a, b, u):
    return tuple(lerp(a[i], b[i], u) for i in range(3))


def ease(u):
    """Smoothstep, for driven motion (a lift, a door) rather than free fall."""
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def uniform_accel(p0, v0, a, dt):
    return p0 + v0 * dt + 0.5 * a * dt * dt


def ballistic(p0, velocity, dt, acceleration=(0.0, 0.0, -G),
              ground_z=None, restitution=0.0, mu=0.0):
    """Projectile motion with one physically correct ground contact."""
    if dt <= 0:
        return tuple(p0)
    pos = [p0[i] + velocity[i] * dt + 0.5 * acceleration[i] * dt * dt for i in range(3)]
    if ground_z is None or pos[2] >= ground_z:
        return tuple(pos)
    az = acceleration[2]
    disc = velocity[2] ** 2 - 2.0 * az * (p0[2] - ground_z)
    if disc <= 0 or az == 0:
        return (pos[0], pos[1], ground_z)
    hit_t = clamp((-velocity[2] - math.sqrt(disc)) / az, 0.0, dt)
    rem = dt - hit_t
    hx = p0[0] + velocity[0] * hit_t + 0.5 * acceleration[0] * hit_t * hit_t
    hy = p0[1] + velocity[1] * hit_t + 0.5 * acceleration[1] * hit_t * hit_t
    scale = max(0.0, 1.0 - mu)
    vx, vy = velocity[0] * scale, velocity[1] * scale
    vz = -(velocity[2] + az * hit_t) * max(0.0, restitution)
    z = ground_z + vz * rem + 0.5 * az * rem * rem
    return (hx + vx * rem, hy + vy * rem, max(ground_z, z))


def slide_to_stop(p0, v0, mu, dt, direction=(1.0, 0.0, 0.0)):
    """Kinetic friction deceleration; the body stops and never reverses.

    Accepts either a scalar coordinate or a 3-vector for `p0`, and returns
    the same kind.  The collision scenes pass a bare x and rebuild the tuple
    themselves, while other scenes pass a full position.
    """
    decel = mu * G
    if decel <= 0:
        s = v0 * dt
    else:
        stop_t = abs(v0) / decel
        t = min(dt, stop_t)
        s = v0 * t - 0.5 * math.copysign(decel, v0) * t * t
    if isinstance(p0, (int, float)):
        return p0 + s
    return tuple(p0[i] + direction[i] * s for i in range(3))


def pendulum_angle(length, theta0, t, omega0=0.0, damping=0.0):
    """EXACT nonlinear pendulum:  th'' = -(g/L) sin(th) - b*th'

    Returns (theta, omega).  The small-angle form th'' = -(g/L) th is about
    8% fast at 65 degrees, which lands a scripted impact on the wrong frame,
    so the full equation is integrated instead.  The original library stubbed
    this function out entirely and returned its first argument.
    """
    if t <= 0:
        return (theta0, omega0)

    def deriv(_t, y):
        return (y[1], -(G / max(length, 1e-6)) * math.sin(y[0]) - damping * y[1])
    return integrate(deriv, (theta0, omega0), t)


def spring(x0, omega, t, damping=0.0):
    return x0 * math.exp(-damping * t) * math.cos(omega * t)


def elastic_1d(m1, m2, v1, v2=0.0):
    """Final velocities of a 1-D elastic collision.

    Argument order is (mass1, mass2, velocity1, velocity2) to match the call
    sites in the collision scenes, where the target usually starts at rest.
    """
    total = float(m1 + m2)
    return (((m1 - m2) * v1 + 2 * m2 * v2) / total,
            ((m2 - m1) * v2 + 2 * m1 * v1) / total)


def inelastic_1d(m1, v1, m2, v2):
    """Common velocity after a perfectly inelastic collision."""
    return (m1 * v1 + m2 * v2) / float(m1 + m2)


def circular(centre, radius, omega, t, phase=0.0, plane="xy"):
    ang = omega * t + phase
    c, s = math.cos(ang), math.sin(ang)
    if plane == "xy":
        return (centre[0] + radius * c, centre[1] + radius * s, centre[2])
    if plane == "xz":
        return (centre[0] + radius * c, centre[1], centre[2] + radius * s)
    return (centre[0], centre[1] + radius * c, centre[2] + radius * s)


def rotate_about(pivot, point, angle, axis="z"):
    """Rotate `point` around `pivot` by `angle` about `axis`.

    PIVOT FIRST. All sixteen callers in the benchmark pass the hinge, edge or
    pivot first and the body's centre second - which is the natural reading of
    "rotate this about that" - but the parameters used to be declared the
    other way round, so every one of those fourteen scenes was rotating the
    PIVOT around the BODY. Scene 29's tower ended up centred on the pivot
    instead of standing on the platform, which put it 0.76 m through the
    floor and showed as two disconnected blue patches.

    `axis` is matched case-insensitively. It was compared against lowercase
    only, so the four callers passing axis='Y' and the one passing axis='Z'
    fell through to the final branch and were rotated about X instead.
    """
    axis = str(axis).lower()
    px = point[0] - pivot[0]
    py = point[1] - pivot[1]
    pz = point[2] - pivot[2]
    c, s = math.cos(angle), math.sin(angle)
    if axis == "z":
        x, y, z = px * c - py * s, px * s + py * c, pz
    elif axis == "y":
        x, y, z = px * c + pz * s, py, -px * s + pz * c
    else:
        x, y, z = px, py * c - pz * s, py * s + pz * c
    return (x + pivot[0], y + pivot[1], z + pivot[2])


def topple_angle(t, t_start, duration, final=math.pi / 2.0):
    """Monotonic tip-over.  Angular speed grows as the centre of mass passes
    outside the base, so the fall accelerates instead of easing out."""
    if t <= t_start:
        return 0.0
    u = clamp((t - t_start) / max(duration, 1e-6), 0.0, 1.0)
    return final * u * u


def roll_angle(distance, radius):
    """Rolling without slipping: contact-point rotation for a given travel."""
    return -distance / max(radius, 1e-6)


# --- Helpers the ORIGINAL library only pretended to provide -------------------
# The old scripts/sb_common.py ended with a __getattr__ that returned
# `args[0]` for ~20 names.  Scenes 1-67 call those roughly 75 times, so a
# large part of the benchmark's physics was the first argument echoed back.
# These are the real implementations, with the signatures those scenes use.

def integrate(deriv, y0, t, steps_per_second=240.0):
    """RK4-integrate dy/dt = deriv(t, y) from 0 to t; returns the state tuple.

    Used as  th, om = sb.integrate(lambda _t, y: (y[1], alpha(y)), (0, 0), t)
    for the toppling-panel and swinging-plank scenes.
    """
    y = tuple(float(v) for v in y0)
    if t <= 0:
        return y
    n = max(1, int(math.ceil(t * steps_per_second)))
    h = t / float(n)
    tc = 0.0
    rng = range(len(y))
    for _ in range(n):
        k1 = deriv(tc, y)
        k2 = deriv(tc + h / 2.0, tuple(y[i] + h / 2.0 * k1[i] for i in rng))
        k3 = deriv(tc + h / 2.0, tuple(y[i] + h / 2.0 * k2[i] for i in rng))
        k4 = deriv(tc + h, tuple(y[i] + h * k3[i] for i in rng))
        y = tuple(y[i] + h / 6.0 * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i])
                  for i in rng)
        tc += h
    return y


def numeric_velocity(pos_fn, t, dt=1.0e-3):
    """Central-difference velocity of a position function at time t."""
    a, b = pos_fn(t - dt), pos_fn(t + dt)
    return tuple((b[i] - a[i]) / (2.0 * dt) for i in range(len(b)))


def linearize(target):
    """Force LINEAR interpolation on an object or shape-key block.

    Per-frame keys already carry the physics; Bezier easing would corrupt it.
    """
    _set_interp(target, "LINEAR")
    return target


def segment_transform(p0, p1, unit_length=1.0):
    """Placement for a unit-length segment stretched from p0 to p1.

    Returns (location, rotation_euler, z_scale) so a cylinder or cube of
    length `unit_length` along +Z exactly spans the two points.
    """
    a, b = Vector(p0), Vector(p1)
    d = b - a
    length = d.length
    if length < 1e-9:
        return tuple(a), (0.0, 0.0, 0.0), 1e-6
    rot = d.to_track_quat("Z", "Y").to_euler()
    return tuple((a + b) / 2.0), (rot.x, rot.y, rot.z), length / max(unit_length, 1e-9)


def anim_segment(obj, frames, p0_fn, p1_fn, unit_length=1.0):
    """Animate a rod/rope so it spans two MOVING points every frame.

    (The original library defined an unrelated function of the same name with
    a different signature, so the one call site in the piston scene raised
    TypeError and that scene could never have run.)
    """
    for frame in frames:
        p0 = p0_fn(frame) if callable(p0_fn) else p0_fn
        p1 = p1_fn(frame) if callable(p1_fn) else p1_fn
        loc, rot, scale = segment_transform(p0, p1, unit_length)
        obj.location = loc
        obj.rotation_euler = rot
        obj.scale = (obj.scale[0], obj.scale[1], scale)
        obj.keyframe_insert(data_path="location", frame=frame)
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)
        obj.keyframe_insert(data_path="scale", frame=frame)
    _linear(obj)
    return obj


def domino_fall_angle(dt, height, theta0=0.05, omega0=0.0):
    """Angle of a toppling domino, as an inverted pendulum:

        theta(t) = theta0 * cosh(w t) + (omega0 / w) * sinh(w t),
        w = sqrt(3g / 2h)

    `omega0` is the angular velocity handed over by the domino that struck
    this one.  Without it a domino must build up from rest at a tiny tilt,
    which takes nearly a second - far slower than a real chain.  Capped at
    90 degrees (flat, or resting against its neighbour).
    """
    if dt <= 0:
        return theta0
    w = math.sqrt(3.0 * G / (2.0 * max(height, 1e-6)))
    theta = theta0 * math.cosh(w * dt) + (omega0 / w) * math.sinh(w * dt)
    return min(math.pi / 2.0, theta)


def _spacing(a, b):
    try:
        return (Vector(a) - Vector(b)).length
    except TypeError:
        return abs(float(a) - float(b))


def domino_trigger_times(centres, height, thickness, t_first, theta0=0.05,
                         transfer=0.55, omega_first=0.0):
    """When each domino in a line starts to fall.

    A domino leans until it touches its neighbour, at angle asin(gap/height);
    that contact both triggers the next domino AND hands it a share
    (`transfer`) of the striker's angular velocity.  Modelling that handover
    matters: released from rest at a small tilt a domino needs nearly a
    second to come over, whereas a struck one arrives with angular velocity
    already and falls several times faster.  That is why a real chain settles
    into a quick, steady propagation rate after the first one.

    A gap wider than the domino's height cannot be bridged, so the time
    becomes infinite - which is exactly what the "Failed Domino" scene needs.
    """
    w = math.sqrt(3.0 * G / (2.0 * max(height, 1e-6)))
    times = [t_first]
    # `omega_first` is the shove that starts the chain.  Released from true
    # rest the first domino is several times slower than every later one;
    # a push makes the propagation uniform from the start.
    th0, om0 = theta0, omega_first
    for i in range(1, len(centres)):
        gap = max(_spacing(centres[i], centres[i - 1]) - thickness, 1e-3)
        if gap >= height:
            times.append(float("inf"))       # chain broken: never triggered
            continue
        theta_contact = math.asin(gap / height)

        # Solve theta(t) = theta_contact by bisection; theta is monotonic.
        def theta(t, a=th0, b=om0):
            return a * math.cosh(w * t) + (b / w) * math.sinh(w * t)

        lo, hi = 0.0, 0.05
        while theta(hi) < theta_contact and hi < 8.0:
            hi *= 2.0
        for _ in range(60):
            mid = (lo + hi) / 2.0
            if theta(mid) < theta_contact:
                lo = mid
            else:
                hi = mid
        t_contact = (lo + hi) / 2.0
        omega_hit = th0 * w * math.sinh(w * t_contact) + om0 * math.cosh(w * t_contact)
        times.append(times[-1] + t_contact)
        th0, om0 = 0.02, transfer * omega_hit
    return times


# =============================================================================
# Output
# =============================================================================

def init(scene_id, scene_name, clean=True):
    """Prepare the output folders for a scene.

    `clean` removes any frames left by a PREVIOUS run.  Frame numbers depend
    on each scene's end_frame, so re-rendering a scene whose timing changed
    would otherwise leave orphaned images from the old version sitting in the
    dataset alongside the new ones.
    """
    scene_dir = DATASET / scene_name
    images_dir = scene_dir / "frames_fixed"
    scene_dir.mkdir(parents=True, exist_ok=True)
    images_dir.mkdir(parents=True, exist_ok=True)
    if clean:
        for stale in images_dir.glob("frame_*.png"):
            try:
                stale.unlink()
            except OSError:
                pass
    return str(scene_dir), str(images_dir)


def render_frame_list(end_frame, count=10):
    """`count` evenly spaced frames spanning the whole action."""
    if end_frame <= 1:
        return [1]
    return [int(round(1 + i * (end_frame - 1) / float(count - 1))) for i in range(count)]


def render(scene_dir, images_dir, frames, meta=None, track=None):
    Path(images_dir).mkdir(parents=True, exist_ok=True)
    # run_all.py asks for any extra frames the released dataset uses that are
    # not among the scene's ten samples: SB_EXTRA_FRAMES="12,27,41".
    extra = os.environ.get("SB_EXTRA_FRAMES", "")
    if extra.strip():
        frames = sorted(set(frames) | {int(f) for f in extra.split(",") if f.strip()})
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        bpy.context.scene.render.filepath = os.path.join(images_dir, "frame_%04d.png" % frame)
        bpy.ops.render.render(write_still=True)
    if meta is not None:
        write_json(Path(scene_dir) / "render_metadata.json", meta)


def save_blend(scene_dir, scene_name):
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(scene_dir) / ("%s.blend" % scene_name)))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def log(message):
    print("[scene] %s" % message)


# =============================================================================
# VQA
# =============================================================================

CAPABILITIES = [
    ("C1_reference_frame_reasoning", "Reference Frames"),
    ("C2_spatial_relations_consistency", "Spatial Relations"),
    ("C3_temporal_trajectory_reasoning", "Temporal Reasoning"),
    ("C4_object_identity_persistence", "Object Permanence"),
    ("C5_metric_quantitative_stability", "Physical Stability"),
    ("C6_latent_physical_property_inference", "Latent Variable Inference"),
    ("C7_counterfactual_reasoning", "Counterfactual Reasoning"),
    ("C8_epistemic_judgment_uncertainty", "Epistemic Judgment"),
    ("C9_world_knowledge_grounding", "World Knowledge"),
]
CAPABILITY_MAP = dict(CAPABILITIES)


def q(key, question, options, answer, explanation):
    """Build one VQA entry, validated at authoring time."""
    if key not in CAPABILITY_MAP:
        raise ValueError("unknown capability %r" % key)
    if sorted(options) != ["A", "B", "C", "D"]:
        raise ValueError("%s: options must be exactly A-D, got %s" % (key, sorted(options)))
    if answer not in options:
        raise ValueError("%s: answer %r not among options" % (key, answer))
    if len(set(v.strip().lower() for v in options.values())) != 4:
        raise ValueError("%s: duplicate option text" % key)
    return {key: {"question": question, "options": options,
                  "correct_answer": answer, "explanation": explanation,
                  "capability_source": key, "capability": CAPABILITY_MAP[key]}}


def build_vqa(scene_id, scene_name, group, frames, questions):
    """Merge per-question dicts and assert full 9-capability coverage."""
    merged = {}
    for item in questions:
        merged.update(item)
    missing = [k for k, _ in CAPABILITIES if k not in merged]
    if missing:
        raise ValueError("scene %s missing capabilities: %s" % (scene_id, missing))
    return {"scene_id": str(int(scene_id)), "scene_name": scene_name, "group": group,
            "frames": frames, "questions": merged}


def write_vqa(scene_dir, scene_id, vqa):
    write_json(Path(scene_dir) / ("scene_%03d_qa.json" % int(scene_id)), vqa)


# =============================================================================
# Self-check
# =============================================================================

def _colour_of(obj):
    if not obj.data or not getattr(obj.data, "materials", None):
        return None
    if len(obj.data.materials) == 0 or obj.data.materials[0] is None:
        return None
    mat = obj.data.materials[0]
    if not mat.use_nodes:
        return None
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if not bsdf:
        return None
    return tuple(round(c, 3) for c in bsdf.inputs["Base Color"].default_value)


def check_scene(expect_primary=1):
    """Assert the colour contract, and that a camera and a shadow-casting sun
    exist.  Every scene's main() calls this so a broken scene fails loudly."""
    target = tuple(round(c, 3) for c in PRIMARY)
    blues = [o.name for o in bpy.data.objects if _colour_of(o) == target]
    if len(blues) != expect_primary:
        raise AssertionError("expected %d primary-blue object(s), found %d: %s"
                             % (expect_primary, len(blues), blues))
    if bpy.context.scene.camera is None:
        raise AssertionError("no camera set")
    suns = [o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN"]
    if not suns:
        raise AssertionError("no sun: the scene would cast no shadow")
    if not any(s.data.use_shadow for s in suns):
        raise AssertionError("sun does not cast shadows")
    if not bpy.context.scene.eevee.use_shadows:
        raise AssertionError("EEVEE shadows are disabled")
    return True
