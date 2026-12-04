"""Shared path and external-tool discovery helpers for mechanical-shorts."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def find_blender() -> str:
    """Locate the Blender executable on macOS/Linux."""
    candidates = [
        os.environ.get("BLENDER_BIN", ""),
        shutil.which("blender") or "",
        "/Users/kangjiacai/.local/bin/blender",
        "/Applications/Blender.app/Contents/MacOS/Blender",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    raise FileNotFoundError("未找到 Blender 可执行文件，请设置 BLENDER_BIN 或将其加入 PATH。")


def find_ffmpeg() -> str:
    """Locate ffmpeg executable."""
    candidates = [
        os.environ.get("FFMPEG_BIN", ""),
        shutil.which("ffmpeg") or "",
        "/opt/homebrew/bin/ffmpeg",
        "/usr/local/bin/ffmpeg",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    raise FileNotFoundError("未找到 ffmpeg，请先通过 Homebrew 安装: brew install ffmpeg")


def resolve_episode(ep_arg: str) -> Path:
    """Resolve an episode directory from either a relative path or episode name."""
    p = Path(ep_arg)
    if p.exists():
        return p.resolve()
    alt = (REPO_ROOT / "episodes" / ep_arg).resolve()
    if alt.exists():
        return alt
    raise FileNotFoundError(f"未找到剧集目录: {ep_arg}")


def ensure_scene_blend(ep_dir: Path, rebuild: bool = False) -> Path:
    """Build scene.blend from build_scene.py if missing or outdated."""
    build_script = ep_dir / "build_scene.py"
    blend_path = ep_dir / "scene.blend"
    studio_base = REPO_ROOT / "studio" / "studio_base.py"

    if not build_script.exists():
        if blend_path.exists():
            return blend_path
        raise FileNotFoundError(f"缺少建模脚本 {build_script} 且不存在 {blend_path}")

    needs_build = rebuild or not blend_path.exists()
    if not needs_build:
        blend_mtime = blend_path.stat().st_mtime
        if build_script.stat().st_mtime > blend_mtime:
            needs_build = True
        elif studio_base.exists() and studio_base.stat().st_mtime > blend_mtime:
            needs_build = True

    if needs_build:
        blender = find_blender()
        print(f"[build] 正在生成场景: {blend_path}")
        subprocess.run(
            [blender, "-b", "--python", str(build_script), "--", "--out", str(blend_path)],
            check=True,
        )
    return blend_path
