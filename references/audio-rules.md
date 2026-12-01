# 音频规则

## 1. 归一化链路（确定性，优于 loudnorm dynamic）

HyperFrames 渲染出的原始音频**恒定在 −22.x LUFS 左右**（因为混音是 `amix normalize=0` unity 求和，不做归一）。所以必须后期补增益。

```
ffmpeg -i raw.mp4 -c:v copy \
  -af "volume=<G>dB,alimiter=limit=0.87:attack=5:release=60:level=disabled" \
  -c:a aac -b:a 256k -ar 48000 out.mp4
```

`G = target_lufs − input_i`，用 `loudnorm=print_format=json` 先测。

**为什么不用 `loudnorm=I=-14:TP=-1.2`**：单遍 loudnorm 在 TP 冲突时自动降级为 dynamic 模式，输出会在 −15.3 左右漂移，且不同素材漂移量不同，不可控。手动 `volume` + `alimiter` 是确定性的。

**为什么不用两遍 loudnorm（linear=true）**：当 `input_tp + gain > TP`（这几乎是必然，人声峰值 −5.8 dB + 8.4 dB = +2.6 dB）时，linear 模式无法满足约束，仍会回退。

## 2. 电平标定（最容易翻车的地方）

HyperFrames 不做归一化，所有 `<audio>` 音量**线性相加**。

```
人声峰值 ≈ −6 dBFS（实测区间 −8 ~ −3）
→ whoosh 峰值应落在 −16 dBFS 附近（低于人声 10 dB）
→ impact 峰值 −15 dBFS
→ tick −18 dBFS
```

若不标定，实测事故：`whoosh=1.30` + `impact=0.85` 在转场点叠加到 **−2.7 dBFS**，比人声峰值高 4 dB，归一化时 limiter 持续动作，整条人声音轨被压 −5 dB。

**标定公式**：
```
data_volume = 10 ^ ((target_peak_dB − 文件峰值_dB) / 20)
target_peak_dB = 人声峰值_dB + sfx_trim_db
```

## 3. 音效合成（程序化，无版权）

`scripts/make_sfx.py` 用 numpy 生成 6 个音效，48kHz / 16bit / 单声道。

| 音效 | 构造 | 时长 | 实测峰值 |
|---|---|---|---|
| `whoosh` | 白噪声 + 移动低通(2→28阶) + `sin(πt)^1.6` 钟形包络 | 0.42s | −13.9 dB |
| `impact` | 68→38Hz 低频 × `exp(-7t)` + 低通 | 0.62s | −4.2 dB |
| `tick` | 2400Hz 正弦 × `exp(-90t)` + 噪声尾巴 | 0.055s | −6.0 dB |
| `pop` | 880→320Hz 滑音 × `exp(-28t)` | 0.13s | −5.2 dB |
| `riser` | 180→1680Hz 扫频，渐强 | 1.30s | −6.9 dB |
| `bed` | 55/110Hz 哼声 + 低通噪声，头 1.5s / 尾 2.5s 淡入出 | 按片长 | −20.0 dB |

**随机数必须播种**：`np.random.default_rng(42)`，否则每次生成不同，破坏可复现性。

## 4. 落点规则

| 视觉事件 | 音效 | 偏移 |
|---|---|---|
| 章节切换（版式变形起点） | `whoosh` | 与变形同帧 |
| 大变形 / 首尾 | `impact` | 变形后 +0.13s |
| 列表条目逐条出现 | `tick` | 与文字入场同帧 |
| 贴片弹入 | `pop` | 与弹入同帧 |
| 情绪爬升转场 | `riser` | 领先大变形 0.9s |
| 全程 | `bed` | 0，音量固定 |

**一条铁律**：音效**必须**对齐到一个视觉事件，不能"为了热闹"插。找不到视觉事件的音效一律删掉。

## 5. 首帧封面段的音频

封面保持段（默认 27 帧 = 0.9s）本身无声，需要：
- 正片音轨整体 `adelay=900`
- 切口处补一个 `whoosh`（`adelay=740`，峰落在 0.85s）
- `amix=inputs=2:normalize=0:duration=longest`

验收：`silencedetect=noise=-40dB:d=0.4` 的首个 `silence_end` 应落在 0.75s 附近。

## 6. 验收

```bash
# 整片
ffmpeg -i out.mp4 -af loudnorm=print_format=summary -f null -
# 期望：Input Integrated −14 ±0.5，Input True Peak ≤ −1.0

# 分窗（转场 vs 人声）
ffmpeg -ss 8.1 -t 0.5 -i out.mp4 -af volumedetect -f null -
# 期望：转场窗口 mean 不高于人声窗口 mean + 3dB
```
