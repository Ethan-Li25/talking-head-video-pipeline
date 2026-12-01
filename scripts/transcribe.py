"""转写 / 对齐 → data/asr.json

三种模式（见 references/input-modes.md）：
  A 只有原片          → ASR 全流程
  B 原片 + 纯文案     → ASR 只取时间戳，文案文本为权威
  C 原片 + 带时间码   → 直接用时间码（.srt / .json），不需要 whisper

用法：
  python scripts/transcribe.py
  python scripts/transcribe.py --script 文案.txt
  python scripts/transcribe.py --script 字幕.srt
  python scripts/transcribe.py --no-asr --script 文案.txt   # 强制用字数估算（无模型时）
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
from pathlib import Path

from common import load_config, probe, project_root, step, warn

PUNCT = "，。？！；：、,.?!;:"
TOKEN_RE = re.compile(rf"[^{re.escape(PUNCT)}]+[{re.escape(PUNCT)}]*")


def norm(s: str) -> str:
    """归一化：去标点空白，统一全角，数字保留（对齐时按字符位置算）。"""
    s = s.replace("　", "")
    s = re.sub(rf"[{re.escape(PUNCT)}\s]", "", s)
    return s.lower()


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.replace("\n", "")) if t.strip()]


# ---------- C：读时间码 ----------

def read_srt(path: Path) -> list[dict]:
    raw = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    out = []
    for block in re.split(r"\n{2,}", raw.strip()):
        lines = [x for x in block.split("\n") if x.strip()]
        if len(lines) < 2:
            continue
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", block)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        text = "".join(lines[1:]) if not re.match(r"^\d+$", lines[0]) else "".join(lines[2:])
        out.append({"s": round(s, 2), "e": round(e, 2), "t": text.strip()})
    return out


def read_json_script(path: Path) -> list[dict]:
    d = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(d, dict):
        d = d.get("segments") or d.get("words") or []
    return [{"s": float(x["s"]), "e": float(x["e"]),
             "t": x.get("t") or x.get("w") or ""} for x in d]


# ---------- A：whisper ----------

def run_whisper(video: Path, cfg: dict, model_name: str):
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
              "http_proxy", "https_proxy", "all_proxy"):
        os.environ.pop(k, None)
    if cfg["asr"].get("offline"):
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None, None

    a = cfg["asr"]
    model = WhisperModel(model_name, device=a["device"], compute_type=a["compute_type"],
                         cpu_threads=a["cpu_threads"])
    segs, info = model.transcribe(
        str(video), language=a["language"], beam_size=a["beam_size"],
        vad_filter=True, vad_parameters={"min_silence_duration_ms": a["vad_min_silence_ms"]},
        word_timestamps=True, initial_prompt=a["initial_prompt"],
    )
    segments, words = [], []
    for s in segs:
        segments.append({"s": round(s.start, 2), "e": round(s.end, 2), "t": s.text.strip()})
        for w in (s.words or []):
            words.append({"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)})
    return segments, words


# ---------- B：文案对齐 ----------

def align(script: str, asr_words: list[dict], cps: float) -> tuple[list[dict], float]:
    """把用户文案的字符对齐到 ASR 词的时间。返回 (words, 平均置信度)。"""
    asr_chars, asr_times = [], []
    for w in asr_words:
        n = norm(w["w"])
        for i, ch in enumerate(n):
            asr_chars.append(ch)
            # 把词时长按字符均分
            span = (w["e"] - w["s"]) / max(len(n), 1)
            asr_times.append((w["s"] + i * span, w["s"] + (i + 1) * span))

    s_norm = norm(script)
    asr_str = "".join(asr_chars)
    sm = difflib.SequenceMatcher(None, s_norm, asr_str, autojunk=False)
    times: list[tuple[float, float] | None] = [None] * len(s_norm)

    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            times[blk.a + k] = asr_times[blk.b + k]

    matched = sum(1 for t in times if t)
    conf = matched / max(len(s_norm), 1)

    # 未匹配字符：在已定位邻居之间线性插值；两端按 cps 外推
    t_start = asr_words[0]["s"] if asr_words else 0.0
    idx = [i for i, t in enumerate(times) if t]
    if not idx:
        return _by_cps(script, t_start, cps), 0.0

    for i in range(len(s_norm)):
        if times[i] is None:
            left = max([j for j in idx if j < i], default=None)
            right = min([j for j in idx if j > i], default=None)
            if left is not None and right is not None:
                a0, a1 = times[left][1], times[right][0]
                ratio = (i - left) / (right - left)
                t = a0 + (a1 - a0) * ratio
                times[i] = (t, t)
            elif left is not None:
                t = times[left][1] + (i - left) / cps
                times[i] = (t, t)
            else:
                t = times[right][0] - (right - i) / cps
                times[i] = (t, t)

    return _tokens_with_times(script, times), conf


def _tokens_with_times(script: str, times: list[tuple[float, float]]) -> list[dict]:
    """按标点切 token，token 时间取其字符时间范围。"""
    out, pos = [], 0
    for tok in tokenize(script):
        n = len(norm(tok))
        if n == 0:
            pos += len(tok)
            continue
        seg = times[pos: pos + n]
        if not seg:
            break
        out.append({"w": tok.strip(), "s": round(seg[0][0], 2), "e": round(seg[-1][1], 2)})
        pos += n
    return out


def _by_cps(script: str, start: float, cps: float) -> list[dict]:
    """纯字数估算：t = 起点 + 累计字数 / cps"""
    out, acc = [], 0.0
    for tok in tokenize(script):
        n = len(norm(tok))
        if n == 0:
            continue
        s = start + acc / cps
        acc += n
        out.append({"w": tok.strip(), "s": round(s, 2), "e": round(start + acc / cps, 2)})
    return out


# ---------- main ----------

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", default=None, help="文案 .txt / .srt / .json")
    ap.add_argument("--no-asr", action="store_true", help="禁用 whisper（走字数估算）")
    a = ap.parse_args()

    root = project_root()
    cfg = load_config(root)
    step(f"转写 / 对齐  ({root.name})")

    video = Path(cfg["input"]["video"]) if cfg["input"].get("video") else None
    if not video or not video.exists():
        video = next((p for p in (root / "input").glob("a.*")), None)
    if not video:
        raise SystemExit("找不到原片，请先跑 init_project.py --video")
    src_dur = float(probe(video)["format"]["duration"])
    print(f"原片 {video.name}  {src_dur:.2f}s")

    script_path = Path(a.script or cfg["input"].get("script") or "")
    script_text = ""
    if script_path and script_path.exists():
        suffix = script_path.suffix.lower()
        if suffix == ".srt":
            segs = read_srt(script_path)
            mode = "C"
        elif suffix == ".json":
            segs = read_json_script(script_path)
            mode = "C"
        else:
            script_text = script_path.read_text(encoding="utf-8-sig").strip()
            segs = None
            mode = "B"
    else:
        segs, mode = None, "A"

    # 模式 C
    if mode == "C" and segs:
        total = segs[-1]["e"] if segs else 0
        if abs(total - src_dur) > max(2.0, src_dur * 0.02):
            warn(f"文案总时长 {total:.2f}s 与原片 {src_dur:.2f}s 偏差过大，确认是否是同一素材")
        words = []
        for s in segs:
            toks = tokenize(s["t"])
            if not toks:
                continue
            span = (s["e"] - s["s"]) / sum(len(norm(t)) or 1 for t in toks)
            cur = s["s"]
            for t in toks:
                d = (len(norm(t)) or 1) * span
                words.append({"w": t, "s": round(cur, 2), "e": round(cur + d, 2)})
                cur += d
        print(f"模式 C：直接采用 {len(segs)} 条时间码 → {len(words)} 词")
        out = {"mode": "C", "duration": src_dur, "language": cfg["asr"]["language"],
               "segments": segs, "words": words}
        (root / "data/asr.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print("→ data/asr.json")
        return

    # 模式 A / B 都要 whisper
    model_name = cfg["asr"]["model"] if mode == "A" else cfg["asr"]["script_mode_model"]
    segs, words = (None, None)
    if not a.no_asr:
        print(f"ASR：{model_name}（{cfg['asr']['device']}/{cfg['asr']['compute_type']}）…")
        segs, words = run_whisper(video, cfg, model_name)
    if words is None:
        warn("whisper 不可用，进入降级路径")
        if mode == "A":
            raise SystemExit("模式 A 必须有 ASR。请装 faster-whisper，或提供文案走模式 B/C。")
        words = []
        segs = []

    if mode == "A":
        out_words = words
        print(f"模式 A：{len(segs)} 段 / {len(words)} 词")
    else:
        out_words, conf = align(script_text, words, cfg["asr"]["cps_fallback"])
        print(f"模式 B：文案 {len(script_text)} 字，ASR 匹配率 {conf*100:.1f}%")
        if conf < 0.7:
            warn("匹配率 <70%，时间轴可能不准，建议人工核对 data/asr.json")

    out = {"mode": mode, "duration": src_dur, "language": cfg["asr"]["language"],
           "segments": segs or [], "words": out_words}
    (root / "data/asr.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"→ data/asr.json  ({len(out_words)} 词)")


if __name__ == "__main__":
    main()
