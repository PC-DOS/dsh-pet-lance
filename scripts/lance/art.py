"""立绘素材、动作曲线与特效贴纸：把一张透明 PNG 变成一段会呼吸的桌宠动画。

构图沿用上游素材链的约定：640×360 画布、人物脚底贴 y=330、人物高约 285px。
动作全部是程序化的「轻动效」——呼吸、摇摆、悬空、抖翅、缩成一团等，
因为本地视频生成不可用，这是静态立绘的临时替代；提示词里另存了真正的 10 秒动作配方，
将来换成真素材时只要保持同名即可无缝替换（见 prompts/）。

本模块不碰 ffmpeg、不读写 config；输出帧由 clips.py 组织、common.encode_webm 编码。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from common import CANVAS_H, CANVAS_W, CHAR_H, FEET_Y, MAX_CHAR_W, REF, CANDY_FONT

# 立绘来源 → 构图。flip=True 的立绘原本朝右，翻成朝左，与其余侧身立绘一致；
# 朝向翻转由播放端按 facing 镜像，素材只需统一朝一个方向。
SPRITES: dict[str, tuple[str, bool]] = {
    "coat34": ("常服立绘侧方视角2.png", True),
    "coat_side": ("常服立绘侧方视角1.png", False),
    "coat_side_blush": ("常服立绘侧方视角1（红晕）.png", False),
    "coat_rear": ("常服立绘侧后方视角1.png", False),
    "coat_rear_blush": ("常服立绘侧后方视角1（红晕）.png", False),
    "under_side": ("内衣立绘侧方视角1.png", False),
    "under_side_blush": ("内衣立绘侧方视角1（红晕）.png", False),
    "under_rear": ("内衣立绘侧后方视角1.png", False),
    "under_front_blush": ("内衣立绘前方视角1（红晕）.png", False),
}

_cache: dict[str, Image.Image] = {}
_anchors: dict[str, tuple[int, int]] = {}


def sprite(name: str) -> Image.Image:
    """按名字取预缩放立绘（RGBA、去透明边、朝左），同一进程内只算一次。"""
    if name in _cache:
        return _cache[name]
    filename, flip = SPRITES[name]
    im = Image.open(REF / filename).convert("RGBA")
    im = im.crop(im.getchannel("A").getbbox())
    if flip:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    scale = min(CHAR_H / im.height, MAX_CHAR_W / im.width)
    im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)
    # 缩到 285px 后线稿会发虚：轻微锐化 + 一点对比/饱和度，让软笔触的侧身稿在
    # 小尺寸下也立得起来（官方素材在 640×360 下也是这个观感）。
    im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=2))
    im = ImageEnhance.Contrast(im).enhance(1.05)
    im = ImageEnhance.Color(im).enhance(1.08)
    _cache[name] = im
    return im


@dataclass
class Pose:
    """一帧里人物自己的变换：围绕脚底中心的缩放、旋转、位移与明暗。"""

    sx: float = 1.0
    sy: float = 1.0
    dx: float = 0.0
    dy: float = 0.0
    angle: float = 0.0
    alpha: float = 1.0
    dim: float = 1.0
    tint: tuple[int, int, int] | None = None
    tint_amount: float = 0.0


def _affine(sprite_w: int, sprite_h: int, pose: Pose) -> tuple[float, ...]:
    """算 PIL AFFINE 的逆映射：输出画布坐标 → 立绘坐标。

    正变换 = 平移到脚底中心、绕该点先缩放再旋转、再落到画布锚点；
    AFFINE 要的是逆矩阵，故这里直接求逆，避免近似带来的抖动。
    """
    rad = math.radians(pose.angle)
    c, s = math.cos(rad), math.sin(rad)
    a00, a01 = c * pose.sx, -s * pose.sy
    a10, a11 = s * pose.sx, c * pose.sy
    det = a00 * a11 - a01 * a10
    if abs(det) < 1e-9:
        det = 1e-9
    i00, i01 = a11 / det, -a01 / det
    i10, i11 = -a10 / det, a00 / det
    # 立绘脚底中心 → 画布锚点（锚点随 dx/dy 移动）
    px, py = sprite_w / 2.0, sprite_h
    qx, qy = CANVAS_W / 2.0 + pose.dx, FEET_Y + pose.dy
    cx = px - (i00 * qx + i01 * qy)
    cy = py - (i10 * qx + i11 * qy)
    return (i00, i01, cx, i10, i11, cy)


def render_sprite(name: str, pose: Pose) -> Image.Image:
    """把一个立绘按 Pose 画到整张透明画布上。"""
    src = sprite(name)
    if pose.dim != 1.0 or (pose.tint is not None and pose.tint_amount > 0):
        arr = np.array(src)
        rgb = arr[:, :, :3].astype(np.float32) * pose.dim
        if pose.tint is not None and pose.tint_amount > 0:
            t = np.array(pose.tint, dtype=np.float32)
            rgb = rgb * (1 - pose.tint_amount) + t * pose.tint_amount
        arr[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
        src = Image.fromarray(arr, "RGBA")
    if pose.angle == 0 and pose.sx == 1 and pose.sy == 1 and pose.dx == 0 and pose.dy == 0:
        frame = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        frame.alpha_composite(src, ((CANVAS_W - src.width) // 2, FEET_Y - src.height))
        out = frame
    else:
        out = src.transform(
            (CANVAS_W, CANVAS_H), Image.Transform.AFFINE, _affine(src.width, src.height, pose),
            resample=Image.Resampling.BICUBIC,
        )
    if pose.alpha < 1.0:
        arr = np.array(out)
        arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * max(0.0, pose.alpha)).astype(np.uint8)
        out = Image.fromarray(arr, "RGBA")
    return out


# ---------------------------------------------------------------- 动作曲线

def ease(x: float) -> float:
    """0→1 的平滑过渡（smoothstep）。"""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def pulse(x: float) -> float:
    """0→1→0 的单峰包络（半个正弦）。"""
    return math.sin(math.pi * min(1.0, max(0.0, x)))


def motion_breathe(t: float, dur: float, p: dict) -> Pose:
    """待机呼吸：胸腔缓慢起伏，鬃毛与尾巴跟着极轻微晃。"""
    w = 2 * math.pi * t / p.get("period", 4.2)
    return Pose(sy=1 + 0.010 * math.sin(w), sx=1 - 0.004 * math.sin(w), dy=1.4 * math.sin(w), angle=0.25 * math.sin(w))


def motion_sway(t: float, dur: float, _p: dict) -> Pose:
    """轻摇：以蹄子为轴左右晃，像被风轻轻推着。"""
    w = 2 * math.pi * t / 3.6
    return Pose(angle=0.9 * math.sin(w), dx=1.6 * math.sin(w + 0.6), dy=1.0 * math.sin(w * 2))


def motion_hover(t: float, dur: float, _p: dict) -> Pose:
    """天马悬空：上下浮，翅膀像在托着自己。"""
    w = 2 * math.pi * t / 3.2
    return Pose(dy=-5 + 4.5 * math.sin(w), angle=0.8 * math.sin(w * 0.5), sy=1 + 0.004 * math.sin(w * 2))


def motion_nod(t: float, dur: float, _p: dict) -> Pose:
    """轻轻点头/低头，适合应答与害羞。"""
    w = 2 * math.pi * t / 2.8
    return Pose(angle=1.2 * math.sin(w), dy=1.2 + 1.0 * math.sin(w), sy=1 - 0.004 * math.sin(w))


def motion_trot(t: float, dur: float, _p: dict) -> Pose:
    """小碎步：蹄子离地的弹跳很小，靠身体上下与轻微前后仰表现。"""
    w = 2 * math.pi * t / 0.8
    return Pose(dy=-abs(math.sin(w)) * 5.0, angle=1.4 * math.sin(w), sx=1 + 0.006 * math.sin(w))


def motion_shiver(t: float, dur: float, p: dict) -> Pose:
    """受惊/害羞的一抖：幅度随时间衰减。"""
    amp = p.get("amp", 3.0)
    d = math.exp(-2.6 * t)
    return Pose(dx=amp * d * math.sin(2 * math.pi * 9 * t), angle=amp * 0.35 * d * math.sin(2 * math.pi * 9 * t + 0.4))


def motion_stretch(t: float, dur: float, _p: dict) -> Pose:
    """伸懒腰：身体拉长、重心略微上提，再落回。"""
    k = pulse(t / dur)
    return Pose(sy=1 + 0.065 * k, sx=1 - 0.025 * k, dy=-5 * k, angle=-0.6 * k)


def motion_squash(t: float, dur: float, _p: dict) -> Pose:
    """缩成一团：压低、变宽，像把翅膀收起来。"""
    k = pulse(t / dur)
    return Pose(sy=1 - 0.075 * k, sx=1 + 0.05 * k, dy=4 * k, alpha=1.0)


def motion_hop(t: float, dur: float, p: dict) -> Pose:
    """原地小跳：蓄力—起跳—落地缓冲—站定。"""
    h = p.get("height", 22.0)
    u = min(1.0, max(0.0, t / dur))
    if u < 0.18:
        k = ease(u / 0.18)
        return Pose(sy=1 - 0.05 * k, sx=1 + 0.035 * k, dy=3 * k)
    if u < 0.62:
        v = (u - 0.18) / 0.44
        return Pose(dy=-h * math.sin(math.pi * v), sy=1 + 0.02 * math.sin(math.pi * v), sx=1 - 0.01 * math.sin(math.pi * v))
    if u < 0.78:
        v = (u - 0.62) / 0.16
        return Pose(sy=1 - 0.05 * math.sin(math.pi * v), sx=1 + 0.035 * math.sin(math.pi * v), dy=2 * math.sin(math.pi * v))
    return Pose()


def motion_peek(t: float, dur: float, p: dict) -> Pose:
    """从画面外探进来，再停住看一会儿（最后回正，保证能接下一段）。"""
    shift = p.get("shift", 70.0)
    u = min(1.0, max(0.0, t / dur))
    if u < 0.35:
        k = ease(u / 0.35)
        return Pose(dx=-shift * (1 - k), angle=-2.5 * (1 - k))
    if u < 0.8:
        return Pose(dx=-shift * 0.12, angle=0.6 * math.sin(2 * math.pi * (t - dur * 0.35) / 2.0))
    k = ease((u - 0.8) / 0.2)
    return Pose(dx=-shift * 0.12 * (1 - k), angle=0.6 * (1 - k))


def motion_turn(t: float, dur: float, _p: dict) -> Pose:
    """转身：先侧倾蓄力，再甩一下，收在正面——播完由播放端翻转朝向。"""
    u = min(1.0, max(0.0, t / dur))
    if u < 0.35:
        return Pose(angle=-2.0 * ease(u / 0.35), dx=-2 * ease(u / 0.35))
    if u < 0.7:
        v = (u - 0.35) / 0.35
        return Pose(angle=-2.0 + 5.0 * math.sin(math.pi * v), dx=-2 + 4 * math.sin(math.pi * v), dy=-2 * math.sin(math.pi * v))
    k = ease((u - 0.7) / 0.3)
    return Pose(angle=3.0 * (1 - k), dx=2 * (1 - k))


def motion_floatup(t: float, dur: float, _p: dict) -> Pose:
    """轻轻飘起再落下（数星星/发呆用）。"""
    k = pulse(t / dur)
    return Pose(dy=-10 * k, angle=1.2 * math.sin(2 * math.pi * t / 2.4), sy=1 + 0.006 * k)


def motion_hair(t: float, dur: float, _p: dict) -> Pose:
    """理鬃毛：头小幅偏转、身体轻轻侧过来。"""
    w = 2 * math.pi * t / 3.0
    return Pose(angle=1.1 * math.sin(w), dx=1.5 * math.sin(w), dy=1.0 * math.sin(w * 2))


def motion_still(t: float, dur: float, _p: dict) -> Pose:
    """完全静止（淡入淡出类片段用）。"""
    return Pose()


MOTIONS = {
    "breathe": motion_breathe,
    "sway": motion_sway,
    "hover": motion_hover,
    "nod": motion_nod,
    "trot": motion_trot,
    "shiver": motion_shiver,
    "stretch": motion_stretch,
    "squash": motion_squash,
    "hop": motion_hop,
    "peek": motion_peek,
    "turn": motion_turn,
    "floatup": motion_floatup,
    "hair": motion_hair,
    "still": motion_still,
}


# ---------------------------------------------------------------- 特效贴纸

def _font(size: int) -> ImageFont.FreeTypeFont:
    """软糖体；缺字体时退回默认字体，不让整条素材链停摆。"""
    try:
        return ImageFont.truetype(str(CANDY_FONT), size)
    except OSError:
        return ImageFont.load_default(size)


def _layer() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def top_anchor(name: str) -> tuple[int, int]:
    """取立绘最高点（耳尖）在画布上的坐标：头顶贴纸都以它为基准，换姿势不跑偏。"""
    if name in _anchors:
        return _anchors[name]
    sp = sprite(name)
    a = np.array(sp)[:, :, 3]
    ys, xs = np.where(a > 40)
    y0 = int(ys.min())
    xs_top = xs[ys < y0 + 12]
    left = (CANVAS_W - sp.width) // 2
    _anchors[name] = (left + int(xs_top.mean()), FEET_Y - sp.height + y0)
    return _anchors[name]


def fx_zzz(t: float, dur: float, p: dict) -> Image.Image:
    """头顶冒出三个 z：依次上浮、放大、淡出，段末全部散尽。"""
    im, d = _layer()
    ax, ay = p.get("anchor", (266, 45))
    base_x, base_y = ax + p.get("dx", -66), ay + p.get("dy", -4)
    for i in range(3):
        start = i * 0.55
        life = 1.9
        age = t - start
        if age < 0 or age > life:
            continue
        k = age / life
        alpha = int(235 * math.sin(math.pi * k))
        size = 24 + int(16 * k) + i * 2
        x = base_x + 14 * k + i * 7
        y = base_y - 34 * k - i * 4
        # 先描一圈浅色再压深色字：气泡透光也能看清，且不会被浅色鬃毛吃掉
        d.text((x, y), "z", font=_font(size), fill=(255, 255, 255, int(alpha * 0.9)),
               stroke_width=4, stroke_fill=(255, 255, 255, int(alpha * 0.9)))
        d.text((x, y), "z", font=_font(size), fill=(38, 106, 170, alpha))
    return im


def fx_sparkle(t: float, dur: float, p: dict) -> Image.Image:
    """金色四角星：位置固定、亮度错相闪烁。"""
    im, d = _layer()
    spots = p.get("spots", [(250, 120), (400, 96), (300, 72), (430, 170), (215, 190)])
    color = p.get("color", (255, 214, 122))
    for i, (x, y) in enumerate(spots):
        a = 0.5 + 0.5 * math.sin(2 * math.pi * t / 1.6 + i * 1.3)
        alpha = int(210 * a)
        r = 4 + 4 * a
        d.polygon(
            [(x, y - r * 2), (x + r * 0.5, y - r * 0.5), (x + r * 2, y), (x + r * 0.5, y + r * 0.5),
             (x, y + r * 2), (x - r * 0.5, y + r * 0.5), (x - r * 2, y), (x - r * 0.5, y - r * 0.5)],
            fill=color + (alpha,),
        )
    return im


def fx_heart(t: float, dur: float, p: dict) -> Image.Image:
    """头顶一颗小心心：轻轻跳动、慢慢升高。"""
    im, d = _layer()
    ax, ay = p.get("anchor", (266, 45))
    x, y = ax + p.get("dx", 34), ay + p.get("dy", 4)
    k = pulse(t / dur)
    s = 1 + 0.12 * math.sin(2 * math.pi * t / 1.2)
    rise = 10 * k
    color = p.get("color", (255, 128, 150))
    r = 11 * s
    cx, cy = x, y - rise
    d.ellipse([cx - r * 1.6, cy - r * 1.1, cx - r * 0.1, cy + r * 0.4], fill=color + (235,))
    d.ellipse([cx + r * 0.1, cy - r * 1.1, cx + r * 1.6, cy + r * 0.4], fill=color + (235,))
    d.polygon([(cx - r * 1.55, cy - r * 0.1), (cx + r * 1.55, cy - r * 0.1), (cx, cy + r * 1.7)], fill=color + (235,))
    return im


def fx_sweat(t: float, dur: float, p: dict) -> Image.Image:
    """额角一滴汗：出现、下滑、消失。"""
    im, d = _layer()
    ax, ay = p.get("anchor", (266, 45))
    x, y = ax + p.get("dx", 26), ay + p.get("dy", 58)
    k = pulse(t / dur)
    if k <= 0:
        return im
    y2 = y + 16 * (t / dur)
    r = 8 + 2 * k
    color = (150, 216, 255)
    d.ellipse([x - r, y2 - r, x + r, y2 + r], fill=color + (int(220 * k),))
    d.polygon([(x, y2 - r * 2.0), (x - r * 0.9, y2 - r * 0.2), (x + r * 0.9, y2 - r * 0.2)], fill=color + (int(220 * k),))
    return im


def fx_dots(t: float, dur: float, p: dict) -> Image.Image:
    """思考气泡：三个点依次亮起。"""
    im, d = _layer()
    ax, ay = p.get("anchor", (266, 45))
    x, y = ax + p.get("dx", 24), ay + p.get("dy", -10)
    for i in range(3):
        phase = (t / 1.4) - i * 0.16
        a = 0.35 + 0.65 * max(0.0, math.sin(2 * math.pi * (phase % 1.0)))
        r = 9
        d.ellipse([x + i * 22 - r, y - r, x + i * 22 + r, y + r], fill=(236, 248, 255, int(250 * a)),
                  outline=(96, 156, 214, int(250 * a)), width=2)
    return im


def fx_butterfly(t: float, dur: float, p: dict) -> Image.Image:
    """一只绕着头顶飞的小蝴蝶（翅膀开合）。"""
    im, d = _layer()
    ax, ay = p.get("anchor", (266, 45))
    w = 2 * math.pi * t / 3.4
    cx = ax - 16 + 44 * math.sin(w)
    cy = ay - 20 - 9 * math.cos(w * 2)
    flap = abs(math.sin(2 * math.pi * t / 0.28))
    for side in (-1, 1):
        ww = 20 * (0.4 + 0.6 * flap)
        d.ellipse([cx + side * 2 - (ww if side < 0 else 0), cy - 18, cx + side * 2 + (ww if side > 0 else 0), cy + 3],
                  fill=(255, 160, 200, 230))
        d.ellipse([cx + side * 2 - (ww * 0.7 if side < 0 else 0), cy + 1, cx + side * 2 + (ww * 0.7 if side > 0 else 0), cy + 20],
                  fill=(255, 198, 220, 220))
    d.line([(cx, cy - 7), (cx, cy + 18)], fill=(120, 70, 100, 240), width=2)
    d.line([(cx, cy - 7), (cx - 7, cy - 16)], fill=(120, 70, 100, 240), width=1)
    d.line([(cx, cy - 7), (cx + 7, cy - 16)], fill=(120, 70, 100, 240), width=1)
    return im


def fx_seeds(t: float, dur: float, p: dict) -> Image.Image:
    """蒲公英种子：白色小伞顺着风飘走。"""
    im, d = _layer()
    ax, ay = p.get("anchor", (266, 45))
    for i in range(7):
        birth = i * 0.32
        age = t - birth
        if age < 0:
            continue
        x = ax + 10 + 26 * math.sin(i * 2.1) + age * 34
        y = ay + 100 + 18 * math.cos(i * 1.7) - age * 26
        a = max(0.0, 1 - age / 2.6)
        if a <= 0:
            continue
        r = 3
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(200 * a)))
        for ang in range(0, 360, 60):
            dx = math.cos(math.radians(ang)) * 5
            dy = math.sin(math.radians(ang)) * 5
            d.line([(x, y), (x + dx, y + dy)], fill=(255, 255, 255, int(110 * a)), width=1)
    return im


def fx_money(t: float, dur: float, p: dict) -> Image.Image:
    """铜币：几枚金币从身侧浮起来又落下，表示余额档位。"""
    im, d = _layer()
    mood = p.get("mood", "ok")
    spots = [(262, 250), (388, 236), (300, 268)]
    for i, (x, y) in enumerate(spots):
        k = pulse(min(1.0, max(0.0, t / dur - i * 0.12)))
        yy = y - 34 * k
        a = int(220 * k)
        r = 7
        color = (255, 208, 96) if mood != "empty" else (198, 206, 216)
        d.ellipse([x - r, yy - r, x + r, yy + r], fill=color + (a,), outline=(150, 110, 40, a), width=2)
    return im


def fx_dark(t: float, dur: float, p: dict) -> Image.Image:
    """一层薄薄的夜色（睡觉用），随睡眠深度加深。"""
    im, d = _layer()
    k = p.get("k", 0.35) * pulse(min(1.0, max(0.0, t / dur)))
    d.rectangle([0, 0, CANVAS_W, CANVAS_H], fill=(20, 40, 80, int(90 * k)))
    return im


OVERLAYS = {
    "zzz": fx_zzz,
    "sparkle": fx_sparkle,
    "heart": fx_heart,
    "sweat": fx_sweat,
    "dots": fx_dots,
    "butterfly": fx_butterfly,
    "seeds": fx_seeds,
    "money": fx_money,
    "dark": fx_dark,
}


@dataclass
class Clip:
    """一段动画的配方：立绘 + 动作曲线 + 可选交叉淡化 + 贴纸。"""

    name: str
    dur: float
    sprite: str
    motion: str = "still"
    motion_params: dict = field(default_factory=dict)
    fade_to: str | None = None
    fade_from: float = 0.0
    fade_to_at: float = 1.0
    dim_from: float = 1.0
    dim_to: float = 1.0
    tint: tuple[int, int, int] | None = None
    tint_amount: float = 0.0
    overlays: list[tuple[str, dict, float]] = field(default_factory=list)
    fps: int = 24

    def frame_at(self, i: int) -> Image.Image:
        """渲染第 i 帧。"""
        t = i / self.fps
        pose = MOTIONS[self.motion](t, self.dur, self.motion_params)
        canvas = render_sprite(self.sprite, pose)
        if self.fade_to is not None:
            w = ease((t - self.fade_from) / max(1e-6, self.fade_to_at - self.fade_from))
            if w > 0:
                canvas = canvas.copy()
                other = render_sprite(self.fade_to, pose)
                canvas.alpha_composite(_alpha_scaled(other, w))
        d = pose.dim * (self.dim_from + (self.dim_to - self.dim_from) * ease(t / self.dur))
        if d != 1.0 or self.tint_amount > 0:
            arr = np.array(canvas)
            rgb = arr[:, :, :3].astype(np.float32) * d
            if self.tint is not None and self.tint_amount > 0:
                k = self.tint_amount * ease(t / self.dur) if self.dim_to != self.dim_from else self.tint_amount
                tint = np.array(self.tint, dtype=np.float32)
                rgb = rgb * (1 - k) + tint * k
            arr[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
            canvas = Image.fromarray(arr, "RGBA")
        for fx, params, start in self.overlays:
            if t < start:
                continue
            p = dict(params)
            p.setdefault("anchor", top_anchor(self.sprite))
            canvas.alpha_composite(OVERLAYS[fx](t - start, self.dur - start, p))
        return canvas

    def frames(self):
        """整段帧流；最后一帧停一整帧时长，保证 ended 前结构完整。"""
        n = max(2, round(self.dur * self.fps))
        for i in range(n):
            yield self.frame_at(i)


def _alpha_scaled(im: Image.Image, w: float) -> Image.Image:
    """把整张图的 alpha 乘 w（用于交叉淡化的淡入侧）。"""
    if w >= 1:
        return im
    arr = np.array(im)
    arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * max(0.0, w)).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")
