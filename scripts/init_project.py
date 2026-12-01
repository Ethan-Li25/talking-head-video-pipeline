"""建工程：拷模板 / 素材库 / 封面模板 / 字体，写 config.json。

用法：
  python scripts/init_project.py <项目名> --video <原片> [--title 标题] [--style green-night]

产出结构：
  <项目名>/
  ├── config.json
  ├── input/a.mp4
  ├── data/            asr.json / cut_plan.json / captions.json
  ├── scripts/         template.tpl / assets-library.html / cover.tpl
  ├── proj/            index.html / a.mp4 / fonts/ / sfx/ / assets/ / compositions/
  ├── out/             raw / 成品 / 封面
  └── frames/          抽帧验收
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from common import RUNTIME, SKILL, load_config, save_config, probe, run, warn

FONT_CANDIDATES = [
    Path("C:/Windows/Fonts/simhei.ttf"),
    Path("C:/Windows/Fonts/msyh.ttc"),
    Path("/System/Library/Fonts/PingFang.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
]

DIRS = ["input", "data", "scripts", "proj/fonts", "proj/sfx", "proj/assets",
        "proj/compositions", "out", "frames", "deliver"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--video", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--style", default=None)
    ap.add_argument("--base", default=".", help="工程建在哪个目录下")
    ap.add_argument("--font", default=None, help="指定中文字体文件（.ttf/.ttc）")
    a = ap.parse_args()

    root = Path(a.base).resolve() / a.name
    if root.exists() and any(root.iterdir()):
        raise SystemExit(f"目录已存在且非空：{root}")
    for d in DIRS:
        (root / d).mkdir(parents=True, exist_ok=True)

    # 1. 配置
    cfg = load_config(root)
    src_video = Path(a.video).resolve()
    if not src_video.exists():
        raise SystemExit(f"找不到原片：{src_video}")
    cfg["input"]["video"] = str(src_video)
    if a.style:
        cfg["style"] = a.style
    save_config(root, cfg)

    # 2. 原片
    dst = root / "input" / ("a" + src_video.suffix.lower())
    shutil.copy2(src_video, dst)
    shutil.copy2(dst, root / "proj" / "a.mp4")
    info = probe(dst)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    print(f"原片 {dst.name}  {v['width']}x{v['height']}  {float(info['format']['duration']):.2f}s")

    # 3. 模板与素材库
    for src, rel in [
        (SKILL / "assets/template.tpl", "scripts/template.tpl"),
        (SKILL / "assets/assets-library.html", "scripts/assets-library.html"),
        (SKILL / "assets/cover.tpl", "scripts/cover.tpl"),
    ]:
        shutil.copy2(src, root / rel)

    # 4. 字体
    font = Path(a.font) if a.font else next((p for p in FONT_CANDIDATES if p.exists()), None)
    if font:
        shutil.copy2(font, root / "proj/fonts/simhei.ttf")
        print(f"字体 {font.name} → proj/fonts/simhei.ttf")
    else:
        warn("没找到中文字体，请手动放一个到 proj/fonts/simhei.ttf（或用 --font 指定 .ttf/.ttc）")

    # 5. gsap：优先用共享运行时，没有再本地装
    gsap_dst = root / "proj/gsap.min.js"
    gsap_src = RUNTIME / "node_modules/gsap/dist/gsap.min.js"
    if gsap_src.exists():
        shutil.copy2(gsap_src, gsap_dst)
        print("gsap ← 共享运行时")
    elif not gsap_dst.exists():
        warn("共享运行时里没有 gsap，尝试本地安装（建议先跑 python scripts/install.py）")
        try:
            run(["npm", "install", "gsap@3.12.5", "--no-audit", "--no-fund"], cwd=root)
            local = root / "node_modules/gsap/dist/gsap.min.js"
            if local.exists():
                shutil.copy2(local, gsap_dst)
        except Exception as e:
            warn(f"gsap 安装失败：{e}")

    print(f"""
工程已建：{root}
下一步：
  cd {root}
  python ../scripts/transcribe.py            # 或 --script 文案.txt（模式 B）
""")


if __name__ == "__main__":
    main()
