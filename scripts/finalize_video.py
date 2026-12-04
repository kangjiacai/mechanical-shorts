"""Finalize Colab output locally: ensure audio mux + generate Douyin 3:4 & 4:3 covers."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.common import find_ffmpeg, resolve_episode
from scripts.generate_covers import generate_covers
from scripts.render_audio import render_episode_audio


def main() -> None:
    parser = argparse.ArgumentParser(description="Finalize Colab render into out/final_9x16.mp4 + covers")
    parser.add_argument("--episode", required=True, help="Episode path or name under episodes/")
    parser.add_argument("--video", default=None, help="Path to Colab final_9x16.mp4 or frames directory")
    parser.add_argument("--hero", default=None, help="Optional hero PNG path")
    parser.add_argument("--fps", type=int, default=30, help="Frame rate when encoding from frames directory")
    args = parser.parse_args()

    ep_dir = resolve_episode(args.episode)
    out_dir = ep_dir / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    final_mp4 = out_dir / "final_9x16.mp4"

    events_path = ep_dir / "audio_events.json"
    audio_path = out_dir / "audio.wav"
    if events_path.exists():
        audio_path = render_episode_audio(ep_dir)

    if args.video:
        src = Path(args.video).resolve()
        ffmpeg = find_ffmpeg()
        if src.is_dir():
            frames = sorted(src.glob("frame_*.png"))
            if not frames:
                raise FileNotFoundError(f"目录 {src} 中未找到 frame_*.png")
            start_num = int(frames[0].stem.split("_")[-1])
            cmd = [
                ffmpeg, "-y",
                "-framerate", str(args.fps),
                "-start_number", str(start_num),
                "-i", str(src / "frame_%04d.png"),
            ]
            if audio_path.exists():
                cmd += ["-i", str(audio_path), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest"]
            cmd += [
                "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(final_mp4),
            ]
            subprocess.run(cmd, check=True)
        elif src.is_file():
            if audio_path.exists():
                cmd = [
                    ffmpeg, "-y",
                    "-i", str(src),
                    "-i", str(audio_path),
                    "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-shortest", "-movflags", "+faststart",
                    str(final_mp4),
                ]
                subprocess.run(cmd, check=True)
            elif src != final_mp4:
                shutil.copy2(src, final_mp4)
        else:
            raise FileNotFoundError(f"未找到输入视频或帧目录: {src}")

    if args.hero or (out_dir / "hero_frame.png").exists():
        generate_covers(ep_dir, args.hero)

    print(f"[finalize] 交付目录已就绪: {out_dir}")


if __name__ == "__main__":
    main()
