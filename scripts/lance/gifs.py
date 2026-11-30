"""把 webm 动画转成 README 用的 GIF 预览（320×180、浅底、12fps）。

webm 是透明背景，GIF 没有 alpha，所以先铺一层与 README 页面接近的浅蓝底再转。
预览只是文档素材，不进 npm 包（prepare.js 的 files 白名单不含 assets/preview）。

用法（在 dsh-pet-lance/scripts/lance 下）：
    python gifs.py               # 全量（已存在的跳过）
    python gifs.py --force
"""
from __future__ import annotations

import argparse
import subprocess
import time

from clips import CLIPS
from common import ASSETS, WEBM, ffmpeg

PREVIEW = ASSETS / "preview"
BG = "0xF5FAFF"


def make_gif(src, dst, duration: float) -> None:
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
    todo = [c for c in CLIPS if args.only in c.name] if args.only else CLIPS
    t0 = time.time()
    for i, clip in enumerate(todo, 1):
        src = WEBM / (clip.name + ".webm")
        dst = PREVIEW / (clip.name + ".gif")
        if not src.exists():
            print(f"[{i}/{len(todo)}] 缺 webm，跳过 {clip.name}")
            continue
        if dst.exists() and not args.force:
            continue
        make_gif(src, dst, clip.dur)
        print(f"[{i}/{len(todo)}] {clip.name} {dst.stat().st_size/1024:.0f}KB", flush=True)
    print(f"完成 {len(todo)} 段，用时 {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
