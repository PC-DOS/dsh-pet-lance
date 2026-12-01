r"""成品预览图：从最终 webm 里抽帧，拼成一张带标签的 3×3 总览。

    python sheet.py ..\..\assets\preview-sheet.png
"""
from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from common import CANDY_FONT, WEBM, ffmpeg

PICKS = [
    ("待机呼吸休闲", 1.9),
    ("点击回应·害羞脸红", 1.4),
    ("追蝴蝶", 1.5),
    ("睡觉·呼吸", 1.2),
    ("用翅膀比心", 1.7),
    ("工作状态·完成", 1.4),
    ("待机浮空", 1.6),
    ("余额·告罄", 1.4),
    ("被拎起悬空", 1.2),
]
CELL_W, CELL_H = 480, 270


def frame_of(name: str, sec: float, out: Path) -> None:
    subprocess.run(
        [ffmpeg(), "-v", "error", "-y", "-c:v", "libvpx-vp9", "-ss", str(sec),
         "-i", str(WEBM / (name + ".webm")), "-frames:v", "1", "-update", "1", str(out)],
        check=True,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    a = ap.parse_args()
    cols, rows = 3, 3
    sheet = Image.new("RGB", (cols * CELL_W, rows * CELL_H + 54), (243, 249, 255))
    d = ImageDraw.Draw(sheet)
    try:
        big = ImageFont.truetype(str(CANDY_FONT), 26)
        small = ImageFont.truetype(str(CANDY_FONT), 18)
    except OSError:
        big = ImageFont.load_default(26)
        small = ImageFont.load_default(18)
    d.text((24, 12), "兰斯 · 桌宠素材预览", font=big, fill=(5, 46, 77))
    d.text((cols * CELL_W - 300, 16), "50 段 · VP9-alpha · 640×360", font=small, fill=(90, 120, 150))
    with tempfile.TemporaryDirectory() as td:
        for i, (name, sec) in enumerate(PICKS):
            png = Path(td) / f"{i}.png"
            frame_of(name, sec, png)
            im = Image.open(png).convert("RGBA").resize((CELL_W, CELL_H), Image.LANCZOS)
            cell = Image.new("RGB", (CELL_W, CELL_H), (243, 249, 255))
            cell.paste(im, (0, 0), im)
            x, y = (i % cols) * CELL_W, 54 + (i // cols) * CELL_H
            sheet.paste(cell, (x, y))
            d.rounded_rectangle([x + 10, y + CELL_H - 42, x + 10 + 178, y + CELL_H - 12],
                                radius=8, fill=(255, 255, 255))
            d.text((x + 18, y + CELL_H - 38), name, font=small, fill=(5, 46, 77))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, optimize=True)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
