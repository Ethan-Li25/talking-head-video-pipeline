# 口播视频流水线（可复现、无 GUI 剪辑）

> 个人作品 · 李晨泽｜AI 应用 / 解决方案工程师｜[GitHub @Ethan-Li25](https://github.com/Ethan-Li25)
> 一条本地口播原片 → 带版式 / 逐字字幕 / 图形素材 / 互动音效的竖版成品，全程脚本化。

**技术栈**：Python 3.10+ · faster-whisper（ASR）· HyperFrames 0.10.1（HTML/CSS/GSAP → 逐帧渲染）· FFmpeg 6 · numpy 程序化音效

**可核对的量**：11 个可执行脚本 · 5 层结构（语音/画面/动效/音效/图形）· 3 种输入模式 · 5 道质量门 · 输出 1080×1920 / −14 LUFS / TP ≤ −1.2 dBTP · 36 条踩坑记录

**为什么做**：口播剪辑是重复劳动且不可复现；把「规则外置到 config.json + 质量门」后，换素材不用改代码。

---
把**一条本地口播原片**变成**带窗口版式 / 逐字字幕 / 图形素材 / 互动音效的成品竖版视频**，
全程脚本化、可复现、不依赖 GUI 剪辑软件。

本技能不做数字人、不做抠像。原片被「窗口化」放进设计好的版式里，前景后景靠 z-index 分层。

---

## 1. 十分钟装好

### 1.1 前置依赖（必须手动装一次）

| 依赖 | 版本 | 装法 |
|---|---|---|
| Python | ≥ 3.10 | https://www.python.org （Windows 装时勾 Add to PATH） |
| Node.js | **≥ 22.19** | https://nodejs.org 选 LTS；低版本 hyperframes 会直接报错 |
| FFmpeg | ≥ 6.0 | Win：`winget install Gyan.FFmpeg` / mac：`brew install ffmpeg` / Linux：`apt install ffmpeg` |

> 装完在终端敲 `python -V`、`node -v`、`ffmpeg -version` 都能出版本号再往下走。

### 1.2 一键装环境

```bash
cd <技能目录>            # 例如 ~/.workbuddy/skills/koubo-video-pipeline
python scripts/install.py
```

它会做四件事：

1. **体检** —— Python / Node / FFmpeg / 中文字体逐项检查，缺哪项给该平台的装法
2. **装 Python 包** —— `numpy`（音效合成必需）、`faster-whisper`（自动转写必需）
3. **装共享运行时** —— 在 `<技能目录>/runtime/` 装 `hyperframes@0.10.1` + `gsap@3.12.5`，
   **只装一次，所有工程共用**（约 124MB，首次约 30s）
4. **自检** —— 再跑一遍体检，全绿才叫装好

常用参数：

```bash
python scripts/install.py --check     # 只体检，不动任何东西
python scripts/install.py --no-asr    # 不装 faster-whisper（只用模式 C：自带时间码文案）
python scripts/install.py --force      # 强制重装运行时
```

> 网络慢就先设镜像：`npm config set registry https://registry.npmmirror.com`
> 内网/代理环境若 `npm install` 卡住，先确认 `npm config get proxy`。

### 1.3 装完的目录长这样

```
koubo-video-pipeline/
├── SKILL.md              ← 给 AI 看的执行手册（流程 / 质量门 / 边界）
├── README.md             ← 本文件（给人看的安装与用法）
├── scripts/              ← 11 个可执行脚本（见第 4 节）
├── assets/               ← 模板、默认配置、风格预设、示例素材库
├── references/           ← 规则文档（唯一权威：rules.md）
└── runtime/              ← install.py 生成的共享运行时（可删，删了重跑 install.py）
```

`runtime/` 不进分发包，换机器重跑 `install.py` 即可重建。

---

## 2. 快速开始（有文案 / 无文案都能跑）

### 模式 A：只有原片，文案让机器听

```bash
cd <技能目录>
python scripts/init_project.py 我的视频 --video "/path/to/原片.mp4"
cd 我的视频
python ../scripts/transcribe.py          # ASR → data/asr.json + data/captions.json
python ../scripts/plan_cut.py            # 剪掉静音/口误 → data/cut_plan.json
python ../scripts/make_captions.py       # 字幕断行 → data/captions.json
python ../scripts/make_sfx.py            # 合成 6 个音效 → proj/sfx/
python ../scripts/build_html.py          # 装配 proj/index.html
python ../scripts/render.py              # 渲染 + 响度归一化 → out/final.mp4
python ../scripts/export.py              # 命名归档 + 平台元数据 → deliver/ publish/
```

### 模式 B：原片 + 作者自己写的文案（推荐，准确率最高）

```bash
python ../scripts/transcribe.py --script 文案.txt
```

时间用机器对齐的，文字用你写的。ASR 常错的同音词（行业术语、品牌名）不用再手改。

### 模式 C：原片 + 带时间码的文案

```bash
python ../scripts/transcribe.py --script 文案.txt --timed
```

已有 `[mm:ss]` 时间码时直接采信，不做 ASR。**不需要装 faster-whisper。**

> 三种模式的区别与时码对齐算法见 `references/input-modes.md`。

---

## 3. 出片前必须改的三处

跑 `init_project.py` 之后，工程里的 `config.json` 是**默认值**，这三处不改，出片一定是错的：

| 位置 | 改什么 | 不改的后果 |
|---|---|---|
| `cover.*` | 标题 / 副标题 / 品牌条 / 取帧时间点 | 封面全是占位文字 |
| `layout.scenes[].label` | 章节名（开场/方法/收尾…） | 左上角章节标签文字对不上内容 |
| `proj/scripts/template.tpl` 的 `CONTENT` 区块 | 要点列表 / 侧栏清单 / 强调贴片 | 屏幕上写着"要点一（改写）" |

`layout.scenes[].t` 默认是**占总时长的比例**（`scene_time_mode: "ratio"`），
换素材不用改；要精确到秒就设 `"scene_time_mode": "abs"`，`t` 填成片绝对秒数。

### 想加图形素材（可选）

默认关闭（`graphics.enabled: false`）。开启要两步：

1. `scripts/assets-library.html` 里改/加素材（内联 SVG，单元是 `<div class="fx" id="...">`）
2. `config.json` 填出场时间：

```json
"graphics": {
  "enabled": true,
  "items": [
    { "id": "fx-ring", "in": 0.13, "out": 0.24, "mode": "ratio" },
    { "id": "fx-icon", "in": 12.4, "out": 18.0, "mode": "abs" },
    { "id": "fx-emoji", "remove": true }
  ]
}
```

素材内部动效不用写 JS，加属性就生效：

| 属性 / 类 | 效果 | 前提 |
|---|---|---|
| `data-arc="0.62"` | 环形按比例描绘 | `stroke-dasharray` = 周长 |
| `data-fill="0.48"` | 条形/电池从左侧生长 | 自动设 transform-origin |
| `data-draw` | 路径描边 | `stroke-dasharray` = 路径长度 |
| `.loop-item` | 循环上浮（蒸汽/飘字） | 循环次数按素材存活时长自动算 |

详见 `references/graphics-rules.md`。

---

## 4. 脚本一览

| 脚本 | 干什么 | 关键参数 |
|---|---|---|
| `install.py` | 体检 + 装环境 | `--check` `--no-asr` `--force` |
| `bootstrap.py` | 等价于 `install.py --check` | — |
| `init_project.py` | 建工程骨架、拷模板/字体/gsap | `--video` `--style` `--font` `--base` |
| `transcribe.py` | ASR 或读外部文案 | `--script` `--timed` `--model` |
| `plan_cut.py` | 剪静音/口误，生成 keep 列表 | `--dry-run` |
| `make_captions.py` | 断行、纠错、关键词高亮 | 读 `caption.*` |
| `make_sfx.py` | numpy 合成 6 个音效（固定种子 42） | — |
| `build_html.py` | 装配 index.html + cover.html | `--style` `--no-graphics` |
| `render.py` | 渲染 + 增益到目标 LUFS + 限幅 | `--crf` `--skip-lint` |
| `export.py` | 归档到 deliver/、生成平台元数据 | `--platform` `--title` |
| `common.py` | 配置合并、时间映射、跨平台执行 | 被其他脚本 import |

所有脚本都在**工程目录下**执行（`cd 我的视频` 后 `python ../scripts/xxx.py`），
它们认「当前目录里的 config.json」当工程根。

---

## 5. 规则在哪改

**唯一权威是 `references/rules.md`**，里面是全部可调参数的总表（阈值、电平、断行长度、版式坐标…）。
`assets/config.default.json` 是这些参数的可执行副本，工程里的 `config.json` 深合并覆盖它。

想改断行长度：改 `config.json` 的 `caption.max_chars`，不要改脚本。
想改整体色调：`"style": "paper-white"` 或自己写一个 `assets/styles/xxx.json`。

| 文档 | 管什么 |
|---|---|
| `references/rules.md` | ★ 参数总表（先看这个） |
| `references/input-modes.md` | 三种输入模式与时码对齐 |
| `references/cut-rules.md` | 剪点判定（静音/口误/长停顿） |
| `references/caption-rules.md` | 断行、纠错表、高亮 |
| `references/audio-rules.md` | 音效电平标定、响度链路 |
| `references/layout-rules.md` | 窗口版式与坐标 |
| `references/graphics-rules.md` | 图形素材与数据可视化 |
| `references/style-presets.md` | 风格预设怎么写 |
| `references/size-matrix.md` | 换尺寸要动哪些地方 |
| `references/platform-export.md` | 平台规格与元数据 |
| `references/pitfalls.md` | ★ 30+ 条踩坑记录（出问题先查这个） |

---

## 6. 常见问题

**`npx hyperframes` 报 WinError 2 / 找不到命令**
Windows 下 npx 是 `.cmd`，脚本已用 `shell=True` 兜住；仍报错说明 Node 没在 PATH 里，重开终端。

**渲染出来人声很轻，音效炸耳**
HyperFrames 混音是 unity 求和、不归一化，原始渲染恒定在 −22 LUFS 左右，靠 `render.py` 后期补增益。
音效过响则是 `audio.sfx` 各值太大——以人声峰值为 0 dB，音效应压在人声 **−9~13 dB**。

**字幕某个小数点消失了**
SimHei 在小字号下会吃掉句点字形。用几何圆点 `.dp` 代替，见 `pitfalls.md` E2。

**抽帧看不到刚加的素材**
成品前拼了 0.9s 封面，正片时间点要 +0.9s 再看。

**换尺寸后版式错位**
只有 9:16 系列能自动缩放（1080×1920 → 720×1280）。4:5 / 16:9 要按 `size-matrix.md` 重排坐标。

**`clip_ends_past_root_duration`**
某个 clip 的 `data-start + data-duration` 超过根容器时长，检查 `bed.wav` 之类的时长是不是写死了。

更多见 `references/pitfalls.md`。

---

## 7. 已验证范围

- 输入：竖屏 1080×1920 口播原片，30fps，单声道/立体声均可
- 时长：单条 60s 左右（更长需要重算音效落点密度）
- 输出：1080×1920 / 30fps / H.264 / −14 LUFS / TP ≤ −1.2 dBTP
- 平台：抖音（默认）、视频号、小红书、B站、YouTube Shorts 的规格表已内置
- 未验证：4:5 与 16:9 版式、多人出镜素材、超过 3 分钟的成片

---

## 8. 许可证与素材来源

- 模板、脚本、规则文档：随技能分发，可自由修改
- 音效：`make_sfx.py` 用 numpy 程序化合成，无第三方版权
- 字体：使用系统自带中文字体（SimHei / 微软雅黑 / 苹方 / Noto），**分发成品前请自行确认字体商用授权**
- 背景纹理：模板内联 SVG 噪声，无外部素材
