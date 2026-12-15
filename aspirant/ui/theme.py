"""The "Record" theme, shared by every window. Colours and fonts match the design canvas."""
from __future__ import annotations

from html import escape

CSS = r"""
<style>
@font-face { font-family: 'Cinzel'; src: url('/fonts/Cinzel.ttf') format('truetype'); font-weight: 400 900; }
@font-face { font-family: 'Cormorant'; src: url('/fonts/CormorantGaramond-Italic.ttf') format('truetype'); font-style: italic; font-weight: 300 700; }
:root {
  --bg: #0c0a08; --panel: #110d09; --border: #4a3820; --bronze: #8a6431; --line: #3a2c1a;
  --text: #e8dcc0; --grey: #a89a80; --dim: #7a6e5a; --hi: #eed490; --live: #d9a35a;
  --pos: #8fcc7a; --neg: #e07a64; --warn: #e29a55;
}
html, body { margin: 0; height: 100%; background: var(--bg); overflow: hidden; scrollbar-width: none; }
::-webkit-scrollbar { display: none; }
.nicegui-content { padding: 0 !important; height: 100vh; }
/* The tracker is designed at 360px wide and zoomed as one piece to fit the window (--z is set
   by a small script), so shrinking the window shrinks everything evenly instead of clipping. */
.ar { zoom: var(--z, 1); height: calc(100vh / var(--z, 1)); display: flex; flex-direction: column; background: var(--bg); color: var(--text);
      font-family: 'DejaVu Sans', 'Segoe UI', Verdana, sans-serif; font-size: 13.5px; user-select: none; }
.ar a { color: inherit; text-decoration: none; }
.cin { font-family: 'Cinzel', serif; }
.gold { background: linear-gradient(180deg, #fff4da, #ecd29a 48%, #b98a45); -webkit-background-clip: text; background-clip: text; color: transparent; }
.bar { height: 36px; flex-shrink: 0; display: flex; align-items: center; gap: 5px; padding: 0 7px;
       border-bottom: 1px solid var(--bronze); background: linear-gradient(180deg, #17110b, #0e0b08); }
.bar .title { font-family: 'Cinzel', serif; font-weight: 700; font-size: 14px; white-space: nowrap; min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.bar .btn { flex-shrink: 0; }
.btn { height: 24px; box-sizing: border-box; display: inline-flex; align-items: center; justify-content: center; gap: 5px;
       padding: 0 9px; border: 1px solid var(--line); background: #15110c; color: #c8baa0; font-size: 12.5px;
       white-space: nowrap; cursor: pointer; }
.btn:hover { border-color: var(--bronze); color: var(--hi); }
.btn.on { border-color: var(--live); color: var(--hi); background: rgba(217,163,90,.14); }
.btn.upd { border-color: var(--bronze); color: var(--hi); background: rgba(232,192,74,.10); }
.hero { position: relative; flex-shrink: 0; padding: 10px 13px 9px; border-bottom: 1px solid var(--bronze);
        background: radial-gradient(ellipse at 85% 0%, rgba(217,163,90,.10), transparent 60%), linear-gradient(90deg, #0c0a08, #1c140c); }
.hero .label { font-family: 'Cinzel', serif; font-size: 12px; letter-spacing: 1.6px; color: var(--live); }
.hero .label { white-space: nowrap; flex-shrink: 0; }
.hero .flav { font-family: 'Cormorant', serif; font-style: italic; font-size: 17px; color: #e2d6be; white-space: nowrap; min-width: 0; overflow: hidden; text-overflow: ellipsis;
              text-shadow: 0 1px 3px #000; }
.hero .big { font-family: 'Cinzel', serif; font-weight: 700; font-size: 40px; line-height: 1.12; letter-spacing: 1px; }
.hero .sub { display: flex; justify-content: space-between; gap: 8px; color: var(--grey); font-size: 13px; white-space: nowrap; }
.row { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
.pos { color: var(--pos); } .neg { color: var(--neg); } .grey { color: var(--grey); } .dim { color: var(--dim); }
.hi { color: var(--hi); } .white { color: var(--text); }
.strip { display: grid; gap: 3px; padding: 9px 9px 0; flex-shrink: 0; }
.cell { border: 1px solid var(--line); background: #120d08; padding: 3px 0 2px; text-align: center; cursor: pointer; }
.cell:hover { border-color: var(--bronze); }
.cell .n { font-family: 'Cinzel', serif; font-size: 13px; line-height: 1.25; }
.cell .d { font-size: 12px; line-height: 1.3; }
.cell.live { border-color: var(--live); background: rgba(217,163,90,.14); }
.cell.sel { box-shadow: inset 0 0 0 1px var(--hi); }
.cell.future-free { cursor: default; } .cell.future-free:hover { border-color: var(--line); }
.z .tier { font-size: 11.5px; color: var(--dim); margin-left: 4px; }
.z.here .tier { font-family: 'DejaVu Sans', sans-serif; color: var(--live); }
.cell.future { cursor: default; } .cell.future .n, .cell.future .d { color: var(--dim); }
.zones { flex: 1; min-height: 0; display: flex; flex-direction: column; padding: 8px 9px 6px; }
/* Bottom-up list that wraps rows it can't fit into a hidden second column, so a row is
   either shown whole or not at all (never cut in half). Rows arrive newest first. */
.zlist { flex: 1; min-height: 0; overflow: hidden; display: flex; flex-direction: column-reverse; flex-wrap: wrap; align-content: flex-start;
         justify-content: flex-end; }   /* few zones: they sit at the top, right under the act line */
.zlist > .z { width: 100%; box-sizing: border-box; }
.zones .head { flex-shrink: 0; font-size: 11.5px; color: var(--dim); padding: 0 5px 4px; margin-bottom: 2px; display: flex; justify-content: space-between; border-bottom: 1px solid var(--line); }
.z { display: flex; align-items: center; gap: 8px; min-height: 25px; padding: 0 5px; font-size: 13.5px; flex-shrink: 0; }
.z .nm { flex: 1; min-width: 0; color: var(--grey); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.z .t { color: var(--text); white-space: nowrap; }
.z .df { width: 58px; text-align: right; white-space: nowrap; font-size: 13px; }
.z.town .nm { color: var(--dim); }
.z.here { background: linear-gradient(90deg, rgba(217,163,90,.18), rgba(217,163,90,0)); box-shadow: inset 2px 0 0 var(--live); }
.z.here .nm { font-family: 'Cinzel', serif; color: var(--hi); padding-left: 3px; }
.z.here .t { color: var(--hi); }
.foot { height: 28px; flex-shrink: 0; display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 0 10px;
        font-size: 13px; color: var(--grey); background: #120d08; border-top: 1px solid var(--line); white-space: nowrap; }
.dot { display: inline-block; width: 7px; height: 7px; border-radius: 4px; margin-right: 5px; }
.msg { flex: 1; min-height: 0; overflow: hidden; display: flex; flex-direction: column; flex-wrap: wrap; align-content: flex-start;
       justify-content: flex-start; gap: 6px; padding: 18px 16px 12px; text-align: center; }
.msg > div { width: 100%; }
.msg .t1 { font-family: 'Cinzel', serif; font-size: 15px; color: var(--hi); }
.msg .t2 { color: var(--grey); font-size: 13px; line-height: 1.45; }
.progress { width: 80%; height: 4px; background: #241b10; } .progress > div { height: 100%; background: var(--live); }
.sec { position: relative; margin: 14px 9px 0; border: 1px solid var(--border); background: var(--panel); padding: 12px 9px 8px; flex-shrink: 0; }
.sec > .st { position: absolute; left: 8px; top: -9px; background: var(--bg); padding: 0 5px; font-family: 'Cinzel', serif;
             font-weight: 600; font-size: 12.5px; color: var(--live); white-space: nowrap; }
.sec > .sr { position: absolute; right: 8px; top: -8px; background: var(--bg); padding: 0 5px; font-size: 11.5px; color: var(--grey); }
.lnfit { position: fixed; inset: 0; background: #0a0806; overflow: hidden; }
/* The launcher is drawn on a fixed 640x410 stage and scaled to fit the window, so Windows
   display scaling (125%, 150%...) never pushes text around. --s is set by a small script. */
.ln { position: absolute; left: 50%; top: 50%; width: 640px; height: 410px; overflow: hidden;
      transform: translate(-50%, -50%) scale(var(--s, 1)); transform-origin: 50% 50%;
      background: #0c0a08; color: var(--text); font-family: 'DejaVu Sans', 'Segoe UI', Verdana, sans-serif; user-select: none; }
.ln .art { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 50% 35%; }
.ln .shade { position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 36%, rgba(7,6,5,.30), rgba(7,6,5,.90) 74%); }
.ln .noart { position: absolute; inset: 0;
      background: radial-gradient(ellipse 60% 45% at 50% 30%, rgba(178,128,62,.20), transparent 70%),
                  radial-gradient(ellipse 90% 50% at 50% 115%, rgba(110,70,28,.22), transparent 70%),
                  linear-gradient(180deg, #110d09, #0a0806); }
.ln .frame { position: absolute; inset: 9px 9px 43px; border: 1px solid rgba(138,100,49,.38); pointer-events: none; }
.ln .frame::after { content: ""; position: absolute; inset: 3px; border: 1px solid rgba(138,100,49,.14); }
.ln .head { position: absolute; left: 0; right: 0; top: 58px; text-align: center; }
.ln .name { display: inline-block; font-family: 'Cinzel', serif; font-weight: 600; font-size: 38px; line-height: 1.1; letter-spacing: 4px; white-space: nowrap;
      filter: drop-shadow(0 2px 3px rgba(0,0,0,.9)) drop-shadow(0 0 16px rgba(217,163,90,.22)); }
.ln .rule { display: flex; align-items: center; justify-content: center; gap: 10px; margin: 15px auto 15px; }
.ln .rule i { display: block; width: 120px; height: 1px; }
.ln .rule i:first-child { background: linear-gradient(to right, rgba(138,100,49,0), #a07a40); }
.ln .rule i:last-child { background: linear-gradient(to left, rgba(138,100,49,0), #a07a40); }
.ln .rule b { width: 5px; height: 5px; border-radius: 50%; border: 1px solid #c49a55; background: #1a130b; }
.ln .tag { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 500; font-size: 19px; line-height: 1.35; color: #ddd5c6;
      text-shadow: 0 1px 3px #000; white-space: nowrap; }
.ln .picks { position: absolute; left: 52px; right: 52px; top: 246px; display: flex; gap: 18px; }
.ln .pick { position: relative; flex: 1 1 0; min-width: 0; height: 72px; display: flex; flex-direction: column; align-items: center; justify-content: center;
      background: linear-gradient(180deg, rgba(36,27,16,.95), rgba(14,11,8,.95)); border: 1px solid #8a6431; cursor: pointer;
      box-shadow: inset 0 0 0 3px rgba(12,10,8,.9), inset 0 0 0 4px rgba(138,100,49,.22), 0 6px 18px rgba(0,0,0,.65);
      transition: border-color .15s, box-shadow .15s; }
.ln .pick:hover { border-color: #d9a35a; box-shadow: inset 0 0 0 3px rgba(12,10,8,.9), inset 0 0 0 4px rgba(217,163,90,.35),
      0 0 18px rgba(217,163,90,.16), 0 6px 18px rgba(0,0,0,.65); }
.ln .pick .t { font-family: 'Cinzel', serif; font-size: 18px; letter-spacing: 1.5px; color: #f5e9cc; text-shadow: 0 1px 2px #000; white-space: nowrap; }
.ln .pick .s { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 500; font-size: 15px; color: #c9bca4; margin-top: 3px; white-space: nowrap; }
.ln .pick.off { cursor: default; border-color: #4a3820; background: linear-gradient(180deg, rgba(24,19,12,.9), rgba(12,10,8,.9)); }
.ln .pick.off:hover { border-color: #4a3820; box-shadow: inset 0 0 0 3px rgba(12,10,8,.9), inset 0 0 0 4px rgba(138,100,49,.12), 0 6px 18px rgba(0,0,0,.65); }
.ln .pick.off .t { color: #9c907a; } .ln .pick.off .s { color: #7a6e5a; }
.ln .soon { position: absolute; top: -8px; left: 50%; transform: translateX(-50%); padding: 0 8px; background: #0c0a08;
      font-family: 'Cinzel', serif; font-size: 9.5px; letter-spacing: 2px; color: #a08a5c; white-space: nowrap; line-height: 15px; }
.ln .lfoot { position: absolute; left: 0; right: 0; bottom: 0; height: 34px; background: linear-gradient(180deg, #15100a, #0e0b08); border-top: 1px solid #8a6431;
      display: flex; align-items: center; gap: 10px; padding: 0 9px 0 14px; font-size: 11.5px; color: #7f7f7f; white-space: nowrap; }
.ln .tick { display: flex; align-items: center; gap: 7px; color: #b5ab9a; cursor: pointer; }
.ln .tick .box { width: 12px; height: 12px; box-sizing: border-box; border: 1px solid #6b4d26; background: #0c0a08;
      display: inline-flex; align-items: center; justify-content: center; font-size: 10px; line-height: 1; color: var(--pos); }
.ln .tick:hover .box { border-color: #a07a40; }
.ln .ver { color: #5f5446; font-size: 10.5px; }
.ln .lbtn { height: 22px; box-sizing: border-box; display: flex; align-items: center; gap: 6px; padding: 0 10px; border: 1px solid #6b4d26;
      background: linear-gradient(#241b12, #120e0a); font-family: 'Cinzel', serif; font-size: 12px; letter-spacing: .5px; color: #d9c48a; cursor: pointer; }
.ln .lbtn:hover, .ln .lbtn.on { border-color: var(--live); color: #efe3c8; }
.ln .menu { position: absolute; right: 74px; bottom: 40px; width: 250px; background: rgba(12,10,8,.97); border: 1px solid #8a6431;
      box-shadow: inset 0 0 0 1px #2a1f12, 0 6px 18px rgba(0,0,0,.8); }
.ln .menu .mt { padding: 8px 12px 6px; font-family: 'Cinzel', serif; font-size: 11px; letter-spacing: 2px; color: #a08a5c; }
.ln .menu .mi { display: flex; align-items: center; justify-content: space-between; padding: 8px 12px; border-top: 1px solid #241b10; }
.ln .menu a.mi { cursor: pointer; } .ln .menu a.mi:hover { background: rgba(217,163,90,.08); }
.ln .menu .mi .n { display: block; font-family: 'Cinzel', serif; font-size: 13px; color: #efe3c8; }
.ln .menu .mi .d { display: block; font-size: 10px; color: #8f8f8f; margin-top: 2px; }
.ln .menu .mi.later { opacity: .55; } .ln .menu .mi.later .n { color: #a9a9a9; }
.ln .menu .go { font-size: 11px; color: #a08a5c; }
.ln .menu a.drag { cursor: grab; } .ln .menu a.drag:active { cursor: grabbing; }
/* Death Counter attached inside the tracker */
.dpanel { position: relative; flex-shrink: 0; display: flex; align-items: center; gap: 12px; margin: 8px 9px 0; padding: 8px 12px 8px 14px;
      border: 1px solid var(--line); background: radial-gradient(ellipse 60% 120% at 12% 50%, rgba(120,40,24,.22), transparent 70%), #110d09; }
.dp-num { font-family: 'Cinzel', serif; font-weight: 700; font-size: 40px; line-height: 1; min-width: 38px; text-align: center;
      filter: drop-shadow(0 2px 2px rgba(0,0,0,.9)) drop-shadow(0 0 10px rgba(217,163,90,.2)); transition: filter .3s; }
.dp-num.hot { filter: drop-shadow(0 0 12px rgba(224,122,100,.95)) drop-shadow(0 0 4px rgba(224,122,100,.9)); }
.dp-mid { flex: 1; min-width: 0; padding-right: 16px; }
/* Short windows keep the Death Counter, just slimmer (only the Deaths button hides it). */
/* The timer block and the Death Counter keep their full size. When the window gets short, the
   parts in between give way instead, in this order: the hint line, the "Act · zones" line,
   the zone list, the act strip, the waiting message (a small script measures the free room). */
html[data-nozones] .zones, html[data-nostrip] .strip, html[data-nomsg] .msg { display: none; }
.ar > .foot { margin-top: auto; }   /* footer always on the bottom edge */
/* Compact (small window, nothing between the timer and the counter): both boxes share the
   spare height and their numbers grow with it, capped by the width so nothing overflows. */
html[data-compact] .ar > .hero { flex: 3 1 0; min-height: 96px; container-type: size; display: flex; flex-direction: column; justify-content: center; }
html[data-compact] .hero .big { font-size: clamp(40px, min(calc((100cqh - 52px) / 1.15), 21cqw), 130px); }
html[data-compact] .ar > .dpanel { flex: 2 1 0; min-height: 70px; container-type: size; margin-bottom: 8px; }
html[data-compact] .dp-num { font-size: clamp(40px, min(calc(100cqh - 20px), 30cqw), 120px); min-width: 1ch; }
html[data-compact] .dp-label { font-size: clamp(11.5px, 13cqh, 17px); }
html[data-compact] .dp-cap { font-size: clamp(16.5px, 21cqh, 28px); }
html[data-compact] .dp-stats { font-size: clamp(12px, 12cqh, 16px); }
html[data-short] .msg .t2.hint { display: none; }
/* The zone you're in always fits whole: short windows drop the "Act · zones" line first. */
html[data-short] .zones .head { display: none; }
html[data-short] .zones { padding: 5px 9px 4px; }
.dp-label { font-family: 'Cinzel', serif; font-weight: 600; font-size: 11.5px; letter-spacing: 1.6px; color: var(--live); text-transform: uppercase;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.dp-char { color: var(--hi); text-transform: none; letter-spacing: .5px; }
.dp-cap { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 600; font-size: 16.5px; line-height: 1.2; color: #f3ead6;
      margin: 2px 0 3px; text-shadow: 0 1px 2px #000; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.dp-stats { display: flex; align-items: center; gap: 7px; font-size: 12px; color: var(--grey); white-space: nowrap; }
.dp-stats b { font-weight: 400; color: var(--text); } .dp-stats b.neg { color: var(--neg); }
.dp-stats .sep { width: 3px; height: 3px; border-radius: 50%; background: #6b4d26; }
.dp-pop { position: absolute; top: 5px; right: 5px; width: 20px; height: 20px; display: flex; align-items: center; justify-content: center;
      color: var(--dim); border: 1px solid transparent; cursor: pointer; }
.dp-pop:hover { color: var(--hi); border-color: var(--bronze); background: #15110c; }
/* Death Counter: sizes follow the window (vmin), with room around every edge.
   Main block and footer share one column, so they can never overlap. */
.dc { position: relative; height: 100vh; box-sizing: border-box; padding: 5vmin 7vmin 4vmin; overflow: hidden;
      display: flex; flex-direction: column; align-items: center; text-align: center;
      background: radial-gradient(ellipse 70% 60% at 50% 42%, rgba(120,40,24,.20), transparent 70%),
                  radial-gradient(ellipse 80% 70% at 50% 45%, rgba(178,128,62,.10), transparent 75%), #0c0a08;
      color: var(--text); font-family: 'DejaVu Sans', 'Segoe UI', Verdana, sans-serif; user-select: none; }
.dc::before { content: ""; position: absolute; inset: 2.2vmin; border: 1px solid rgba(138,100,49,.30); pointer-events: none; }
.dc-main { flex: 1; min-height: 0; width: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.dc-label { display: flex; align-items: center; gap: 2.4vmin; font-family: 'Cinzel', serif; font-weight: 600;
      font-size: clamp(10px, 4.4vmin, 22px); letter-spacing: .3em; color: var(--live); text-transform: uppercase; }
.dc-label i { display: block; width: 9vmin; height: 1px; }
.dc-label i:first-child { background: linear-gradient(to right, rgba(138,100,49,0), #a07a40); }
.dc-label i:last-child { background: linear-gradient(to left, rgba(138,100,49,0), #a07a40); }
.dc-num { font-family: 'Cinzel', serif; font-weight: 700; font-size: clamp(36px, 30vmin, 300px); line-height: 1.02;
      margin: .4vmin 0 .8vmin; filter: drop-shadow(0 2px 3px rgba(0,0,0,.9)) drop-shadow(0 0 18px rgba(217,163,90,.22)); }
.dc-char { font-family: 'Cinzel', serif; font-size: clamp(11px, 4.4vmin, 24px); letter-spacing: .06em; color: var(--hi);
      max-width: 100%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.dc-cap { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 600; font-size: clamp(15px, 6vmin, 34px); line-height: 1.2;
      color: #f3ead6; margin-top: 1vmin; max-width: 100%; text-shadow: 0 1px 2px #000, 0 0 8px rgba(0,0,0,.8);
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.dc-chat { margin-top: 1.6vmin; font-size: clamp(10px, 3.8vmin, 18px); color: var(--grey); }
.dc-chat b { font-family: 'Cinzel', serif; color: var(--hi); border: 1px solid var(--live); background: rgba(217,163,90,.12); padding: 0 .5em; }
.dc-foot { flex-shrink: 0; margin-top: 1.6vmin; padding-top: 1.4vmin; border-top: 1px solid rgba(138,100,49,.25);
      display: flex; justify-content: center; align-items: center; gap: 2.4vmin;
      font-size: clamp(11px, 3.6vmin, 16px); color: var(--grey); white-space: nowrap; }
.dc-foot b { font-weight: 400; color: var(--text); } .dc-foot b.neg { color: var(--neg); }
.dc-foot .sep { width: 4px; height: 4px; border-radius: 50%; background: #6b4d26; }
@media (max-height: 215px) { .dc-foot { display: none; } }   /* very short windows keep the number and the caption */
.dc-tools { position: absolute; top: 3.6vmin; right: 3.6vmin; display: flex; gap: 4px; opacity: 0; transition: opacity .2s; z-index: 2; }
.dc:hover .dc-tools { opacity: 1; }
@keyframes dcFlash { 0% { transform: scale(1.18); filter: drop-shadow(0 0 22px rgba(224,122,100,.95)); } 100% { transform: scale(1); } }
.dc-num.flash { animation: dcFlash .9s ease-out; }
@keyframes arPulse { 0%,100% { opacity: 1 } 50% { opacity: .55 } }
.pulse { animation: arPulse 1.6s ease-in-out infinite; }

/* ---- Campaign Tracker (card layout) ---- */
.tk-bar { flex-shrink: 0; height: 30px; display: flex; align-items: center; gap: 4px; padding: 0 6px 0 6px; border-bottom: 1px solid #241b10;
          background: linear-gradient(180deg, #15100b, #0e0b08); }
.tk-bar .btn { height: 21px; }
.tk-title { flex: 1; min-width: 0; padding-left: 4px; font-family: 'Cinzel', serif; font-weight: 700; font-size: 12px; letter-spacing: 1px; color: #8f7a55;
            white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hv { opacity: 0; transition: opacity .2s; }
.ar:hover .hv { opacity: 1; }
.tk-card { flex-shrink: 0; margin: 10px 10px 0; display: flex; flex-direction: column; }
.tk-card .kc { flex: 1; }
.tk-sec { flex-shrink: 0; margin: 12px 10px 0; }
.tk-sec.grow { flex: 1 1 0; min-height: 52px; display: flex; flex-direction: column; }
.tk-sh { display: flex; justify-content: space-between; gap: 10px; font-family: 'Cinzel', serif; font-size: 11.5px; letter-spacing: 1.5px;
         text-transform: uppercase; color: #b08a52; padding: 0 2px 6px; white-space: nowrap; }
.tk-sh span:last-child { font-family: 'DejaVu Sans', sans-serif; letter-spacing: 0; text-transform: none; color: #7a6e5a; overflow: hidden; text-overflow: ellipsis; }
.tk-acts { display: grid; gap: 4px; }
.tk-a { border: 1px solid #3a2c1a; border-radius: 4px; background: #120d08; text-align: center; padding: 4px 0 3px; cursor: pointer; }
.tk-a:hover { border-color: var(--bronze); }
.tk-a .n { font-family: 'Cinzel', serif; font-size: 13px; color: var(--text); line-height: 1.25; }
.tk-a .d { font-size: 11.5px; line-height: 1.3; white-space: nowrap; }
.tk-a.now { border-color: var(--live); background: rgba(217,163,90,.12); }
.tk-a.sel { box-shadow: inset 0 0 0 1px var(--hi); }
.tk-a.fut { cursor: default; } .tk-a.fut:hover { border-color: #3a2c1a; } .tk-a.fut .n, .tk-a.fut .d { color: #5f5446; }
/* rows: newest first in the page, drawn bottom-up; rows that don't fit drop out whole */
.tk-list { flex: 0 1 auto; min-height: 0; border: 1px solid #2e2416; border-radius: 4px; overflow: hidden; display: flex; flex-direction: column; }
.tk-rows { flex: 1; min-height: 0; overflow: hidden; display: flex; flex-direction: column-reverse; flex-wrap: wrap; align-content: flex-start; justify-content: flex-end; }
.tk-z { width: 100%; box-sizing: border-box; display: flex; align-items: center; gap: 8px; height: 25px; flex-shrink: 0; padding: 0 10px;
        font-size: 13px; border-bottom: 1px solid #1c150d; }
.tk-z .nm { flex: 1; min-width: 0; color: #b9ac92; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tk-z .nm i { font-style: normal; color: #7a6e5a; font-size: 11.5px; margin-left: 5px; }
.tk-z .t { color: var(--text); white-space: nowrap; } .tk-z .df { width: 64px; text-align: right; font-size: 12.5px; white-space: nowrap; }
.tk-z.town .nm { color: var(--dim); }
.tk-z.here { background: linear-gradient(90deg, rgba(217,163,90,.16), rgba(217,163,90,0)); box-shadow: inset 2px 0 0 var(--live); }
.tk-z.here .nm { font-family: 'Cinzel', serif; color: var(--hi); } .tk-z.here .t { color: var(--hi); } .tk-z.here .nm i { color: var(--live); }
.tk-tot { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 4px; }
.tk-tot > div { border: 1px solid #3a2c1a; border-radius: 4px; background: #120d08; text-align: center; padding: 4px 0; }
.tk-tot .k { font-family: 'Cinzel', serif; font-size: 10.5px; letter-spacing: 1px; text-transform: uppercase; color: #a08a5c; }
.tk-tot .v { font-size: 14px; margin-top: 1px; }
.tk-msg { font-size: 13px; color: var(--grey); line-height: 1.5; text-align: center; padding: 6px 8px; }
.ar > :last-child { margin-bottom: 10px; }
.gone { display: none !important; }
/* nothing below the card: it grows into the window, numbers scale with it (capped by the width) */
html[data-compact] .tk-card { flex: 1 1 0; container-type: size; margin-bottom: 10px; }
html[data-compact] .tk-card .kc { display: flex; flex-direction: column; justify-content: center; }
html[data-compact] .tk-card .kc-time { font-size: clamp(60px, min(calc(60px + (100cqh - 250px) * .55), 21cqw), 150px); }
html[data-compact] .tk-card .kc-dnum { font-size: clamp(44px, min(calc(44px + (100cqh - 250px) * .25), 15cqw), 90px); }
html[data-compact] .tk-card .kc-where { font-size: clamp(18px, calc(18px + (100cqh - 250px) * .06), 26px); }
</style>
"""


def clock(seconds: float | None, hours: bool = True) -> str:
    """2:21:11 / 4:05."""
    if seconds is None:
        return "—"
    s = int(round(max(0, seconds)))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h or hours:
        return f"{h}:{m:02d}:{sec:02d}"
    return f"{m}:{sec:02d}"


def short(seconds: float | None) -> str:
    """Zone-sized times: 4:05, or 1:02:03 when over an hour."""
    if seconds is None:
        return "—"
    return clock(seconds, hours=seconds >= 3600)


def diff(seconds: float | None) -> tuple[str, str]:
    """('-0:19', 'pos') ; faster is green."""
    if seconds is None:
        return "", "grey"
    sign = "-" if seconds < 0 else "+"
    return sign + short(abs(seconds)), ("pos" if seconds < 0 else "neg" if seconds > 0 else "grey")


def esc(text) -> str:
    return escape(str(text or ""))
