# dsh-pet 🐾 —— 兰斯（Lancet Dois）

<p align="center">
  <img alt="platform" src="https://img.shields.io/badge/platform-DeepSeek%20Harness%20Web%20%2F%20Desktop-8A2BE2">
  <img alt="assets" src="https://img.shields.io/badge/assets-50%20VP9--alpha%20clips-ff69b4">
  <a href="LICENSE"><img alt="license" src="https://img.shields.io/badge/license-MIT-orange"></a>
  <a href="https://github.com/PC2005-cloud/dsh-pet"><img alt="framework" src="https://img.shields.io/badge/framework-PC2005--cloud%2Fdsh--pet-5C6BC0"></a>
</p>

一只住在 [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) 里的小天马：待机呼吸、偶尔抖抖翅膀、偷偷看你、追蝴蝶、缩成一团、站着打盹……共 50 段透明动画可无缝衔接；还能跟随 DSH 会话事件切换工作状态动画、按档位播余额动画 + 头顶气泡、碎碎念与对话聊天、窗口失焦时弹系统通知。可多开同屏，能脱离浏览器住上**桌面**（透明置顶小窗），也能自己添加**全新宠物种类**（pet pack）。

角色是 **兰斯（Lancet Dois）**：一匹稍显女性化的雄性天马，白色微蓝的身体、天蓝色的鬃毛与眼睛，常披一件白大褂；文静、腼腆、怕生，被夸会脸红。人设与台词全部写在 `dsh-pet/assets/config.jsonc`，可以按自己的喜好改。

<p align="center">
  <img src="dsh-pet/assets/main-character.png" width="620" alt="兰斯三视图" title="兰斯三视图">
  <br>
  <img src="dsh-pet/assets/preview/待机呼吸休闲.gif" width="220" alt="待机呼吸休闲" title="待机呼吸休闲">
  <img src="dsh-pet/assets/preview/点击回应·害羞脸红.gif" width="220" alt="点击回应·害羞脸红" title="点击回应·害羞脸红">
  <img src="dsh-pet/assets/preview/追蝴蝶.gif" width="220" alt="追蝴蝶" title="追蝴蝶">
</p>

<p align="center">
  <img src="assets/preview-sheet.png" width="760" alt="兰斯桌宠素材预览" title="兰斯桌宠素材预览">
</p>

这不是一个普通插件，而是**完整的三件套项目**：

```
① 提示词（配方）    →  ② 素材生成链（引擎）  →  ③ 插件（成品）
AI 生成动画的配方     源视频 → 透明动画的管线    运行在 DSH 里的宠物
```

> **本版素材说明**：50 段动画由本地 ComfyUI 跑的 **MiniMax H3** 生成（绿幕视频 → 抠像 → VP9-alpha webm），
> 画风由一张「标准站姿」母版锁死，所有动作共用同一首帧，切换时不会跳风格。
> 完整管线在 `scripts/lance/h3_*.py`；`prompts/` 里的 10 秒动作提示词是同一套动作的文字配方。
> 没有视频生成工具时，`scripts/lance/clips.py` 还有一条静态立绘替代链可以兜底。

任何人 clone 本仓库，都可以**从零生成自己的桌面宠物**——换角色、换动作、换风格，全流程可复现。

---

## 快速开始（安装插件）

两种装法，任选一种：

- **图形化（桌面应用内）**：打开「插件管理」页，在安装框里填 `dsh-pet`，不用开终端。
- **命令行**：`dsh plugin --profile <profile> add dsh-pet`，`<profile>` 按你在用的界面填——`dsh web` 填 `web`，桌面应用（Electron 版）填 `desktop`。

**不想装 DSH？** Release 里提供 Windows x64 绿色包 `dsh-pet-win-x64.zip`，解压后双击 `dsh-pet.exe` 就能跑——那是独立模式，不依赖 DSH 环境。

装完**重开 DSH**（`dsh web` 用户则重启 `dsh web`）才生效——运行中的进程持有内存里的旧插件。宠物默认落在界面右上角。

前置要求、源码安装、独立模式的用法与打包、Electron 首次下载、装完会看到什么，见 **[INSTALL.md](INSTALL.md)**。

## 插件功能

只做桌宠本身，不碰 DSH 内核；能力就下面这些。

- **50 段动画资产**：待机、移动、点击回应、小动作、玩耍、小心思、余额、碎碎念、工作状态与睡觉，全部由透明视频动画驱动，按权重首尾相接，也可换成自己的素材。
- **多开与种类**：同时养多只，各自大小与位置；也能自定义宠物种类（pet pack），一类一套动画与素材。
- **三种运行形态**：DSH web 的浏览器 overlay、DSH 桌面应用的透明置顶窗、完全不依赖 DSH 的独立模式。
- **交互与物理**：点击回应、拖拽甩抛、双击弹弓、宠物互撞，同一套物理与 Q 弹挤压手感，参数可调。
- **手机与触屏**：触屏直接拖拽甩抛，与鼠标共用同一套物理与挤压手感；手机浏览器上还能倾斜手机改变重力方向、摇一摇把宠物甩出去、碰撞时震动反馈——三项可在设置页「移动端效果」里分别关闭。传感器只在 HTTPS 或 localhost 下可用（iOS 还需点一次授权），iOS 与桌面端没有振动 API，会自动跳过。
- **碎碎念与对话**：按周期自动说一句，也能随时聊；记忆持久化、可配图、可念出来。人设是兰斯本人，说话轻声细语。
- **语音（说与听）**：对话回复与手动碎碎念会念出来，音色、音量与总开关可配；按住对话窗的话筒说一句，录音转成文字直接填进输入框。
- **余额展示**：内置常见服务商的余额 / 额度查询，按剩余额度分档播动画并弹气泡；也可以登记自己的服务商。
- **天气与位置**：右键「查询天气」查一次当前城市与天气（按出口 IP 粗定位 + Open-Meteo，免 key、免配置），气泡里给气温、体感、湿度、风速和对应天气图标；这份环境也会作为背景交给对话。
- **工作状态联动**：跟随 DSH 会话状态切档位动画，并在头顶常驻一句话（六档台词都是兰斯的口吻）。
- **待办事项**：一句话加可选到期时间，清单挂在宠物头顶；越临近到期提醒越密，由宠物说出来。
- **睡觉**：右键「睡觉」让他站着打盹，点一下或右键「起来」叫醒；睡着时完全安静——随机动作、碎碎念、余额、待办与工作状态都不打扰，还会按周期说梦话；睡姿可用 `animations.sleep` 配多套。
- **系统通知**：任务完成或需要确认时弹系统通知——标题是会话名（取不到就用事件名），正文写明发生了什么（完成只留回复第一句、太短就顺延，批准/提问分别以「需要批准：」「待回答：」开头）；点一下回到对应会话。
- **右键菜单**：换动画、开聊、回到原位、打开 DSH / 网站、重载配置。
- **其他**：点击音效、系统托盘与每只宠物的显示位置。

> 「吃白饭」玩法需要 `animations.baifan` 里恰好 5 段专门动画；本版兰斯没有配这一项，
> 所以右键菜单里不会出现这个玩法，其余功能不受影响。

各项能力的详细说明见 **[FEATURES.md](FEATURES.md)**；配置（大小 / 位置 / 多开 / 物理 / 模型 / 人设 / 宠物种类）见 **[CONFIG.md](CONFIG.md)**。

## 🔌 对外接口（供其他插件调用）

桌宠不只自己玩，也**对外开放两条调用通道**，让别的插件或脚本能驱动它、读它的状态。

- **能做什么**：让它说一句指定的话、播一段指定动画、与它对话；读它当前说的话、工作状态、系统通知、余额，以及所在城市与当前天气
- **为什么开放**：桌宠不该只是个摆设——比如一个「女仆」插件巡检验完想说句话，就能让桌宠当它的「实体」开口；也方便任何人基于它做二次开发
- **通道一 · HTTP**：挂在 DSH 自己的 Web 服务上（前缀 `/dsh-pet-7340`，只监听本机、无鉴权），跨进程、脚本可直接调。动作类接口只回 `{ok}`，数据统一从 `GET /state` 读
- **通道二 · Cordis 服务**：客户端半侧在 DSH web 页面内注册，同页客户端插件用 `ctx.get('petApi7340')` 直接取，零网络、零端口；只在该页面实例内有效，方法与返回见 [`CORDIS.md`](CORDIS.md)

相关文件（HTTP 与 Cordis 各一套）：

- [`API.md`](API.md) —— HTTP 接口一览（每个接口一句话，功能预览）
- [`openapi.yaml`](openapi.yaml) —— 完整契约（OpenAPI 3.1，可直接导入 Swagger UI / Postman）
- [`CORDIS-API.md`](CORDIS-API.md) —— Cordis 服务一览（每个成员一句话，功能预览）
- [`CORDIS.md`](CORDIS.md) —— 对外 Cordis 服务（客户端半侧，页面内 `ctx.get('petApi7340')`，不走网络）
- [`tools/api-tester.html`](tools/api-tester.html) —— HTTP 侧示例：桌宠控制台，扮演第三方消费方，可直观试用（`node tools/api-tester.cjs` 启动）
- [`tools/cordis-probe`](tools/cordis-probe/README.md) —— Cordis 侧示例：扮演同页客户端插件，用 `ctx.get()` 消费服务

## 兼容性

- **操作系统**：Windows / Linux / macOS 三端均可运行——浏览器 overlay 与桌面模式（Electron 透明置顶窗）行为完全一致；Electron 按平台自动探测/下载（`electron.exe` / `Electron.app` / linux 单文件），无需手动安装
- **无头 / 无桌面环境**：支持 Linux headless 等无图形会话——桌面模式自动检测显示环境（Linux 无 `DISPLAY` / `WAYLAND_DISPLAY` 时判定无显示、跳过桌面窗口，仅日志告警），浏览器 overlay 不受影响
- **浏览器**：浏览器 overlay 兼容 **Chromium 内核（Chrome / Edge 等）与 Firefox**——透明动画依赖 VP9-Alpha webm，三者均已实测透明确认；**不支持 Safari**（macOS 不认 webm alpha，透明渲染为黑底）——macOS 用 `.mov` 素材（GitHub Release `assets-mov`），下载放入即可（见「②.5 Safari/HEVC 兼容素材」）
- **多显示器**：支持多屏环境——跨屏漫游/抛掷以各屏工作区为界，异构缩放（各屏 DPI 不同）、任务栏条带、屏幕之间空洞均正确判定（横屏 / 竖屏 / 上下叠放皆可）；设置页「锁定在当前屏幕」可让宠物（抛掷与漫游）只在当前所在那块屏内活动

## 效果预览

全部动画（640×360，插件实际播放用的资源）——GIF 预览存放于仓库 `dsh-pet/assets/preview/`（文件名与动画名一致），完整透明视频见 `dsh-pet/assets/webm/`（VP9-alpha，唯一发布格式）。50 段预览按分类列在下面：

**待机 / 转向 / 拖拽**

<p>
  <img src="dsh-pet/assets/preview/待机呼吸休闲.gif" width="160" alt="待机呼吸休闲" title="待机呼吸休闲">
  <img src="dsh-pet/assets/preview/待机垂眸.gif" width="160" alt="待机垂眸" title="待机垂眸">
  <img src="dsh-pet/assets/preview/待机浮空.gif" width="160" alt="待机浮空" title="待机浮空">
  <img src="dsh-pet/assets/preview/待机·偷溜泡温泉.gif" width="160" alt="待机·偷溜泡温泉" title="待机·偷溜泡温泉">
  <img src="dsh-pet/assets/preview/待机·吃巧克力蛋糕.gif" width="160" alt="待机·吃巧克力蛋糕" title="待机·吃巧克力蛋糕">
  <img src="dsh-pet/assets/preview/待机·喝热可可.gif" width="160" alt="待机·喝热可可" title="待机·喝热可可">
  <img src="dsh-pet/assets/preview/待机·看雪.gif" width="160" alt="待机·看雪" title="待机·看雪">
  <img src="dsh-pet/assets/preview/转身回眸.gif" width="160" alt="转身回眸" title="转身回眸">
  <img src="dsh-pet/assets/preview/被拎起悬空.gif" width="160" alt="被拎起悬空" title="被拎起悬空">
</p>

**点击回应**

<p>
  <img src="dsh-pet/assets/preview/点击回应·害羞脸红.gif" width="160" alt="点击回应·害羞脸红" title="点击回应·害羞脸红">
  <img src="dsh-pet/assets/preview/点击回应·受惊抖翅.gif" width="160" alt="点击回应·受惊抖翅" title="点击回应·受惊抖翅">
  <img src="dsh-pet/assets/preview/点击回应·小声应答.gif" width="160" alt="点击回应·小声应答" title="点击回应·小声应答">
  <img src="dsh-pet/assets/preview/点击回应·开心拍拍.gif" width="160" alt="点击回应·开心拍拍" title="点击回应·开心拍拍">
</p>

**移动**

<p>
  <img src="dsh-pet/assets/preview/轻飘飘滑行.gif" width="160" alt="轻飘飘滑行" title="轻飘飘滑行">
  <img src="dsh-pet/assets/preview/急急小跑.gif" width="160" alt="急急小跑" title="急急小跑">
</p>

**小动作**

<p>
  <img src="dsh-pet/assets/preview/打哈欠.gif" width="160" alt="打哈欠" title="打哈欠">
  <img src="dsh-pet/assets/preview/伸懒腰.gif" width="160" alt="伸懒腰" title="伸懒腰">
  <img src="dsh-pet/assets/preview/整理白大褂.gif" width="160" alt="整理白大褂" title="整理白大褂">
  <img src="dsh-pet/assets/preview/抖抖翅膀.gif" width="160" alt="抖抖翅膀" title="抖抖翅膀">
  <img src="dsh-pet/assets/preview/偷偷看你.gif" width="160" alt="偷偷看你" title="偷偷看你">
  <img src="dsh-pet/assets/preview/被吓一跳.gif" width="160" alt="被吓一跳" title="被吓一跳">
  <img src="dsh-pet/assets/preview/打瞌睡.gif" width="160" alt="打瞌睡" title="打瞌睡">
  <img src="dsh-pet/assets/preview/甩甩尾巴.gif" width="160" alt="甩甩尾巴" title="甩甩尾巴">
</p>

**玩耍**

<p>
  <img src="dsh-pet/assets/preview/追蝴蝶.gif" width="160" alt="追蝴蝶" title="追蝴蝶">
  <img src="dsh-pet/assets/preview/吹蒲公英.gif" width="160" alt="吹蒲公英" title="吹蒲公英">
  <img src="dsh-pet/assets/preview/数星星.gif" width="160" alt="数星星" title="数星星">
  <img src="dsh-pet/assets/preview/用翅膀比心.gif" width="160" alt="用翅膀比心" title="用翅膀比心">
  <img src="dsh-pet/assets/preview/原地转圈.gif" width="160" alt="原地转圈" title="原地转圈">
</p>

**小心思**

<p>
  <img src="dsh-pet/assets/preview/害羞绞蹄.gif" width="160" alt="害羞绞蹄" title="害羞绞蹄">
  <img src="dsh-pet/assets/preview/想爸爸了.gif" width="160" alt="想爸爸了" title="想爸爸了">
  <img src="dsh-pet/assets/preview/缩成一团.gif" width="160" alt="缩成一团" title="缩成一团">
  <img src="dsh-pet/assets/preview/轻轻叹气.gif" width="160" alt="轻轻叹气" title="轻轻叹气">
</p>

**余额**（按余额已用百分比分档，满格 → 告急 → 耗尽）

<p>
  <img src="dsh-pet/assets/preview/余额·宽裕.gif" width="160" alt="余额·宽裕" title="余额·宽裕">
  <img src="dsh-pet/assets/preview/余额·安稳.gif" width="160" alt="余额·安稳" title="余额·安稳">
  <img src="dsh-pet/assets/preview/余额·平常.gif" width="160" alt="余额·平常" title="余额·平常">
  <img src="dsh-pet/assets/preview/余额·皱眉.gif" width="160" alt="余额·皱眉" title="余额·皱眉">
  <img src="dsh-pet/assets/preview/余额·紧张.gif" width="160" alt="余额·紧张" title="余额·紧张">
  <img src="dsh-pet/assets/preview/余额·告罄.gif" width="160" alt="余额·告罄" title="余额·告罄">
</p>

**碎碎念 / 工作状态**（工作状态跟随 DSH 会话事件，六档：思考 / 工作 / 整理 / 等待 / 成功 / 出错）

<p>
  <img src="dsh-pet/assets/preview/碎碎念·低头嘟囔.gif" width="160" alt="碎碎念·低头嘟囔" title="碎碎念·低头嘟囔">
  <img src="dsh-pet/assets/preview/碎碎念·偷偷抬眼.gif" width="160" alt="碎碎念·偷偷抬眼" title="碎碎念·偷偷抬眼">
  <img src="dsh-pet/assets/preview/碎碎念·甩尾.gif" width="160" alt="碎碎念·甩尾" title="碎碎念·甩尾">
  <img src="dsh-pet/assets/preview/工作状态·思考.gif" width="160" alt="工作状态·思考" title="工作状态·思考">
  <img src="dsh-pet/assets/preview/工作状态·忙碌.gif" width="160" alt="工作状态·忙碌" title="工作状态·忙碌">
  <img src="dsh-pet/assets/preview/工作状态·整理.gif" width="160" alt="工作状态·整理" title="工作状态·整理">
  <img src="dsh-pet/assets/preview/工作状态·等待.gif" width="160" alt="工作状态·等待" title="工作状态·等待">
  <img src="dsh-pet/assets/preview/工作状态·完成.gif" width="160" alt="工作状态·完成" title="工作状态·完成">
  <img src="dsh-pet/assets/preview/工作状态·出错.gif" width="160" alt="工作状态·出错" title="工作状态·出错">
</p>

**睡觉**（右键「睡觉」或鼠标停上去按 `S`；睡着时点一下叫醒）

<p>
  <img src="dsh-pet/assets/preview/睡觉·入睡.gif" width="160" alt="睡觉·入睡" title="睡觉·入睡">
  <img src="dsh-pet/assets/preview/睡觉·呼吸.gif" width="160" alt="睡觉·呼吸" title="睡觉·呼吸">
  <img src="dsh-pet/assets/preview/睡觉·醒来.gif" width="160" alt="睡觉·醒来" title="睡觉·醒来">
</p>

> 注：动画为透明背景；GIF 预览中透明部分显示为页面底色，实际 webm 播放为透明。
> 以上都是 MiniMax H3 生成的正式素材（绿幕 → 抠像 → VP9-alpha）；GIF 由 `scripts/lance/gifs.py` 从 webm 重出。

## 角色设定（兰斯）

| 项 | 内容 |
| --- | --- |
| 名字 | Lancet Dois；昵称 Lance / 兰斯；PD 唤他「兰儿」「小天马」 |
| 种族 | 天马（雄性，稍显女性化） |
| 外观 | 略带蓝的白色身体（`#E1F5F5`）、天蓝色鬃毛/尾巴/眼睛（`#00AFF5`）；可爱标志是一卷空白的小卷轴 |
| 常服 | 白色白大褂（翻领、宽翻袖口、腰部束带、两粒扣） |
| 性格 | 文静、腼腆、怕生、容易害羞；说话轻声细语、短句 |
| 家人 | 养父 Dr. Picsell Dois（PD），他叫「爸爸」 |

文本里他不会说自己有「手」——只有蹄子和翅膀；用翅膀比心、拢住、扇风是被允许的。
人设（`whisperPrompt`）、入睡/醒来/拒绝台词、工作状态台词与表情包描述都在 `dsh-pet/assets/config.jsonc`，
想换口吻直接改那里，不用碰代码。

## 从零生成你自己的宠物

两条素材路线，按工具条件选：

- **有视频生成工具（推荐，正式素材）**：AI 提示词 → 绿幕视频 → 透明动画 → 插件。步骤见 **[MAKE-YOUR-OWN-PET.md](MAKE-YOUR-OWN-PET.md)**（提示词配方、素材链、Safari 兼容、发布）。
- **暂时没有视频生成工具（本仓库现状）**：静态立绘 + 程序化轻动效。见 `scripts/lance/` ——
  `clips.py` 逐帧合成并编码 VP9-alpha webm，`stills.py` 出 logo / 通知图标 / 表情包 / 角色参考图，
  `gifs.py` 出 README 预览。立绘、动作函数与贴纸都在 `art.py` 里，换角色只要换立绘与动作表；
  以后有了正式视频，同名覆盖 `assets/webm/*.webm` 即可，配置与代码都不用动。

## 项目结构

只列代码与发布相关目录；素材链的 video / step / pr 见 [MAKE-YOUR-OWN-PET.md](MAKE-YOUR-OWN-PET.md) 的 ② 章节（gitignore 的本地目录不列）：

```
├── README.md  INSTALL.md  FEATURES.md  MAKE-YOUR-OWN-PET.md  CONFIG.md  API.md  CORDIS.md  openapi.yaml   # 说明 / 安装 / 功能详解 / 宠物制作指南 / 配置 / HTTP 接口 / Cordis 服务 / OpenAPI 规范
├── prompts/           # ① 动画生成提示词配方（角色设定 + 绿幕规范 + 按秒分解，50 段与素材同名）
├── assets/            # 仓库展示用截图
├── scripts/lance/     # 素材生成：H3 出片管线（h3_*.py）+ 静态立绘替代链（clips.py 等）
├── tools/             # 开发工具：API 调试页、cordis-probe mock 服务商、DPI 探针
├── .github/workflows/ # CI：Safari/HEVC 转码流水线（macOS runner，手动触发 → 发布 assets-mov Release）
├── dsh-pet/           # ③ 插件（可独立 npm 发布）
│   ├── src/
│   │   ├── host/       # 宿主半侧：配置 / 路由 / 余额 / 工作状态
│   │   ├── client/     # 浏览器半侧：宠物渲染 / 动画链 / 设置页
│   │   ├── shared/     # 双端共用纯逻辑（物理 / 菜单 / 取数）
│   │   └── standalone/ # 独立模式 CLI（不依赖 DSH 直接跑桌宠）
│   ├── lib/            # 构建产物（npm run build 生成，不入库）
│   ├── runtime/        # 桌面模式运行壳（Electron 透明窗）
│   ├── assets/         # webm 动画 / preview GIF / 字体 / 图标 / config.jsonc 默认配置
│   └── scripts/        # 构建、发布与开发脚本
└── LICENSE             # MIT
```

## 相关项目

- **[aipets](https://github.com/kallen-noelle/aipets)** —— Windows 11 桌面宠物，五个角色可多开，透明置顶、点击穿透、甩动带惯性。特色在**动作由大模型决定**：每轮对话后模型结合时间、天气、电量与好感度挑动作，无人说话时还能排出接近一整天的编排，模型不可用时回退内置规则。聊天接任意 OpenAI 兼容接口，带长期记忆、贴纸、画图与工具调用（联网搜索 / Home Assistant / MCP），支持语音朗读与语音输入；同一套代码既有单文件 `aipets.exe` 桌面版，也有浏览器里的整页舞台版。

## 💬 反馈

- **插件本身的 bug**（动画链、物理、设置页、接口）：到上游仓库 [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet) 提 issue，附插件版本、`dsh` 版本、系统与复现步骤。
- **兰斯相关的设定、台词、素材**：这是本仓库自己的角色改版，直接改 `dsh-pet/assets/config.jsonc`（人设/台词/表情包）或 `scripts/lance/`（素材），不必等上游。
- 本仓库是**个人二创改版**，不跟随上游的发版节奏；上游更新了插件代码时，合并 `src/` 即可，素材与人设都在 `assets/` 与 `scripts/lance/`，互不冲突。

## 许可

- **代码**：MIT（沿用上游 dsh-pet）。
- **角色「兰斯（Lancet Dois）」与相关立绘**：由本仓库所有者提供的原创角色，版权归其所有；在公开渠道使用、分发或二次创作前请先取得作者许可。
- **上游致谢（必须保留）**：本项目的插件框架、「提示词 → 绿幕视频 → 透明动画 → 插件」的素材链与文档结构来自 [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet)。按其[二创约定](https://github.com/PC2005-cloud/dsh-pet)，基于本框架的衍生 / 改版 / 换皮作品在公开渠道上须附上原作者地址。
- **上游形象说明**：上游原宠物形象为社区二创的 DeepSeek「大肥鱼」（鲸鱼娘），非 DeepSeek 官方形象，遵循 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)；本仓库已把该形象的全部素材（webm / 表情包 / 通知图标 / 预览 GIF）换成兰斯，仅保留其框架代码与文档结构。
