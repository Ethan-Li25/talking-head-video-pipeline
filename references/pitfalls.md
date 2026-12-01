# 踩坑清单（v1 全量）

> 全部来自 V1–V6 实跑。按「现象 → 原因 → 处理」组织，报错先来这里搜。

---

## A. 环境与依赖

### A1 `npx -y hyperframes@0.10.1` 报 "npx canceled due to missing packages and no YES option"
**原因**：沙箱/CI 环境 npx 不接受隐式安装。
**处理**：`npm install hyperframes@0.10.1 --no-audit --no-fund`，装到工程目录后用 `npx hyperframes`。

### A2 Whisper 转写报 `httpx2.ProxyError: 502 Bad Gateway`
**原因**：模型已缓存，但 `huggingface_hub` 仍先尝试联网校验。
**处理**：
```bash
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy
```
`scripts/transcribe.py` 已内置（`asr.offline=true`）。

### A3 `reg.exe` 每次渲染后被安全策略拦截
**原因**：HyperFrames 探测 Windows 环境时调用 `reg.exe`，与渲染无关。
**处理**：忽略。不要试图绕过或换 shell。

### A4 找不到 `faster_whisper` / `numpy`
**处理**：跑 `python scripts/bootstrap.py`，它会检查并给出一条 pip 安装命令。模型缓存在 `~/.cache/huggingface/hub`，重装包不用重新下模型。

---

## B. FFmpeg

### B1 `-t` 写在两个 `-i` 之间导致时长失效
**现象**：想要 29.84s，输出 30.30s。
**原因**：`-t` 夹在 `-i` 之间会被解析成**后一个输入**的选项。
**处理**：`-t` 必须写在所有 `-i` 之后。

### B2 `drawbox` 用时间变量 `w='iw*t/DUR'` 报 "Error reinitializing filters!"
**原因**：`drawbox` 的 w/h 不支持 `t`。
**处理**：改用 `lavfi color` 生成素材 + `overlay x='-w+w*min(1,t/DUR)'` 做滑入。

### B3 `noise=alls=4` 让码率从 3 Mbps 飙到 14.5 Mbps
**处理**：降为 `alls=2`，观感无差，码率回落 2.97 Mbps。

### B4 `drawtext` 渲染中文报 "Invalid argument" / "Could not open encoder before EOF"
**原因**：字体路径 + 中文编码在 Windows 下的 ffmpeg 组合不稳。
**处理**：不要在 ffmpeg 里排中文。改用 HyperFrames 渲染 HTML 再抽帧（封面就是这么做的）。

### B5 `xfade` 叠化后出现两套文字双重曝光
**现象**：封面切正片，0.88s 处封面文案与正片字幕叠在一起。
**原因**：`xfade` 是真混合，两张都有文字就会叠。
**处理**：改用 `concat` 硬切 + 切口补 `whoosh`。需要软过渡时，先做一张"无文字版封面"再淡化。

### B6 抽帧核对时"素材没渲染出来"
**原因**：成品前插了 0.9s 封面，正片时间点在成品里要 +0.9s。
**处理**：核对一律在 **raw 版**（未拼封面）上做，或在时间上加偏移。

---

## C. HyperFrames 结构

### C1 lint `media_missing_id` 导致画面冻结
**原因**：`<video>` 没有 `id`，运行时无法定位媒体。
**处理**：每个 video 必须 `id="v1/v2/v3"`。

### C2 lint `font_family_without_font_face`
**原因**：微软雅黑/PingFang 不在自动解析列表。
**处理**：拷 `C:/Windows/Fonts/simhei.ttf` 到 `proj/fonts/`，用 `@font-face` 声明 `HeiCN`。

### C3 lint `multiple_root_compositions`
**原因**：模板文件 `index.template.html` 放在项目根，被识别为第二个入口。
**处理**：模板移出 `proj/`（放 `scripts/template.tpl`）。

### C4 lint `overlapping_gsap_tweens`
**原因**：同一元素的两个 tween 时间区间重叠。
**处理**：加 `overwrite: "auto"`；同元素的连续 `fromTo` 只有最早那条 `immediateRender: true`，其余 `false`。

### C5 lint `gsap_non_transform_motion`（**唯一接受的 error**）
**原因**：窗口矩形变形用 `left/top/width/height`。
**处理**：接受。改 `clip-path` 会丢三层阴影；改 `x/y` 无法同时改尺寸与圆角。缓解见 `layout-rules.md`。

### C6 `data-track-index` 改了层次没变
**原因**：`data-track-index` 只影响 Studio 显示。
**处理**：层次用 CSS `z-index`。

### C7 想用数字滚动（count-up）做数据动效
**原因**：需要 `onUpdate` 回调，逐帧截图会错乱（破坏 `f(t)`）。
**处理**：用遮罩揭示或图表绘制（`stroke-dashoffset` / `scaleX`）。

### C8 `snapshot` 单帧快照比整片渲染快得多
**用法**：`npx hyperframes snapshot --at 6.6 -o dir/`，输出帧 + contact sheet。排查"元素没出现"首选。

---

## D. 音频

### D1 误判「原声被压低 6.5 dB」
**现象**：V5 原始渲染 −21.8 LUFS，V4 成品 −15.3，以为新版本压了音量。
**原因**：拿 V4 的**后处理版**比 V5 的**原始版**。
**事实**：HyperFrames 混音是 `amix normalize=0`（unity 求和、不归一），原始渲染恒在 −22.x；−15.3 是 `loudnorm` 后处理的结果。
**教训**：比响度必须同口径（原始 vs 原始，成品 vs 成品）。

### D2 音效太响导致整条人声被压
**现象**：加了音效后成品 −21.75 LUFS，人声段电平掉了 5 dB。
**原因**：`whoosh=1.30` + `impact=0.85` 在转场点叠加到 −2.7 dBFS，比人声峰值高 4 dB，limiter 持续动作。
**处理**：按 `audio-rules.md` 的电平标定公式重算 `data-volume`。

### D3 `loudnorm=I=-14:TP=-1.2` 输出漂到 −15.3
**原因**：TP 冲突时 loudnorm 自动降级 dynamic 模式，不可控。
**处理**：改确定性链路 `volume=<G>dB,alimiter=limit=0.87:...`。

### D4 音效文件每次生成都不一样
**原因**：未播种随机数。
**处理**：`np.random.default_rng(42)`。

---

## E. 字幕

### E1 断行迭代 4 次才稳定
1. 固定 16 字 → 29 字超长行
2. 按字符硬切 → 「健康了」拆成「健/康了」
3. 按词边界切 → 逗号不断，整句连成长行
4. **按标点分短语 + 词边界 + 虚词优先 + 合残行** → 30 行 / 最长 17 字 ✓

### E2 SimHei 的小数点在 52px 下会"消失"
**现象**：`X.X%` 这类带小数点的数字渲染成 `X X%`，加点 span + 负 margin 后整个点不见了（放大裁切确认）。
**处理**：小字号用几何圆点替代字形 —
```css
.dp { display:inline-block; width:9px; height:9px; border-radius:50%;
      background:#FFB84D; margin:0 6px 0 2px; vertical-align:1px; }
```
大字号（≥180px）仍可用字形 + `margin: 0 -12px`。

### E3 逐字入场后字幕意外换行
**原因**：`.ch { display:inline-block }` 改变换行行为。
**处理**：保证 `max_chars × font_size + 字间距 ≤ 容器宽`（1080 宽、左右各 60 → 960px；17×54 ≈ 918px，余量 42px）。

### E4 关键词高亮框错位
**原因**：关键词表未按长度降序，四字短语被它包含的两字词截断。
**处理**：alternation 正则按长度降序拼接。

---

## F. 图形素材

### F1 一条弧线画腿 → 读成火柴人
**处理**：改用椭圆盘坐底 + 双臂下垂至膝。

### F2 盆口弧线被读成提篮把手
**处理**：两条小腿插进盆口 + 橙色水面横线。

### F3 zzz 放在弯月内部糊成一团
**处理**：移到右上外侧，字号加大、改橙色。

### F4 SVG 条形从中间向两侧长
**原因**：`transform-origin` 默认是包围盒中心。
**处理**：`transform-box: fill-box; transform-origin: left center;`

### F5 同一信息出现三次
**现象**：侧栏写了一遍数字、字幕说了一遍、条形图又画了一遍，三处同信息。
**处理**：删侧栏那条。**规则：一个数据点只在一个位置可视化。**

### F6 ImageGen 生成的底图右下角带水印
**处理**：`ffmpeg -vf "crop=iw:ih-130:0:0"` 裁掉底部 130px。

---

## G. 素材获取

### G1 `yt-dlp` 下载抖音报 "Fresh cookies are needed"
**原因**：抖音风控；`--cookies-from-browser` 常被安全策略拦。
**处理**：用通用视频链接提取脚本（ASR 兜底路径），或让用户直接提供原片。

### G2 抖音风控波动
**处理**：单次失败换时段/换线路复测，不要一次下结论。

---

## H. 流程类

### H1 原素材已是成品（带烧录字幕 + 贴片）
**现象**：V1 假设素材是"毛片"，实跑发现已有字幕和推镜。
**处理**：先 `ffprobe` + 抽 3 帧判断素材状态，再决定策略：
- 已有烧录字幕 → 版式必须避让（窗口下移，字幕放上方）
- 已有贴片 → 不要在同区域叠素材

### H2 封面取帧比正片首帧清晰
**现象**：封面（源 2.6s）清晰，正片首帧（源 0s）有相机沉降糊。
**处理**：硬切 + `whoosh` 掩盖；不做交叉淡化（会双文字曝光）。这是素材固有，不做插帧修复。

---

## 排查顺序（效果不对时）

```
1. npx hyperframes lint          结构性问题
2. npx hyperframes snapshot --at <t>   单帧看元素在不在
3. ffmpeg -ss <t> 抽帧            成片实际效果（注意封面偏移！）
4. ffmpeg -af loudnorm            响度
5. ffmpeg -af volumedetect 分窗    音效是否盖人声
6. grep index.html                配置是否真的注入了
```
