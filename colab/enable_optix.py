"""Configure Blender headless rendering (OptiX / CUDA / Metal / CPU + resumable PNGs).

Intended to be passed via `blender -b scene.blend -P enable_optix.py`.
All behavior can be controlled cleanly via environment variables:
  FORCE_ENGINE      CYCLES | BLENDER_EEVEE | BLENDER_WORKBENCH (default: CYCLES)
  RENDER_SAMPLES    int (default: 96)
  NOISE_THRESHOLD   float (default: 0.03)
  RES_X             int (default: keep scene or 1080)
  RES_Y             int (default: keep scene or 1920)
  RES_PERCENT       int (default: 100)
  USE_PLACEHOLDER   0 | 1 (default: 1)
  USE_OVERWRITE     0 | 1 (default: 0)
"""

from __future__ import annotations

import os
import bpy


def _env_int(key: str, default: int) -> int:
    val = os.environ.get(key, "").strip()
    return int(val) if val else default


def _env_float(key: str, default: float) -> float:
    val = os.environ.get(key, "").strip()
    return float(val) if val else default


def _env_bool(key: str, default: bool) -> bool:
    val = os.environ.get(key, "").strip().lower()
    if not val:
        return default
    return val in {"1", "true", "yes", "on"}


def configure_cycles_device(scene: bpy.types.Scene) -> str:
    """Select the fastest available Cycles compute backend (OPTIX > CUDA > METAL > CPU)."""
    addons = bpy.context.preferences.addons
    if "cycles" not in addons:
        scene.cycles.device = "CPU"
        return "CPU"

    prefs = addons["cycles"].preferences
    available_types = {item[0] for item in prefs.get_device_types(bpy.context)}

    chosen_type = "NONE"
    for candidate in ("OPTIX", "CUDA", "METAL"):
        if candidate in available_types:
            prefs.compute_device_type = candidate
            try:
                prefs.get_devices_for_type(candidate)
            except Exception:
                prefs.get_devices()
            gpu_devices = [d for d in prefs.devices if d.type == candidate]
            if gpu_devices:
                chosen_type = candidate
                break

    if chosen_type != "NONE":
        for dev in prefs.devices:
            dev.use = dev.type == chosen_type
        scene.cycles.device = "GPU"
        enabled = [d.name for d in prefs.devices if d.use]
        print(f"[enable_optix] Cycles backend={chosen_type}, devices={enabled}")
        return chosen_type

    prefs.compute_device_type = "NONE"
    scene.cycles.device = "CPU"
    print("[enable_optix] No GPU found, falling back to Cycles CPU")
    return "CPU"


def main() -> None:
    scene = bpy.context.scene
    engine = os.environ.get("FORCE_ENGINE", "CYCLES").strip() or "CYCLES"
    samples = _env_int("RENDER_SAMPLES", 96)
    noise_threshold = _env_float("NOISE_THRESHOLD", 0.03)
    res_x = _env_int("RES_X", scene.render.resolution_x or 1080)
    res_y = _env_int("RES_Y", scene.render.resolution_y or 1920)
    res_pct = _env_int("RES_PERCENT", 100)
    use_placeholder = _env_bool("USE_PLACEHOLDER", True)
    use_overwrite = _env_bool("USE_OVERWRITE", False)

    scene.render.engine = engine
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = res_pct

    img = scene.render.image_settings
    if hasattr(img, "media_type"):
        img.media_type = "IMAGE"
    img.file_format = "PNG"
    img.color_mode = "RGBA"

    scene.render.use_placeholder = use_placeholder
    scene.render.use_overwrite = use_overwrite

    if engine == "CYCLES":
        configure_cycles_device(scene)
        scene.cycles.samples = samples
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = noise_threshold
        scene.cycles.use_denoising = True
        if hasattr(scene.cycles, "denoiser"):
            try:
                scene.cycles.denoiser = "OPENIMAGEDENOISE"
            except Exception:
                pass
        if hasattr(scene.cycles, "use_persistent_data"):
            scene.cycles.use_persistent_data = True
        print(
            f"[enable_optix] Configured CYCLES: {res_x}x{res_y}@{res_pct}%, "
            f"samples={samples}, threshold={noise_threshold}, "
            f"overwrite={use_overwrite}, placeholder={use_placeholder}"
        )
    elif engine == "BLENDER_EEVEE":
        if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples
        print(
            f"[enable_optix] Configured BLENDER_EEVEE: {res_x}x{res_y}@{res_pct}%, "
            f"samples={samples}"
        )
    else:
        print(f"[enable_optix] Configured {engine}: {res_x}x{res_y}@{res_pct}%")


if __name__ == "__main__":
    main()
