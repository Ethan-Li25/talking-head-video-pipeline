---
name: koubo-video-pipeline
description: 口播视频一键成片流水线。把本地口播原素材（带文案/不带文案均可）自动做成带窗口化版式、逐字字幕、图形素材、数据可视化、互动音效和封面的成品竖版视频。当用户提供口播原片、口播素材、录屏素材、抖音下载素材，要求"剪辑成片""出成品视频""做口播视频""加字幕加动效""做封面"时使用；也用于把已有的 PRD/逐字稿转成可渲染的视频工程。技术栈为 HyperFrames（HTML→确定性 MP4）+ FFmpeg，不走 GUI 剪辑、不做数字人。
agent_created: true
---

# 口播视频一键成片流水线 v1

## 这个技能解决什么

把「一段手机拍的/下载的口播原片」变成「可直接发布的竖版成品视频」，全流程无 GUI、可复现、可批量。

核心判断：**口播视频的价值在信息密度和节奏，不在剪辑技巧**。所以放弃抠像、放弃转场库、放弃关键帧手 K，改用「窗口化版式 + 内容驱动的确定性动效」——把人的注意力锁在文字和图上的同时，保留真人可信度。

## 什么时候用

- 用户给一条口播原片（.mp4/.mov），要求出成品
- 用户要"加字幕/加动效/加音效/加图表/做封面"
- 用户要把已写好的文案配到素材上
- 用户要按某个已有风格批量产出多条口播视频

不要用它：
- 需要抠像换背景 / 数字人口型 → 走数字人方案
- 需要多机位剪辑、复杂调色、影视级特效 → 走专业 NLE
- 素材是横屏访谈、多人对话 → 窗口化版式不适用，需另建版式

## 五层结构（理解这个就理解了全流程）

| 层 | 内容 | 时间轴来源 | 落地方式 |
|---|---|---|---|
| L1 语音 | 逐字稿 + 词级时间戳 | ASR 或用户文案对齐 | `data/asr.json` |
| L2 画面 | 原素材窗口化 + 跳剪 | 停顿检测 | 3 段 `<video>` + `data-media-start` |
| L3 动效 | 版式变形 / 逐字字幕 / 光扫 | 版式表 + 字幕起点 | GSAP timeline（`f(t)` 纯函数） |
| L4 音效 | whoosh/impact/tick/pop/riser/bed | 视觉事件点 | `<audio data-volume>` |
| L5 图形 | 卡通插图 / 数据可视化 / 贴纸 | 语义关键词 | 内联 SVG + `data-in/data-out` |

渲染引擎：HyperFrames 用 headless Chrome 逐帧 seek 截图 → FFmpeg 编码。因此**画面状态必须是 `f(t)` 纯函数**：禁 `Date.now()`、禁 `rAF` 累加、禁未播种 `Math.random()`、禁 `setInterval`。

## 环境准备（首次 / 换机器必做）

```
python scripts/install.py          # 体检 + 装 numpy/faster-whisper + 共享运行时（hyperframes/gsap）
python scripts/install.py --check  # 只体检
```
前置：Python ≥3.10、**Node ≥22.19**、FFmpeg ≥6。装完看得到全绿再往下。
给人看的安装说明与常见问题在 `README.md`；本文件只讲流程。

## 标准执行流程

```
0. 读规则    → references/rules.md 拿到全部可调参数
1. 建工程    → python scripts/init_project.py <项目名> --video <原片>
2. 转写/对齐 → python scripts/transcribe.py
                python scripts/transcribe.py --script 文案.txt      （有文案模式）
3. 跳剪决策  → python scripts/plan_cut.py
4. 字幕      → python scripts/make_captions.py
5. 音效      → python scripts/make_sfx.py
6. 合成      → python scripts/build_html.py && (cd proj && hyperframes lint)
7. 渲染      → python scripts/render.py
8. 封面+首帧 → python scripts/compose.py
9. 导出      → python scripts/export.py --platform douyin
```

每步可单独跑、单独改。中间产物全部落盘 JSON，改规则不用重跑全链。

## 规则可调机制（重要）

**所有"停顿多少秒剪、几个字一行、响度多少"这类判断，不写在代码里，写在配置里。**

- `config.json`（工程根）：唯一可调入口，由 `init_project.py` 从 `assets/config.default.json` 生成
- `references/rules.md`：配置项 ↔ 业务含义 ↔ 影响面 ↔ 调整建议 对照表

改规则三种粒度：

| 粒度 | 做法 |
|---|---|
| 单条视频 | 改该工程的 `config.json` |
| 长期默认 | 改 `assets/config.default.json`，新工程自动继承 |
| 改规则文档 | 改 `references/*-rules.md`（说明性），同步改默认配置（生效性） |

**改配置后必须回归**：字幕断行（`caption.max_chars`）、响度（`audio.target_lufs`）、版式（`layout`）、尺寸（`size`）。回归清单见 `references/rules.md` 末尾。

## 输入模式（有文案 / 无文案都直接跑）

| 模式 | 输入 | 处理策略 |
|---|---|---|
| A 只有声音 | 原片 | ASR 全流程，词级时间戳即时间轴 |
| B 素材 + 纯文案 | 原片 + .txt | ASR 用 small 模型只取时间戳；文案文本为权威（不被 ASR 错字污染）；按字符序列对齐 |
| C 素材 + 带时间码文案 | 原片 + .srt/.json | 直接用时间码，跳过 ASR |

细节与降级路径见 `references/input-modes.md`。

## 出片前必须改的内容位

`config.json` 由默认值生成，这三处不改一定出不了对的片：

| 位置 | 改什么 |
|---|---|
| `cover.*` | 标题 / 副标题 / 品牌条 / 取帧时间 |
| `layout.scenes[].label` | 章节名（通用默认值是「开场/铺垫/展开/方法/细节/收尾」） |
| `scripts/template.tpl` 的 `CONTENT` 区块 | 要点列表 / 侧栏清单 / 强调贴片（默认写的是「要点一（改写）」这类占位） |

图形素材层默认 **关闭**。开启方式：`graphics.enabled: true` + 在 `graphics.items` 里给每个素材填
`{"id","in","out","mode"}`（`mode` 为 `ratio` 或 `abs`）。素材图形本体改 `scripts/assets-library.html`。

## 质量门（每步都要过，别跳）

| 门 | 命令 | 通过标准 |
|---|---|---|
| G1 lint | `npx hyperframes lint` | 已知仅 1 个 error（窗口 left/top 变形），不新增 |
| G2 抽帧 | `ffmpeg -ss <t> -i out.mp4 -frames:v 1` | 字幕不断词、素材不压字幕、图形可辨认 |
| G3 响度 | `ffmpeg -af loudnorm=print_format=summary` | −14 ±0.5 LUFS，TP ≤ −1.0 dBTP |
| G4 首帧 | 首帧与封面逐字节比对 | 平均差 < 8/255 |
| G5 音画同步 | `silencedetect` + 首句起点 | 偏差 < 50ms |

## 目录结构

```
koubo-video-pipeline/
├── SKILL.md                      本文件：流程与索引（给 AI 执行）
├── README.md                     安装 + 快速开始 + 常见问题（给人看）
├── runtime/                      install.py 生成的共享运行时（hyperframes/gsap，不进分发包）
├── references/
│   ├── rules.md                  ★ 规则总表（参数 ↔ 含义 ↔ 影响）
│   ├── input-modes.md            三种输入模式与对齐/降级策略
│   ├── cut-rules.md              跳剪与停顿判定
│   ├── caption-rules.md          字幕断行、纠错、高亮
│   ├── audio-rules.md            响度、音效合成、电平标定
│   ├── layout-rules.md           窗口版式、安全区、素材落位
│   ├── graphics-rules.md         图形素材与数据可视化规范
│   ├── style-presets.md          风格模板
│   ├── size-matrix.md            尺寸矩阵
│   ├── platform-export.md        发布平台对接
│   └── pitfalls.md               ★ 踩坑清单（照着躲）
├── scripts/
│   ├── install.py                一键装环境（体检/装包/装运行时/自检）
│   ├── bootstrap.py              等价于 install.py --check
│   ├── init_project.py           建工程（拷模板/字体/素材/配置）
│   ├── transcribe.py             ASR / 文案对齐
│   ├── plan_cut.py               停顿 → 跳剪计划
│   ├── make_captions.py          字幕断行与纠错
│   ├── make_sfx.py               音效程序化合成
│   ├── build_html.py             模板注入 → index.html
│   ├── render.py                 渲染 + 响度归一
│   ├── compose.py                封面 → 首帧 → 拼接
│   └── export.py                 平台导出（含上传预留位）
└── assets/
    ├── config.default.json       默认规则值
    ├── template.tpl              主合成模板（参数化）
    ├── cover.tpl                 封面模板
    ├── assets-library.html       图形素材库（SVG）
    ├── design-tokens.json        设计令牌（只读）
    └── styles/                   风格预设
```

## 已知边界（v1 如实说）

1. **已验证**：1080×1920 / 30fps / 单人正对镜头口播 / 30–90s / 模式 A（只有声音）/ 图形素材层（7 类素材示例）
2. **预留未回归**：4:5、1:1、16:9 尺寸；模式 B/C；`paper-white` 风格；平台自动上传
3. **结构性限制**：窗口矩形变形只能用 `left/top/width/height`，HyperFrames lint 永远报 1 个 `gsap_non_transform_motion`（改 `clip-path` 会丢三层阴影，选择接受）
4. **字体**：必须本地 `@font-face`（从系统拷 simhei.ttf），微软雅黑/PingFang 不在 HyperFrames 自动解析列表
5. **素材依赖**：原片若自带烧录字幕或贴片，本流程不擦除，只能靠版式避让

## 先读哪份

- 要装环境 / 报环境错：`README.md`
- 第一次用：本文件 → `references/rules.md` → `references/pitfalls.md`
- 要改参数：`references/rules.md`（总表）→ 对应 `*-rules.md`
- 要做新风格：`references/style-presets.md`
- 要发别的平台：`references/platform-export.md`
- 报错/效果不对：`references/pitfalls.md`（90% 的问题在里面）
