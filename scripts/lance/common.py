"""兰斯桌宠素材生成：公共路径、ffmpeg 探测与 VP9-alpha 编码。

这是「视频生成不可用期的静态立绘替代链」的底座：把 `Reference/` 里的透明立绘
按固定构图（640×360、脚底 y=330、人物高 285px）逐帧合成，再交给 ffmpeg 编成
与官方素材同规格的 VP9-alpha webm（640×360 / 24fps / ALPHA_MODE=1）。

只做「画布 + 编码」这类与角色无关的事；立绘、动作曲线与贴纸图标分别在
`art.py`（part sprites / motion / overlays）和 `stills.py`（logo / notify / memes）里。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

# scripts/lance/common.py → 上一层 scripts → 再上一层 dsh-pet-lance → 再上一层工作区根
WS = Path(__file__).resolve().parents[3]
REPO = WS / "dsh-pet-lance"
PLUGIN = REPO / "dsh-pet"
REF = WS / "Reference"
ASSETS = PLUGIN / "assets"
WEBM = ASSETS / "webm"
FONTS = ASSETS / "fonts"

# 与 shared/constants.ts、runtime/electron-helper/pointer-target.js 同一套画布几何。
CANVAS_W = 640
CANVAS_H = 360
FEET_Y = 330
FPS = 24
# 官方素材的人物高度约 270px（y 60..330）；这里同量级，保证换素材后观感一致。
CHAR_H = 285
MAX_CHAR_W = 300

CANDY_FONT = FONTS / "上首软糖体.ttf"


def _ffmpeg_candidates() -> list[str]:
    """按优先级列出可用的 ffmpeg：环境变量 → 工作区 .tools → PATH → Program Files。"""
    out: list[str] = []
    env = os.environ.get("DSH_PET_FFMPEG")
    if env:
        out.append(env)
    for p in sorted((REPO / ".tools").glob("ffmpeg*/bin/ffmpeg.exe")):
        out.append(str(p))
    found = shutil.which("ffmpeg")
    if found:
        out.append(found)
    out.append(r"C:\Program Files\FFmpeg\bin\ffmpeg.exe")
    return out


def ffmpeg() -> str:
    """取一个真实存在的 ffmpeg 可执行文件；找不到就明确报错，不静默降级。"""
    for cand in _ffmpeg_candidates():
        if Path(cand).is_file():
            return cand
    raise SystemExit("找不到 ffmpeg：设置 DSH_PET_FFMPEG，或把 ffmpeg 放进 PATH / 工作区 .tools/")


def encode_webm(frames, out: Path, *, fps: int = FPS, crf: int = 32, threads: int = 4) -> None:
    """把 RGBA 帧流编成 VP9-alpha webm。

    frames 是可迭代的 PIL Image（RGBA、CANVAS_W×CANVAS_H）；函数自己起 ffmpeg、
    逐帧写 stdin，避免几千张中间 PNG 落在磁盘上。

    Args:
        frames: 帧迭代器（长度决定时长）。
        out: 输出路径（父目录自动建）。
        fps: 帧率，官方素材为 24。
        crf: VP9 质量（越大越小越糊）；静态立绘动效 32 足够且体积小。
        threads: libvpx 线程数；Windows 上给 4 比较稳。
    """
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg(), "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{CANVAS_W}x{CANVAS_H}", "-r", str(fps), "-i", "-",
        "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", str(crf),
        "-auto-alt-ref", "0", "-row-mt", "1", "-threads", str(threads),
        "-metadata:s:v:0", "alpha_mode=1",
        str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    count = 0
    try:
        for im in frames:
            if im.mode != "RGBA" or im.size != (CANVAS_W, CANVAS_H):
                im = im.convert("RGBA").resize((CANVAS_W, CANVAS_H))
            proc.stdin.write(im.tobytes())
            count += 1
    except BrokenPipeError:
        pass
    finally:
        proc.stdin.close()
        code = proc.wait()
    if code != 0 or count == 0:
        raise SystemExit(f"ffmpeg 编码失败（exit={code}, frames={count}）：{out}")


def probe_webm(path: Path) -> dict[str, str]:
    """读回素材的编码信息，供生成后自检（宽高、alpha_mode、时长）。"""
    exe = Path(ffmpeg()).with_name("ffprobe.exe")
    r = subprocess.run(
        [str(exe), "-v", "error", "-show_streams", "-show_format", str(path)],
        capture_output=True, text=True, errors="replace",
    )
    info: dict[str, str] = {}
    for line in r.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            # ffprobe 把容器标签打成 TAG:ALPHA_MODE / TAG:ENCODER；归一到末段键名再查。
            info[k.strip().split(":")[-1]] = v.strip()
    return info


def main_guard() -> None:
    """生成脚本统一入口检查：工作区与素材目录都在位时才继续。"""
    for p in (REF, ASSETS, CANDY_FONT):
        if not p.exists():
            print(f"缺少输入：{p}", file=sys.stderr)
            raise SystemExit(1)
