.PHONY: setup new preview audio pack covers finalize studio

EP ?= episodes/_template

setup:
	uv sync

new:
	@if [ -z "$(NAME)" ]; then echo "用法: make new NAME=ep01-click-pen"; exit 1; fi
	uv run python scripts/new_episode.py $(NAME)

studio:
	blender -b --python studio/build_studio_template.py

preview:
	uv run python scripts/render_preview.py --episode $(EP)

audio:
	uv run python scripts/render_audio.py --episode $(EP)

pack:
	uv run python scripts/pack_for_colab.py --episode $(EP)

covers:
	uv run python scripts/generate_covers.py --episode $(EP)

finalize:
	uv run python scripts/finalize_video.py --episode $(EP)
