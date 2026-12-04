# Repository Instructions (`AGENTS.md`)

You are working inside `mechanical-shorts`, the 3D mechanical disassembly pipeline for Douyin channel **「康个明白」**.

## Core Creative Constraints (Must Follow)
1. **Pure Visual Storytelling**: Target duration is **15–25s (default 20s = 600 frames @ 30fps)**. **NO voiceover, NO TTS, NO narrative subtitles.** The viewer must understand the mechanism purely from cutaway geometry, contrast highlight materials (`accent_orange` for key active pins/pawls/cams), camera framing, pacing, and crisp frame-synced mechanical SFX.
2. **Minimal User Touch**: Automate scene generation, preview rendering, audio synthesis, Colab job packing, and Douyin cover generation. Only pause for the user to review the low-res preview MP4 (`preview_9x16.mp4` + `sheet.png`) or perform manual Google Drive / Colab clicks.
3. **Douyin Safe Area & Covers**:
   - Main video is `1080×1920` (9:16). Keep critical mechanical action centered in the middle-upper safe region (`x ∈ [160, 920]`, `y ∈ [280, 1400]`) away from right-side action buttons and bottom captions.
   - Always maintain `cover_config.json` for BOTH **3:4 (`1080×1440`)** and **4:3 (`1440×1080`)** Douyin covers.

## Technical Conventions
- **Blender Version**: **Blender 5.2.2 LTS** (`/Users/kangjiacai/.local/bin/blender` on Mac, cached `blender-5.2.2-linux-x64.tar.xz` on Colab).
- **Engine Names in Blender 5.2.2**: Use `'BLENDER_EEVEE'`, `'BLENDER_WORKBENCH'`, or `'CYCLES'` (never `'BLENDER_EEVEE_NEXT'`). When configuring PNG/JPEG outputs in Blender 5.2.2, keep `image_settings.media_type = 'IMAGE'` before setting `file_format`.
- **Shared Studio Primitives**: Every episode `episodes/<ep-id>/build_scene.py` MUST import `studio/studio_base.py` so lighting, warm neutral backdrop, camera tracking, and PBR materials stay consistent across the whole channel.
- **No Heavy Binaries in Git**: Never commit `.blend`, `.mp4`, `.wav`, `.png`, `.jpg`, or `.venv/` files (this repo is mounted in Antigravity Cloud for lightweight remote drafting).

## Episode Directory Layout
Each episode lives in `episodes/<ep-id>/` (copied from `episodes/_template/`):
- `brief.md`: Mechanism principle, patent/reference notes, parts list, 20s 4-beat shot list.
- `build_scene.py`: Standalone Blender Python script creating the full rigged & animated 3D scene (`--out <path.blend>`).
- `audio_events.json`: Frame-accurate mechanical SFX cues (+ optional BGM).
- `cover_config.json`: Minimalist 3:4 & 4:3 cover text and hero frame settings.
- `publish.md`: Douyin publish title, description, tags, and patent/reference note.
