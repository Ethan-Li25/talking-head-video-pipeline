# 风格模板（Style Presets）

## 机制

风格 = `assets/styles/<name>.json`，`build_html.py --style <name>` 把它注入模板的 `{{STYLE_VARS}}`（CSS 变量）。

```json
{
  "name": "green-night",
  "label": "深绿夜谈（默认）",
  "bg": "#06090D",
  "bg_asset": "assets/bg-tex.jpg",
  "tint": "radial-gradient(120% 75% at 50% 0%, rgba(20,36,48,.55) 0%, rgba(10,17,23,.78) 48%, rgba(5,8,12,.94) 100%)",
  "accent": "#5BE49B",
  "accent2": "#FFB84D",
  "text": "#FFFFFF",
  "text_dim": "#8FA8B8",
  "bar": "linear-gradient(90deg,#5BE49B 0%,#9BE87F 55%,#FFB84D 100%)",
  "font_family": "HeiCN",
  "font_file": "fonts/simhei.ttf",
  "caption_weight": 700,
  "radius_default": 44,
  "sweep_color": "rgba(198,255,224,0.34)"
}
```

## 内置预设

| 名称 | 定位 | 状态 |
|---|---|---|
| `green-night` | 深绿夜谈，墨绿纹理 + 荧光绿/橙 | **已验证**（V6 成品） |
| `paper-white` | 米白纸感 + 深墨字 + 单一砖红强调 | 预留，需回归 |

## 新增风格步骤

1. 复制 `green-night.json` → `<name>.json`，改色值
2. `bg_asset`：如需底纹，放 `proj/assets/` 下（生成位图见下）
3. 跑 `build_html.py --style <name>` → `npx hyperframes validate`（检查对比度）
4. 抽 6 个场景各 1 帧，肉眼确认：
   - 字幕在亮背景上仍可读（`text-shadow` 够不够）
   - 窗口阴影在浅背景上会不会消失
   - 图形素材的绿色线条在浅背景上是否会糊

## 对比度硬要求

| 元素 | 最低对比度 |
|---|---|
| 字幕 vs 背景 | 4.5:1 |
| 章节标签 | 3:1 |
| 图形线条 vs 背景 | 3:1 |
| 数据图文字 | 4.5:1 |

`npx hyperframes validate` 会报 `contrast` 类告警，别忽略。

## 背景底纹生成

当前 `bg-tex.jpg` 是 AIGC 生成的深墨绿雾状纹理（1024×1536，裁掉底部水印 130px）。

规则：
- 必须是**低对比、无明确主体**的纹理，否则抢注意力
- 亮度集中在 8–22%，保证文字层可读
- 生成后 `ffmpeg -vf "crop=iw:ih-130:0:0"` 裁掉右下角 AI 水印
- 存 `proj/assets/bg-tex.jpg`，尺寸不重要（CSS `cover` 拉伸）

## 风格与版式的耦合

换风格**不改版式**。版式（窗口矩形/圆角/素材位置）属于结构，风格只改颜色与字体。

唯一例外：`radius_default` 会影响视觉风格（圆润 vs 硬朗），改它要同步检查圆形场景（场景 06 的 350px 圆）。

## 字体

- 必须本地 `@font-face`，因为 HyperFrames 的字体自动解析列表不含微软雅黑/PingFang
- `init_project.py` 会从 `C:/Windows/Fonts/simhei.ttf` 拷到 `proj/fonts/`
- 换字体时改 `font_file`，并重新检查 `caption.max_chars`（不同字体字宽不同）
- 商业授权：SimHei 用于商业投放需确认授权；替换候选：思源黑体 / 阿里巴巴普惠体
