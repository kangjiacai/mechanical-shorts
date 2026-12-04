# mechanical-shorts · 「康个明白」机械原理 3D 短片工作流

面向抖音账号 **「康个明白」** 的 20 秒纯视觉机械拆解短片工程：
- **零口播、零字幕**：仅靠 3D 剖切运动结构 + 机械拟音（可选轻 BGM）把原理讲明白。
- **最少操作闭环**：选题与脚本可在 **Antigravity Cloud** 手机端随时推进；本机只做快速低清预览审片；高画质 Cycles 渲染交给 **Google Colab L4** 后台自动完成并自动关机。

---

## 日常出片 4 步极简操作（你只需要做的事）

1. **定选题（本机或手机 Cloud）**
   告诉 AI 你想拆解的机械结构（或从 `topics/BACKLOG.md` 挑一个），AI 会新建 `episodes/epXX-xxx/` 并写好 20 秒运动脚本与音效事件。
2. **审片（本机 1 条命令 + 看视频）**
   ```bash
   make preview EP=episodes/ep01-click-pen
   ```
   打开生成的 `episodes/ep01-click-pen/preview/preview_9x16.mp4` 和分镜总览 `sheet.png`：
   - 确认**运动逻辑正确、零穿模、20 秒节奏看得懂**；有问题直接让 AI 改脚本重出预览。
3. **云端精渲（打包 → 拖进 Drive → Colab 点一次运行）**
   ```bash
   make pack EP=episodes/ep01-click-pen
   ```
   - 把生成的 `episodes/ep01-click-pen/render_job` 改名为期号（如 `ep01-click-pen`），拖进 Google Drive 的 `MyDrive/mechanical-shorts-render/jobs/`；
   - 打开 `colab/blender_l4_render.ipynb`（首次上传到 Colab / Drive），确认右上角运行时是 **L4 GPU**（开启后台执行），点 **全部运行（Run all）**，之后直接关掉网页即可，渲完会自动合成 MP4 并自动断开释放 GPU。
4. **收片 + 生成双封面 + 发布抖音**
   从 Google Drive 的 `jobs/<期号>/output/` 下载 `final_9x16.mp4` 与 `hero_frame.png`，放到 `episodes/<期号>/out/` 后执行：
   ```bash
   make covers EP=episodes/ep01-click-pen
   ```
   直接拿着 `out/final_9x16.mp4`、`out/cover_3x4.jpg`、`out/cover_4x3.jpg` 和 `publish.md` 上传抖音。

---

## 首次环境初始化

```bash
make setup
```

详细分工与规范请阅读 [WORKFLOW.md](WORKFLOW.md)。
