"""20-second (600 frames @ 30fps) Scotch-Yoke / Eccentric Cam demonstration scene.

Builds a clean, zero-collision mechanical assembly using studio/studio_base.py,
ready for fast local preview or Colab L4 Cycles OptiX final rendering.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bmesh
import bpy

from studio.studio_base import (
    add_bevel,
    assign_material,
    configure_render_output,
    ensure_collection,
    get_material_library,
    reset_scene,
    set_smooth,
    setup_studio_environment,
    setup_vertical_camera,
)


def _create_box(
    name: str,
    size: tuple[float, float, float],
    location: tuple[float, float, float],
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    bevel: float = 0.0018,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    col.objects.link(obj)
    assign_material(obj, mat)
    if bevel > 0:
        add_bevel(obj, width=bevel, segments=2)
    return obj


def _create_cylinder(
    name: str,
    radius: float,
    depth: float,
    location: tuple[float, float, float],
    rotation: tuple[float, float, float],
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    vertices: int = 48,
    bevel: float = 0.0012,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=vertices,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    col.objects.link(obj)
    assign_material(obj, mat)
    set_smooth(obj, True)
    if bevel > 0:
        add_bevel(obj, width=bevel, segments=2)
    return obj


def _create_slotted_yoke(
    name: str,
    col: bpy.types.Collection,
    mat: bpy.types.Material,
) -> bpy.types.Object:
    """Create a U-shaped / rectangular slotted yoke with a crisp vertical channel."""
    mesh = bpy.data.meshes.new(f"{name}Mesh")
    bm = bmesh.new()

    # Build around origin (x=0, y=0, z=0) with ZERO overlapping coplanar faces
    parts = [
        # (cx, cy, cz, sx, sy, sz)
        (-0.0155, 0.0, 0.0, 0.012, 0.016, 0.072),   # left wall (z: -0.036 .. +0.036)
        (0.0155, 0.0, 0.0, 0.012, 0.016, 0.072),    # right wall (z: -0.036 .. +0.036)
        (0.0, 0.0, 0.0422, 0.043, 0.016, 0.012),    # top bridge (z: +0.0362 .. +0.0482)
        (0.0, 0.0, -0.0422, 0.043, 0.016, 0.012),   # bottom bridge (z: -0.0482 .. -0.0362)
        (0.0566, 0.0, 0.0, 0.070, 0.012, 0.014),    # right output rod (starts flush outside right wall)
        (-0.0486, 0.0, 0.0, 0.054, 0.012, 0.014),   # left guide rod (starts flush outside left wall)
    ]
    for cx, cy, cz, sx, sy, sz in parts:
        res = bmesh.ops.create_cube(bm, size=1.0)
        verts = res["verts"]
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=verts)
        bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=verts)

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    assign_material(obj, mat)
    add_bevel(obj, width=0.001, segments=2)
    return obj


def _create_helical_spring(
    name: str,
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    coil_radius: float = 0.011,
    wire_radius: float = 0.0018,
    turns: float = 6.5,
    length: float = 0.050,
) -> bpy.types.Object:
    """Create a helical coil mesh along +X starting at local x=0."""
    curve_data = bpy.data.curves.new(f"{name}Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = wire_radius
    curve_data.bevel_resolution = 4
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new("POLY")
    steps = int(turns * 24)
    spline.points.add(steps)
    for i in range(steps + 1):
        t = i / steps
        ang = t * turns * 2.0 * math.pi
        x = t * length
        y = coil_radius * math.cos(ang)
        z = coil_radius * math.sin(ang)
        spline.points[i].co = (x, y, z, 1.0)

    obj = bpy.data.objects.new(name, curve_data)
    col.objects.link(obj)
    assign_material(obj, mat)
    return obj


def _angle_at_frame(frame: int) -> float:
    """Smooth multi-speed rotation angle (radians): normal -> slow-mo close-up -> normal."""
    # Angular velocity per frame (rad/frame):
    # 1..150: fast clear cycle (~2.5 rev/s? 0.095 rad/frame => ~1.43s/rev)
    # 151..450: 0.35x slow-motion close-up (0.032 rad/frame)
    # 451..600: normal speed (0.095 rad/frame)
    theta = 0.0
    for f in range(2, frame + 1):
        if 151 <= f <= 450:
            omega = 0.032
        else:
            omega = 0.095
        theta += omega
    return theta


def build_scene(out_blend: Path | None = None) -> bpy.types.Scene:
    scene = reset_scene(fps=30, frame_start=1, frame_end=600, width=1080, height=1920)
    setup_studio_environment(target=(0.0, 0.0, 0.085))
    cam_obj, cam_tgt = setup_vertical_camera(
        location=(0.13, -0.44, 0.22),
        target=(0.0, 0.0, 0.085),
        lens=64.0,
    )
    mats = get_material_library()
    col = ensure_collection("Mechanism")

    center_z = 0.085
    crank_radius = 0.026

    # 1. Base plate & rail guide posts
    _create_box(
        "BasePlate",
        size=(0.24, 0.09, 0.016),
        location=(0.0, 0.0, 0.008),
        col=col,
        mat=mats["slate_housing"],
    )
    _create_box(
        "LeftGuideBlock",
        size=(0.022, 0.044, 0.086),
        location=(-0.098, 0.0, 0.059),
        col=col,
        mat=mats["slate_housing"],
    )
    _create_box(
        "RightGuideBlock",
        size=(0.022, 0.044, 0.086),
        location=(0.098, 0.0, 0.059),
        col=col,
        mat=mats["slate_housing"],
    )
    _create_box(
        "BackPlate",
        size=(0.175, 0.014, 0.098),
        location=(0.0, 0.024, center_z),
        col=col,
        mat=mats["slate_housing"],
    )

    # 2. Rotating brass eccentric drive wheel + shaft mounted on a world-Y pivot
    pivot = bpy.data.objects.new("WheelPivot", None)
    pivot.empty_display_type = "PLAIN_AXES"
    pivot.empty_display_size = 0.02
    pivot.location = (0.0, 0.008, center_z)
    col.objects.link(pivot)

    wheel = _create_cylinder(
        "DriveWheel",
        radius=0.040,
        depth=0.012,
        location=(0.0, 0.0, 0.0),
        rotation=(math.radians(90.0), 0.0, 0.0),
        col=col,
        mat=mats["brass"],
    )
    wheel.parent = pivot

    _create_cylinder(
        "InputShaft",
        radius=0.008,
        depth=0.044,
        location=(0.0, 0.024, center_z),
        rotation=(math.radians(90.0), 0.0, 0.0),
        col=col,
        mat=mats["dark_steel"],
    )

    # 3. Highlighted orange eccentric pin parented to WheelPivot (axis along Y)
    pin = _create_cylinder(
        "EccentricPin",
        radius=0.0065,
        depth=0.024,
        location=(crank_radius, -0.016, 0.0),
        rotation=(math.radians(90.0), 0.0, 0.0),
        col=col,
        mat=mats["accent_orange"],
        bevel=0.001,
    )
    pin.parent = pivot

    # 4. Slotted yoke reciprocating purely along X
    yoke = _create_slotted_yoke("SlottedYoke", col=col, mat=mats["brushed_steel"])
    yoke.location = (0.0, -0.012, center_z)

    # 5. Compression spring anchored at right guide block, scaling dynamically with yoke
    spring_anchor_x = 0.086
    spring = _create_helical_spring(
        "ReturnSpring",
        col=col,
        mat=mats["dark_steel"],
        coil_radius=0.011,
        wire_radius=0.0018,
        turns=6.0,
        length=0.048,
    )
    spring.location = (spring_anchor_x, -0.012, center_z)
    spring.rotation_euler = (0.0, 0.0, math.pi)  # extends toward -X to touch yoke right flange

    # 6. Front cutaway protective cover (slides up & hides during frames 90..150)
    cover = _create_box(
        "CutawayCover",
        size=(0.172, 0.010, 0.098),
        location=(0.0, -0.029, center_z),
        col=col,
        mat=mats["matte_body"],
        bevel=0.002,
    )

    # Animate mechanism frame by frame for exact pin-in-slot alignment
    for f in range(1, 601):
        theta = _angle_at_frame(f)
        pivot.rotation_euler = (0.0, theta, 0.0)
        pivot.keyframe_insert(data_path="rotation_euler", frame=f)

        # Rotating local (crank_radius, -0.016, 0) around Y by theta yields world x = crank_radius * cos(theta)
        yoke_x = crank_radius * math.cos(theta)
        yoke.location = (yoke_x, -0.012, center_z)
        yoke.keyframe_insert(data_path="location", frame=f)

        # Spring spans from spring_anchor_x (0.086) to yoke right block outer face (yoke_x + 0.0215)
        span = max(0.016, spring_anchor_x - (yoke_x + 0.0215))
        spring.scale = (span / 0.048, 1.0, 1.0)
        spring.keyframe_insert(data_path="scale", frame=f)

    # Animate cutaway cover lift & reveal
    cover.location = (0.0, -0.029, center_z)
    cover.hide_render = False
    cover.keyframe_insert(data_path="location", frame=1)
    cover.keyframe_insert(data_path="location", frame=85)
    cover.keyframe_insert(data_path="hide_render", frame=1)
    cover.keyframe_insert(data_path="hide_render", frame=144)

    cover.location = (0.0, -0.029, center_z + 0.16)
    cover.keyframe_insert(data_path="location", frame=145)
    cover.hide_render = True
    cover.keyframe_insert(data_path="hide_render", frame=145)

    # Bring cover gently back near end (frames 530..580) for clean loop
    cover.keyframe_insert(data_path="location", frame=529)
    cover.hide_render = True
    cover.keyframe_insert(data_path="hide_render", frame=529)
    cover.hide_render = False
    cover.keyframe_insert(data_path="hide_render", frame=530)
    cover.location = (0.0, -0.029, center_z)
    cover.keyframe_insert(data_path="location", frame=580)

    # Subtle camera push-in during slow-mo close-up (frames 150..450), keeping full assembly in 9:16 safe zone
    cam_obj.location = (0.14, -0.66, 0.26)
    cam_obj.keyframe_insert(data_path="location", frame=1)
    cam_obj.keyframe_insert(data_path="location", frame=120)
    cam_obj.location = (0.09, -0.52, 0.21)
    cam_obj.keyframe_insert(data_path="location", frame=200)
    cam_obj.keyframe_insert(data_path="location", frame=430)
    cam_obj.location = (0.14, -0.66, 0.26)
    cam_obj.keyframe_insert(data_path="location", frame=510)
    cam_obj.keyframe_insert(data_path="location", frame=600)

    configure_render_output("//frames/frame_####", file_format="PNG")

    if out_blend is not None:
        out_blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
        print(f"[build_scene] Saved {out_blend}")
    return scene


def main() -> None:
    argv = sys.argv
    extra = argv[argv.index("--") + 1 :] if "--" in argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=None, help="Output .blend path")
    args = parser.parse_args(extra)
    out_path = Path(args.out).resolve() if args.out else Path(__file__).resolve().parent / "scene.blend"
    build_scene(out_path)


if __name__ == "__main__":
    main()
