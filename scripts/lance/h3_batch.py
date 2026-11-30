"""H3 批量出片：关键帧 → 49 段 mp4 → 抠像/归一化 → assets/webm。

    python h3_batch.py keyframes          # 只做 4 张关键帧（stand 由立绘合成，其余由 H3 派生）
    python h3_batch.py clips --only 待机   # 出片（可断点续跑，已存在的 mp4 跳过）
    python h3_batch.py post               # mp4 → webm（可断点续跑）
    python h3_batch.py all

关键帧统一放在 assets/h3/keyframes/：
  stand  参考立绘（常服 3/4 站姿）合成在纯绿上——它是所有动作的首帧，画风由此锁定
  home   居家装（条纹短裤+长袜），由 stand 派生
  sleep  站着睡着的姿态，由 stand 派生
  drag   被拎起悬空的姿态，由 stand 派生
"""
from __future__ import annotations

import argparse
import time
import zlib
from pathlib import Path

from PIL import Image

from common import ASSETS, REF, REPO, WEBM
from h3 import KEYFRAMES, RAW, frame, generate
from h3_clips import CLIPS, KEYFRAME_PROMPTS, prompt_of
from h3_post import process

H3_DIR = REPO / "assets" / "h3"
STEPS = 12


def build_stand_ref() -> Path:
    """参考立绘 → 640×384 纯绿「种子」帧（人物高 320、脚底 y=356、水平居中）。"""
    KEYFRAMES.mkdir(parents=True, exist_ok=True)
    out = KEYFRAMES / "stand_ref.png"
    src = Image.open(REF / "常服立绘侧方视角2.png").convert("RGBA")
    src = src.crop(src.getchannel("A").getbbox())
    h, feet = 320, 356
    s = h / src.height
    src = src.resize((round(src.width * s), h), Image.LANCZOS)
    canvas = Image.new("RGBA", (640, 384), (0, 255, 0, 255))
    canvas.alpha_composite(src, ((640 - src.width) // 2, feet - h))
    canvas.convert("RGB").save(out)
    return out


def build_home_ref() -> Path:
    """居家立绘（正视图）→ 640×384 纯绿种子帧；居家装用正视图才看得清。"""
    KEYFRAMES.mkdir(parents=True, exist_ok=True)
    out = KEYFRAMES / "home_ref.png"
    src = Image.open(REF / "内衣立绘前方视角1（红晕）.png").convert("RGBA")
    src = src.crop(src.getchannel("A").getbbox())
    h, feet = 320, 356
    s = h / src.height
    src = src.resize((round(src.width * s), h), Image.LANCZOS)
    canvas = Image.new("RGBA", (640, 384), (0, 255, 0, 255))
    canvas.alpha_composite(src, ((640 - src.width) // 2, feet - h))
    canvas.convert("RGB").save(out)
    return out


def ensure_keyframes(force: bool = False) -> dict[str, Path]:
    """三张关键帧：stand 由常服立绘转译一次；sleep / drag 由 stand 派生。"""
    stand_ref = build_stand_ref()
    stand = KEYFRAMES / "stand.png"
    if force or not stand.exists():
        seed = RAW / "stand_seed.mp4"
        if force and seed.exists():
            seed.unlink()
        if not seed.exists():
            print("== 关键帧 stand：参考立绘 → H3 转译（取首帧） ==", flush=True)
            idle = next(c for c in CLIPS if c.name == "待机呼吸休闲")
            generate(prompt_of(idle), seed, first=stand_ref, length=73, steps=STEPS,
                     seed=20261130, prefix="video/lance/keyframe")
        frame(seed, 0.0, stand)
    kf = {"stand": stand}

    for name, length, at in [("sleep", 107, 4.25), ("drag", 90, 2.6)]:
        out = KEYFRAMES / (name + ".png")
        kf[name] = out
        if out.exists() and not force:
            continue
        raw = RAW / ("keyframe_" + name + ".mp4")
        if force and raw.exists():
            raw.unlink()
        print(f"== 关键帧 {name}：由 H3 派生 ==", flush=True)
        generate(KEYFRAME_PROMPTS[name], raw, first=stand, length=length, steps=STEPS,
                 seed=1000 + length, prefix="video/lance/keyframe")
        frame(raw, at, out)
    return kf


def run_clips(kf: dict[str, Path], only: str = "", force: bool = False) -> None:
    """逐段出片；已存在的 mp4 直接跳过。"""
    todo = [c for c in CLIPS if only in c.name] if only else CLIPS
    print(f"待出片 {len(todo)} 段", flush=True)
    for i, clip in enumerate(todo, 1):
        out = RAW / (clip.name + ".mp4")
        if force and out.exists():
            out.unlink()
        if out.exists():
            print(f"[{i}/{len(todo)}] skip {clip.name}", flush=True)
            continue
        print(f"[{i}/{len(todo)}] {clip.name} frames={clip.frames} {clip.first}->{clip.last}", flush=True)
        t0 = time.time()
        for attempt in (1, 2):
            try:
                generate(prompt_of(clip), out, first=kf[clip.first], last=kf[clip.last],
                         length=clip.frames, steps=STEPS, seed=zlib.crc32(clip.name.encode()) % 1000000,
                         prefix="video/lance/clip")
                break
            except Exception as exc:  # 单段失败不拖垮整批：记下、重试一次、仍失败就跳过
                print(f"  !! {clip.name} 第 {attempt} 次失败：{exc}", flush=True)
                if attempt == 2:
                    print(f"  !! 跳过 {clip.name}", flush=True)
        print(f"  {time.time()-t0:.0f}s", flush=True)


def run_post(only: str = "", debug: bool = False) -> None:
    """mp4 → 抠像 → 640×360 → VP9 alpha webm；全部动作共用 stand 的缩放与落点。"""
    if not WEBM.exists():
        WEBM.mkdir(parents=True, exist_ok=True)
    anchor = KEYFRAMES / "stand.png"
    todo = [c for c in CLIPS if only in c.name] if only else CLIPS
    for i, clip in enumerate(todo, 1):
        src = RAW / (clip.name + ".mp4")
        out = WEBM / (clip.name + ".webm")
        if not src.exists():
            print(f"[{i}/{len(todo)}] 缺 mp4，跳过 {clip.name}")
            continue
        print(f"[{i}/{len(todo)}] post {clip.name}", flush=True)
        dbg = (H3_DIR / "debug" / (clip.name + ".png")) if debug else None
        process(src, clip.name, anchor=anchor, debug=dbg)


def main() -> None:
    ap = argparse.ArgumentParser(description="兰斯 H3 素材批处理")
    ap.add_argument("cmd", choices=["keyframes", "clips", "post", "all"])
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()

    H3_DIR.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    if a.cmd in ("keyframes", "all"):
        ensure_keyframes(a.force)
    kf = {n: KEYFRAMES / (n + ".png") for n in ("stand", "home", "sleep", "drag")}
    if a.cmd in ("clips", "all"):
        run_clips(kf, a.only, a.force)
    if a.cmd in ("post", "all"):
        run_post(a.only, a.debug)


if __name__ == "__main__":
    main()
