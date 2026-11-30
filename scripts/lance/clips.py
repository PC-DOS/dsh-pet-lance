"""兰斯桌宠动画片段表：一段一段生成 assets/webm/<动画名>.webm。

用法（在 dsh-pet-lance/scripts/lance 下）：
    python clips.py                 # 全量生成（已存在的跳过）
    python clips.py --force         # 全量重出
    python clips.py --only 待机呼吸休闲
    python clips.py --sheet tmp.png # 只出分镜接触表，便于肉眼检查构图

动作名与 dsh-pet/assets/config.jsonc 里的动画池一一对应：改名字要同时改两处。
本文件只描述「哪张立绘 + 哪条曲线 + 什么贴纸」，渲染与编码分别在 art.py / common.py。
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

from art import Clip
from common import WEBM, encode_webm, main_guard, probe_webm

# --------------------------------------------------------------- 片段表

CLIPS: list[Clip] = [
    # ===== 待机：循环播放，时长取动作周期的整数倍，接缝不跳 =====
    Clip("待机呼吸休闲", 4.2, "coat34", "breathe"),
    Clip("待机垂眸", 5.6, "coat34", "nod"),
    Clip("待机浮空", 3.2, "coat_side", "hover"),
    # ===== 转向：播完由播放端翻朝向 =====
    Clip("转身回眸", 2.2, "coat_side", "turn"),
    # ===== 拖拽：悬空姿态，循环 =====
    Clip("被拎起悬空", 3.2, "coat_side", "hover"),
    # ===== 点击回应 =====
    Clip("点击回应·害羞脸红", 2.8, "coat_side", "shiver", {"amp": 2.2},
         fade_to="coat_side_blush", fade_from=0.2, fade_to_at=0.9),
    Clip("点击回应·受惊抖翅", 2.0, "coat34", "shiver", {"amp": 5.0},
         overlays=[("sweat", {}, 0.3)]),
    Clip("点击回应·小声应答", 2.6, "coat34", "nod"),
    Clip("点击回应·开心拍拍", 2.4, "coat34", "hop", {"height": 20},
         overlays=[("heart", {}, 0.4), ("sparkle", {"spots": [(250, 120), (404, 110)]}, 0.4)]),
    # ===== 移动 =====
    Clip("轻飘飘滑行", 2.4, "coat_side", "hover"),
    Clip("急急小跑", 1.6, "coat_side", "trot"),
    # ===== 小动作 =====
    Clip("打哈欠", 3.2, "coat34", "stretch", overlays=[("zzz", {}, 0.9)]),
    Clip("伸懒腰", 3.2, "coat_side", "stretch"),
    Clip("整理白大褂", 3.6, "coat34", "hair"),
    Clip("抖抖翅膀", 2.2, "coat_side", "shiver", {"amp": 2.0},
         overlays=[("sparkle", {"spots": [(250, 132), (396, 120)]}, 0.2)]),
    Clip("偷偷看你", 3.6, "coat34", "peek", {"shift": 86},
         overlays=[("dots", {"dx": 66, "dy": 4}, 0.6)]),
    Clip("被吓一跳", 2.0, "coat34", "shiver", {"amp": 6.0},
         overlays=[("sweat", {}, 0.2)]),
    Clip("打瞌睡", 4.4, "coat34", "nod", dim_to=0.9, tint=(150, 175, 225), tint_amount=0.16,
         overlays=[("zzz", {}, 1.2)]),
    Clip("甩甩尾巴", 2.8, "coat_side", "sway"),
    # ===== 玩耍 =====
    Clip("追蝴蝶", 4.2, "coat34", "hover", overlays=[("butterfly", {}, 0.2)]),
    Clip("吹蒲公英", 4.2, "coat34", "breathe", overlays=[("seeds", {}, 0.3)]),
    Clip("数星星", 4.4, "coat34", "floatup", overlays=[("sparkle", {}, 0.2)]),
    Clip("用翅膀比心", 3.6, "coat_side", "sway", overlays=[("heart", {}, 0.5)]),
    Clip("原地转圈", 2.6, "coat34", "turn"),
    # ===== 小心思 =====
    Clip("害羞绞蹄", 3.0, "coat_side_blush", "shiver", {"amp": 1.8}),
    Clip("想爸爸了", 4.2, "coat34", "nod", dim_to=0.94, overlays=[("dots", {"dx": 60}, 1.0)]),
    Clip("缩成一团", 3.2, "coat34", "squash"),
    Clip("轻轻叹气", 3.8, "coat34", "breathe", dim_to=0.9, overlays=[("sweat", {}, 1.2)]),
    # ===== 居家：白大褂 ↔ 条纹内裤的交叉淡化（两张立绘同底稿，淡化不位移） =====
    Clip("换下白大褂", 3.6, "coat_side", "breathe", fade_to="under_side", fade_from=0.6, fade_to_at=1.6),
    Clip("居家伸展", 3.4, "under_side", "stretch"),
    Clip("披上白大褂", 3.6, "under_side", "breathe", fade_to="coat_side", fade_from=0.7, fade_to_at=1.7),
    # ===== 余额档位（低→高消耗） =====
    Clip("余额·宽裕", 3.2, "coat34", "hop", {"height": 14},
         overlays=[("money", {"mood": "ok"}, 0.2), ("sparkle", {"spots": [(256, 240), (388, 226)]}, 0.2)]),
    Clip("余额·安稳", 3.2, "coat34", "breathe", overlays=[("money", {"mood": "ok"}, 0.3)]),
    Clip("余额·平常", 3.0, "coat_side", "nod", overlays=[("money", {"mood": "ok"}, 0.3)]),
    Clip("余额·皱眉", 3.0, "coat_side", "shiver", {"amp": 1.6},
         overlays=[("money", {"mood": "empty"}, 0.3), ("sweat", {}, 0.6)]),
    Clip("余额·紧张", 2.8, "coat_side", "squash", dim_to=0.92, overlays=[("sweat", {}, 0.3)]),
    Clip("余额·告罄", 3.0, "coat_side", "squash", dim_to=0.78,
         overlays=[("money", {"mood": "empty"}, 0.2), ("sweat", {}, 0.5)]),
    # ===== 碎碎念 =====
    Clip("碎碎念·低头嘟囔", 3.2, "coat34", "nod", overlays=[("dots", {"dx": 58, "dy": 8}, 0.4)]),
    Clip("碎碎念·偷偷抬眼", 3.4, "coat34", "peek", {"shift": 52}, overlays=[("dots", {"dx": 64}, 0.4)]),
    Clip("碎碎念·甩尾", 3.0, "coat_side", "sway"),
    # ===== 工作状态六档 =====
    Clip("工作状态·思考", 3.6, "coat34", "floatup", overlays=[("dots", {"dx": 62}, 0.3)]),
    Clip("工作状态·忙碌", 2.6, "coat_side", "trot"),
    Clip("工作状态·整理", 3.0, "coat34", "nod"),
    Clip("工作状态·等待", 3.4, "coat_side", "peek", {"shift": 44}, overlays=[("dots", {"dx": 58}, 0.6)]),
    Clip("工作状态·完成", 3.0, "coat34", "hop", {"height": 18},
         overlays=[("sparkle", {}, 0.2), ("heart", {}, 0.5)]),
    Clip("工作状态·出错", 2.8, "coat_side", "squash", dim_to=0.9, overlays=[("sweat", {}, 0.3)]),
    # ===== 睡觉三段：站立打盹（马可以站着睡），循环段首尾同相位 =====
    Clip("睡觉·入睡", 4.0, "coat34", "nod", dim_to=0.88, tint=(140, 170, 225), tint_amount=0.2,
         overlays=[("zzz", {}, 1.4)]),
    Clip("睡觉·呼吸", 4.0, "coat34", "breathe", {"period": 4.0}, dim_from=0.88, dim_to=0.88,
         tint=(140, 170, 225), tint_amount=0.2, overlays=[("zzz", {}, 0.0)]),
    Clip("睡觉·醒来", 3.2, "coat34", "stretch", dim_from=0.88, dim_to=1.0,
         tint=(140, 170, 225), tint_amount=0.2),
]


# --------------------------------------------------------------- 入口

def build_one(clip: Clip, force: bool) -> tuple[str, float, int]:
    """生成一段；返回（是否写入、秒数、字节数）。已存在且未 force 时跳过。"""
    out = WEBM / (clip.name + ".webm")
    if out.exists() and not force:
        return ("skip", 0.0, out.stat().st_size)
    t0 = time.time()
    encode_webm(clip.frames(), out, fps=clip.fps)
    info = probe_webm(out)
    if info.get("ALPHA_MODE") != "1" or info.get("width") != "640":
        raise SystemExit(f"素材自检失败：{out} 不是 640 宽的 alpha webm（{info.get('ALPHA_MODE')}）")
    return ("ok", time.time() - t0, out.stat().st_size)


def make_sheet(out_path: Path) -> None:
    """把每段的中点帧拼成一张接触表，检查构图与大小是否统一。"""
    from PIL import Image, ImageDraw

    cols = 6
    rows = (len(CLIPS) + cols - 1) // cols
    sheet = Image.new("RGB", (320 * cols, 180 * rows), (238, 244, 252))
    d = ImageDraw.Draw(sheet)
    for i, clip in enumerate(CLIPS):
        mid = clip.frame_at(max(1, round(clip.dur * clip.fps / 2)))
        cell = Image.new("RGB", (320, 180), (238, 244, 252))
        small = mid.resize((320, 180), Image.LANCZOS)
        cell.paste(small, (0, 0), small)
        sheet.paste(cell, ((i % cols) * 320, (i // cols) * 180))
        d.text(((i % cols) * 320 + 6, (i // cols) * 180 + 4), str(i), fill=(40, 60, 90))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    print(f"接触表：{out_path}（{len(CLIPS)} 段）")


def main() -> None:
    ap = argparse.ArgumentParser(description="生成兰斯桌宠的 webm 动画素材")
    ap.add_argument("--force", action="store_true", help="覆盖已存在的素材")
    ap.add_argument("--only", default="", help="只生成名字里含该子串的片段")
    ap.add_argument("--sheet", default="", help="只出接触表到指定 png")
    args = ap.parse_args()

    main_guard()
    if args.sheet:
        make_sheet(Path(args.sheet))
        return

    WEBM.mkdir(parents=True, exist_ok=True)
    todo = [c for c in CLIPS if args.only in c.name] if args.only else CLIPS
    if not todo:
        raise SystemExit(f"没有匹配 --only {args.only!r} 的片段")
    total = 0
    t_all = time.time()
    for i, clip in enumerate(todo, 1):
        state, secs, size = build_one(clip, args.force)
        total += size
        print(f"[{i}/{len(todo)}] {clip.name} {state} {secs:.1f}s {size/1024:.0f}KB", flush=True)
    print(f"完成：{len(todo)} 段，共 {total/1024/1024:.1f} MB，用时 {time.time()-t_all:.0f}s")


if __name__ == "__main__":
    main()
