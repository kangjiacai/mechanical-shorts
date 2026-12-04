"""Create a new episode folder from episodes/_template."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.common import REPO_ROOT


def main() -> None:
    parser = argparse.ArgumentParser(description="Scaffold a new episode from episodes/_template")
    parser.add_argument("name", help="Episode folder name, e.g. ep01-click-pen")
    args = parser.parse_args()

    src = REPO_ROOT / "episodes" / "_template"
    dst = REPO_ROOT / "episodes" / args.name
    if dst.exists():
        raise FileExistsError(f"剧集目录已存在: {dst}")

    ignore = shutil.ignore_patterns("out", "preview", "render_job", "*.blend", "*.blend1", "__pycache__")
    shutil.copytree(src, dst, ignore=ignore)
    print(f"[new] 已创建新剧集模板: {dst}")


if __name__ == "__main__":
    main()
