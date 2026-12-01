<!doctype html>
<html lang="zh-CN" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="gsap.min.js"></script>
    <style>
      * { margin: 0; padding: 0; box-sizing: border-box; }
      @font-face {
        font-family: "HeiCN";
        src: url("fonts/simhei.ttf") format("truetype");
        font-weight: 400;
        font-display: block;
      }
      html, body {
        width: 1080px; height: 1920px; overflow: hidden;
        background: #06090D;
        font-family: "HeiCN", sans-serif;
      }
      #root { position: relative; width: 1080px; height: 1920px; overflow: hidden; }

      /* ===== z0 背景：AIGC 纹理 + 色调统一 ===== */
      .bg {
        position: absolute; inset: 0; z-index: 0;
        background: url("assets/bg-tex.jpg") center / cover no-repeat;
      }
      .bg-tint {
        position: absolute; inset: 0; z-index: 0;
        background:
          radial-gradient(120% 75% at 50% 0%, rgba(20,36,48,0.55) 0%, rgba(10,17,23,0.78) 48%, rgba(5,8,12,0.94) 100%);
      }
      .grid {
        position: absolute; inset: 0; z-index: 0; opacity: 0.4;
        background-image:
          linear-gradient(rgba(91,228,155,0.05) 1px, transparent 1px),
          linear-gradient(90deg, rgba(91,228,155,0.05) 1px, transparent 1px);
        background-size: 90px 90px;
        mask-image: radial-gradient(65% 45% at 50% 42%, #000 15%, transparent 82%);
      }
      .glow {
        position: absolute; z-index: 0; width: 880px; height: 880px;
        left: 100px; top: 200px; border-radius: 50%;
        background: radial-gradient(circle, rgba(91,228,155,0.16) 0%, rgba(91,228,155,0.05) 42%, transparent 72%);
      }
      .warm {
        position: absolute; inset: 0; z-index: 1; pointer-events: none; opacity: 0;
        background:
          radial-gradient(75% 55% at 50% 62%, rgba(255,178,92,0.13) 0%, rgba(255,178,92,0.04) 45%, transparent 72%);
      }

      /* ===== z2 人像窗口 ===== */
      .win {
        position: absolute; z-index: 2; overflow: hidden;
        left: 0; top: 0; width: 1080px; height: 1920px; border-radius: 0px;
        background: #000;
        box-shadow:
          0 0 0 1px rgba(255,255,255,0.10),
          0 10px 30px rgba(0,0,0,0.50),
          0 50px 120px rgba(0,0,0,0.72);
      }
      .win video {
        position: absolute; inset: 0; width: 100%; height: 100%;
        object-fit: cover;
        object-position: center 22%;
      }
      .win-sheen {
        position: absolute; inset: 0; z-index: 2; pointer-events: none;
        border-radius: inherit;
        background: linear-gradient(160deg, rgba(255,255,255,0.10) 0%, rgba(255,255,255,0) 34%, rgba(0,0,0,0.16) 100%);
      }

      /* ===== z3 图形层 ===== */
      .num-wrap {
        position: absolute; z-index: 3; left: 0; top: 1140px;
        width: 1080px; height: 300px; overflow: hidden;
      }
      .num {
        position: absolute; left: 0; top: 0; width: 100%;
        text-align: center;
        font-size: 260px; line-height: 1.1; font-weight: 800;
        color: #5BE49B; letter-spacing: -2px;
        text-shadow: 0 20px 80px rgba(91,228,155,0.40);
      }
      .num .dot { margin: 0 -12px; }
      .num .pct { font-size: 130px; color: #FFB84D; margin-left: 2px; }

      .list { position: absolute; z-index: 3; left: 110px; right: 110px; top: 250px; }
      .list-item {
        display: flex; align-items: center; gap: 28px;
        margin-bottom: 46px; opacity: 0;
        font-size: 56px; color: #E6EEF6; font-weight: 700;
      }
      .list-dot {
        flex: none; width: 18px; height: 18px; border-radius: 50%;
        background: #FFB84D;
        transform-origin: center center;
        box-shadow: 0 0 20px rgba(255,184,77,0.55);
      }

      .side-list { position: absolute; z-index: 3; left: 790px; top: 320px; width: 270px; }
      .side-item {
        font-size: 42px; color: #C9D8E6; margin-bottom: 40px; opacity: 0;
        padding-left: 20px; border-left: 5px solid #5BE49B; line-height: 1.35;
      }

      /* ===== z4 标签 / 贴片 / 字幕 ===== */
      .kicker {
        position: absolute; z-index: 4; left: 90px; top: 120px;
        font-size: 34px; letter-spacing: 6px; color: #5BE49B; opacity: 0;
        padding: 9px 22px; border-radius: 10px;
        background: rgba(5,9,13,0.66);
        border: 1px solid rgba(91,228,155,0.22);
        text-shadow: 0 2px 10px rgba(0,0,0,0.9);
      }
      .kicker b { color: #FFB84D; font-weight: 800; }

      .tag {
        position: absolute; z-index: 4; right: 80px; top: 516px;
        padding: 16px 30px; border-radius: 14px; opacity: 0;
        background: rgba(255,184,77,0.14);
        border: 1.5px solid rgba(255,184,77,0.65);
        color: #FFC46B; font-size: 42px; font-weight: 800; letter-spacing: 1px;
        box-shadow: 0 10px 40px rgba(255,184,77,0.18);
      }

      .cap {
        position: absolute; z-index: 4; left: 60px; right: 60px; bottom: 263px;
        text-align: center; font-size: 54px; line-height: 1.42; font-weight: 700;
        color: #FFFFFF;
        text-shadow: 0 4px 18px rgba(0,0,0,0.9), 0 0 3px rgba(0,0,0,0.95);
      }
      .cap .ch { display: inline-block; }
      .cap .hl { color: #FFC55C; }

      /* ===== 章节切换光扫 ===== */
      .sweep {
        position: absolute; z-index: 4; top: -40%; left: -520px;
        width: 44%; height: 180%; pointer-events: none; opacity: 0;
        background: linear-gradient(100deg,
          rgba(255,255,255,0) 0%, rgba(198,255,224,0.34) 46%, rgba(255,255,255,0) 100%);
        transform: skewX(-14deg);
      }

      /* ===== 图形素材层 ===== */
      .fx { position: absolute; z-index: 3; opacity: 0; pointer-events: none; }
      .fx svg { display: block; width: 100%; height: auto; overflow: visible; }
      .fx-tr     { right: 76px; top: 208px;  width: 226px; }
      .fx-bl     { left: 66px;  bottom: 456px; width: 224px; }
      .fx-center { left: 350px; top: 1146px; width: 380px; }
      .fx-lb     { left: 92px;  top: 1214px; width: 258px; }
      .fx-charge { left: 422px; top: 1108px; width: 236px; }
      .fx-top    { left: 390px; top: 116px;  width: 300px; }
      .fx-label {
        margin-top: 2px; text-align: center;
        font-size: 34px; letter-spacing: 5px; color: #9FD9BC;
        text-shadow: 0 3px 14px rgba(0,0,0,0.85);
      }

      /* 环形数据图文字 */
      .ring-txt {
        position: absolute; left: 0; right: 0; top: 112px; text-align: center;
        font-size: 104px; font-weight: 800; color: #EAF7F0; letter-spacing: -2px;
        text-shadow: 0 6px 30px rgba(91,228,155,0.30);
      }
      .ring-txt .dp {
        display: inline-block; width: 14px; height: 14px; border-radius: 50%;
        background: #EAF7F0; margin: 0 7px 0 3px; vertical-align: 22px;
      }
      .ring-txt .pct { font-size: 54px; color: #FFB84D; margin-left: 4px; }
      .ring-sub {
        position: absolute; left: 0; right: 0; top: 248px; text-align: center;
        font-size: 34px; letter-spacing: 4px; color: #B9CEDD;
      }

      /* 条形数据图（比例型数字都用它：data-fill=0~1） */
      .fx-bar { left: 92px; top: 1212px; width: 896px; }
      .bar-head { display: flex; align-items: baseline; gap: 20px; }
      .bar-head b { font-size: 86px; font-weight: 800; color: #FFB84D; letter-spacing: -2px; }
      .bar-head span { font-size: 38px; color: #C9D8E6; letter-spacing: 2px; }
      .bar-track {
        margin-top: 14px; width: 100%; height: 26px; border-radius: 13px;
        background: rgba(255,255,255,0.10); overflow: hidden;
      }
      .bar-fill {
        display: block; height: 100%; width: 100%; border-radius: 13px;
        transform-origin: left center;
        background: linear-gradient(90deg, #5BE49B 0%, #9BE87F 58%, #FFB84D 100%);
      }
      .bar-foot { margin-top: 16px; font-size: 34px; letter-spacing: 4px; color: #8FA8B8; }
      /* 任何带 data-fill 的元素（SVG rect 或 HTML div）都从左侧生长 */
      .bar-fill, [data-fill] { transform-box: fill-box; transform-origin: left center; }

      /* ===== z5 UI ===== */
      #bar {
        position: absolute; z-index: 5; left: 0; bottom: 0; height: 8px; width: 1080px;
        background: linear-gradient(90deg, #5BE49B 0%, #9BE87F 55%, #FFB84D 100%);
        transform-origin: left center; transform: scaleX(0);
      }
      .vignette {
        position: absolute; inset: 0; z-index: 5; pointer-events: none;
        background: radial-gradient(112% 82% at 50% 44%, transparent 42%, rgba(0,0,0,0.58) 100%);
      }
      .grain {
        position: absolute; inset: 0; z-index: 5; pointer-events: none; opacity: 0.055;
        background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3'/></filter><rect width='180' height='180' filter='url(%23n)'/></svg>");
      }
{{STYLE_CSS}}
    </style>
  </head>
  <body>
    <div
      id="root"
      data-composition-id="main"
      data-start="0"
      data-duration="{{DURATION}}"
      data-width="1080"
      data-height="1920"
      data-fps="30"
    >
      <div class="bg"></div>
      <div class="bg-tint"></div>
      <div class="grid"></div>
      <div class="glow" id="glow"></div>
      <div class="warm" id="warm"></div>

      <div class="win" id="win">
{{VIDEO_SEGMENTS}}
        <div class="win-sheen"></div>
      </div>

      <!-- ================= CONTENT-START =================
           下面是「这条视频专属」的内容层，必须按逐字稿改写：
             #list   要点/痛点列表（默认 3 条，时间由 JS 里的 B.list 推导）
             #side   侧栏清单（默认 3 条，B.side）
             #tag    强调贴片（B.tag）
           用不到的元素直接整块删掉，对应的 GSAP 分支会自动跳过。
      ================================================== -->
      <div class="list" id="list">
        <div class="list-item" id="li1"><i class="list-dot"></i>要点一（改写）</div>
        <div class="list-item" id="li2"><i class="list-dot"></i>要点二（改写）</div>
        <div class="list-item" id="li3"><i class="list-dot"></i>要点三（改写）</div>
      </div>

      <div class="side-list" id="sideList">
        <div class="side-item" id="si1">清单 A</div>
        <div class="side-item" id="si2">清单 B</div>
        <div class="side-item" id="si3">清单 C</div>
      </div>

{{KICKERS}}

      <div class="tag" id="tag1">强调贴片（改写）</div>

{{ASSETS}}

{{CAPTIONS}}

      <!-- ===== 音效层（由 build_html 按场景生成，音量取自 config.audio.sfx） ===== -->
{{SFX}}

      <!-- CONTENT: 需要额外音效（tick/pop/riser）时按下面格式加，落点必须对齐某个视觉事件
      <audio id="t1" class="clip" src="sfx/tick.wav" data-start="10.20" data-duration="0.06" data-volume="0.24"></audio>
      -->

      <div class="sweep" id="sweep"></div>
      <div id="bar"></div>
      <div class="vignette"></div>
      <div class="grain"></div>
    </div>

    <script>
      const tl = gsap.timeline({ paused: true });

      /* ===== 场景版式（由 config.layout.scenes 生成，勿手改） ===== */
{{SCENES_JS}}

      /* 场景时间点（成片秒）。下游所有动效都由它推导，模板里不写死任何时间 */
      const T = LAYOUTS.map((x) => x[0]);
      const DUR = {{DURATION}};

      /* ===== CONTENT BEATS：内容层时间 =====
         默认由场景时间推导，换任何素材都不用改；
         需要精确对齐语音时，直接改这里的数字（成片秒）。 */
      const B = {
        list:    [T[2] + 0.30, T[2] + 2.00, T[2] + 3.80],
        listOut: T[3] - 0.55,
        side:    [T[3] + 0.85, T[3] + 4.20, T[3] + 5.20],
        sideOut: T[4] - 0.45,
        tag:     T[2] + 2.55,
        tagOut:  T[3] - 0.85,
        glow:    [[T[0], 0.85], [T[1], 1.15], [T[2], 0.80], [T[3], 1.00], [T[4], 1.20],
                  [(T[4] + T[5]) / 2, 0.90], [T[5], 1.30], [DUR - 0.1, 0.75]],
        warm:    [[T[4] + 2.95, 0.55, 3.2], [T[5], 0.95, 2.8], [T[5] + 12.8, 0.45, 4.0]],
      };

      /* 场景版式变形 */
      LAYOUTS.forEach(([t, g, r], i) => {
        if (i === 0) return;
        tl.to("#win", {
          left: g.l, top: g.t, width: g.w, height: g.h, borderRadius: r,
          duration: 0.62, ease: "power3.inOut",
        }, t);
      });

      /* 跳剪 punch：默认落在第 2、第 5 个场景，按需增删 */
      [T[1], T[4]].forEach((t) => {
        tl.to("#win", { scale: 1.045, duration: 0.10, ease: "power2.out", overwrite: "auto" }, t)
          .to("#win", { scale: 1.0, duration: 0.22, ease: "power2.inOut", overwrite: "auto" }, t + 0.10);
      });

      /* 窗口内人物推镜：每段独立，与 #win 变形互不干扰（由视频段生成） */
{{KENBURNS_JS}}

      /* 章节切换光扫 */
      T.slice(1).forEach((t, i) => {
        tl.fromTo("#sweep", { xPercent: 0, opacity: 0 },
          { xPercent: 320, opacity: 1, duration: 0.62, ease: "power2.inOut",
            immediateRender: i === 0, overwrite: "auto" }, t - 0.14)
          .to("#sweep", { opacity: 0, duration: 0.14, overwrite: "auto" }, t + 0.34);
      });

      /* 背景光斑漂移（按总时长分两段，不写死秒数） */
      tl.fromTo("#glow", { x: -50, y: 30, scale: 1.0 },
        { x: 60, y: -80, scale: 1.16, duration: DUR * 0.42, ease: "sine.inOut" }, 0)
        .to("#glow", { x: -20, y: 50, scale: 1.04, duration: DUR * 0.58, ease: "sine.inOut" }, DUR * 0.42);

      /* 进度条 */
      tl.fromTo("#bar", { scaleX: 0 }, { scaleX: 1, duration: DUR, ease: "none" }, 0);

      /* 章节标签 */
      {{KICKERS_JS}}
        .forEach(([sel, s, e]) => {
          tl.fromTo(sel, { opacity: 0, y: -14 }, { opacity: 1, y: 0, duration: 0.45 }, s)
            .to(sel, { opacity: 0, duration: 0.35 }, e);
        });

      /* ===== CONTENT：列表 / 贴片 / 侧栏（改写 markup 即可，这里不用动） ===== */
      B.list.forEach((t, i) => {
        const sel = `#li${i + 1}`;
        tl.fromTo(sel, { opacity: 0, x: -50 }, { opacity: 1, x: 0, duration: 0.45, ease: "power2.out" }, t);
        tl.fromTo(`${sel} .list-dot`, { scale: 0.2, opacity: 0 },
          { scale: 1, opacity: 1, duration: 0.34, ease: "back.out(3)" }, t + 0.06);
      });
      tl.to("#list", { opacity: 0, duration: 0.40 }, B.listOut);

      tl.fromTo("#tag1", { opacity: 0, scale: 0.82, y: 16 },
          { opacity: 1, scale: 1, y: 0, duration: 0.45, ease: "back.out(2.2)" }, B.tag)
        .to("#tag1", { rotate: -2.4, duration: 0.09 }, B.tag + 0.49)
        .to("#tag1", { rotate: 1.6, duration: 0.11 }, B.tag + 0.58)
        .to("#tag1", { rotate: 0, duration: 0.13 }, B.tag + 0.69)
        .to("#tag1", { opacity: 0, scale: 0.94, duration: 0.32 }, B.tagOut);

      B.side.forEach((t, i) => {
        tl.fromTo(`#si${i + 1}`, { opacity: 0, x: 40 },
          { opacity: 1, x: 0, duration: 0.42, ease: "power2.out" }, t);
      });
      tl.to("#sideList", { opacity: 0, duration: 0.40 }, B.sideOut);

      /* ===== 字幕：逐字入场 + 关键词脉冲 ===== */
      document.querySelectorAll(".cap").forEach((el) => {
        const s = parseFloat(el.dataset.start);
        const dur = parseFloat(el.dataset.duration) || 0.8;
        const chars = el.querySelectorAll(".ch");
        const stagger = chars.length ? Math.min(0.016, (0.34 * 0.6) / chars.length) : 0.016;
        tl.fromTo(chars, { opacity: 0, y: 14 },
          { opacity: 1, y: 0, duration: 0.16, ease: "power2.out", stagger: stagger }, s);
        const hl = el.querySelector(".hl");
        if (hl) {
          tl.fromTo(hl, { scale: 1 },
            { scale: 1.16, duration: 0.13, yoyo: true, repeat: 1, ease: "power2.out" },
            s + Math.min(0.30, dur * 0.5));
        }
      });

      /* ===== 背景光晕随情绪强弱 ===== */
      B.glow.forEach(([t, v], i) => {
        tl.to("#glow", { opacity: v, duration: i === 0 ? 0.01 : 2.6, ease: "sine.inOut" }, t);
      });

      /* ===== 色温转暖（改 B.warm 控制；留空则不启用） ===== */
      B.warm.forEach(([t, o, d]) => {
        tl.to("#warm", { opacity: o, duration: d, ease: "sine.inOut" }, t);
      });

      /* ===== 图形素材层：入场 / 退场（全部由 data-in / data-out 驱动） ===== */
      document.querySelectorAll(".fx").forEach((el) => {
        const tin = parseFloat(el.dataset.in);
        const tout = parseFloat(el.dataset.out);
        if (isNaN(tin)) return;
        tl.fromTo(el, { opacity: 0, y: 30, scale: 0.82 },
          { opacity: 1, y: 0, scale: 1, duration: 0.52, ease: "back.out(1.7)" }, tin);
        if (!isNaN(tout)) {
          tl.to(el, { opacity: 0, y: -22, scale: 0.90, duration: 0.32, ease: "power2.in" }, tout);
        }
      });

      /* ===== 素材内部动效：按 data-* 约定自动生效，换素材不用改 JS =====
         [data-arc="0.626"]   环形/圆弧按比例绘制（需配 stroke-dasharray）
         [data-fill="0.385"]  条形按比例增长（transform-origin 需 left center）
         [data-draw]          路径描画（需配 stroke-dasharray）
         .loop-item           循环上浮（蒸汽/雾/飘字）
      */
      const fxIn = (el) => {
        const host = el.closest(".fx");
        return host ? parseFloat(host.dataset.in) || 0 : 0;
      };
      document.querySelectorAll("[data-arc]").forEach((el) => {
        const pct = Math.min(Math.max(parseFloat(el.dataset.arc) || 1, 0), 1);
        const C = parseFloat(el.getAttribute("stroke-dasharray")) || 942.5;
        tl.fromTo(el, { strokeDashoffset: C },
          { strokeDashoffset: C * (1 - pct), duration: 1.55, ease: "power2.inOut" }, fxIn(el) + 0.08);
      });
      document.querySelectorAll("[data-fill]").forEach((el) => {
        const pct = Math.min(Math.max(parseFloat(el.dataset.fill) || 1, 0), 1);
        tl.fromTo(el, { scaleX: 0 },
          { scaleX: pct, duration: 1.15, ease: "power2.out" }, fxIn(el) + 0.10);
      });
      document.querySelectorAll("[data-draw]").forEach((el) => {
        const C = parseFloat(el.getAttribute("stroke-dasharray")) || 70;
        tl.fromTo(el, { strokeDashoffset: C },
          { strokeDashoffset: 0, duration: 0.55, ease: "power2.out" }, fxIn(el) + 0.9);
      });
      document.querySelectorAll(".fx").forEach((host) => {
        const items = host.querySelectorAll(".loop-item");
        if (!items.length) return;
        const tin = parseFloat(host.dataset.in) || 0;
        const tout = parseFloat(host.dataset.out);
        // 循环次数由素材存活时长推导，保证素材消失时循环恰好停在端点（确定性）
        const span = isNaN(tout) ? 3 : Math.max(1.3, tout - tin);
        tl.fromTo(items, { y: 12, opacity: 0.10 },
          { y: -14, opacity: 0.9, duration: 1.3, ease: "sine.inOut",
            repeat: Math.max(1, Math.round(span / 1.3) - 1), yoyo: true,
            stagger: 0.24 }, tin);
      });

      window.__timelines = window.__timelines || {};
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
