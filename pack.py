"""打包可分享 zip（排除运行时、缓存、测试产物）

用法：
  python pack.py                 # → dist/koubo-video-pipeline-v<版本>.zip
  python pack.py --out ~/Desktop

排除：runtime/（124MB，靠 install.py 重建）、__pycache__、*.pyc、.DS_Store、
      dist/ 自身、以及工程级临时目录。
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import zipfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent
EXCLUDE_DIRS = {"runtime", "__pycache__", "dist", ".git", ".idea", ".vscode",
                "node_modules", "proj", "out", "frames", "deliver", "data", "input"}
EXCLUDE_FILES = {"*.pyc", "*.pyo", "*.log", ".DS_Store", "Thumbs.db", "*.bak", "*.zip"}


def version() -> str:
    t = (SKILL / "SKILL.md")
    m = re.search(r"流水线 v([\d.]+)", t.read_text(encoding="utf-8")) if t.exists() else None
    v = m.group(1) if m else ""
    return v if "." in v else "1.0.0"       # 「v1」这种粗版本号补成 1.0.0


def skip(p: Path, rel: Path) -> bool:
    if any(part in EXCLUDE_DIRS for part in rel.parts[:-1]):
        return True
    if rel.parts and rel.parts[0] in EXCLUDE_DIRS:
        return True
    return any(fnmatch.fnmatch(rel.name, pat) for pat in EXCLUDE_FILES)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    ver = version()
    out_dir = Path(a.out).expanduser().resolve() if a.out else SKILL / "dist"
    out_dir.mkdir(parents=True, exist_ok=True)
    zpath = out_dir / f"koubo-video-pipeline-v{ver}.zip"

    files: list[tuple[Path, str]] = []
    for p in sorted(SKILL.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(SKILL)
        if skip(p, rel):
            continue
        files.append((p, f"koubo-video-pipeline/{rel.as_posix()}"))

    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for src, arc in files:
            z.write(src, arc)

    size = zpath.stat().st_size / 1024
    print(f"→ {zpath}  {size:.0f} KB  {len(files)} files")
    # 清单，便于核对没有夹带测试内容
    by_dir: dict[str, int] = {}
    for _, arc in files:
        d = arc.split("/")[1] if arc.count("/") > 1 else "(root)"
        by_dir[d] = by_dir.get(d, 0) + 1
    print(json.dumps(by_dir, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
