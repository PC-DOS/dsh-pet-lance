"""对已发布的 webm 做帧级去黄：解码 RGBA → 抹掉臀部卷轴色块 → 重新编码 VP9-alpha。

只改指定片段，不重新跑 ComfyUI，所以动作、时长、首尾帧都与原片一致。
用法（在 scripts/lance 下）：

    python erase_marks.py
    python erase_marks.py --only 原地转圈 待机浮空 睡觉·呼吸
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from common import CANVAS_H, CANVAS_W, FPS, WEBM, encode_webm, ffmpeg
from h3_post import MARK_ROI, OUTLINE_CLIPS, RECT_CLIPS, erase_cutie_mark

DEFAULT_NAMES = [
    "原地转圈", "待机浮空", "睡觉·呼吸", "害羞绞蹄",
    "余额·宽裕", "余额·平常", "工作状态·出错", "整理白大褂",
    "点击回应·害羞脸红", "点击回应·开心拍拍", "睡觉·入睡", "睡觉·醒来",
    "碎碎念·甩尾", "转身回眸",
]


def decode_rgba(path: Path):
    """用 ffmpeg 把 webm 解成 640×360 RGBA 帧。"""
    proc = subprocess.Popen(
        [ffmpeg(), "-v", "error", "-c:v", "libvpx-vp9", "-i", str(path),
         "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
        stdout=subprocess.PIPE,
    )
    assert proc.stdout is not None
    size = CANVAS_W * CANVAS_H * 4
    try:
        while True:
            buf = proc.stdout.read(size)
            if len(buf) < size:
                break
            yield np.frombuffer(buf, np.uint8).reshape(CANVAS_H, CANVAS_W, 4)
    finally:
        proc.stdout.close()
        proc.wait()


def process(name: str) -> None:
    src = WEBM / (name + ".webm")
    if not src.exists():
        raise SystemExit(f"缺文件：{src}")
    tmp = src.with_suffix(".erase.tmp.webm")
    frames = (
        Image.fromarray(
            erase_cutie_mark(
                f,
                MARK_ROI.get(name),
                include_outline=name in OUTLINE_CLIPS,
                rect_margin=RECT_CLIPS.get(name),
            ),
            "RGBA",
        )
        for f in decode_rgba(src)
    )
    encode_webm(frames, tmp, fps=FPS, crf=24)
    tmp.replace(src)
    print(f"{name}: {src.stat().st_size // 1024} KB", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="webm 帧级去黄")
    ap.add_argument("--only", nargs="*", default=DEFAULT_NAMES)
    args = ap.parse_args()
    for name in args.only:
        process(name)


if __name__ == "__main__":
    main()
