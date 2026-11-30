# 兰斯桌宠素材生成器（静态立绘替代链）

本地视频生成工具（MiniMax H3）还没部署，所以兰斯版的 49 段动画不是「绿幕视频 → 透明动画」，
而是**把 `Reference/` 里的透明立绘按固定构图逐帧合成、再编码成同规格 VP9-alpha webm**。
正式素材上线后，用同名 webm 覆盖 `dsh-pet/assets/webm/` 即可无缝替换，配置与代码都不用动。

## 依赖

- Python 3.10+、`Pillow`、`numpy`
- ffmpeg（找的顺序：`DSH_PET_FFMPEG` 环境变量 → `dsh-pet-lance/.tools/ffmpeg*/bin/ffmpeg.exe` → `PATH` → `C:\Program Files\FFmpeg\bin\ffmpeg.exe`）
- 输入：工作区同级目录 `Reference/` 里的立绘（脚本按文件名引用），字体用 `dsh-pet/assets/fonts/上首软糖体.ttf`

## 用法

在**本目录**下执行（`common.py` / `art.py` 按当前目录 import）：

```sh
python clips.py                 # 全量生成 assets/webm/*.webm，已存在则跳过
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
| `common.py` | 路径、ffmpeg 探测、RGBA 帧流 → VP9-alpha 编码、编码后自检 |
| `art.py` | 立绘加载与构图、动作曲线（呼吸/摇摆/悬空/抖翅/缩团/淡入淡出…）、头顶贴纸（z、心、汗、星光、蝴蝶、蒲公英、金币）、片段数据结构 `Clip` |
| `clips.py` | **片段表**：49 段的「立绘 + 曲线 + 贴纸 + 时长」，与 `assets/config.jsonc` 的动画池一一对应 |
| `stills.py` | 静态素材：插件图标、6 张系统通知图标、11 张表情包、角色三视图参考图 |
| `gifs.py` | webm → 浅底 GIF（README 展示用，不进 npm 包） |

## 规格（与正式素材一致，别改）

- 画布 640×360、24fps，人物脚底贴 `y=330`、人物高 `285px`、水平居中；
- 输出 `-c:v libvpx-vp9 -pix_fmt yuva420p`，写 `alpha_mode=1`（浏览器与桌面模式都按 VP9-alpha 播）；
- 名字即文件名，必须与 `dsh-pet/assets/config.jsonc` 的动画池逐字一致（`待机呼吸休闲.webm` 是播放链起点，别删）。

## 换角色 / 加动作

1. 新立绘（透明 PNG）放进 `Reference/`，在 `art.py` 的 `SPRITES` 里登记「短名 → (文件名, 是否水平翻转)」；
   翻转是为了让所有立绘统一朝左，播放端再按 `facing` 做镜像。
2. 在 `clips.py` 的 `CLIPS` 里加一段：选立绘、选曲线（`MOTIONS` 的键）、可选贴纸与明暗。
3. 跑 `python clips.py --only 新名字`，再到 `config.jsonc` 的对应动画池里加上这个名字。
4. 表情包：在 `stills.py` 的 `MEMES` 里加「键 → (台词, 头像来源)」，跑 `stills.py --only memes`，
   同时在 `config.jsonc` 的 `memes` 里加同名键与描述。

## 已知边界

- 只有轻动效：呼吸、摇摆、悬空、抖翅、缩团、明暗、贴纸；没有抬蹄、张嘴、眨眼等骨骼动作。
- 侧身立绘本身是「四蹄悬空」的姿态，用在移动/悬空/抖翅这类动作上是合理的（天马），
  站立类动作都改用三分之四视角的站立稿。
- 睡觉是「站着打盹」（马可以站着睡）：靠低头、闭眼、明暗与 z 表现，不做躺卧。
