"""公共工具：配置读写、时间轴映射、日志。

所有脚本都从这里拿配置，保证"规则只有一份"。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

SKILL = Path(__file__).resolve().parent.parent
DEFAULT_CFG = SKILL / "assets" / "config.default.json"
RUNTIME = SKILL / "runtime"          # install.py 装的共享运行时（hyperframes / gsap）


# ---------- 配置 ----------

def _deep_merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(project: Path) -> dict[str, Any]:
    cfg = json.loads(DEFAULT_CFG.read_text(encoding="utf-8"))
    local = project / "config.json"
    if local.exists():
        cfg = _deep_merge(cfg, json.loads(local.read_text(encoding="utf-8")))
    return cfg


def save_config(project: Path, cfg: dict) -> None:
    (project / "config.json").write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def project_root() -> Path:
    """在 <project>/scripts/ 下运行时返回 <project>；否则返回 cwd。"""
    here = Path(__file__).resolve().parent
    if (here.parent / "config.json").exists():
        return here.parent
    return Path.cwd()


# ---------- 时间轴 ----------

def make_map_t(cuts: list[list[float]]):
    """返回 f(源时间) -> 成片时间 的映射函数。"""
    cuts = sorted(cuts)

    def map_t(t: float) -> float:
        dt = 0.0
        for a, b in cuts:
            if t >= b:
                dt += b - a
            elif t > a:
                dt += t - a
        return round(max(t - dt, 0.0), 2)

    return map_t


def film_duration(src_duration: float, cuts: list[list[float]]) -> float:
    removed = sum(b - a for a, b in cuts)
    return round(src_duration - removed, 2)


# ---------- 外部命令 ----------

NT_SHIMS = {"npx", "npm", "pnpm", "yarn"}


def run(cmd: list[str] | str, **kw) -> subprocess.CompletedProcess:
    """跨平台执行外部命令。Windows 下 npx/npm 是 .cmd，需走 shell。"""
    if isinstance(cmd, str):
        import shlex
        cmd = shlex.split(cmd, posix=False)
    print("  $", " ".join(str(c) for c in cmd[:6]), "..." if len(cmd) > 6 else "")
    if os.name == "nt" and cmd[0] in NT_SHIMS:
        kw.setdefault("shell", True)
        return subprocess.run(
            " ".join(f'"{c}"' if " " in str(c) else str(c) for c in cmd), check=True, **kw)
    return subprocess.run(cmd, check=True, **kw)


# ---------- HyperFrames ----------

def hf_bin() -> str | None:
    """找已装好的 hyperframes CLI：先工程内，再技能共享运行时，最后 None（走 npx）。"""
    cands = [
        project_root() / "node_modules",     # 工程内 npm install 的
        RUNTIME / "node_modules",            # install.py 装的共享运行时
    ]
    for base in cands:
        d = base / ".bin"
        if not d.is_dir():
            continue
        for name in ("hyperframes.cmd", "hyperframes"):
            p = d / name
            if p.exists():
                return str(p)
    return None


def hf(args: list[str], cwd: Path | None = None) -> None:
    """执行 hyperframes 子命令。已装则直调 CLI，未装则退回 npx（会现场下载）。"""
    exe = hf_bin()
    if exe:
        run([exe] + args, cwd=cwd, shell=os.name == "nt")
    else:
        warn("未找到本地 hyperframes，用 npx 现场拉取（首次较慢，建议先跑 python scripts/install.py）")
        run(["npx", "hyperframes"] + args, cwd=cwd)


def probe(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json",
         "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(out)


def loudness(path: Path) -> dict:
    """返回 input_i / input_tp / input_lra / input_thresh"""
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
         "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    blob = p.stderr[p.stderr.rfind("{"): p.stderr.rfind("}") + 1]
    return json.loads(blob)


# ---------- 日志 ----------

def step(msg: str) -> None:
    print(f"\n=== {msg}")


def warn(msg: str) -> None:
    print(f"  [warn] {msg}", file=sys.stderr)


def die(msg: str) -> None:
    print(f"  [error] {msg}", file=sys.stderr)
    raise SystemExit(1)
