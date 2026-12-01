"""一键装环境：体检 → 装 Python 包 → 装共享运行时（hyperframes / gsap）→ 自检

用法：
  python scripts/install.py                 # 全量安装（推荐首次/换机器时跑）
  python scripts/install.py --check         # 只体检，不装任何东西
  python scripts/install.py --no-asr        # 跳过 faster-whisper（只用模式 C：已有时间码）
  python scripts/install.py --force         # 强制重装运行时

装到哪：
  <skill>/runtime/          hyperframes 0.10.1 + gsap 3.12.5，所有工程共用，不用每个工程重装
  <当前 python>/site-packages   numpy / faster-whisper

装完自检会打印每个依赖的状态。任何一项 ✗ 都会给出该平台的修复命令。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RUNTIME, SKILL, run, step, warn  # noqa: E402

NODE_MIN = (22, 19)
HF_VER = "0.10.1"
GSAP_VER = "3.12.5"
PY_MIN = (3, 10)

OK, NO, WARN = "✓", "✗", "!"


# ---------------- 体检 ----------------

def _ver_tuple(s: str, pat: str = r"(\d+)\.(\d+)") -> tuple[int, ...] | None:
    m = re.search(pat, s)
    return tuple(int(x) for x in m.groups()) if m else None


def cmd_version(cmd: str, args: list[str]) -> str | None:
    if not shutil.which(cmd):
        return None
    try:
        p = subprocess.run([cmd] + args, capture_output=True, text=True, timeout=25,
                           shell=(os.name == "nt" and cmd in ("npx", "npm")))
        return ((p.stdout or "") + (p.stderr or "")).strip().splitlines()[0][:70]
    except Exception:
        return None


def has_module(mod: str) -> bool:
    import importlib
    try:
        importlib.import_module(mod)
        return True
    except Exception:
        return False


def _disp_w(s: str) -> int:
    return sum(2 if ord(c) > 0x2E80 else 1 for c in s)


def _line(name: str, val: str, w: int = 14) -> None:
    print(name + " " * max(w - _disp_w(name), 1) + val)


def report() -> dict:
    """返回体检结果 dict，并打印表格。"""
    r: dict = {"problems": []}
    _line("python", f"{sys.version.split()[0]}  ({sys.executable})")
    if sys.version_info[:2] < PY_MIN:
        r["problems"].append(f"Python 需要 ≥ {PY_MIN[0]}.{PY_MIN[1]}，当前 {sys.version.split()[0]}")
        _line("", f"{NO} 版本过低，需要 ≥ {'.'.join(map(str, PY_MIN))}")

    ff = cmd_version("ffmpeg", ["-version"])
    fp = cmd_version("ffprobe", ["-version"])
    _line("ffmpeg", ff or f"{NO} 未安装")
    _line("ffprobe", fp or f"{NO} 未安装")
    if not (ff and fp):
        hint = {
            "nt": "winget install Gyan.FFmpeg   或  scoop install ffmpeg",
            "darwin": "brew install ffmpeg",
        }.get("nt" if os.name == "nt" else ("darwin" if sys.platform == "darwin" else "linux"),
              "sudo apt install ffmpeg")
        r["problems"].append(f"缺 ffmpeg/ffprobe → {hint}")
        _line("", f"{NO} 装法：{hint}")

    node = cmd_version("node", ["-v"])
    _line("node", node or f"{NO} 未安装")
    v = _ver_tuple(node, r"v?(\d+)\.(\d+)") if node else None
    if not node:
        r["problems"].append("缺 Node.js → https://nodejs.org  (需要 ≥ 22.19)")
        _line("", f"{NO} 装法：https://nodejs.org 选 LTS（要 ≥ 22.19）")
    elif v and v < NODE_MIN:
        r["problems"].append(f"Node {v[0]}.{v[1]} 低于 {NODE_MIN[0]}.{NODE_MIN[1]}，hyperframes 跑不起来")
        _line("", f"{NO} 需要 ≥ {'.'.join(map(str, NODE_MIN))}，升级：nvm install 22 / 官网下载")

    npm = cmd_version("npm", ["-v"])
    _line("npm", npm or f"{NO} 未安装")

    r["missing_py"] = []
    for mod, pkg in (("numpy", "numpy"), ("faster_whisper", "faster-whisper")):
        ok = has_module(mod)
        _line(pkg, OK if ok else NO)
        if not ok:
            r["missing_py"].append(pkg)

    bin_dir = RUNTIME / "node_modules" / ".bin"
    hf_ok = (bin_dir / "hyperframes.cmd").exists() or (bin_dir / "hyperframes").exists()
    _line("运行时", f"{OK} {RUNTIME}" if hf_ok else f"{NO} 未安装（跑 python scripts/install.py）")
    r["hf_ok"] = hf_ok

    gs = RUNTIME / "node_modules/gsap/dist/gsap.min.js"
    _line("gsap", OK if gs.exists() else NO)

    font = first_font()
    _line("中文字体", font.name if font else f"{NO} 没找到，需手动放 proj/fonts/simhei.ttf")
    r["font"] = str(font) if font else None
    if not font:
        r["problems"].append("没有中文字体 → 放一个 .ttf 到 proj/fonts/simhei.ttf（或用 --font 指定）")
    return r


FONT_CANDIDATES = [
    Path("C:/Windows/Fonts/simhei.ttf"),
    Path("C:/Windows/Fonts/msyh.ttc"),
    Path("/System/Library/Fonts/PingFang.ttc"),
    Path("/System/Library/Fonts/Supplemental/Songti.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
    Path("/usr/share/fonts/truetype/arphic/uming.ttc"),
]


def first_font() -> Path | None:
    return next((p for p in FONT_CANDIDATES if p.exists()), None)


# ---------------- 安装 ----------------

def install_py(pkgs: list[str]) -> None:
    if not pkgs:
        return
    step("安装 Python 包")
    run([sys.executable, "-m", "pip", "install", "--upgrade"] + pkgs)


def install_runtime(force: bool = False) -> bool:
    step("安装共享运行时（hyperframes / gsap）")
    if not shutil.which("npm"):
        warn("没有 npm，跳过。请先装 Node ≥ 22.19")
        return False
    RUNTIME.mkdir(parents=True, exist_ok=True)
    pkg = RUNTIME / "package.json"
    if not pkg.exists():
        pkg.write_text(json.dumps(
            {"name": "koubo-pipeline-runtime", "private": True,
             "dependencies": {"hyperframes": HF_VER, "gsap": GSAP_VER}},
            indent=2), encoding="utf-8")
    if force and (RUNTIME / "node_modules").exists():
        shutil.rmtree(RUNTIME / "node_modules", ignore_errors=True)
    try:
        run(["npm", "install", "--no-audit", "--no-fund"], cwd=RUNTIME)
    except subprocess.CalledProcessError as e:
        warn(f"npm install 失败（{e.returncode}）。若在国内网络，先设镜像：")
        warn("  npm config set registry https://registry.npmmirror.com")
        return False

    g = RUNTIME / "node_modules/gsap/dist/gsap.min.js"
    if g.exists():
        shutil.copy2(g, RUNTIME / "gsap.min.js")
    (RUNTIME / ".ready.json").write_text(json.dumps(
        {"hyperframes": HF_VER, "gsap": GSAP_VER,
         "installed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
         "python": sys.executable, "node": cmd_version("node", ["-v"])}, indent=2),
        encoding="utf-8")
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只体检")
    ap.add_argument("--no-asr", action="store_true", help="不装 faster-whisper")
    ap.add_argument("--force", action="store_true", help="强制重装运行时")
    a = ap.parse_args()

    print(f"技能目录 {SKILL}\n")
    step("体检")
    r = report()

    if a.check:
        print()
        print("体检完成。" + ("" if not r["problems"] else f"发现 {len(r['problems'])} 个问题，见上方 ✗"))
        return

    pkgs = [p for p in r.get("missing_py", []) if not (a.no_asr and p == "faster-whisper")]
    if pkgs:
        install_py(pkgs)
    if a.no_asr and "faster-whisper" in r.get("missing_py", []):
        warn("已跳过 faster-whisper：只能用模式 C（自带时间码文案），不能自动转写")

    if a.force or not r["hf_ok"]:
        ok = install_runtime(a.force)
    else:
        ok = True
        print("\n运行时已存在，跳过（要重装加 --force）")

    step("自检")
    r2 = report()
    print()
    if r2["problems"]:
        print(f"还有 {len(r2['problems'])} 项待处理：")
        for p in r2["problems"]:
            print(f"  - {p}")
    elif ok:
        print("环境就绪。下一步：")
    else:
        print("Python 侧就绪，但运行时没装上，见上方 warn。")
    print("""  1) 建工程   python scripts/init_project.py <项目名> --video <原片路径>
  2) 转写     cd <项目名> && python ../scripts/transcribe.py
  3) 走完整流程见 README.md 的「快速开始」""")


if __name__ == "__main__":
    main()
