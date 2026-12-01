"""把 50 段 H3 出片的中段帧拼成接触表，肉眼过一遍有没有崩形/出框/掉色。

    python h3_review.py tmp\review.png
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from common import CANDY_FONT, ffmpeg
from h3 import RAW
from h3_clips import CLIPS

CELL_W, CELL_H = 320, 192


def mid_frame(src: Path, out: Path) -> bool:
    """抽中间帧（按视频时长一半处）。"""
    probe = subprocess.run(
        [str(Path(ffmpeg()).with_name("ffprobe.exe")), "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(src)], capture_output=True, text=True,
    )
    try:
        dur = float(probe.stdout.strip())
    except ValueError:
        dur = 3.0
    r = subprocess.run([ffmpeg(), "-v", "error", "-y", "-ss", f"{dur/2:.2f}", "-i", str(src),
                        "-frames:v", "1", "-update", "1", str(out)], capture_output=True)
    return r.returncode == 0 and out.exists()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--cols", type=int, default=7)
    a = ap.parse_args()
    tmp = Path(a.out).with_suffix(".frames")
    tmp.mkdir(parents=True, exist_ok=True)
    cols = a.cols
    rows = (len(CLIPS) + cols - 1) // cols
    sheet = Image.new("RGB", (CELL_W * cols, CELL_H * rows), (238, 244, 252))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(str(CANDY_FONT), 15)
    except OSError:
        font = ImageFont.load_default(15)
    for i, clip in enumerate(CLIPS):
        src = RAW / (clip.name + ".mp4")
        x, y = (i % cols) * CELL_W, (i // cols) * CELL_H
        if not src.exists():
            d.text((x + 6, y + 6), "MISSING " + clip.name, font=font, fill=(180, 40, 40))
            continue
        png = tmp / f"{i:02d}.png"
        if not mid_frame(src, png):
            d.text((x + 6, y + 6), "BAD " + clip.name, font=font, fill=(180, 40, 40))
            continue
        im = Image.open(png).convert("RGB").resize((CELL_W, CELL_H), Image.LANCZOS)
        sheet.paste(im, (x, y))
        d.rectangle([x, y + CELL_H - 26, x + min(300, int(font.getlength(clip.name)) + 12), y + CELL_H - 2],
                    fill=(255, 255, 255))
        d.text((x + 6, y + CELL_H - 24), clip.name, font=font, fill=(5, 46, 77))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.out)
    print(a.out, sheet.size)


if __name__ == "__main__":
    main()
