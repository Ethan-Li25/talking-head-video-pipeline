"""asr.json + cut_plan.json → data/captions.json

规则见 references/caption-rules.md：
  1 合并被误拆的数字词
  2 按标点分短语
  3 超长短语在词边界切，优先断在虚词后
  4 合并短残行，时长兜底
"""
from __future__ import annotations

import json
import re

from common import load_config, make_map_t, project_root, step, warn

PUNCT = "，。？！,?!"


def main() -> None:
    root = project_root()
    cfg = load_config(root)
    c = cfg["caption"]
    step("字幕生成")

    asr = json.loads((root / "data/asr.json").read_text(encoding="utf-8"))
    plan = json.loads((root / "data/cut_plan.json").read_text(encoding="utf-8"))
    cuts = plan["cuts"]
    film = float(plan["film_duration"])
    map_t = make_map_t(cuts)

    max_chars = int(c["max_chars"])
    merge_max = int(c["merge_max"])
    min_dur = float(c["min_dur"])

    raw = [w for w in asr["words"] if w["s"] <= asr["duration"]]

    # 1) 合并数字（"12." + "5%" → "12.5%"）
    merged = []
    for w in raw:
        tok = w["w"].replace(",", "，").replace("?", "？").replace("!", "！")
        if not tok.strip():
            continue
        if merged and re.search(r"[\d.]$", merged[-1]["w"]) and re.match(r"^[\d.%]", tok):
            merged[-1]["w"] += tok
            merged[-1]["e"] = w["e"]
        else:
            merged.append({"w": tok, "s": w["s"], "e": w["e"]})

    # 2) 按标点分短语
    phrases, cur = [], []
    for w in merged:
        cur.append(w)
        if w["w"][-1] in PUNCT:
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)

    # 3) 超长短语按词边界切
    def split_phrase(ph):
        texts = [w["w"] for w in ph]
        if len("".join(texts)) <= max_chars:
            return [ph]
        rows, i = [], 0
        while i < len(ph):
            best, acc = i, ""
            for j in range(i, len(ph)):
                acc += texts[j]
                if len(acc) > max_chars:
                    break
                best = j
            cut = None
            for j in range(best + 1, i, -1):
                if texts[j - 1] and texts[j - 1][-1] in c["soft_words"]:
                    cut = j
                    break
            rows.append(ph[i:cut if cut else max(best + 1, i + 1)])
            i = cut if cut else max(best + 1, i + 1)
        return rows

    rows = []
    for ph in phrases:
        rows.extend(split_phrase(ph))

    hard_fix = sorted(c["hard_fix"].items(), key=lambda kv: -len(kv[0]))
    out = []
    for r in rows:
        text = "".join(x["w"] for x in r)
        for a, b in hard_fix:
            text = text.replace(a, b)
        text = text.strip("，。、？！ ").strip()
        if not text:
            continue
        out.append({"s": map_t(r[0]["s"]), "e": map_t(r[-1]["e"]), "t": text})

    # 4) 合并短残行
    fixed = []
    for x in out:
        if (fixed and len(x["t"]) <= 4
                and len(fixed[-1]["t"]) + len(x["t"]) <= merge_max
                and x["s"] - fixed[-1]["e"] < 0.45):
            fixed[-1]["t"] += x["t"]
            fixed[-1]["e"] = x["e"]
        else:
            fixed.append(x)

    # 时长兜底
    for i, x in enumerate(fixed):
        nxt = fixed[i + 1]["s"] if i + 1 < len(fixed) else film + 0.01
        if x["e"] - x["s"] < min_dur:
            x["e"] = round(min(x["s"] + min_dur, max(nxt - 0.02, x["s"] + 0.1)), 2)

    (root / "data/captions.json").write_text(
        json.dumps(fixed, ensure_ascii=False, indent=1), encoding="utf-8")

    over = [x for x in fixed if len(x["t"]) > merge_max]
    if over:
        warn(f"{len(over)} 条超过 {merge_max} 字，检查 max_chars 或断行规则")

    print(f"字幕 {len(fixed)} 条，最长 {max(len(x['t']) for x in fixed)} 字，"
          f"末条结束 {fixed[-1]['e']:.2f}s")
    for x in fixed:
        flag = "  <<< 过长" if len(x["t"]) > merge_max else ""
        print(f"{x['s']:6.2f}-{x['e']:6.2f}  {len(x['t']):2d}  {x['t']}{flag}")
    print("→ data/captions.json")


if __name__ == "__main__":
    main()
