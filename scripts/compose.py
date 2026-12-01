"""封面渲染 + 首帧拼接 → out/cut.mp4

1. 渲染 compositions/cover.html → out/cover.mp4 → 抽帧 out/cover.jpg
2. 封面保持 cover.hold_frames 帧（30fps），硬切进正片
3. 正片音轨 adelay，切口补 whoosh
4. 校验首帧与封面一致性

用法：
  python scripts/compose.py
  python scripts/compose.py --no-first-frame     # 只出封面，不拼首帧
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from common import load_config, probe, project_root, run, step, warn

W, H = 1080, 1920


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-first-frame", action="store_true")
    a = ap.parse_args()

    root = project_root()
    cfg = load_config(root)
    step("封面 / 首帧")
    proj, out = root / "proj", root / "out"

    if not cfg["cover"]["enabled"]:
        print("cover.enabled=false，跳过")
        return

    # 1) 渲染封面
    run(["npx", "hyperframes", "render", "-c", "compositions/cover.html",
         "-o", str(out / "cover.mp4"), "--start", "0", "--end", "1", "--crf", "16"], cwd=proj)
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-ss", "0.3", "-i", str(out / "cover.mp4"), "-frames:v", "1", "-q:v", "1",
         str(out / "cover.jpg")])
    print("→ out/cover.jpg")

    if a.no_first_frame:
        return

    frames = int(cfg["cover"]["hold_frames"])
    if frames <= 0:
        print("hold_frames=0，不做首帧封面")
        return

    final = out / "final.mp4"
    if not final.exists():
        raise SystemExit("找不到 out/final.mp4，先跑 render.py")

    delay_ms = round(frames / cfg["video"]["fps"] * 1000)
    whoosh = proj / "sfx" / "whoosh.wav"
    has_sfx = whoosh.exists()
    sfx_vol = cfg["audio"]["sfx"]["whoosh"] * 4.0     # whoosh 原始峰值 −13.9dB，抬到可用电平

    inputs = ["-loop", "1", "-framerate", str(cfg["video"]["fps"]), "-t", "1.5",
              "-i", str(out / "cover.jpg"), "-i", str(final)]
    if has_sfx:
        inputs += ["-i", str(whoosh)]

    fc = (f"[0:v]scale={W}:{H}:flags=lanczos,format=yuv420p,setsar=1,fps={cfg['video']['fps']},"
          f"settb=AVTB,trim=end_frame={frames},setpts=N/{cfg['video']['fps']}/TB[cv];"
          f"[1:v]format=yuv420p,setsar=1,fps={cfg['video']['fps']},settb=AVTB[mv];"
          f"[cv][mv]concat=n=2:v=1:a=0[vout];"
          f"[1:a]adelay={delay_ms}|{delay_ms}[va]")
    if has_sfx:
        wd = max(delay_ms - 160, 0)
        fc += f";[2:a]volume={sfx_vol:.2f},adelay={wd}|{wd}[wh];[va][wh]amix=inputs=2:normalize=0:duration=longest[aout]"
    else:
        fc += ";[va]anull[aout]"

    dst = out / "cut.mp4"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + inputs +
        ["-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
         "-c:v", "libx264", "-preset", "medium", "-crf", str(cfg["video"]["crf"]),
         "-pix_fmt", "yuv420p", "-r", str(cfg["video"]["fps"]),
         "-c:a", "aac", "-b:a", cfg["audio"]["bitrate"],
         "-ar", str(cfg["audio"]["sample_rate"]), "-movflags", "faststart", str(dst)])

    info = probe(dst)
    print(f"→ {dst.name}  {float(info['format']['duration']):.2f}s  "
          f"{int(info['format']['size']) / 1e6:.1f}MB  封面 {frames} 帧")

    # 校验首帧与封面
    def raw_frame(path: Path) -> bytes:
        return subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(path),
             "-vf", "select=eq(n\\,0),scale=90:160", "-frames:v", "1", "-f", "rawvideo", "-"],
            capture_output=True).stdout

    a_bytes, b_bytes = raw_frame(dst), raw_frame(out / "cover.jpg")
    if a_bytes and b_bytes and len(a_bytes) == len(b_bytes):
        diff = sum(abs(x - y) for x, y in zip(a_bytes, b_bytes)) / len(a_bytes)
        print(f"首帧 vs 封面 平均差 {diff:.2f}/255", "✓" if diff < 8 else "✗ 不一致")
    else:
        warn("首帧比对失败")


if __name__ == "__main__":
    main()
