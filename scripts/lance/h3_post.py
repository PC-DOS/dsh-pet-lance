"""H3 视频 → 桌宠透明动画：抠绿、统一构图、编码 VP9-alpha webm。

输入是 ComfyUI 出的绿幕 mp4（640×384、24fps、角色全身），输出与正式素材同规格：
640×360、24fps、脚底贴 y=330、人物高 285px、`alpha_mode=1`。

抠像用「绿色优势」而不是 ffmpeg 的 chromakey：白大褂与浅蓝体色都接近高亮，
固定色距容易把衣角啃掉；按 G - max(R,B) 做软阈值，再对前景做去绿污染（despill），
边缘更稳。整段只算一次包围盒并全程共用，避免逐帧对齐把动作抖掉。

用法：
    python h3_post.py in.mp4 动画名 [--trim 0.0] [--debug out.png]
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from common import CANVAS_H, CANVAS_W, CHAR_H, FEET_Y, MAX_CHAR_W, encode_webm, ffmpeg

# 抠像阈值：G 比 max(R,B) 高出这么多就判为背景；两档之间线性过渡。
GREEN_LOW = 18.0
GREEN_HIGH = 64.0
# 背景亮度的下限：深色物体即使偏绿也不抠（角色线稿接近墨蓝，不会被误伤）。
GREEN_MIN_LUMA = 60.0

# 可爱标志（空白小卷轴）在侧身/转身帧里被 H3 画成偏黄的色块。
# 这两段直接做帧级抹除：检测暖黄像素 → 膨胀到描边 → 用周围的体色填掉，连色块和卷轴边一起消失。
ERASE_MARK_CLIPS = frozenset({
    "用翅膀比心", "原地转圈", "待机浮空", "睡觉·呼吸", "害羞绞蹄",
    "余额·宽裕", "余额·平常", "工作状态·出错", "整理白大褂",
    "点击回应·害羞脸红", "点击回应·开心拍拍", "睡觉·入睡", "睡觉·醒来",
    "碎碎念·甩尾", "转身回眸",
})

# 这些片段的卷轴描边较深，只填暖色会留下黑框；额外把紧贴色块的深色描边一起填掉。
OUTLINE_CLIPS = frozenset()

# 这一段卷轴紧贴翅膀，不能用膨胀蒙版，否则会盖住翅膀外框；改为覆盖卷轴本身的窄矩形。
RECT_CLIPS: dict[str, int] = {"碎碎念·甩尾": 3}

# 每段后腿黄块的粗略活动范围（640×360）：只在这块区域里找暖色，避免误伤脸和腮红。
MARK_ROI: dict[str, tuple[int, int, int, int]] = {
    "用翅膀比心": (250, 140, 390, 270),
    "原地转圈": (270, 140, 390, 270),
    "待机浮空": (240, 130, 350, 250),
    "睡觉·呼吸": (240, 140, 360, 260),
    "害羞绞蹄": (250, 135, 350, 245),
    "余额·宽裕": (255, 130, 335, 225),
    "余额·平常": (250, 150, 330, 225),
    "工作状态·出错": (255, 145, 335, 215),
    "整理白大褂": (250, 175, 335, 235),
    "点击回应·害羞脸红": (245, 150, 315, 215),
    "点击回应·开心拍拍": (300, 130, 375, 195),
    "睡觉·入睡": (260, 150, 330, 220),
    "睡觉·醒来": (245, 155, 325, 235),
    "碎碎念·甩尾": (250, 165, 325, 225),
    "转身回眸": (340, 165, 415, 240),
}


def erase_cutie_mark(
    rgba: np.ndarray,
    roi: tuple[int, int, int, int] | None = None,
    *,
    include_outline: bool = False,
    rect_margin: int | None = None,
) -> np.ndarray:
    """抹掉臀部偏黄的卷轴色块：只选下半身暖黄/米黄像素，用冷调体色覆盖。"""
    r = rgba[:, :, 0].astype(np.float32)
    g = rgba[:, :, 1].astype(np.float32)
    b = rgba[:, :, 2].astype(np.float32)
    a = rgba[:, :, 3]
    # 暖黄：R/G 明显高于 B；绿色背景 R 极低，腮红 G 不高于 B，都会被排除。
    warm = (
        (a > 128)
        & (r > 145)
        & (g > 130)
        & (b < 232)
        & ((r - b) > 9)
        & ((r - b) < 130)
        & ((g - b) > 7)
        & ((g - b) < 130)
    )
    # 只取指定 ROI（没给就退回身体下半部）：脸部腮红也可能偏暖，绝不能把眼睛和嘴一起填掉。
    if roi is not None:
        x0, y0, x1, y1 = roi
        keep = np.zeros_like(warm)
        keep[y0:y1, x0:x1] = warm[y0:y1, x0:x1]
        warm = keep
    else:
        h = rgba.shape[0]
        warm[: int(h * 0.42), :] = False
    if int(warm.sum()) < 20:
        return rgba
    seed = Image.fromarray((warm * 255).astype(np.uint8), "L")
    if rect_margin is not None:
        # 只覆盖卷轴暖色像素的外接矩形（含 3px 描边余量），不向翅膀方向膨胀。
        ys, xs = np.nonzero(warm)
        x0, x1 = max(0, int(xs.min()) - rect_margin), int(xs.max()) + rect_margin + 1
        y0, y1 = max(0, int(ys.min()) - rect_margin), int(ys.max()) + rect_margin + 1
        mask_bin = np.zeros_like(warm)
        mask_bin[y0:y1, x0:x1] = True
        mask_img = Image.fromarray((mask_bin * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.6))
    elif include_outline:
        # 只把紧贴暖色块的深色线稿一起纳入，不碰蓝色翅膀/白色高光。
        luma = 0.299 * r + 0.587 * g + 0.114 * b
        dark = (a > 128) & (luma < 130)
        near = np.asarray(seed.filter(ImageFilter.MaxFilter(11)), dtype=np.uint8) > 127
        mask_bin = warm | (near & dark)
        mask_img = Image.fromarray((mask_bin * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(7))
    else:
        # 只向外扩 1px 盖住抗锯齿，不加大模糊：否则会形成白圈光晕，糊住旁边的翅膀尖。
        mask_img = seed.filter(ImageFilter.MaxFilter(3))
    mask = np.asarray(mask_img, dtype=np.float32) / 255.0
    # 体色接近白；用偏亮的冷白填，比就近取样更不容易把线稿阴影带进来。
    fill = np.array([240.0, 244.0, 248.0], dtype=np.float32)
    m = mask[:, :, None]
    rgb = rgba[:, :, :3].astype(np.float32) * (1.0 - m) + fill * m
    out = rgba.copy()
    out[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return out


def decode_frames(path: Path):
    """用 ffmpeg 解成 RGB 帧，逐帧 yield uint8[H,W,3]。"""
    probe = subprocess.run(
        [str(Path(ffmpeg()).with_name("ffprobe.exe")), "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    w, h = (int(x) for x in probe.stdout.strip().split(",")[:2])
    proc = subprocess.Popen(
        [ffmpeg(), "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE,
    )
    assert proc.stdout is not None
    size = w * h * 3
    try:
        while True:
            buf = proc.stdout.read(size)
            if len(buf) < size:
                break
            yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    finally:
        proc.stdout.close()
        proc.wait()


def key_green(rgb: np.ndarray) -> np.ndarray:
    """绿幕 → RGBA：软阈值 alpha + 收边 + 去绿污染。

    视频压缩会把绿色渗进角色边缘 1~2px，只按色差抠会留下一圈绿边；
    这里对 alpha 做一次「收边」（低于 0.15 的直接归零、其余重映射），
    再把所有像素的 G 压到 max(R,B) 附近——蓝白角色本身 G 不会高于 B，压不到。
    """
    r = rgb[:, :, 0].astype(np.float32)
    g = rgb[:, :, 1].astype(np.float32)
    b = rgb[:, :, 2].astype(np.float32)
    dominance = g - np.maximum(r, b)
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    t = np.clip((dominance - GREEN_LOW) / (GREEN_HIGH - GREEN_LOW), 0.0, 1.0)
    bg = t * np.clip((luma - GREEN_MIN_LUMA) / 30.0, 0.0, 1.0)
    alpha = np.clip((1.0 - bg - 0.15) / 0.85, 0.0, 1.0)
    # 去绿污染：G 不得超过 max(R,B)，所有像素都压（透明处无所谓，边缘处去绿晕）
    cap = np.maximum(r, b) + 2.0
    g2 = np.minimum(g, cap)
    out = np.stack([r, g2, b, alpha * 255.0], axis=2)
    return np.clip(out, 0, 255).astype(np.uint8)


def union_bbox(frames: list[np.ndarray], threshold: int = 16) -> tuple[int, int, int, int]:
    """整段共用的 alpha 包围盒（帧越界时并集），保证缩放与落点全片一致。"""
    x0, y0, x1, y1 = 10**9, 10**9, -1, -1
    for rgba in frames:
        a = rgba[:, :, 3]
        ys, xs = np.nonzero(a > threshold)
        if len(xs) == 0:
            continue
        x0, y0 = min(x0, int(xs.min())), min(y0, int(ys.min()))
        x1, y1 = max(x1, int(xs.max())), max(y1, int(ys.max()))
    if x1 < 0:
        raise SystemExit("整段没有前景：抠像阈值可能不对")
    return x0, y0, x1, y1


def compose(rgba: np.ndarray, box: tuple[int, int, int, int], scale: float, ox: float, oy: float) -> Image.Image:
    """把抠好的整帧按统一缩放/落点画进 640×360 透明画布。"""
    im = Image.fromarray(rgba, "RGBA")
    if scale != 1.0:
        im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)
    canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    canvas.alpha_composite(im, (round(ox), round(oy)))
    return canvas


def process(src: Path, name: str, *, anchor: Path | None = None, trim: float = 0.0,
            debug: Path | None = None, fps: int = 24):
    """完整后处理：解码 → 抠像 → 统一构图 → 编码。

    anchor 给一张「标准站姿」绿幕帧时，用它算出的缩放/落点套到整段——
    所有动作共用同一套变换，切换时人物大小与脚底线完全一致；
    不给则退回本段的并集包围盒。
    """
    raw = [key_green(f) for f in decode_frames(src)]
    if name in ERASE_MARK_CLIPS:
        raw = [
            erase_cutie_mark(
                f,
                MARK_ROI.get(name),
                include_outline=name in OUTLINE_CLIPS,
                rect_margin=RECT_CLIPS.get(name),
            )
            for f in raw
        ]
    if trim > 0:
        raw = raw[: max(2, round((len(raw) / fps - trim) * fps))]
    if anchor is not None:
        box = union_bbox([key_green(np.array(Image.open(anchor).convert("RGB")))])
    else:
        box = union_bbox(raw)
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    scale = min(CHAR_H / bh, MAX_CHAR_W / bw)
    # 包围盒底边贴脚底线，水平中心贴画布中心
    ox = CANVAS_W / 2 - (x0 + x1 + 1) / 2 * scale
    oy = FEET_Y - (y1 + 1) * scale
    frames = [compose(f, box, scale, ox, oy) for f in raw]
    if debug is not None:
        mid = frames[len(frames) // 2]
        bg = Image.new("RGB", (CANVAS_W, CANVAS_H), (245, 250, 255))
        bg.paste(mid, (0, 0), mid)
        debug.parent.mkdir(parents=True, exist_ok=True)
        bg.save(debug)
    from common import WEBM
    out = WEBM / (name + ".webm")
    encode_webm(iter(frames), out, fps=fps)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="H3 绿幕视频 → 桌宠 webm")
    ap.add_argument("src")
    ap.add_argument("name")
    ap.add_argument("--trim", type=float, default=0.0, help="裁掉末尾多少秒")
    ap.add_argument("--anchor", default="", help="标准站姿关键帧（统一缩放与落点）")
    ap.add_argument("--debug", default="")
    a = ap.parse_args()
    out = process(Path(a.src), a.name, anchor=Path(a.anchor) if a.anchor else None,
                  trim=a.trim, debug=Path(a.debug) if a.debug else None)
    print(out, out.stat().st_size // 1024, "KB")

if __name__ == "__main__":
    main()
