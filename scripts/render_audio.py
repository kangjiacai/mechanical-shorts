"""Frame-accurate mechanical SFX synthesizer + BGM mixer for 20s shorts.

Uses custom CC0 recordings in assets/sfx/<type>.wav when present, otherwise
synthesizes crisp mechanical sound effects procedurally with NumPy, then
loudness-normalizes to -14 LUFS (48kHz stereo WAV) using ffmpeg.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.common import REPO_ROOT, find_ffmpeg, resolve_episode

SR = 48000


def _db_to_amp(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def _load_wav_stereo(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        rate = wf.getframerate()
        raw = wf.readframes(wf.getnframes())

    if sw == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 4:
        data = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        raise ValueError(f"Unsupported WAV sample width {sw} in {path}")

    data = data.reshape(-1, ch)
    if ch == 1:
        data = np.repeat(data, 2, axis=1)
    elif ch > 2:
        data = data[:, :2]

    if rate != SR:
        old_x = np.linspace(0.0, 1.0, len(data), endpoint=False)
        new_len = int(round(len(data) * SR / rate))
        new_x = np.linspace(0.0, 1.0, new_len, endpoint=False)
        out = np.empty((new_len, 2), dtype=np.float32)
        out[:, 0] = np.interp(new_x, old_x, data[:, 0])
        out[:, 1] = np.interp(new_x, old_x, data[:, 1])
        return out
    return data


def _synth_sfx(kind: str, pitch: float = 1.0, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)

    if kind == "click":
        dur = 0.065
        t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
        body = np.sin(2 * np.pi * (1750 * pitch) * t) * np.exp(-t * 145)
        snap = np.sin(2 * np.pi * (4200 * pitch) * t) * np.exp(-t * 260)
        noise = rng.normal(0, 0.25, len(t)) * np.exp(-t * 190)
        mono = 0.55 * body + 0.35 * snap + 0.25 * noise

    elif kind == "latch":
        dur = 0.14
        t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
        first = np.sin(2 * np.pi * (1200 * pitch) * t) * np.exp(-t * 120)
        t2 = np.maximum(0.0, t - 0.022)
        second = np.where(
            t >= 0.022,
            np.sin(2 * np.pi * (2400 * pitch) * t2) * np.exp(-t2 * 150)
            + 0.4 * np.sin(2 * np.pi * (380 * pitch) * t2) * np.exp(-t2 * 55),
            0.0,
        )
        noise = rng.normal(0, 0.18, len(t)) * np.exp(-t * 95)
        mono = 0.45 * first + 0.7 * second + noise

    elif kind == "gear_tick":
        dur = 0.045
        t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
        mono = (
            0.6 * np.sin(2 * np.pi * (2900 * pitch) * t) * np.exp(-t * 210)
            + 0.25 * rng.normal(0, 0.25, len(t)) * np.exp(-t * 240)
        )

    elif kind == "spring_boing":
        dur = 0.26
        t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
        f = (460 * pitch) + 120 * np.sin(2 * np.pi * 24 * t)
        phase = 2 * np.pi * np.cumsum(f) / SR
        mono = (
            0.55 * np.sin(phase) * np.exp(-t * 14)
            + 0.25 * np.sin(2.4 * phase) * np.exp(-t * 22)
        )

    elif kind == "slide":
        dur = 0.22
        t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
        raw = rng.normal(0, 1.0, len(t))
        # Simple high-mid emphasis by finite difference
        filt = np.diff(raw, prepend=raw[0]) * 0.45 + raw * 0.15
        env = np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 1.3
        mono = filt * env * 0.35

    elif kind == "thud":
        dur = 0.16
        t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
        freq = (180 * pitch) * np.exp(-t * 16) + 55
        phase = 2 * np.pi * np.cumsum(freq) / SR
        mono = 0.8 * np.sin(phase) * np.exp(-t * 28)

    elif kind == "whoosh_cutaway":
        dur = 0.45
        t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
        raw = rng.normal(0, 1.0, len(t))
        # Smooth moving-average low-pass
        kernel = np.ones(24) / 24.0
        soft = np.convolve(raw, kernel, mode="same")
        env = np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 1.6
        sweep = np.sin(2 * np.pi * (140 + 260 * (t / dur)) * t) * 0.15
        mono = (soft * 0.85 + sweep) * env

    else:
        # Fallback neutral tick
        dur = 0.05
        t = np.linspace(0.0, dur, int(SR * dur), endpoint=False)
        mono = 0.5 * np.sin(2 * np.pi * 1500 * t) * np.exp(-t * 160)

    mono = mono.astype(np.float32)
    peak = float(np.max(np.abs(mono))) or 1.0
    if peak > 0.95:
        mono = mono * (0.95 / peak)
    return np.stack([mono, mono], axis=1)


def _decode_audio_to_wav(src: Path, dst_wav: Path, duration_sec: float) -> None:
    ffmpeg = find_ffmpeg()
    subprocess.run(
        [
            ffmpeg, "-y", "-stream_loop", "-1",
            "-i", str(src),
            "-t", f"{duration_sec:.3f}",
            "-ar", str(SR),
            "-ac", "2",
            "-c:a", "pcm_s16le",
            str(dst_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def render_episode_audio(ep_dir: Path) -> Path:
    events_path = ep_dir / "audio_events.json"
    if not events_path.exists():
        raise FileNotFoundError(f"缺少音效配置文件: {events_path}")

    cfg = json.loads(events_path.read_text(encoding="utf-8"))
    fps = float(cfg.get("fps", 30))
    duration_sec = float(cfg.get("duration_sec", 20.0))
    total_samples = int(round(duration_sec * SR))
    mix = np.zeros((total_samples, 2), dtype=np.float32)

    sfx_dir = REPO_ROOT / "assets" / "sfx"
    for idx, ev in enumerate(cfg.get("events", [])):
        frame = int(ev.get("frame", 1))
        kind = str(ev.get("type", "click"))
        gain_db = float(ev.get("gain_db", -3.0))
        pitch = float(ev.get("pitch", 1.0))

        custom_wav = sfx_dir / f"{kind}.wav"
        if custom_wav.exists():
            clip = _load_wav_stereo(custom_wav)
        else:
            clip = _synth_sfx(kind, pitch=pitch, seed=idx + frame)

        start_idx = max(0, int(round(((frame - 1) / fps) * SR)))
        end_idx = min(total_samples, start_idx + len(clip))
        if start_idx < total_samples and end_idx > start_idx:
            mix[start_idx:end_idx] += clip[: end_idx - start_idx] * _db_to_amp(gain_db)

    bgm_cfg = cfg.get("bgm")
    if isinstance(bgm_cfg, dict) and bgm_cfg.get("path"):
        bgm_path = Path(bgm_cfg["path"])
        if not bgm_path.is_absolute():
            bgm_path = REPO_ROOT / bgm_path
        if bgm_path.exists():
            bgm_db = float(bgm_cfg.get("volume_db", -22.0))
            with tempfile.TemporaryDirectory() as tmpd:
                tmp_bgm = Path(tmpd) / "bgm.wav"
                _decode_audio_to_wav(bgm_path, tmp_bgm, duration_sec)
                bgm_data = _load_wav_stereo(tmp_bgm)[:total_samples]
                fade_len = min(int(1.2 * SR), len(bgm_data))
                if fade_len > 0:
                    bgm_data[-fade_len:] *= np.linspace(1.0, 0.0, fade_len)[:, None]
                mix[: len(bgm_data)] += bgm_data * _db_to_amp(bgm_db)

    # Gentle soft limiter before ffmpeg loudnorm
    peak = float(np.max(np.abs(mix)))
    if peak > 0.95:
        mix = mix * (0.95 / peak)

    out_dir = ep_dir / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    final_wav = out_dir / "audio.wav"

    ffmpeg = find_ffmpeg()
    with tempfile.TemporaryDirectory() as tmpd:
        raw_wav = Path(tmpd) / "raw.wav"
        pcm16 = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
        with wave.open(str(raw_wav), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm16.tobytes())

        # If track has audible signal, apply EBU R128 loudness normalization (-14 LUFS)
        if peak > 1e-4:
            subprocess.run(
                [
                    ffmpeg, "-y", "-i", str(raw_wav),
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
                    str(final_wav),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            raw_wav.replace(final_wav)

    print(f"[audio] 已生成规范化音轨: {final_wav} ({duration_sec:.1f}s)")
    return final_wav


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthesize frame-synced mechanical SFX audio")
    parser.add_argument("--episode", required=True, help="Episode path or name under episodes/")
    args = parser.parse_args()
    ep_dir = resolve_episode(args.episode)
    render_episode_audio(ep_dir)


if __name__ == "__main__":
    main()
