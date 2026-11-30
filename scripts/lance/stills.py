"""兰斯桌宠的静态素材：logo、系统通知图标、表情包、角色参考图。

全部由 `Reference/` 立绘裁切 + 程序化贴纸（气泡、徽章、文字）合成，
风格与动画素材一致；视频生成工具上线后可以整套换成新画的图，
只要保持文件名与 config.jsonc 的 memes 键对齐即可。

用法（在 dsh-pet-lance/scripts/lance 下）：
    python stills.py            # 生成全部静态素材
    python stills.py --only logo
"""
from __future__ import annotations

import argparse

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from common import ASSETS, CANDY_FONT, REF

MEMES_DIR = ASSETS / "memes"
PIC_DIR = ASSETS / "pic"

# 统一色板（与 Reference/名字与颜色.pptx 的设定一致）
DEEP = (5, 46, 77)


def font(size: int) -> ImageFont.FreeTypeFont:
    """软糖体；缺字体时退回默认字体，保证脚本仍能出图。"""
    try:
        return ImageFont.truetype(str(CANDY_FONT), size)
    except OSError:
        return ImageFont.load_default(size)


def head_crop(sprite_file: str, box: tuple[int, int, int, int], fade_h: int = 60) -> Image.Image:
    """从原图裁出头像（保留 alpha），底边做一段渐隐，贴到卡片上不生硬。

    fade_h 按用途给：图标用 60px，表情包用更长的渐隐，让胸口/鬃毛在卡片底边自然消失。
    """
    im = Image.open(REF / sprite_file).convert("RGBA").crop(box)
    # 轻微羽化 alpha，避免裁切边在深色气泡上露出直角
    alpha = im.getchannel("A").filter(ImageFilter.GaussianBlur(1.2))
    # 底边渐隐：裁切处本来就是躯干，硬边会像被切断
    w, h = im.size
    fade = Image.new("L", (w, h), 255)
    fd = ImageDraw.Draw(fade)
    span = min(fade_h, h)
    for i in range(span):
        fd.line([(0, h - span + i), (w, h - span + i)], fill=int(255 * (1 - i / span)))
    alpha = ImageChops.multiply(alpha, fade)
    im.putalpha(alpha)
    return im


# 头像来源：正视图（唯一正面稿，带一点害羞的红晕）与 3/4 侧身稿（常服）。
# FRONT_HEAD / COAT_HEAD 给 logo 与通知图标用（含肩膀，圆形裁切好看）；
# MEME_FRONT / MEME_COAT 是收得更紧的脸部裁切，避免把手部草稿和身体带进表情包。
FRONT_HEAD = ("内衣立绘前方视角1（红晕）.png", (55, 0, 920, 700))
COAT_HEAD = ("常服立绘侧方视角2.png", (600, 105, 1230, 735))
MEME_FRONT = ("内衣立绘前方视角1（红晕）.png", (150, 0, 640, 620))
MEME_COAT = ("常服立绘侧方视角2.png", (730, 100, 1180, 700))


def rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    """圆角矩形蒙版（用于 logo 底与卡片）。"""
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return m


def make_logo() -> None:
    """256×256 插件图标 / 聊天头像：圆角浅蓝底 + 正面头像。"""
    S = 256
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    # 背景：浅蓝渐变（上浅下深），用两段矩形近似，省事且不会有明显色带
    for i in range(S):
        t = i / S
        color = (
            int(232 - 26 * t), int(246 - 18 * t), int(255 - 6 * t), 255,
        )
        ImageDraw.Draw(canvas).line([(0, i), (S, i)], fill=color)
    canvas.putalpha(rounded_mask((S, S), 56))
    # 内圈描边
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([3, 3, S - 4, S - 4], radius=54, outline=(127, 217, 254, 255), width=4)
    head = head_crop(*FRONT_HEAD)
    # 以「脸部」为中心裁一个方形，缩放到 210 并放在略偏下的位置（头像构图）
    head = head.resize((212, round(head.height * 212 / head.width)), Image.LANCZOS)
    canvas.alpha_composite(head, ((S - head.width) // 2, 44))
    canvas.save(ASSETS / "logo.png", optimize=True)


def _badge(d: ImageDraw.ImageDraw, kind: str) -> None:
    """通知图标右上角的徽章：不同事件用不同颜色与图形，不靠文字。"""
    colors = {
        "done": (96, 200, 140),
        "error": (232, 96, 96),
        "truncated": (240, 176, 72),
        "approval": (86, 150, 236),
        "question": (150, 120, 220),
        "test": (80, 196, 200),
    }
    cx, cy, r = 150, 150, 34
    d.ellipse([cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4], fill=(255, 255, 255, 255))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colors[kind] + (255,))
    if kind in ("done", "test"):
        d.line([(cx - 14, cy + 1), (cx - 4, cy + 12), (cx + 16, cy - 12)], fill=(255, 255, 255, 255), width=7, joint="curve")
    elif kind == "error":
        d.line([(cx - 12, cy - 12), (cx + 12, cy + 12)], fill=(255, 255, 255, 255), width=8)
        d.line([(cx + 12, cy - 12), (cx - 12, cy + 12)], fill=(255, 255, 255, 255), width=8)
    elif kind == "truncated":
        for i in range(3):
            d.ellipse([cx - 20 + i * 15, cy - 5, cx - 8 + i * 15, cy + 7], fill=(255, 255, 255, 255))
    elif kind == "approval":
        d.rounded_rectangle([cx - 16, cy - 4, cx + 16, cy + 18], radius=4, fill=(255, 255, 255, 255))
        d.arc([cx - 12, cy - 20, cx + 12, cy + 4], start=180, end=360, fill=(255, 255, 255, 255), width=6)
    elif kind == "question":
        d.text((cx, cy - 25), "?", font=font(48), fill=(255, 255, 255, 255))


def make_notify_icons() -> None:
    """6 张 192×192 的通知图标：正面头像 + 事件徽章 + 同色细描边。"""
    rings = {
        "done": (96, 200, 140),
        "error": (232, 96, 96),
        "truncated": (240, 176, 72),
        "approval": (86, 150, 236),
        "question": (150, 120, 220),
        "test": (80, 196, 200),
    }
    for kind, ring in rings.items():
        S = 192
        canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(canvas)
        d.ellipse([2, 2, S - 3, S - 3], fill=(255, 255, 255, 255), outline=ring + (255,), width=5)
        head = head_crop(*FRONT_HEAD)
        head = head.resize((170, round(head.height * 170 / head.width)), Image.LANCZOS)
        canvas.alpha_composite(head, ((S - head.width) // 2, 2))
        # 把头像裁回圆内，避免头发盖住描边
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).ellipse([6, 6, S - 7, S - 7], fill=255)
        canvas.putalpha(Image.composite(canvas.getchannel("A"), Image.new("L", (S, S), 0), mask))
        _badge(d, kind)
        canvas.save(PIC_DIR / f"notify-{kind}.png", optimize=True)


# ---------------------------------------------------------------- 表情包

# 键 = config.jsonc 的 memes 键（也是文件名），值 = (画在图上的台词, 头像来源)
MEMES: dict[str, tuple[str, tuple[str, tuple[int, int, int, int]]]] = {
    "害羞": ("别、别一直看着兰儿……", MEME_FRONT),
    "偷看": ("爸爸在忙吗？", MEME_COAT),
    "困困": ("哈啊……兰儿困了……", MEME_FRONT),
    "被吓到": ("呜哇！吓、吓到兰儿了……", MEME_FRONT),
    "拍拍翅膀": ("兰儿给你扇扇风～", MEME_COAT),
    "别过头": ("哼……才、才没有。", MEME_COAT),
    "蹄子不行": ("蹄子笨……帮不上忙……", MEME_FRONT),
    "白大褂": ("穿好了，可以出门了。", MEME_COAT),
    "开心": ("今天也辛苦啦，爸爸！", MEME_FRONT),
    "认真": ("兰儿在认真看哦。", MEME_COAT),
}


def _wrap(text: str, f: ImageFont.FreeTypeFont, width: int) -> list[str]:
    """按像素宽度断行（中文没有空格，按字符累加量宽）。"""
    lines: list[str] = []
    cur = ""
    for ch in text:
        if f.getlength(cur + ch) <= width:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def make_meme(key: str, caption: str, crop: tuple[str, tuple[int, int, int, int]]) -> None:
    """384×384 贴纸卡：上方台词气泡 + 下方居中的圆角头像框。

    头像不再直接贴到卡片右下角，而是「装进一个固定位置、固定大小的头像框」：
    缩放按框的高度/宽度取 contain，水平居中、底边贴框底，再用圆角蒙版裁切。
    这样裁切图里偶尔带到的鬃毛尖、蹄子或手部草稿都会被框边裁掉，
    每张卡的人物大小与位置完全一致，不会出现偏位。
    """
    S = 384
    canvas = Image.new("RGBA", (S, S), (255, 255, 255, 255))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([4, 4, S - 5, S - 5], radius=30, outline=(127, 217, 254, 255), width=4)

    f = font(30)
    lines = _wrap(caption, f, 300)
    line_h = 42
    bubble_h = line_h * len(lines) + 30
    bubble = [16, 16, S - 16, 16 + bubble_h]
    d.rounded_rectangle(bubble, radius=22, fill=(240, 250, 255, 255), outline=(127, 217, 254, 255), width=3)
    # 气泡小尾巴
    d.polygon([(60, bubble[3] - 2), (100, bubble[3] - 2), (72, bubble[3] + 20)], fill=(240, 250, 255, 255))
    y = bubble[1] + 15
    for line in lines:
        w = f.getlength(line)
        d.text(((S - w) / 2, y), line, font=f, fill=DEEP)
        y += line_h

    fx0, fy0, fx1, fy1 = 67, 120, 317, 384
    fw, fh = fx1 - fx0, fy1 - fy0
    head = head_crop(*crop, fade_h=40)
    bbox = head.getbbox()
    if bbox is not None:
        head = head.crop(bbox)
    scale = min((fw - 16) / head.width, (fh - 6) / head.height)
    head = head.resize((round(head.width * scale), round(head.height * scale)), Image.LANCZOS)
    frame = Image.new("RGBA", (fw, fh), (255, 255, 255, 255))
    frame.alpha_composite(head, ((fw - head.width) // 2, fh - head.height - 3))
    mask = Image.new("L", (fw, fh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, fw - 1, fh - 1], radius=18, fill=255)
    frame.putalpha(mask)
    canvas.paste(frame, (fx0, fy0), frame)
    d.rounded_rectangle([fx0, fy0, fx1, fy1], radius=18, outline=(127, 217, 254, 255), width=3)

    canvas.convert("RGB").save(MEMES_DIR / f"{key}.png", optimize=True)


def make_character_sheet() -> None:
    """1920×1072 的角色参考图（/character 接口的兜底）：常服的三个视角并排。"""
    W, H = 1920, 1000
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    picks = [
        ("常服立绘侧方视角2.png", False),
        ("常服立绘侧方视角1.png", False),
        ("常服立绘侧后方视角1.png", False),
    ]
    # 三视图同一人物高度；侧身稿尾巴横展，故按高度缩放并留够列宽（1920/3=640）
    target_h = 640
    slots = [W * 1 / 6, W * 3 / 6, W * 5 / 6]
    for (fn, flip), cx in zip(picks, slots):
        im = Image.open(REF / fn).convert("RGBA")
        im = im.crop(im.getchannel("A").getbbox())
        s = target_h / im.height
        im = im.resize((round(im.width * s), target_h), Image.LANCZOS)
        if flip:
            im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        canvas.paste(im, (round(cx - im.width / 2), H - target_h - 24), im)
    canvas.save(ASSETS / "main-character.png", optimize=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="生成兰斯桌宠的静态素材")
    ap.add_argument("--only", default="", help="只生成某一类：logo / notify / memes / character")
    args = ap.parse_args()

    MEMES_DIR.mkdir(parents=True, exist_ok=True)
    PIC_DIR.mkdir(parents=True, exist_ok=True)

    if args.only in ("", "logo"):
        make_logo()
        print("logo.png")
    if args.only in ("", "notify"):
        make_notify_icons()
        print("notify-*.png ×6")
    if args.only in ("", "memes"):
        for key, (caption, crop) in MEMES.items():
            make_meme(key, caption, crop)
        print(f"memes ×{len(MEMES)}")
    if args.only in ("", "character"):
        make_character_sheet()
        print("main-character.png")


if __name__ == "__main__":
    main()
