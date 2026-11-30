# 兰斯桌宠素材生成器

素材有两条链，**默认走 H3**：

1. **MiniMax H3（正式素材，当前仓库里的 46 段就是这条链出的）**：ComfyUI 本地出绿幕视频 →
   抠像 → 640×360 VP9-alpha webm。风格由一张「标准站姿」母版锁死，所有动作共用同一首帧。
2. **静态立绘替代链（fallback）**：没有视频生成工具时，用 `Reference/` 立绘 + 程序化轻动效合成。

## H3 链（ComfyUI）

前置：ComfyUI 跑在 `127.0.0.1:2455`，装好 `minimax_h3_fl2va_pruned_int8_convrot` /
`qwen3vl_32b_minimax_h3_nvfp4_awq` / `minimax_h3_video_vae_fp16`；Python 3 + Pillow + numpy + ffmpeg。

```sh
cd scripts/lance
python h3_batch.py keyframes     # 4 张关键帧：stand / home / sleep / drag（约 8 分钟）
python h3_batch.py clips         # 46 段 mp4 → assets/h3/raw/（可断点续跑）
python h3_batch.py post          # mp4 → 抠像 → assets/webm/*.webm
python h3_batch.py all           # 三步一起
python h3_batch.py clips --only 待机   # 只补某几段；--force 重出
```

**画风一致的关键**（`h3.py` / `h3_batch.py`）：

- `stand.png` 由参考立绘经 H3 转译一次得到；`home` / `sleep` / `drag` 再由 `stand` 派生。
- 46 段动作全部 `first_frame=last_frame=<关键帧>`：首尾同帧既保证循环无缝，也让每个动作的第一帧
  与其它动作完全一致（插件切换动画时不会跳画风）。
- 生成参数：640×384、24fps、12 步、`res_multistep` + `simple`、不带音频；帧数按 17k+5 取
  73（3.0s）/ 90（3.8s）/ 107（4.5s）。
- 动作提示词刻意只做「头、身体、翅膀、明暗」这类小动作：H3 对四足角色的抬蹄/抓握很容易把形体拉坏，
  所以换装、整理等动作都改成魔法光点或目光示意（见 `h3_clips.py`）。

**后期**（`h3_post.py`）：

- 按 `G - max(R,B)` 做软阈值抠像，alpha 收边 0.15、G 压到 max(R,B)+2，去掉视频压缩留下的绿边。
- 所有片段共用 `stand.png` 算出的缩放与落点：人物高 285px、脚底 y=330、水平居中。
- 编码 VP9-alpha（`alpha_mode=1`），与插件原有素材同规格。

> 居家装：四足角色画「三角内裤」会被模型画成裸体，故正式素材改为**宽松的蓝白条纹毛衣 + 长筒袜**，
> 既保留角色设定里的条纹元素，也避免不合适的画面；`config.jsonc` 的人设与表情包描述已同步。

## 静态立绘替代链（fallback）

本地视频生成工具没就绪时的兜底：把 `Reference/` 里的透明立绘按固定构图逐帧合成、再编码成同规格
webm。脚本如下，产物同样落 `dsh-pet/assets/webm/`，与正式素材同名可互相覆盖。

## 依赖

- Python 3.10+、`Pillow`、`numpy`
- ffmpeg（找的顺序：`DSH_PET_FFMPEG` 环境变量 → `dsh-pet-lance/.tools/ffmpeg*/bin/ffmpeg.exe` → `PATH` → `C:\Program Files\FFmpeg\bin\ffmpeg.exe`）
- 输入：工作区同级目录 `Reference/` 里的立绘（脚本按文件名引用），字体用 `dsh-pet/assets/fonts/上首软糖体.ttf`

## 用法（本目录下执行）

```sh
python clips.py                 # 静态链：全量生成 assets/webm/*.webm，已存在则跳过
python clips.py --force         # 全部重出
python clips.py --only 待机     # 只重出名字含「待机」的片段
python clips.py --sheet x.png   # 只出接触表（每段取中间帧拼一张），检查构图/大小
python stills.py                # logo.png / notify-*.png ×6 / memes ×11 / main-character.png
python stills.py --only memes   # 只出某一类
python gifs.py                  # README 预览 GIF → assets/preview/（--force 重出）
```

## 文件职责

| 文件 | 职责 |
| --- | --- |
| `h3.py` | ComfyUI 客户端：上传关键帧、拼 H3 工作流、提交/轮询/下载 mp4 |
| `h3_clips.py` | **H3 片段表**：46 段的帧数、首尾关键帧与动作提示词；`STYLE` 是共用画风描述 |
| `h3_batch.py` | H3 批处理：关键帧 → 出片 → 后期，断点续跑 |
| `h3_post.py` | 绿幕 mp4 → 抠像 → 统一构图 → VP9-alpha webm |
| `common.py` | 路径、ffmpeg 探测、RGBA 帧流 → VP9-alpha 编码、编码后自检 |
| `art.py` | 静态链：立绘加载与构图、动作曲线、头顶贴纸、片段数据结构 `Clip` |
| `clips.py` | 静态链片段表 |
| `stills.py` | 静态素材：插件图标、6 张系统通知图标、11 张表情包、角色三视图参考图 |
| `gifs.py` | webm → 浅底 GIF（README 展示用，不进 npm 包） |

## 规格（两条链共用，别改）

- 画布 640×360、24fps，人物脚底贴 `y=330`、人物高 `285px`、水平居中；
- 输出 `-c:v libvpx-vp9 -pix_fmt yuva420p`，写 `alpha_mode=1`（浏览器与桌面模式都按 VP9-alpha 播）；
- 名字即文件名，必须与 `dsh-pet/assets/config.jsonc` 的动画池逐字一致（`待机呼吸休闲.webm` 是播放链起点，别删）。

## 换角色 / 加动作

**H3 链**：换角色时把新立绘放进 `Reference/`，改 `h3_batch.build_stand_ref()` 的文件名；
动作在 `h3_clips.CLIPS` 里加一条（名字、帧数、首/尾关键帧、动作描述），跑
`python h3_batch.py clips --only 新名字` 再 `python h3_batch.py post --only 新名字`，
最后到 `config.jsonc` 的动画池里加上这个名字。`home` / `sleep` / `drag` 关键帧由 `h3_batch.py keyframes` 派生。

**静态链**：新立绘放进 `Reference/`，在 `art.py` 的 `SPRITES` 里登记「短名 → (文件名, 是否水平翻转)」，
在 `clips.py` 的 `CLIPS` 里加一段（选立绘、曲线、贴纸、明暗），跑 `python clips.py --only 新名字`。

表情包两条链共用：在 `stills.py` 的 `MEMES` 里加「键 → (台词, 头像来源)」，跑 `stills.py --only memes`，
再在 `config.jsonc` 的 `memes` 里加同名键与描述。

## 已知边界

- H3 对四足角色的抬蹄、抓握、脱衣这类动作容易把形体拉坏，提示词刻意只做头/身体/翅膀/光点的小动作；
  换装用「光点显形」代替真的脱衣服。
- 居家装做成条纹毛衣而不是三角内裤：模型会把四足角色的内裤画成裸体，毛衣既保留条纹元素也足够得体。
- 睡觉是「站着打盹」（马可以站着睡）：靠低头、闭眼、明暗与 z 表现，不做躺卧。
- 静态链只有轻动效（呼吸、摇摆、悬空、抖翅、缩团、明暗、贴纸），没有骨骼动作。
