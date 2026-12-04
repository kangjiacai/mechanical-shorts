"""Fast local low-res preview renderer + contact-sheet QA generator."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.common import REPO_ROOT, ensure_scene_blend, find_blender, find_ffmpeg, resolve_episode
from scripts.render_audio import render_episode_audio


def _build_contact_sheet(frames: list[Path], out_path: Path) -> None:
    if not frames:
        return
    cols, rows = 3, 3
    count = min(cols * rows, len(frames))
    if count == 1:
        picks = [frames[0]]
    else:
        indices = [round(i * (len(frames) - 1) / (count - 1)) for i in range(count)]
        picks = [frames[idx] for idx in indices]

    sample = Image.open(picks[0]).convert("RGB")
    fw, fh = sample.size
    thumb_w = 360
    thumb_h = int(round(thumb_w * fh / fw))
    pad = 16
    sheet = Image.new(
        "RGB",
        (cols * thumb_w + (cols + 1) * pad, rows * thumb_h + (rows + 1) * pad),
        (24, 24, 26),
    )
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    for idx, fpath in enumerate(picks):
        r, c = divmod(idx, cols)
        x = pad + c * (thumb_w + pad)
        y = pad + r * (thumb_h + pad)
        im = Image.open(fpath).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        label = fpath.stem
        draw.rectangle([x + 6, y + 6, x + 116, y + 26], fill=(20, 20, 22))
        draw.text((x + 12, y + 10), label, fill=(255, 130, 75), font=font)

    sheet.save(out_path, quality=92)
    print(f"[preview] 已生成 3x3 分镜验收图: {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render fast local preview MP4 + 3x3 contact sheet")
    parser.add_argument("--episode", required=True, help="Episode path or name under episodes/")
    parser.add_argument(
        "--engine",
        default="auto",
        choices=["auto", "BLENDER_EEVEE", "CYCLES", "BLENDER_WORKBENCH"],
        help="Render engine for local preview",
    )
    parser.add_argument("--scale", type=int, default=50, help="Resolution percentage (default 50 => 540x960)")
    parser.add_argument("--samples", type=int, default=8, help="Samples per frame for preview")
    parser.add_argument("--start", type=int, default=None, help="Optional start frame override")
    parser.add_argument("--end", type=int, default=None, help="Optional end frame override")
    parser.add_argument("--fps", type=int, default=30, help="Preview FPS (default 30)")
    parser.add_argument("--rebuild", action="store_true", help="Force rebuild scene.blend from build_scene.py")
    args = parser.parse_args()

    ep_dir = resolve_episode(args.episode)
    blend_path = ensure_scene_blend(ep_dir, rebuild=args.rebuild)

    preview_dir = ep_dir / "preview"
    frames_dir = preview_dir / "frames"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    # Refresh audio track when audio_events.json exists
    audio_path = ep_dir / "out" / "audio.wav"
    events_path = ep_dir / "audio_events.json"
    if events_path.exists():
        if not audio_path.exists() or events_path.stat().st_mtime > audio_path.stat().st_mtime:
            audio_path = render_episode_audio(ep_dir)

    blender = find_blender()
    optix_helper = REPO_ROOT / "colab" / "enable_optix.py"

    engine = "BLENDER_EEVEE" if args.engine == "auto" else args.engine
    env = os.environ.copy()
    env["FORCE_ENGINE"] = engine
    env["RENDER_SAMPLES"] = str(args.samples)
    env["NOISE_THRESHOLD"] = "0.08"
    env["RES_X"] = "1080"
    env["RES_Y"] = "1920"
    env["RES_PERCENT"] = str(args.scale)
    env["USE_PLACEHOLDER"] = "0"
    env["USE_OVERWRITE"] = "1"

    cmd = [
        blender,
        "-b", str(blend_path),
        "-P", str(optix_helper),
        "-o", str(frames_dir / "frame_####"),
        "-F", "PNG",
    ]
    if args.start is not None:
        cmd += ["-s", str(args.start)]
    if args.end is not None:
        cmd += ["-e", str(args.end)]
    cmd.append("-a")

    print(f"[preview] 开始本机低清预览渲染 ({engine}, {args.scale}%, {args.samples} samples)...")
    subprocess.run(cmd, env=env, check=True)

    frames = sorted(frames_dir.glob("frame_*.png"))
    if not frames:
        raise RuntimeError(f"未在 {frames_dir} 生成任何预览帧")

    first_num = int(frames[0].stem.split("_")[-1])
    sheet_path = preview_dir / "sheet.png"
    _build_contact_sheet(frames, sheet_path)

    preview_mp4 = preview_dir / "preview_9x16.mp4"
    ffmpeg = find_ffmpeg()
    ff_cmd = [
        ffmpeg, "-y",
        "-framerate", str(args.fps),
        "-start_number", str(first_num),
        "-i", str(frames_dir / "frame_%04d.png"),
    ]
    if audio_path.exists():
        ff_cmd += ["-i", str(audio_path), "-c:a", "aac", "-b:a", "160k", "-shortest"]
    ff_cmd += [
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(preview_mp4),
    ]
    subprocess.run(ff_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[preview] 预览视频已就绪，请审片: {preview_mp4}")


if __name__ == "__main__":
    main()
