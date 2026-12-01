"""装配 proj/index.html 与 proj/compositions/cover.html

注入：视频分段 / 场景版式 / 章节标签 / 字幕 / 图形素材 / 风格 CSS / 时长

用法：
  python scripts/build_html.py
  python scripts/build_html.py --no-graphics      # 关闭图形素材层
  python scripts/build_html.py --style paper-white
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil

from common import SKILL, load_config, project_root, step, warn

W, H = 1080, 1920          # 设计画布（模板坐标基准）
NUM = re.compile(r"(\d+(?:\.\d+)?%?)")


def split_chars(text: str) -> str:
    out = []
    for ch in text:
        out.append(" " if ch == " " else f'<span class="ch">{html.escape(ch)}</span>')
    return "".join(out)


def build_captions(caps: list[dict], keywords: list[str], numbers: bool) -> str:
    pats = ([NUM.pattern] if numbers else []) + [re.escape(k) for k in
                                                 sorted(keywords, key=len, reverse=True)]
    hl = re.compile("|".join(pats)) if pats else None
    lines = []
    for i, c in enumerate(caps, 1):
        dur = round(max(c["e"] - c["s"], 0.2), 2)
        body, pos, raw = [], 0, c["t"]
        if hl:
            for m in hl.finditer(raw):
                body.append(split_chars(raw[pos:m.start()]))
                body.append(f'<span class="hl">{split_chars(m.group(0))}</span>')
                pos = m.end()
        body.append(split_chars(raw[pos:]))
        lines.append(
            f'      <div id="cap-{i}" class="cap clip" data-start="{c["s"]:.2f}" '
            f'data-duration="{dur:.2f}">{"".join(body)}</div>'
        )
    return "\n".join(lines)


def build_video_segments(keep: list[list[float]], map_t) -> str:
    out = []
    for i, (s, e) in enumerate(keep, 1):
        out.append(
            f'        <video id="v{i}" class="clip" src="a.mp4" playsinline\n'
            f'               data-start="{map_t(s):.2f}" data-duration="{e - s:.2f}" '
            f'data-media-start="{s:.2f}"\n'
            f'               data-track-index="0" data-has-audio="true"></video>'
        )
    return "\n".join(out)


def scene_times(scenes: list[dict], film: float, mode: str) -> list[float]:
    """scenes[].t 的含义：ratio=占总时长比例，abs=成片绝对秒数。"""
    if mode == "abs":
        return [float(sc["t"]) for sc in scenes]
    return [round(float(sc["t"]) * film, 2) for sc in scenes]


def _sec(v, film: float, mode: str) -> float:
    return round(float(v) * film, 2) if mode == "ratio" else round(float(v), 2)


def retime_assets(src: str, items: list[dict], film: float) -> str:
    """按 config.graphics.items 覆盖素材库里的 data-in / data-out，并可移除素材。

    items 元素：{"id": "fx-ring", "in": 0.13, "out": 0.22, "mode": "ratio"}
    指定 remove=true 则整块 <div class="fx" id=...> 删除（含其内部）。
    """
    for it in items or []:
        aid = it.get("id")
        if not aid:
            continue
        if it.get("remove"):
            src = re.sub(r'[ \t]*<div[^>]*id="%s".*?</div>\s*(?=<!--|</body>|$)' % re.escape(aid),
                         "", src, flags=re.S)
            continue
        mode = it.get("mode", "ratio")
        tin = _sec(it["in"], film, mode)
        tout = _sec(it["out"], film, mode)
        if tout <= tin:
            warn(f"素材 {aid} 的 out({tout}) <= in({tin})，出场时间已忽略")

        def _fix(m: re.Match) -> str:
            tag = re.sub(r'data-in="[\d.]+"', f'data-in="{tin:.2f}"', m.group(0))
            tag = re.sub(r'data-out="[\d.]+"', f'data-out="{tout:.2f}"', tag)
            return tag

        src, n = re.subn(r'<div[^>]*id="%s"[^>]*>' % re.escape(aid), _fix, src)
        if n == 0:
            warn(f"素材库中找不到 id={aid}，跳过")
    return src


def build_scenes_js(scenes: list[dict], times: list[float]) -> str:
    rows = []
    for sc, t in zip(scenes, times):
        rows.append(
            f'        [{t:.2f},  {{ l: {round(sc["l"] * W)}, t: {round(sc["top"] * H)}, '
            f'w: {round(sc["w"] * W)}, h: {round(sc["h"] * H)} }}, {sc["radius"]}],'
        )
    return "      const LAYOUTS = [\n" + "\n".join(rows) + "\n      ];"


def build_kickers(scenes: list[dict]) -> str:
    return "\n".join(
        f'      <div class="kicker" id="k{i}"><b>{i:02d}</b>　{html.escape(sc["label"])}</div>'
        for i, sc in enumerate(scenes, 1)
    )


def build_kickers_js(times: list[float], film: float) -> str:
    rows = []
    for i, t in enumerate(times):
        s = t + (0.30 if i == 0 else 0.13)
        e = times[i + 1] - 0.30 if i + 1 < len(times) else film - 0.85
        rows.append(f'["#k{i + 1}", {s:.2f}, {e:.2f}]')
    return "[" + ", ".join(rows) + "]"


def rhythm(times: list[float]) -> dict:
    """内容节奏锚点。**必须与 assets/template.tpl 里的 const B 保持一致**，
    否则音效会和画面对不上（这是本流水线唯一的双份逻辑，改动时两边一起改）。"""
    T = list(times)
    n = len(T)
    pad = T[-1] if n else 0.0
    g = lambda i: T[i] if i < n else pad          # 越界时退化到末段，不报错
    return {
        "list": [g(2) + 0.30, g(2) + 2.00, g(2) + 3.80],
        "listOut": g(3) - 0.55,
        "side": [g(3) + 0.85, g(3) + 4.20, g(3) + 5.20],
        "sideOut": g(4) - 0.45,
        "tag": g(2) + 2.55,
        "tagOut": g(3) - 0.85,
    }


SFX_DUR = {"whoosh": 0.42, "tick": 0.055, "pop": 0.13, "impact": 0.62, "riser": 1.30}


def build_sfx(times: list[float], film: float, cfg: dict) -> str:
    """按场景切点 + 内容节奏铺音效。音量取 config.audio.sfx（线性增益）。"""
    vol = cfg["audio"]["sfx"]
    B = rhythm(times)
    cues: list[tuple[str, float]] = [("impact", 0.0)]
    for t in times[1:]:                                  # 每章切换一个 whoosh
        cues.append(("whoosh", max(t - 0.14, 0.0)))
    for t in B["list"]:                                  # 列表项逐条 tick
        cues.append(("tick", t))
    cues.append(("pop", B["tag"]))                       # 贴片 pop
    if film > 3.0:
        cues.append(("riser", max(film - 2.40, 0.0)))    # 收尾 riser
    cues = [(n, round(t, 2)) for n, t in cues if 0 <= t <= film - SFX_DUR[n]]

    rows = [f'      <audio id="bed" class="clip" src="sfx/bed.wav" data-start="0" '
            f'data-duration="{film:.2f}" data-volume="{vol["bed"]}"></audio>']
    for i, (name, t) in enumerate(cues, 1):
        rows.append(f'      <audio id="sfx{i}" class="clip" src="sfx/{name}.wav" '
                    f'data-start="{t:.2f}" data-duration="{SFX_DUR[name]}" '
                    f'data-volume="{vol[name]}"></audio>')
    print(f"   音效 {len(cues)} 落点（impact 1 / whoosh {len(times) - 1} / "
          f"tick {len(B['list'])} / pop 1 / riser 1）+ 全程 bed")
    return "\n".join(rows)


def build_kenburns(keep: list[list[float]], map_t, film: float) -> str:
    """窗口内人物推镜：每段独立 transform，不碰 #win 的 clip-path 变形。"""
    rows = []
    for i, (s, e) in enumerate(keep, 1):
        st = map_t(s)
        d = min(e - s, film - st)
        if d <= 0.2:
            continue
        zoom = 1.045 if i % 2 else 1.055          # 交替幅度，避免机械感
        rows.append(f'        ["#v{i}", {st:.2f}, {d:.2f}, 1.000, {zoom:.3f}],')
    if not rows:
        return "      /* 无视频段，跳过推镜 */"
    return ("      [\n" + "\n".join(rows) + "\n      ].forEach(([sel, s, d, z0, z1]) => {\n"
            '        tl.fromTo(sel, { scale: z0, transformOrigin: "50% 50%" },\n'
            '          { scale: z1, duration: d, ease: "none" }, s);\n'
            "      });")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--style", default=None)
    ap.add_argument("--no-graphics", action="store_true")
    a = ap.parse_args()

    root = project_root()
    cfg = load_config(root)
    step("装配 index.html")

    proj = root / "proj"
    caps = json.loads((root / "data/captions.json").read_text(encoding="utf-8"))
    plan = json.loads((root / "data/cut_plan.json").read_text(encoding="utf-8"))
    from common import make_map_t
    map_t = make_map_t(plan["cuts"])
    film = float(plan["film_duration"])

    style_name = a.style or cfg["style"]
    style_file = SKILL / "assets/styles" / f"{style_name}.json"
    if not style_file.exists():
        warn(f"找不到风格 {style_name}，用 green-night")
        style_file = SKILL / "assets/styles/green-night.json"
    style = json.loads(style_file.read_text(encoding="utf-8"))
    if not style.get("verified", False):
        warn(f"风格 {style_name} 未标记为已验证，出片后必须做 6 场景抽帧回归")

    tpl = (root / "scripts/template.tpl").read_text(encoding="utf-8")
    gcfg = cfg["graphics"]
    lib = root / "scripts" / gcfg.get("library", "assets-library.html")
    if gcfg["enabled"] and not a.no_graphics:
        if not lib.exists():
            warn(f"素材库 {lib} 不存在，跳过图形素材层")
            assets = ""
        else:
            assets = retime_assets(lib.read_text(encoding="utf-8"), gcfg.get("items") or [], film)
            if not (gcfg.get("items") or []):
                warn("图形素材层已开启但 graphics.items 为空 —— 素材将按素材库自带时间出场，"
                     "换素材后可能全堆在开头。请在 config.json 填 items 或设 enabled=false")
    else:
        assets = ""

    times = scene_times(cfg["layout"]["scenes"], film,
                        cfg["layout"].get("scene_time_mode", "ratio"))
    out = (tpl
           .replace("{{DURATION}}", f"{film:.2f}")
           .replace("{{VIDEO_SEGMENTS}}", build_video_segments(plan["keep"], map_t))
           .replace("{{SCENES_JS}}", build_scenes_js(cfg["layout"]["scenes"], times))
           .replace("{{KICKERS}}", build_kickers(cfg["layout"]["scenes"]))
           .replace("{{KICKERS_JS}}", build_kickers_js(times, film))
           .replace("{{KENBURNS_JS}}", build_kenburns(plan["keep"], map_t, film))
           .replace("{{SFX}}", build_sfx(times, film, cfg))
           .replace("{{STYLE_CSS}}", "      " + (style.get("css") or "").strip())
           .replace("{{ASSETS}}", assets.strip("\n"))
           .replace("{{CAPTIONS}}", build_captions(
               caps, cfg["caption"]["keywords"], cfg["caption"]["numbers_highlight"])))

    left = [x for x in ("{{",) if x in out]
    if left:
        warn("仍有未替换占位符：" + ", ".join(sorted(set(re.findall(r"\{\{\w+\}\}", out)))))
    (proj / "index.html").write_text(out, encoding="utf-8")
    print(f"→ proj/index.html ({len(out)} bytes)  时长 {film:.2f}s  风格 {style_name}")
    print(f"   字幕 {len(caps)} 条 / 视频段 {len(plan['keep'])} / 场景 {len(cfg['layout']['scenes'])}")

    # 封面
    if cfg["cover"]["enabled"]:
        cover = (root / "scripts/cover.tpl").read_text(encoding="utf-8")
        cv = cfg["cover"]
        cover = (cover
                 .replace("{{COVER_T}}", str(cv["source_time"]))
                 .replace("{{COVER_CHIP}}", cv["chip"])
                 .replace("{{COVER_TITLE}}", cv["title"])
                 .replace("{{COVER_SUB}}", cv["sub"])
                 .replace("{{COVER_BRAND}}", cv["brand"])
                 .replace("{{STYLE_CSS}}", "      " + (style.get("css") or "").strip()))
        (proj / "compositions").mkdir(exist_ok=True)
        (proj / "compositions/cover.html").write_text(cover, encoding="utf-8")
        print("→ proj/compositions/cover.html")


if __name__ == "__main__":
    main()
