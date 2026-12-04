# 自定义音效目录 (`assets/sfx/`)

`scripts/render_audio.py` 内置程序化机械音效合成器，默认无需外部文件即可直接按帧生成机械声。

如果你想替换为真实录音（强烈推荐用于提升完播率），只需把 **单声道/立体声 CC0 `.wav` 文件** 按以下类型名放入本目录，脚本会自动优先读取：

- `click.wav` — 清脆微动/卡扣咔哒声
- `latch.wav` — 锁止/咬合金属闷响
- `spring_boing.wav` — 弹簧压缩或弹起声
- `slide.wav` — 滑块金属/塑料摩擦滑动声
- `gear_tick.wav` — 棘轮/齿轮逐齿拨动声
- `thud.wav` — 部件到位撞击声
- `whoosh_cutaway.wav` — 外壳剖切/透明展开过渡声
