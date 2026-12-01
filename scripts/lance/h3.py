"""MiniMax H3（ComfyUI）批量出片：上传关键帧、提交图生视频、下载 mp4。

只做「提交与取回」，不做抠像与编码——那一步在 `h3_post.py`。工作流与
`/history` 里那条成功测试同构：UNETLoader + CLIPLoader + VAELoader(video)
→ MiniMaxH3ImageToVideo(first/last frame) → SamplerCustomAdvanced
→ VAEDecode → CreateVideo(24fps) → SaveVideo(mp4)，音频不取。
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from common import REPO

HOST = "http://127.0.0.1:2455"
CLIENT_ID = "lance-h3"
RAW = REPO / "assets" / "h3" / "raw"
KEYFRAMES = REPO / "assets" / "h3" / "keyframes"

UNET = "minimax_h3_fl2va_pruned_int8_convrot.safetensors"
CLIP = "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"
VAE = "minimax_h3_video_vae_fp16.safetensors"


def upload_image(path: Path) -> str:
    """上传到 ComfyUI input/，返回 LoadImage 用的名字。"""
    boundary = "----lance" + uuid.uuid4().hex
    data = path.read_bytes()
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="image"; filename="{path.name}"\r\n'
        f"Content-Type: {mime}\r\n\r\n"
    ).encode() + data + (
        f"\r\n--{boundary}\r\n"
        'Content-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n'
        f"--{boundary}--\r\n"
    ).encode()
    req = urllib.request.Request(
        HOST + "/upload/image", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        info = json.load(r)
    name = info["name"]
    sub = info.get("subfolder") or ""
    return f"{sub}/{name}" if sub else name


def build_graph(prompt: str, *, width=640, height=384, length=90, steps=12, seed=1,
                first_frame: str | None = None, last_frame: str | None = None,
                prefix: str = "video/lance/clip") -> dict:
    """拼 H3 图生视频图（不含音频分支）。"""
    g: dict = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": UNET, "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": CLIP, "type": "minimax", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": VAE}},
        "10": {"class_type": "MiniMaxH3ImageToVideo", "inputs": {
            "clip": ["2", 0], "vae": ["3", 0], "prompt": prompt,
            "width": width, "height": height, "length": length}},
        "11": {"class_type": "BasicGuider", "inputs": {"model": ["1", 0], "conditioning": ["10", 0]}},
        "12": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "res_multistep"}},
        "13": {"class_type": "BasicScheduler", "inputs": {
            "model": ["1", 0], "scheduler": "simple", "steps": steps, "denoise": 1.0}},
        "14": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "15": {"class_type": "SamplerCustomAdvanced", "inputs": {
            "noise": ["14", 0], "guider": ["11", 0], "sampler": ["12", 0], "sigmas": ["13", 0],
            "latent_image": ["10", 1]}},
        "16": {"class_type": "VAEDecode", "inputs": {"samples": ["15", 0], "vae": ["3", 0]}},
        "17": {"class_type": "CreateVideo", "inputs": {"images": ["16", 0], "fps": 24.0}},
        "18": {"class_type": "SaveVideo", "inputs": {
            "video": ["17", 0], "filename_prefix": prefix, "format": "auto", "codec": "auto"}},
    }
    if first_frame:
        g["4"] = {"class_type": "LoadImage", "inputs": {"image": first_frame}}
        g["10"]["inputs"]["first_frame"] = ["4", 0]
    if last_frame:
        g["5"] = {"class_type": "LoadImage", "inputs": {"image": last_frame}}
        g["10"]["inputs"]["last_frame"] = ["5", 0]
    return g


def submit(graph: dict) -> str:
    body = json.dumps({"prompt": graph, "client_id": CLIENT_ID}).encode()
    req = urllib.request.Request(HOST + "/prompt", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        info = json.load(r)
    if "prompt_id" not in info:
        raise RuntimeError(f"提交失败：{info}")
    return info["prompt_id"]


def wait(prompt_id: str, timeout: float = 7200) -> dict:
    """轮询 history 直到完成；期间打印进度行，便于长时间批量跑。"""
    t0 = time.time()
    last = 0
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(HOST + "/history/" + prompt_id, timeout=60) as r:
                hist = json.load(r)
        except Exception:
            hist = {}
        item = hist.get(prompt_id)
        # 失败也会进 history，但 completed=false；只看 completed 会一直轮询到 timeout。
        if item and item.get("status", {}).get("status_str") == "error":
            raise RuntimeError("ComfyUI 执行失败：" + json.dumps(item.get("status"), ensure_ascii=False)[:800])
        if item and item.get("status", {}).get("completed"):
            return item
        if time.time() - last > 60:
            last = time.time()
            print(f"  … {time.time()-t0:.0f}s", flush=True)
        time.sleep(5)
    raise TimeoutError("等待生成超时：" + prompt_id)


def download(item: dict, out: Path) -> Path:
    """取 history 里第一个 mp4 并下载。"""
    for node in item.get("outputs", {}).values():
        for f in node.get("images", []) or []:
            if str(f.get("filename", "")).lower().endswith(".mp4"):
                q = urllib.parse.urlencode({
                    "filename": f["filename"], "subfolder": f.get("subfolder", ""),
                    "type": f.get("type", "output"),
                })
                out.parent.mkdir(parents=True, exist_ok=True)
                tmp = out.with_suffix(out.suffix + ".part")
                urllib.request.urlretrieve(HOST + "/view?" + q, tmp)
                tmp.replace(out)
                return out
    raise RuntimeError("history 里没有 mp4：" + json.dumps(item.get("outputs"), ensure_ascii=False)[:400])


def generate(prompt: str, out: Path, *, first: Path | None = None, last: Path | None = None,
             width=640, height=384, length=90, steps=12, seed=1, prefix="video/lance/clip") -> Path:
    """一次完整生成（含上传与下载）；out 已存在则直接复用。"""
    if out.exists() and out.stat().st_size > 0:
        print("skip", out.name, flush=True)
        return out
    kw: dict = {}
    if first is not None:
        kw["first_frame"] = upload_image(first)
    if last is not None:
        kw["last_frame"] = upload_image(last)
    graph = build_graph(prompt, width=width, height=height, length=length, steps=steps,
                        seed=seed, prefix=prefix, **kw)
    t0 = time.time()
    pid = submit(graph)
    print(f"queued {out.name} {pid} ({time.time()-t0:.0f}s)", flush=True)
    item = wait(pid)
    path = download(item, out)
    print(f"done {out.name} {time.time()-t0:.0f}s", flush=True)
    return path


def frame(src: Path, sec: float, out: Path) -> Path:
    """从 mp4 抽一帧（关键帧制作与检查用）。"""
    import subprocess
    from common import ffmpeg
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-ss", str(sec), "-i", str(src), "-frames:v", "1", str(out)], check=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="H3 单段生成（调试用；批量见 h3_batch.py）")
    ap.add_argument("prompt_file")
    ap.add_argument("out")
    ap.add_argument("--first")
    ap.add_argument("--last")
    ap.add_argument("--length", type=int, default=90)
    ap.add_argument("--steps", type=int, default=12)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    generate(
        Path(a.prompt_file).read_text(encoding="utf-8"), Path(a.out),
        first=Path(a.first) if a.first else None, last=Path(a.last) if a.last else None,
        length=a.length, steps=a.steps, seed=a.seed,
    )
