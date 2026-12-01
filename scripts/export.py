"""导出到 deliver/ 与 publish/，生成平台元数据

用法：
  python scripts/export.py
  python scripts/export.py --platform douyin,xhs,shorts
  python scripts/export.py --title "视频标题"
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

from common import load_config, loudness, probe, project_root, step, warn

# tags 只是平台通用标签，垂类话题由 config.export.tags + caption.keywords 补
PLATFORM = {
    "douyin":   {"label": "抖音", "note": "封面手动指定，勿用自动截帧", "tags": ["口播"]},
    "channels": {"label": "视频号", "note": "标题≤16字更稳",             "tags": ["口播"]},
    "xhs":      {"label": "小红书", "note": "优先 4:5，9:16 会被上下裁",  "tags": ["口播"]},
    "bilibili": {"label": "B站",   "note": "横屏优先，竖屏走「竖屏模式」", "tags": ["口播"]},
    "shorts":   {"label": "YouTube Shorts", "note": "≤60s",            "tags": ["shorts"]},
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", default=None)
    ap.add_argument("--title", default=None)
    a = ap.parse_args()

    root = project_root()
    cfg = load_config(root)
    step("导出")

    out, deliver = root / "out", root / "deliver"
    deliver.mkdir(exist_ok=True)
    publish = deliver / "publish"
    publish.mkdir(exist_ok=True)

    final = out / "cut.mp4" if (out / "cut.mp4").exists() else out / "final.mp4"
    if not final.exists():
        raise SystemExit("没有成品，先跑 render.py / compose.py")
    cover = out / "cover.jpg"
    info = probe(final)
    dur = float(info["format"]["duration"])
    lu = loudness(final)

    title = a.title or re.sub(r"<[^>]+>", "", cfg["cover"]["title"]).replace(" ", "")
    title = title[:20]
    safe = re.sub(r'[\\/:*?"<>|\s]+', "_", title)

    # 1) 交付目录
    src = next(iter((root / "input").glob("a.*")), None)
    if src:
        shutil.copy2(src, deliver / f"01_原素材_{safe}_{int(float(probe(src)['format']['duration']))}s{src.suffix}")
    shutil.copy2(final, deliver / f"02_成品_{cfg['style']}_{safe}_{int(dur)}s.mp4")
    if cover.exists():
        shutil.copy2(cover, deliver / f"03_封面_{safe}.jpg")

    # 2) 平台包
    plats = (a.platform.split(",") if a.platform else cfg["export"]["platforms"])
    for p in plats:
        p = p.strip()
        meta = PLATFORM.get(p)
        if not meta:
            warn(f"未知平台 {p}，跳过")
            continue
        dst = publish / f"{p}_{safe}_{int(dur)}s.mp4"
        shutil.copy2(final, dst)
        if cover.exists():
            shutil.copy2(cover, publish / f"{p}_{safe}_cover.jpg")

        tags = list(dict.fromkeys(meta["tags"] + (cfg["export"].get("tags") or [])
                                  + cfg["caption"]["keywords"][:4]))
        (publish / f"{p}_{safe}.txt").write_text(
            f"""【平台】{meta['label']}
【标题】{title}
【简介】{cfg['cover']['sub']}。{cfg['cover']['brand']}
【话题】{' '.join('#' + t for t in tags[:5])}
【封面】{p}_{safe}_cover.jpg（上传时手动指定）
【时长】{dur:.1f}s
【规格】{cfg['size']} / {cfg['video']['fps']}fps / H.264 / {lu['input_i']} LUFS / TP {lu['input_tp']}
【注意】{meta['note']}
""", encoding="utf-8")
        print(f"  {p:10s} → publish/{dst.name}")

    # 3) 清单
    (deliver / "manifest.json").write_text(json.dumps({
        "title": title, "style": cfg["style"], "size": cfg["size"],
        "duration": round(dur, 2), "lufs": lu["input_i"], "true_peak": lu["input_tp"],
        "platforms": plats, "short_video_pipeline": "v1",
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"→ deliver/  成品 {dur:.2f}s / {lu['input_i']} LUFS")


if __name__ == "__main__":
    main()
