"""渲染 + 响度归一化

1. hyperframes lint（不阻断，只提示；优先用共享运行时 runtime/ 里的 CLI，没有才退回 npx）
2. hyperframes render → out/raw.mp4
3. 测响度 → 计算增益 → volume + alimiter → out/final.mp4
4. 同比例小尺寸（720x1280 等）在此缩放
5. 校验响度与真峰值

用法：
  python scripts/render.py
  python scripts/render.py --crf 18 --skip-lint
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from common import hf, hf_bin, load_config, loudness, probe, project_root, run, step, warn

KNOWN_ERRORS = ("gsap_non_transform_motion",)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--crf", type=int, default=None)
    ap.add_argument("--skip-lint", action="store_true")
    a = ap.parse_args()

    root = project_root()
    cfg = load_config(root)
    step("渲染")

    proj = root / "proj"
    out = root / "out"
    out.mkdir(exist_ok=True)
    crf = a.crf or cfg["video"]["crf"]

    if not a.skip_lint:
        exe = hf_bin() or "npx"
        cmd = ([exe, "lint"] if exe != "npx" else ["npx", "hyperframes", "lint"])
        r = subprocess.run(cmd, cwd=proj, capture_output=True, text=True,
                           shell=(os.name == "nt" and exe != "npx"))
        errs = [ln for ln in (r.stdout + r.stderr).splitlines() if "✗" in ln]
        unknown = [e for e in errs if not any(k in e for k in KNOWN_ERRORS)]
        print(f"lint: {len(errs)} error（已知 {len(errs) - len(unknown)}，新增 {len(unknown)}）")
        for e in unknown:
            warn(e.strip())

    raw = out / "raw.mp4"
    hf(["render", "-o", str(raw), "--crf", str(crf)], cwd=proj)

    step("响度归一化")
    m = loudness(raw)
    i_in, tp_in = float(m["input_i"]), float(m["input_tp"])
    gain = round(cfg["audio"]["target_lufs"] - i_in, 2)
    limit = cfg["audio"]["limiter_limit"]
    print(f"原始 {i_in:.2f} LUFS / TP {tp_in:.2f} dBTP → 增益 {gain:+.2f} dB, 限幅 {limit}")

    final = out / "final.mp4"
    af = (f"volume={gain}dB,alimiter=limit={limit}:attack=5:release=60:level=disabled")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw),
         "-c:v", "copy", "-af", af,
         "-c:a", "aac", "-b:a", cfg["audio"]["bitrate"],
         "-ar", str(cfg["audio"]["sample_rate"]), str(final)])

    # 同比例缩放（只支持 9:16 系列，避免版式错位）
    size = cfg["size"].lower().replace("×", "x")
    w, h = (int(x) for x in size.split("x"))
    if (w, h) != (1080, 1920):
        if abs(w / h - 9 / 16) < 0.005:
            scaled = out / f"final_{w}x{h}.mp4"
            run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(final),
                 "-vf", f"scale={w}:{h}:flags=lanczos", "-c:v", "libx264", "-crf", str(crf),
                 "-preset", "medium", "-pix_fmt", "yuv420p",
                 "-c:a", "copy", str(scaled)])
            final = scaled
            print(f"缩放 → {w}×{h}")
        else:
            warn(f"尺寸 {w}×{h} 不是 9:16，未做自动缩放。请按 references/size-matrix.md 手工重排版式")

    step("校验")
    m2 = loudness(final)
    v = probe(final)
    print(f"响度 {m2['input_i']} LUFS（目标 {cfg['audio']['target_lufs']}）")
    print(f"真峰值 {m2['input_tp']} dBTP（上限 {cfg['audio']['true_peak']}）")
    print(f"时长 {float(v['format']['duration']):.2f}s  码率 {int(v['format']['bit_rate'])//1000} kbps")
    if float(m2["input_tp"]) > cfg["audio"]["true_peak"] + 0.3:
        warn("真峰值超标，调低 audio.limiter_limit（如 0.85）后重跑")
    (out / "loudness.json").write_text(json.dumps({"raw": m, "final": m2}, indent=1), encoding="utf-8")
    print(f"→ {final}")


if __name__ == "__main__":
    main()
