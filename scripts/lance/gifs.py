"""把 webm 动画转成 README 用的 GIF 预览（320×180、浅底、12fps）。

webm 是透明背景，GIF 没有 alpha，所以先铺一层与 README 页面接近的浅蓝底再转。
直接扫 assets/webm/ 下的文件名与时长——H3 链与静态链的产物都能出，不依赖某张片段表。
预览只是文档素材，不进 npm 包（prepare.js 的 files 白名单不含 assets/preview）。

用法（在 dsh-pet-lance/scripts/lance 下）：
    python gifs.py               # 全量（已存在的跳过）
    python gifs.py --force
    python gifs.py --only 待机
"""
from __future__ import annotations

import argparse
import subprocess
import time
from pathlib import Path

from common import ASSETS, WEBM, ffmpeg

PREVIEW = ASSETS / "preview"
BG = "0xF5FAFF"


def duration_of(src: Path) -> float:
    """读视频时长（秒）；读不到就按 3 秒算。"""
    probe = Path(ffmpeg()).with_name("ffprobe.exe")
    r = subprocess.run(
        [str(probe), "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(src)],
        capture_output=True, text=True,
    )
    try:
        return max(0.5, float(r.stdout.strip()))
    except ValueError:
        return 3.0


def make_gif(src: Path, dst: Path, duration: float) -> None:
    """单段 webm → gif：先解码 alpha，再叠浅底、降帧、调色板量化。"""
    cmd = [
        ffmpeg(), "-v", "error", "-y",
        "-c:v", "libvpx-vp9", "-i", str(src),
        "-f", "lavfi", "-t", f"{duration:.3f}", "-i", f"color=c={BG}:s=640x360:r=24",
        "-filter_complex",
        "[1:v][0:v]overlay=format=auto:shortest=1,fps=12,scale=320:180:flags=lanczos,split[a][b];"
        "[a]palettegen=max_colors=192:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=3",
        "-loop", "0", str(dst),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        raise SystemExit(f"GIF 生成失败：{src.name}\n{r.stderr[-800:]}")


def main() -> None:
    ap = argparse.ArgumentParser(description="生成 README 用的 GIF 预览")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    PREVIEW.mkdir(parents=True, exist_ok=True)
    sources = sorted(WEBM.glob("*.webm"))
    todo = [p for p in sources if args.only in p.stem] if args.only else sources
    t0 = time.time()
    for i, src in enumerate(todo, 1):
        dst = PREVIEW / (src.stem + ".gif")
        if dst.exists() and not args.force and dst.stat().st_mtime >= src.stat().st_mtime:
            continue
        make_gif(src, dst, duration_of(src))
        print(f"[{i}/{len(todo)}] {src.stem} {dst.stat().st_size/1024:.0f}KB", flush=True)
    print(f"完成 {len(todo)} 段，用时 {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
