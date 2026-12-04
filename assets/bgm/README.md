# 背景音乐目录 (`assets/bgm/`)

20 秒纯机械短片可选择**纯音效**，或叠加极轻的节拍/环境铺底音乐。

将免署名商用（CC0）`.wav` 或 `.mp3` 文件放到本目录后，在具体某期的 `audio_events.json` 中配置：

```json
"bgm": {
  "path": "assets/bgm/your_track.mp3",
  "volume_db": -22.0
}
```

留空 `"bgm": null` 则输出纯机械音效版本。
