"""Shared Blender 5.2.2 LTS studio environment, camera, and PBR material helpers.

Matches the visual identity of Douyin channel 「康个明白」:
- 9:16 vertical framing (1080x1920 @ 30fps)
- Warm neutral studio backdrop (#EAE4DC) with soft 3-point area lighting
- Consistent hard-surface PBR palette with high-contrast accent orange for active parts
"""

from __future__ import annotations

import math
from typing import Iterable

import bmesh
import bpy


def reset_scene(
    fps: int = 30,
    frame_start: int = 1,
    frame_end: int = 600,
    width: int = 1080,
    height: int = 1920,
) -> bpy.types.Scene:
    """Reset the active Blender scene to a clean vertical shorts baseline."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    scene.frame_start = frame_start
    scene.frame_end = frame_end
    scene.frame_current = frame_start

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = 1.0
    scene.render.pixel_aspect_y = 1.0

    # Color management: prefer AgX for clean highlights on metals/plastics
    view_settings = scene.view_settings
    try:
        view_settings.view_transform = "AgX"
        view_settings.look = "AgX - Medium Contrast"
    except Exception:
        try:
            view_settings.view_transform = "Filmic"
            view_settings.look = "None"
        except Exception:
            pass
    view_settings.exposure = 0.0
    view_settings.gamma = 1.0
    return scene


def set_bsdf_input(node: bpy.types.Node, name: str, value) -> None:
    """Safely assign a Principled BSDF socket across Blender 4.x/5.x versions."""
    if name in node.inputs:
        node.inputs[name].default_value = value


def _make_pbr_material(
    name: str,
    base_color: tuple[float, float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.4,
    ior: float = 1.45,
    alpha: float = 1.0,
    transmission: float = 0.0,
    coat_weight: float = 0.0,
    specular: float = 0.5,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)

    set_bsdf_input(bsdf, "Base Color", base_color)
    set_bsdf_input(bsdf, "Metallic", metallic)
    set_bsdf_input(bsdf, "Roughness", roughness)
    set_bsdf_input(bsdf, "IOR", ior)
    set_bsdf_input(bsdf, "Alpha", alpha)
    set_bsdf_input(bsdf, "Transmission Weight", transmission)
    set_bsdf_input(bsdf, "Coat Weight", coat_weight)
    set_bsdf_input(bsdf, "Specular IOR Level", specular)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def get_material_library() -> dict[str, bpy.types.Material]:
    """Create and return the standard channel PBR material palette."""
    return {
        "matte_body": _make_pbr_material(
            "MatteBody",
            base_color=(0.76, 0.75, 0.72, 1.0),
            metallic=0.0,
            roughness=0.45,
            specular=0.45,
        ),
        "slate_housing": _make_pbr_material(
            "SlateHousing",
            base_color=(0.24, 0.28, 0.33, 1.0),
            metallic=0.05,
            roughness=0.38,
            coat_weight=0.1,
        ),
        "cutaway_glass": _make_pbr_material(
            "CutawayGlass",
            base_color=(0.90, 0.93, 0.96, 1.0),
            metallic=0.0,
            roughness=0.12,
            ior=1.49,
            alpha=0.22,
            transmission=0.65,
        ),
        "brushed_steel": _make_pbr_material(
            "BrushedSteel",
            base_color=(0.72, 0.74, 0.77, 1.0),
            metallic=0.95,
            roughness=0.26,
        ),
        "dark_steel": _make_pbr_material(
            "DarkSteel",
            base_color=(0.16, 0.17, 0.19, 1.0),
            metallic=0.90,
            roughness=0.34,
        ),
        "brass": _make_pbr_material(
            "Brass",
            base_color=(0.82, 0.61, 0.25, 1.0),
            metallic=0.95,
            roughness=0.24,
        ),
        "dark_rubber": _make_pbr_material(
            "DarkRubber",
            base_color=(0.06, 0.06, 0.07, 1.0),
            metallic=0.0,
            roughness=0.78,
            specular=0.25,
        ),
        "accent_orange": _make_pbr_material(
            "AccentOrange",
            base_color=(0.88, 0.28, 0.09, 1.0),
            metallic=0.05,
            roughness=0.32,
            coat_weight=0.2,
        ),
    }


def assign_material(obj: bpy.types.Object, mat: bpy.types.Material) -> None:
    """Assign a single material to an object, replacing existing slots."""
    if obj.data is None:
        return
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def add_bevel(obj: bpy.types.Object, width: float = 0.002, segments: int = 2) -> None:
    """Add a clean hardware bevel modifier so edges catch studio highlights."""
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(30.0)


def set_smooth(obj: bpy.types.Object, smooth: bool = True) -> None:
    """Apply smooth shading to mesh polygons."""
    if obj.type != "MESH" or obj.data is None:
        return
    for poly in obj.data.polygons:
        poly.use_smooth = smooth


def ensure_collection(name: str) -> bpy.types.Collection:
    """Return or create a collection linked to the active scene."""
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_to_collection(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    """Move an object into a target collection exclusively."""
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def _create_cyclorama(col: bpy.types.Collection) -> bpy.types.Object:
    """Create a seamless curved studio backdrop in warm neutral gray-beige."""
    mesh = bpy.data.meshes.new("StudioBackdropMesh")
    bm = bmesh.new()

    width = 3.2
    y_front = -1.4
    y_curve_start = 0.45
    radius = 0.65
    z_top = 2.0
    curve_steps = 12

    profile: list[tuple[float, float]] = [(y_front, 0.0), (y_curve_start, 0.0)]
    for i in range(1, curve_steps + 1):
        ang = (math.pi / 2.0) * (i / curve_steps)
        py = y_curve_start + radius * math.sin(ang)
        pz = radius * (1.0 - math.cos(ang))
        profile.append((py, pz))
    profile.append((y_curve_start + radius, z_top))

    prev_row = None
    for py, pz in profile:
        v_left = bm.verts.new((-width / 2.0, py, pz))
        v_right = bm.verts.new((width / 2.0, py, pz))
        if prev_row is not None:
            bm.faces.new((prev_row[0], prev_row[1], v_right, v_left))
        prev_row = (v_left, v_right)

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("StudioBackdrop", mesh)
    col.objects.link(obj)
    set_smooth(obj, True)

    mat = _make_pbr_material(
        "StudioBackdropMat",
        base_color=(0.79, 0.75, 0.69, 1.0),
        metallic=0.0,
        roughness=0.88,
        specular=0.15,
    )
    assign_material(obj, mat)
    return obj


def _add_area_light(
    col: bpy.types.Collection,
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float,
    size: float,
    color: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> bpy.types.Object:
    light_data = bpy.data.lights.new(name=name, type="AREA")
    light_data.energy = energy
    light_data.size = size
    light_data.color = color
    light_obj = bpy.data.objects.new(name=name, object_data=light_data)
    light_obj.location = location
    col.objects.link(light_obj)

    tgt = bpy.data.objects.get("StudioLightTarget")
    if tgt is None:
        tgt = bpy.data.objects.new("StudioLightTarget", None)
        tgt.empty_display_type = "PLAIN_AXES"
        tgt.empty_display_size = 0.05
        tgt.location = target
        col.objects.link(tgt)

    track = light_obj.constraints.new(type="TRACK_TO")
    track.target = tgt
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    return light_obj


def setup_studio_environment(
    target: tuple[float, float, float] = (0.0, 0.0, 0.08),
    include_backdrop: bool = True,
) -> bpy.types.Collection:
    """Create neutral world lighting, seamless backdrop, and 3-point softbox lights."""
    scene = bpy.context.scene
    col = ensure_collection("Studio")

    world = bpy.data.worlds.get("StudioWorld") or bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.64, 0.61, 0.57, 1.0)
    bg.inputs["Strength"].default_value = 0.45
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if include_backdrop:
        _create_cyclorama(col)

    _add_area_light(
        col,
        name="KeyLight",
        location=(0.55, -0.70, 0.80),
        target=target,
        energy=42.0,
        size=0.65,
        color=(1.0, 0.98, 0.95),
    )
    _add_area_light(
        col,
        name="FillLight",
        location=(-0.68, -0.55, 0.42),
        target=target,
        energy=18.0,
        size=0.85,
        color=(0.94, 0.96, 1.0),
    )
    _add_area_light(
        col,
        name="RimLight",
        location=(-0.15, 0.65, 0.68),
        target=target,
        energy=28.0,
        size=0.50,
        color=(1.0, 0.99, 0.97),
    )
    return col


def setup_vertical_camera(
    location: tuple[float, float, float] = (0.16, -0.42, 0.24),
    target: tuple[float, float, float] = (0.0, 0.0, 0.065),
    lens: float = 60.0,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Set up a 9:16 tracked camera with smooth lens framing."""
    col = ensure_collection("Studio")
    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.lens = lens
    cam_data.clip_start = 0.005
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("MainCamera", cam_data)
    cam_obj.location = location
    col.objects.link(cam_obj)

    tgt = bpy.data.objects.new("CameraTarget", None)
    tgt.empty_display_type = "PLAIN_AXES"
    tgt.empty_display_size = 0.03
    tgt.location = target
    col.objects.link(tgt)

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = tgt
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    bpy.context.scene.camera = cam_obj
    return cam_obj, tgt


def configure_render_output(
    output_prefix: str,
    file_format: str = "PNG",
    color_mode: str = "RGBA",
) -> None:
    """Configure Blender 5.2.2 image output safely."""
    img = bpy.context.scene.render.image_settings
    if hasattr(img, "media_type"):
        img.media_type = "IMAGE"
    img.file_format = file_format
    img.color_mode = color_mode
    bpy.context.scene.render.filepath = output_prefix


def set_linear_keyframes(
    fcurves: Iterable[bpy.types.FCurve],
) -> None:
    """Force linear interpolation on given F-curves when crisp mechanical motion is desired."""
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
