# 处理规则总表（v1）

> 本文件是**唯一权威参数表**。所有"剪多少、几字一行、多响、放哪"的判断都在这里定义，代码只读取不硬编码。
> 修改流程：改 `config.json`（单条视频）或 `assets/config.default.json`（长期默认）→ 按文末「回归清单」验证。

配置层级：`assets/config.default.json`（技能默认）→ `config.json`（工程覆盖，同名键覆盖默认）

---

## 1. 输入与转写

| 配置键 | 默认 | 含义 | 可调范围 | 影响面 |
|---|---|---|---|---|
| `input.video` | — | 原片路径，必填 | — | 全流程 |
| `input.script` | `""` | 用户文案（`.txt`/`.srt`/`.json`），空则走 ASR | — | 决定输入模式 A/B/C |
| `asr.model` | `large-v3` | 转写模型 | `tiny/base/small/medium/large-v3` | 精度 vs 耗时；B 模式建议 `small` |
| `asr.device` | `cpu` | 推理设备 | `cpu/cuda` | CUDA 需装 cuBLAS，CPU 30s 素材约 40s |
| `asr.compute_type` | `int8` | 量化精度 | `int8/int8_float16/float16` | CPU 用 `int8` |
| `asr.cpu_threads` | `8` | 线程数 | 4–16 | 小于物理核数时更快 |
| `asr.beam_size` | `5` | 束搜索宽度 | 1–8 | 提高略增精度，明显增耗时 |
| `asr.vad_min_silence_ms` | `300` | VAD 判定停顿长度 | 200–600 | **直接影响跳剪点数量** |
| `asr.initial_prompt` | 见配置 | 引导简体中文与标点 | 任意 | 影响断句与标点质量 |
| `asr.offline` | `true` | 强制离线（`HF_HUB_OFFLINE=1`） | true/false | 置 false 会走网络，容易 502 |

**规则**：`asr.offline=true` 时必须同时清空 `HTTP_PROXY/HTTPS_PROXY/ALL_PROXY`，否则 huggingface_hub 仍会尝试联网并 502。

---

## 2. 跳剪

| 配置键 | 默认 | 含义 | 可调范围 | 影响面 |
|---|---|---|---|---|
| `cut.enabled` | `true` | 是否执行跳剪 | true/false | 关闭后保留全部呼吸声 |
| `cut.min_pause_ms` | `220` | 小于此长度的停顿不剪 | 120–400 | 越小越"快"，过大显毛躁 |
| `cut.silence_db` | `-35` | 停顿判定阈值 | −45 ~ −25 | 与录音底噪有关，先测底噪 |
| `cut.keep_pad` | `0.04` | 切口两侧保留时长（秒） | 0.02–0.10 | 0 会削掉字头 |
| `cut.drop_ranges` | `[]` | 手动强制删除区间（源时间秒） | — | 口误、重复句 |
| `cut.max_total_ratio` | `0.25` | 累计删除上限（占总时长） | 0.1–0.4 | 超过则告警，防误剪 |
| `cut.min_clip_s` | `1.2` | 单段最短保留时长 | 0.8–3.0 | 防止切出碎片 |

**判定顺序**：VAD 停顿 → 过滤 < `min_pause_ms` → 扣除 `keep_pad` → 合并 `drop_ranges` → 校验 `max_total_ratio` 与 `min_clip_s` → 输出 `cut_plan.json`。

**输出契约**：`[[start, end], ...]`（源时间轴），下游全部用它做 `map_t()` 重映射。

---

## 3. 字幕

| 配置键 | 默认 | 含义 | 可调范围 | 影响面 |
|---|---|---|---|---|
| `caption.max_chars` | `17` | 单行最大字数 | 12–20 | 17 字 @54px 在 1080 宽刚好不出第二行 |
| `caption.merge_max` | `19` | 残行合并上限 | max_chars ~ +4 | 防止出现 3 字孤儿行 |
| `caption.min_dur` | `0.45` | 单条字幕最短停留（秒） | 0.35–0.8 | 太短闪、太长拖 |
| `caption.font_size` | `54` | 字号（px @1080 宽） | 46–64 | 与 max_chars 强耦合，见回归清单 |
| `caption.soft_words` | 见配置 | 优先断行位置（虚词后） | 任意 | 断在"的/了/是"后更顺 |
| `caption.hard_fix` | 见配置 | ASR 错词强制纠正表 | 任意 | 同音错字 |
| `caption.keywords` | 见配置 | 高亮词表（含数字） | 任意 | 越长优先匹配，防截断 |
| `caption.numbers_highlight` | `true` | 数字自动高亮 | true/false | — |
| `caption.chars_stagger` | `0.016` | 逐字入场间隔（秒） | 0.010–0.024 | 整句须 ≤0.34s 出齐 |

**断行规则（顺序不可换）**：
1. 按标点切成短语
2. 超 `max_chars` 的短语，在**词边界**切
3. 断点优先落在 `soft_words` 之后
4. 剩余 < 4 字合并到上一行
5. 时长兜底 `min_dur`

**禁止**：按字符硬切（会把「健康了」拆成「健/康了」）。

---

## 4. 音频

| 配置键 | 默认 | 含义 | 可调范围 | 影响面 |
|---|---|---|---|---|
| `audio.target_lufs` | `-14` | 整片目标响度 | −16 ~ −12 | 短视频平台安全区 |
| `audio.true_peak` | `-1.2` | 真峰值上限（dBTP） | −2.0 ~ −1.0 | 高于 −1.0 有削波风险 |
| `audio.limiter_limit` | `0.87` | `alimiter` 线性限幅（≈−1.2dBFS） | 0.85–0.92 | 与 true_peak 对齐 |
| `audio.sample_rate` | `48000` | 采样率 | 44100/48000 | 平台统一 48k |
| `audio.bitrate` | `256k` | AAC 码率 | 192k–320k | 音效多时别低于 192k |
| `audio.sfx.<name>` | 见配置 | 各音效播放音量（线性） | 0–2 | 见下表基准 |
| `audio.sfx_trim_db.<name>` | 见配置 | 相对人声峰值的电平余量（dB，负值） | −8 ~ −16 | **标定基准，优先改这里** |

**电平标定规则**：以人声峰值为 0 dB 参考，音效峰值压在人声峰值下方 `sfx_trim_db` 指定的 dB 数；底噪压在人声**均值**下方 15 dB。

| 音效 | 默认余量 | 用途 | 必要性 |
|---|---|---|---|
| `whoosh` | −10 dB | 章节切换 | 必选 |
| `impact` | −9 dB | 大变形 / 首尾 | 必选 |
| `tick` | −13 dB | 列表逐条出现 | 可选 |
| `pop` | −10 dB | 贴片弹入 | 可选 |
| `riser` | −12 dB | 情绪爬升 | 可选 |
| `bed` | −15 dB（相对均值） | 全程底噪 | 可选 |

**已知坑**：HyperFrames 混音是 `amix normalize=0`（unity 求和、不归一），音效过响会与人声峰值叠加，导致成品响度被压低。改动 `sfx` 后必须复测转场窗口电平。

---

## 5. 版式与安全区

| 配置键 | 默认 | 含义 | 可调范围 | 影响面 |
|---|---|---|---|---|
| `layout.scenes` | 见配置 | 6 个场景的窗口矩形（归一化 0–1） | — | 视觉节奏 |
| `layout.caption_bottom` | `0.137` | 字幕距底边比例（263/1920） | 0.10–0.20 | 与平台 UI 遮挡相关 |
| `layout.asset_max_bottom` | `0.80` | 素材底边不得低于（比例） | 0.72–0.85 | 防压字幕 |
| `layout.radius` | 见配置 | 各场景圆角（px） | 0–360 | 风格相关 |
| `layout.window_shadow` | `3` | 窗口阴影层数 | 1–3 | 质感 |
| `layout.sheen` | `true` | 玻璃反光 | true/false | 质感 |

**安全区规则**：竖版 1080×1920 下，顶部 0–160px 与底部 1580–1920px 为平台 UI 高风险区；字幕基线与素材底边必须避开。

---

## 6. 图形素材

| 配置键 | 默认 | 含义 | 可调范围 | 影响面 |
|---|---|---|---|---|
| `graphics.enabled` | `false` | 是否启用素材层（默认关，开启前必须填 items） | true/false | 信息密度 |
| `graphics.library` | `assets-library.html` | 素材库文件（工程内 scripts/ 下） | — | 可替换自建库 |
| `graphics.items` | `[]` | 每个素材的出场时间与移除 | `[{id,in,out,mode}]` | 素材节奏 |
| `graphics.max_per_scene` | `2` | 单场景最多同时出现素材数 | 1–3 | 多则杂乱 |
| `graphics.enter_ease` | `back.out(1.7)` | 入场缓动 | 任意 GSAP ease | 手感 |
| `graphics.enter_duration` | `0.52` | 入场时长 | 0.3–0.8 | 手感 |
| `graphics.data_viz` | `true` | 数字类文案是否转图表 | true/false | 数据可读性 |

**规则**：数字/比例类文案必须转数据可视化（环形图/条形图），不得只用大字号数字。

---

## 7. 风格与尺寸

| 配置键 | 默认 | 含义 | 可选 |
|---|---|---|---|
| `style` | `green-night` | 风格预设名 | `green-night` / `paper-white`（预留） |
| `size` | `1080x1920` | 输出尺寸 | 见 `size-matrix.md` |
| `video.fps` | `30` | 帧率 | 25/30/60 |
| `video.crf` | `19` | 编码质量 | 16–23 |

---

## 8. 封面与首帧

| 配置键 | 默认 | 含义 | 可调范围 | 影响面 |
|---|---|---|---|---|
| `cover.enabled` | `true` | 是否生成封面 | true/false | — |
| `cover.source_time` | `2.6` | 封面取帧的源时间（秒） | 任何表情好的帧 | 封面质量 |
| `cover.hold_frames` | `27` | 首帧保持帧数（30fps → 0.9s） | 0–45 | 0 表示不做首帧封面 |
| `cover.title` | 见配置 | 主标题（`\n` 分行） | — | 点击率 |
| `cover.kicker` | 见配置 | 胶囊小标 | — | 信息层级 |
| `cover.sub` | 见配置 | 橙色副条 | — | 价值锚点 |

**规则**：首帧封面与投放封面必须是同一张图，否则平台自动截帧会露出不一致的画面。

---

## 9. 平台导出（预留）

| 配置键 | 默认 | 含义 |
|---|---|---|
| `export.platforms` | `["douyin"]` | 目标平台列表，见 `platform-export.md` |
| `export.naming` | `{idx}_{stage}_{title}_{dur}s` | 文件命名模板 |
| `export.upload.enabled` | `false` | 是否自动上传（v1 未实现，仅占位） |

---

## 回归清单（改配置后必做）

| 改了 | 必须验证 | 怎么验 |
|---|---|---|
| `caption.max_chars` / `font_size` | 无字幕换行、无断词、无孤儿行 | 抽帧 5 处 × `grep` 生成的字幕表 |
| `audio.*` | 响度 −14±0.5、TP ≤ −1.0、转场窗口不高于人声 | `ffmpeg -af loudnorm` + `volumedetect` 分窗测 |
| `cut.*` | 跳剪后 A/V 同步、接缝无爆音 | 交界处 ±0.1s 抽帧听感 + `map_t` 校验 |
| `layout.*` | 素材不压字幕、窗口不出血、圆形场景不变形 | 6 个场景各抽 1 帧 |
| `size` | 全元素不出血、字幕单行、字号可读 | 全场景抽帧 + 手机预览 |
| `style` | 对比度 ≥ 4.5:1、字体可加载 | `npx hyperframes validate` |
| `graphics.*` | 图形可辨认、不遮挡人脸、不超过 2 个/场景 | 每个素材出现时刻各抽 1 帧 |
