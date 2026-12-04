"""Package an approved episode into a self-contained Google Colab L4 render_job."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.common import REPO_ROOT, ensure_scene_blend, find_blender, resolve_episode
from scripts.render_audio import render_episode_audio


def main() -> None:
    parser = argparse.ArgumentParser(description="Pack episode scene & audio for Google Colab L4 render")
    parser.add_argument("--episode", required=True, help="Episode path or name under episodes/")
    parser.add_argument("--samples", type=int, default=96, help="Recommended Cycles samples for Colab L4")
    parser.add_argument("--rebuild", action="store_true", help="Force rebuild scene.blend before packing")
    args = parser.parse_args()

    ep_dir = resolve_episode(args.episode)
    src_blend = ensure_scene_blend(ep_dir, rebuild=args.rebuild)

    job_dir = ep_dir / "render_job"
    shutil.rmtree(job_dir, ignore_errors=True)
    job_dir.mkdir(parents=True, exist_ok=True)

    packed_blend = job_dir / "scene.blend"
    blender = find_blender()

    # Pack external resources and read authoritative scene timing metadata
    meta_json = job_dir / "_scene_meta.json"
    py_expr = (
        "import bpy, json; "
        "bpy.ops.file.pack_all(); "
        "s = bpy.context.scene; "
        "meta = {'fps': s.render.fps, 'frame_start': s.frame_start, 'frame_end': s.frame_end, "
        "'resolution_x': s.render.resolution_x, 'resolution_y': s.render.resolution_y}; "
        f"open({str(meta_json)!r}, 'w').write(json.dumps(meta)); "
        f"bpy.ops.wm.save_as_mainfile(filepath={str(packed_blend)!r})"
    )
    subprocess.run([blender, "-b", str(src_blend), "--python-expr", py_expr], check=True)
    meta = json.loads(meta_json.read_text(encoding="utf-8"))
    meta_json.unlink(missing_ok=True)

    # Copy Colab GPU configurator
    shutil.copy2(REPO_ROOT / "colab" / "enable_optix.py", job_dir / "enable_optix.py")

    # Ensure and copy audio.wav
    events_path = ep_dir / "audio_events.json"
    audio_path = ep_dir / "out" / "audio.wav"
    if events_path.exists():
        audio_path = render_episode_audio(ep_dir)
    if audio_path.exists():
        shutil.copy2(audio_path, job_dir / "audio.wav")

    # Merge cover hero_frame into render_config.json
    cover_cfg_path = ep_dir / "cover_config.json"
    cover_cfg = json.loads(cover_cfg_path.read_text(encoding="utf-8")) if cover_cfg_path.exists() else {}
    hero_frame = int(cover_cfg.get("hero_frame", max(meta["frame_start"], meta["frame_end"] // 3)))

    render_config = {
        "episode": ep_dir.name,
        "fps": meta["fps"],
        "frame_start": meta["frame_start"],
        "frame_end": meta["frame_end"],
        "resolution_x": meta["resolution_x"],
        "resolution_y": meta["resolution_y"],
        "hero_frame": hero_frame,
        "recommended_samples": args.samples,
    }
    (job_dir / "render_config.json").write_text(
        json.dumps(render_config, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\n========================================")
    print(f"[pack] 已打包完成: {job_dir}")
    print(f"接下来只需 1 步：把 {job_dir} 改名为 `{ep_dir.name}`，拖进 Google Drive:")
    print("  MyDrive/mechanical-shorts-render/jobs/")
    print("然后在 Colab 打开 blender_l4_render.ipynb 点「全部运行 (Run all)」即可。")
    print("========================================")


if __name__ == "__main__":
    main()
