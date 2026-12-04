"""Generate Douyin 3:4 (1080x1440) and 4:3 (1440x1080) minimalist covers."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.common import resolve_episode

FONT_CANDIDATES = [
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Light.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
]


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _sample_edge_bg(hero: Image.Image) -> tuple[int, int, int]:
    """Sample median background color from top/bottom safe corners of hero render."""
    rgb = hero.convert("RGB")
    w, h = rgb.size
    samples = [
        rgb.getpixel((max(0, min(w - 1, int(w * x))), max(0, min(h - 1, int(h * y)))))
        for x in (0.1, 0.5, 0.9)
        for y in (0.04, 0.96)
    ]
    return tuple(int(round(sum(c[i] for c in samples) / len(samples))) for i in range(3))  # type: ignore[return-value]


def _fit_and_blend_hero(
    hero: Image.Image,
    target_w: int,
    target_h: int,
    bg_rgb: tuple[int, int, int],
) -> Image.Image:
    """Resize hero render to fit box and feather edges softly into cover background."""
    src = hero.convert("RGBA")
    scale = min(target_w / src.width, target_h / src.height)
    nw = max(1, int(round(src.width * scale)))
    nh = max(1, int(round(src.height * scale)))
    resized = src.resize((nw, nh), Image.Resampling.LANCZOS)

    # Soft rectangular vignette mask so studio cyclorama edges melt cleanly into background
    mask = Image.new("L", (nw, nh), 255)
    fade_x = max(24, int(nw * 0.16))
    fade_y = max(24, int(nh * 0.14))
    px = mask.load()
    for y in range(nh):
        wy = 1.0
        if y < fade_y:
            wy = y / fade_y
        elif y > nh - fade_y:
            wy = (nh - 1 - y) / fade_y
        for x in range(nw):
            wx = 1.0
            if x < fade_x:
                wx = x / fade_x
            elif x > nw - fade_x:
                wx = (nw - 1 - x) / fade_x
            px[x, y] = int(255 * min(wx, wy))

    base = Image.new("RGBA", (nw, nh), (*bg_rgb, 255))
    blended = Image.composite(resized, base, mask)
    return blended.convert("RGB")


def _resolve_hero_image(ep_dir: Path, hero_arg: str | None) -> Path:
    if hero_arg:
        p = Path(hero_arg).resolve()
        if p.exists():
            return p
        raise FileNotFoundError(f"指定的封面源图不存在: {p}")

    out_hero = ep_dir / "out" / "hero_frame.png"
    if out_hero.exists():
        return out_hero

    preview_frames = sorted((ep_dir / "preview" / "frames").glob("frame_*.png"))
    if preview_frames:
        mid = preview_frames[len(preview_frames) // 2]
        print(f"[covers] 未找到 out/hero_frame.png，暂用预览帧生成封面: {mid.name}")
        return mid

    raise FileNotFoundError(
        f"未找到封面源图 {out_hero}。请先从 Colab 下载 hero_frame.png 放到 out/，或通过 --hero 指定一张 PNG。"
    )


def generate_covers(ep_dir: Path, hero_arg: str | None = None) -> tuple[Path, Path]:
    cfg_path = ep_dir / "cover_config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}

    eyebrow = str(cfg.get("eyebrow", "康个明白"))
    prefix = str(cfg.get("prefix", "拆解"))
    title = str(cfg.get("title", ep_dir.name))
    ink_rgb = (24, 24, 24)
    accent_rgb = (214, 68, 28)

    hero_path = _resolve_hero_image(ep_dir, hero_arg)
    hero_img = Image.open(hero_path)
    bg_rgb = (
        _hex_to_rgb(str(cfg["bg_color"]))
        if cfg.get("bg_color") and cfg.get("bg_color") != "auto"
        else _sample_edge_bg(hero_img)
    )

    out_dir = ep_dir / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1) 3:4 Portrait Cover (1080 x 1440)
    c34 = Image.new("RGB", (1080, 1440), bg_rgb)
    d34 = ImageDraw.Draw(c34)
    f_eye = _load_font(42)
    f_pre = _load_font(62)
    f_tit = _load_font(104)

    d34.text((96, 86), eyebrow, fill=accent_rgb, font=f_eye)
    d34.text((96, 152), prefix, fill=ink_rgb, font=f_pre)
    d34.text((96, 226), title, fill=ink_rgb, font=f_tit)

    hero_34 = _fit_and_blend_hero(hero_img, 960, 1020, bg_rgb)
    hx = (1080 - hero_34.width) // 2
    hy = 370 + max(0, (1020 - hero_34.height) // 2)
    c34.paste(hero_34, (hx, hy))

    out_34 = out_dir / "cover_3x4.jpg"
    c34.save(out_34, quality=94)

    # 2) 4:3 Landscape Cover (1440 x 1080)
    c43 = Image.new("RGB", (1440, 1080), bg_rgb)
    d43 = ImageDraw.Draw(c43)
    f_eye_43 = _load_font(40)
    f_pre_43 = _load_font(58)
    f_tit_43 = _load_font(96)

    d43.text((92, 270), eyebrow, fill=accent_rgb, font=f_eye_43)
    d43.text((92, 342), prefix, fill=ink_rgb, font=f_pre_43)

    # Wrap long title if needed for left column (max width ~580px)
    if len(title) > 5:
        split = (len(title) + 1) // 2
        line1, line2 = title[:split], title[split:]
        d43.text((92, 424), line1, fill=ink_rgb, font=f_tit_43)
        d43.text((92, 540), line2, fill=ink_rgb, font=f_tit_43)
    else:
        d43.text((92, 434), title, fill=ink_rgb, font=f_tit_43)

    hero_43 = _fit_and_blend_hero(hero_img, 700, 960, bg_rgb)
    rx = 690 + max(0, (700 - hero_43.width) // 2)
    ry = (1080 - hero_43.height) // 2
    c43.paste(hero_43, (rx, ry))

    out_43 = out_dir / "cover_4x3.jpg"
    c43.save(out_43, quality=94)

    print(f"[covers] 已生成抖音双封面:\n  - 3:4 -> {out_34}\n  - 4:3 -> {out_43}")
    return out_34, out_43


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Douyin 3:4 and 4:3 covers")
    parser.add_argument("--episode", required=True, help="Episode path or name under episodes/")
    parser.add_argument("--hero", default=None, help="Optional explicit hero PNG path")
    args = parser.parse_args()
    ep_dir = resolve_episode(args.episode)
    generate_covers(ep_dir, args.hero)


if __name__ == "__main__":
    main()
