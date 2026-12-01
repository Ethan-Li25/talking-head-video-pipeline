"""程序化合成音效 → proj/sfx/*.wav（48kHz / 16bit / 单声道）

全部 numpy 生成，无版权。种子固定（42）保证可复现。
参数（时长/峰值）见 references/audio-rules.md。
"""
from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np

from common import load_config, probe, project_root, step

SR = 48000
rng = np.random.default_rng(42)


def save(out: Path, name: str, x: np.ndarray) -> None:
    x = np.clip(x, -1, 1)
    pcm = (x * 32767).astype("<i2")
    with wave.open(str(out / name), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(pcm.tobytes())
    peak = 20 * np.log10(max(np.abs(x).max(), 1e-9))
    print(f"  {name:14s} {len(x)/SR:6.2f}s  peak={peak:6.1f} dB")


def lowpass(x: np.ndarray, k: int) -> np.ndarray:
    if k < 1:
        return x
    return np.convolve(x, np.ones(k) / k, mode="same")


def main() -> None:
    root = project_root()
    cfg = load_config(root)
    step("音效合成")

    out = root / "proj" / "sfx"
    out.mkdir(parents=True, exist_ok=True)

    # 1) whoosh：噪声 + 移动低通 + 钟形包络
    dur, n = 0.42, int(0.42 * SR)
    noise = rng.normal(0, 1, n)
    t = np.linspace(0, 1, n)
    lp = np.zeros(n)
    for i in range(0, n, 512):
        seg = slice(i, min(i + 512, n))
        k = int(2 + 26 * (1 - t[i]))          # 从窄到宽 = 从暗到亮
        lp[seg] = lowpass(noise, k)[seg]
    bell = np.sin(np.pi * t) ** 1.6
    save(out, "whoosh.wav", lp / np.abs(lp).max() * 0.55 * bell)

    # 2) tick：短促高频点击
    n = int(0.055 * SR)
    t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 90)
    sig += rng.normal(0, 0.25, n) * np.exp(-t * 200)
    save(out, "tick.wav", sig / np.abs(sig).max() * 0.5)

    # 3) pop：中频弹跳
    n = int(0.13 * SR)
    t = np.arange(n) / SR
    f = 880 * np.exp(-t * 8) + 320
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 28)
    sig += 0.3 * rng.normal(0, 1, n) * np.exp(-t * 60)
    save(out, "pop.wav", sig / np.abs(sig).max() * 0.55)

    # 4) impact：低频冲击
    n = int(0.62 * SR)
    t = np.arange(n) / SR
    f = 68 * np.exp(-t * 5) + 38
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
    sig += 0.22 * np.sin(2 * np.pi * 122 * t) * np.exp(-t * 16)
    sig = lowpass(sig, 6)
    save(out, "impact.wav", sig / np.abs(sig).max() * 0.62)

    # 5) riser：扫频渐强
    n = int(1.30 * SR)
    t = np.linspace(0, 1, n)
    f = 180 + 1500 * (t ** 2.1)
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR)
    sig += 0.4 * lowpass(rng.normal(0, 1, n), 4)
    sig *= np.linspace(0, 1, n) ** 1.4
    save(out, "riser.wav", sig / np.abs(sig).max() * 0.45)

    # 6) bed：环境底噪（时长跟随成片）
    film = cfg["audio"]["bed_duration"]
    plan = root / "data/cut_plan.json"
    if plan.exists():
        film = json.loads(plan.read_text(encoding="utf-8"))["film_duration"]
    n = int(film * SR)
    t = np.arange(n) / SR
    hum = 0.5 * np.sin(2 * np.pi * 55 * t) + 0.25 * np.sin(2 * np.pi * 110 * t + 1.1)
    air = lowpass(rng.normal(0, 1, n), 40) * 0.35
    b = hum + air
    fade = np.ones(n)
    fi, fo = int(1.5 * SR), int(2.5 * SR)
    fade[:fi] = np.linspace(0, 1, fi)
    fade[-fo:] = np.linspace(1, 0, fo)
    save(out, "bed.wav", b / np.abs(b).max() * 0.10 * fade)

    print(f"→ {out}")


if __name__ == "__main__":
    main()
