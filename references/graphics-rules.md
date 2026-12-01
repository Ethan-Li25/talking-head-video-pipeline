# 图形素材与数据可视化规则

## 为什么要有这一层

纯文字动效看 20s 就腻。图形素材提供"信息之外的看点"，同时把抽象数字变成可读的图形（一个比例画成圆环，比印一遍数字有效）。

## 素材类型与使用判定

| 类型 | 什么时候用 | 例（按你这条视频的题材替换） |
|---|---|---|
| 卡通插图 | 文案例举具体物件/动作 | 文案里点名的物件、场景、动作 |
| 数据可视化 | 文案含数字、比例、趋势 | 比例→环形，对比→条形，时间轴→刻度 |
| 贴纸/emoji | 情绪词、场景词 | 情绪词用一个符号，别画复杂插画 |
| 结构性图示 | 文案含"三种/步骤/对比" | N 个人形表示"人"，并列条表示"对比" |

**规则**：数字/比例类文案**必须**转图表，不能只放大字号。这是硬性要求，写进 `graphics.data_viz`。

## 统一视觉规范

| 项 | 值 |
|---|---|
| viewBox | `0 0 200 200`（统一，便于等比缩放） |
| 线宽 | 7（圆头 `stroke-linecap="round"`） |
| 主色 | 品牌绿 `#5BE49B` |
| 强调色 | 橙 `#FFB84D` |
| 填充 | 主色的 9–14% 透明度（`rgba(91,228,155,0.09)`） |
| 背景 | 透明（不画底板，融入画面） |
| 文字 | 尽量用 HTML 而不是 SVG `<text>`（字体一致性），SVG 内文字仅用于单字符符号（如 zzz） |

## 实施方式（关键）

素材本体写在 `scripts/assets-library.html`，**出场时间写在 config.json**，两边解耦：

```html
<div class="fx fx-top" id="fx-icon" data-in="0.00" data-out="0.00">
  <svg viewBox="0 0 200 200">…</svg>
  <div class="fx-label">标签文字</div>
</div>
```
```json
"graphics": {
  "enabled": true,
  "items": [
    {"id": "fx-icon",  "in": 0.34, "out": 0.46, "mode": "ratio"},
    {"id": "fx-ring",  "in": 18.2, "out": 23.6, "mode": "abs"},
    {"id": "fx-emoji", "remove": true}
  ]
}
```

`build_html.py` 会把 `items` 里的 in/out 覆盖回 `data-in/out`；素材库里的 `0.00` 只是占位，不填 `items` 会全部堆在开头（脚本会 warn）。

统一由 JS 遍历（模板已内置，不用改）：
```js
document.querySelectorAll(".fx").forEach((el) => {
  const tin = parseFloat(el.dataset.in), tout = parseFloat(el.dataset.out);
  tl.fromTo(el, {opacity:0, y:30, scale:0.82},
    {opacity:1, y:0, scale:1, duration:0.52, ease:"back.out(1.7)"}, tin)
    .to(el, {opacity:0, y:-22, scale:0.90, duration:0.32}, tout);
});
```

素材**内部**动效同样走属性约定，零 JS：`data-arc` / `data-fill` / `data-draw` / `.loop-item`。

**好处**：加素材只写 HTML + 一行 items；改时间只改 items；换素材不影响动效代码。

## 数据可视化的确定性实现

| 图表 | 实现 | 参数 |
|---|---|---|
| 环形进度 | `stroke-dasharray = 2πr`，动画 `stroke-dashoffset` | r=150 → C=942.48，比例 p → offset = C×(1−p) |
| 条形进度 | 元素 `scaleX` 0 → 比例值 | 需 `transform-origin: left center` |
| 点阵 | N 个点 + stagger 填充 | 精度差时不要用（10 个点表达 37% 会被迫变成 40%） |

**SVG 元素做 scaleX 的坑**：默认 `transform-origin` 是元素包围盒中心，必须加
```css
#chgFill { transform-box: fill-box; transform-origin: left center; }
```
否则条形从中间向两侧长。

**不要做数字滚动（count-up）**：需要 `onUpdate` 回调，破坏 `f(t)` 纯函数，逐帧截图会错乱。用"遮罩揭示"或"图表绘制"代替。

## 图标可读性三原则（从失败案例总结）

1. **能用闭合形状就不要用线**：一条弧线画腿 → 被读成人形符号；改成椭圆盘坐底 → 一眼看懂
2. **避免"像容器"的弧**：盆口弧线被读成提篮把手 → 改成腿插进盆口 + 水面横线
3. **附属元素要出框**：zzz 放在弯月内部 → 糊成一团；移到右上外侧 → 清楚

## 与文案的绑定

素材的 `data-in` 必须等于（或略早于）对应关键词的语音起点，`data-out` 落在该句结束 + 0.3s。

映射写在 `V6剪辑映射表.md` 这类文档里，格式：`素材 | 时间 | 对应语音 | 类型 | 内部动画`。

## 自建素材库

1. 在 `assets/assets-library.html` 里加 `<div class="fx" data-in data-out>` 块
2. 位置由 CSS 类决定（`fx-tr` / `fx-bl` / `fx-center` / `fx-lb` / `fx-top` / `fx-charge`），新位置在模板 CSS 里加一条
3. 需要内部循环动画（蒸汽/呼吸/对勾）就在模板 JS 里加一条 tween，selector 指向素材 id
