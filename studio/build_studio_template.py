"""Generate a reusable blank studio template .blend file under studio/out/."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bpy
from studio.studio_base import (
    get_material_library,
    reset_scene,
    setup_studio_environment,
    setup_vertical_camera,
)


def main() -> None:
    out_dir = ROOT / "studio" / "out"
    os.makedirs(out_dir, exist_ok=True)
    out_path = out_dir / "studio_template.blend"

    reset_scene()
    setup_studio_environment()
    setup_vertical_camera()
    get_material_library()

    bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
    print(f"Saved studio template: {out_path}")


if __name__ == "__main__":
    main()
