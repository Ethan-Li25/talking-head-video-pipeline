"""停顿检测 → 跳剪计划 data/cut_plan.json

判定：相邻词的间隙 ≥ cut.min_pause_ms，扣掉两侧 keep_pad 后仍 > 0，才剪。
校验：累计删除 ≤ max_total_ratio；单段保留 ≥ min_clip_s。

用法：
  python scripts/plan_cut.py
  python scripts/plan_cut.py --no-cut          # 关闭跳剪（生成空计划）
  python scripts/plan_cut.py --add 12.4-13.1   # 追加手动删除区间（源时间）
"""
from __future__ import annotations

import argparse
import json

from common import film_duration, load_config, project_root, step, warn


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-cut", action="store_true")
    ap.add_argument("--add", action="append", default=[], help="手动删除区间 s-e（源时间）")
    a = ap.parse_args()

    root = project_root()
    cfg = load_config(root)
    step("跳剪计划")

    asr = json.loads((root / "data/asr.json").read_text(encoding="utf-8"))
    dur = float(asr["duration"])
    words = asr["words"]
    c = cfg["cut"]

    if a.no_cut or not c["enabled"]:
        cuts: list[list[float]] = []
        print("跳剪已关闭")
    else:
        pad = float(c["keep_pad"])
        thresh = float(c["min_pause_ms"]) / 1000.0
        cuts = []
        for prev, nxt in zip(words, words[1:]):
            gap = nxt["s"] - prev["e"]
            if gap < thresh:
                continue
            s, e = round(prev["e"] + pad, 2), round(nxt["s"] - pad, 2)
            if e - s > 0.05:
                cuts.append([s, e])

    for spec in list(c.get("drop_ranges") or []) + a.add:
        if isinstance(spec, str):
            s, e = spec.split("-")
            cuts.append([float(s), float(e)])
        else:
            cuts.append([float(spec[0]), float(spec[1])])

    # 合并重叠
    cuts.sort()
    merged: list[list[float]] = []
    for s, e in cuts:
        if merged and s <= merged[-1][1] + 0.02:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])

    # 校验
    removed = sum(b - a for a, b in merged)
    if removed / dur > c["max_total_ratio"]:
        warn(f"累计删除 {removed:.2f}s 占比 {removed/dur*100:.0f}% 超过上限 "
             f"{c['max_total_ratio']*100:.0f}%，请检查 silence_db / min_pause_ms")

    # 单段保留时长
    keep, cursor = [], 0.0
    for s, e in merged + [[dur, dur]]:
        if s - cursor >= c["min_clip_s"]:
            keep.append([round(cursor, 2), round(s, 2)])
        cursor = e
    if len(keep) < len(merged) + 1:
        warn(f"合并后段落从 {len(merged)+1} 减到 {len(keep)}，有片段短于 min_clip_s={c['min_clip_s']}s")

    film = film_duration(dur, merged)
    out = {"src_duration": dur, "film_duration": film, "cuts": merged, "keep": keep}
    (root / "data/cut_plan.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"源 {dur:.2f}s → 成片 {film:.2f}s（删 {removed:.2f}s / {len(merged)} 处）")
    for s, e in merged:
        print(f"  剪 {s:6.2f} → {e:6.2f}  ({e-s:.2f}s)")
    print("→ data/cut_plan.json")


if __name__ == "__main__":
    main()
