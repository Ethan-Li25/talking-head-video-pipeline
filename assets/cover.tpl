<!doctype html>
<html lang="zh-CN" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="../gsap.min.js"></script>
    <style>
      * { margin: 0; padding: 0; box-sizing: border-box; }
      @font-face {
        font-family: "HeiCN";
        src: url("../fonts/simhei.ttf") format("truetype");
        font-weight: 400;
        font-display: block;
      }
      html, body {
        width: 1080px; height: 1920px; overflow: hidden;
        background: #06090D;
        font-family: "HeiCN", sans-serif;
      }
      #root { position: relative; width: 1080px; height: 1920px; overflow: hidden; }

      /* 首帧画面（与正片首段同构图、同 object-position） */
      .hero { position: absolute; inset: 0; z-index: 0; background: #000; }
      .hero video {
        width: 100%; height: 100%; object-fit: cover; object-position: center 22%;
        filter: contrast(1.06) saturate(1.10) brightness(0.97);
      }

      /* 上/下压暗，把画面收进黑场，顺带吃掉顶部的杂物 */
      .top-scrim {
        position: absolute; left: 0; right: 0; top: 0; height: 34%; z-index: 1;
        background: linear-gradient(180deg,
          rgba(4,8,12,0.86) 0%, rgba(4,8,12,0.55) 26%, rgba(4,8,12,0.18) 62%, rgba(4,8,12,0) 100%);
      }
      .bot-scrim {
        position: absolute; left: 0; right: 0; bottom: 0; height: 62%; z-index: 1;
        background: linear-gradient(180deg,
          rgba(4,8,12,0) 0%, rgba(4,8,12,0.42) 28%, rgba(4,8,12,0.80) 52%, rgba(4,8,12,0.95) 78%, #04080C 100%);
      }
      .vignette {
        position: absolute; inset: 0; z-index: 2; pointer-events: none;
        background: radial-gradient(108% 76% at 50% 34%, transparent 40%, rgba(0,0,0,0.62) 100%);
      }
      .grain {
        position: absolute; inset: 0; z-index: 2; pointer-events: none; opacity: 0.055;
        background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3'/></filter><rect width='180' height='180' filter='url(%23n)'/></svg>");
      }

      /* ===== 文案块 ===== */
      .chip {
        position: absolute; z-index: 3; left: 88px; top: 1168px;
        display: inline-flex; align-items: center;
        padding: 16px 30px 16px 28px; border-radius: 14px;
        background: rgba(91,228,155,0.13);
        border: 1.5px solid rgba(91,228,155,0.55);
        font-size: 44px; font-weight: 800; letter-spacing: 2px; color: #CFF6E2;
      }
      .chip b { color: #FFB84D; font-size: 54px; margin-right: 14px; letter-spacing: 0; }
      .dp {
        display: inline-block; width: 9px; height: 9px; border-radius: 50%;
        background: #FFB84D; margin: 0 6px 0 2px; vertical-align: 1px;
      }

      .title {
        position: absolute; z-index: 3; left: 88px; top: 1296px;
        font-size: 118px; line-height: 1.16; font-weight: 800;
        color: #FFFFFF; letter-spacing: 1px;
        text-shadow: 0 8px 40px rgba(0,0,0,0.85);
      }

      .price {
        position: absolute; z-index: 3; left: 88px; top: 1612px;
        display: flex; align-items: center; gap: 20px;
        font-size: 56px; font-weight: 800; color: #FFC55C; letter-spacing: 3px;
      }
      .price .rule {
        width: 56px; height: 6px; border-radius: 3px;
        background: linear-gradient(90deg, #5BE49B, #FFB84D);
      }

      .brand {
        position: absolute; z-index: 3; left: 88px; bottom: 92px;
        font-size: 32px; letter-spacing: 8px; color: rgba(200,220,235,0.62);
      }

      .bar {
        position: absolute; left: 0; bottom: 0; width: 1080px; height: 10px;
        background: linear-gradient(90deg, #5BE49B 0%, #9BE87F 55%, #FFB84D 100%);
      }
{{STYLE_CSS}}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="cover5" data-start="0" data-duration="1"
         data-width="1080" data-height="1920" data-fps="30">
      <div class="hero">
        <video id="cv" src="../a.mp4" muted playsinline
               data-start="0" data-duration="1" data-media-start="{{COVER_T}}"></video>
      </div>

      <div class="top-scrim"></div>
      <div class="bot-scrim"></div>
      <div class="vignette"></div>
      <div class="grain"></div>

      <div class="chip">{{COVER_CHIP}}</div>
      <div class="title">{{COVER_TITLE}}</div>
      <div class="price"><i class="rule"></i>{{COVER_SUB}}</div>
      <div class="brand">{{COVER_BRAND}}</div>

      <div class="bar"></div>
    </div>
    <script>
      const tl = gsap.timeline({ paused: true });
      window.__timelines = window.__timelines || {};
      window.__timelines["cover5"] = tl;
    </script>
  </body>
</html>
