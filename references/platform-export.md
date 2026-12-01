# 发布平台对接

## v1 能力边界

| 能力 | 状态 |
|---|---|
| 按平台生成规格化文件（命名/尺寸/封面/元数据） | ✅ 实现（`scripts/export.py`） |
| 输出投稿元数据（标题/话题/简介草稿） | ✅ 实现（模板填充） |
| 自动上传到平台 | ⬜ 预留位（`export.upload.enabled=false`） |

自动上传不做，原因：各平台开放接口都需要企业资质 + 应用审核，个人号走接口容易被判营销号。v1 只做"一次导出、手动上传"，把重复劳动压在命名和规格上。

## 平台规格表

| 平台 | 尺寸 | 时长上限 | 封面 | 音频 | 文件名建议 |
|---|---|---|---|---|---|
| 抖音 | 1080×1920 | 15min | 1080×1920（自定义） | AAC 48k | `douyin_<标题>_<时长>s.mp4` |
| 视频号 | 1080×1920 | 30min | 1080×1920 | AAC | `channels_...` |
| 小红书 | 1080×1350 优先 | 5min | 3:4 或 1:1 | AAC | `xhs_...` |
| B站 | 1920×1080 优先 | 无限制 | 16:9 1146×717 | AAC | `bilibili_...` |
| YouTube Shorts | 1080×1920 | 60s（Shorts） | 自动取帧 | AAC 48k | `shorts_...` |

## 导出命令

```bash
python scripts/export.py --platform douyin
python scripts/export.py --platform douyin,xhs,shorts
```

输出结构：

```
deliver/
├── 01_原素材_<主题>_<时长>s.mp4
├── 02_成品_<风格>_<主题>_<时长>s.mp4
├── 03_封面_<主题>.jpg
├── publish/
│   ├── douyin_<标题>_<时长>s.mp4
│   ├── douyin_<标题>_cover.jpg
│   ├── douyin_<标题>.txt          ← 标题 / 简介 / 话题 / 首帧说明
│   └── ...
└── 交付说明.md
```

## 元数据模板

`publish/<platform>_<标题>.txt`：

```
【标题】<cover.title 去掉换行>
【简介】<caption 前两句拼接>…
【话题】#<export.tags> #<keywords 取 4 个> #口播
【封面】<platform>_<标题>_cover.jpg（上传时手动指定，勿用平台自动截帧）
【时长】<dur>s
【规格】<W×H> / 30fps / H.264 / <-14 LUFS>
```

标题规则：
- ≤ 20 字（抖音展示截断约 20 字）
- 含数字或反差（"每月不到 100 块"比"低成本方案"点击率高）
- 不带书名号、不带 emoji（部分平台限流）

话题规则：
- 3–5 个，先泛后垂
- 从 `export.tags` + `caption.keywords` 合并取前 4 个（去重、去单字）

## 上传预留位（未来实现）

`export.py` 里保留 `upload()` 空函数，签名：

```python
def upload(path: str, platform: str, meta: dict[str, str]) -> dict:
    """上传到平台。v1 未实现，返回 {"ok": False, "reason": "not_implemented"}。"""
```

要接的时候按平台填：
- 抖音：开放平台 `video/upload`（需 client_key + 企业资质）
- 视频号：微信开放平台（需认证服务号）
- B站：`member.bilibili.com` 投稿接口（需 cookie + 风控）

## 发布后回收

v1 不做数据回收。若后续要，建议拉：
- 完播率、3s 跳出率 → 反推钩子长度是否合适（当前钩子在 0–8.17s）
- 平均观看时长 → 反推总时长是否过长
- 互动率 → 反推图形素材密度是否够

这三个指标会直接反馈到 `cut.*` 与 `graphics.*` 的调整。
