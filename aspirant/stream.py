"""The stream overlay: a plain web page for an OBS Browser Source.

  http://127.0.0.1:<port>/stream                 stacked card (about 400x250)
  http://127.0.0.1:<port>/stream?layout=strip    wide strip for a screen edge (about 880x110)
  add &bg=none for no backing plate, &bg=solid for an opaque one

It's a separate, light page (no NiceGUI connection), so it stays sharp at any size in OBS,
can be transparent, and simply keeps its last picture if the app is closed. It polls
/stream/data twice a second. Only what's already on the tracker is shown: no chat, no
account names.
"""
from __future__ import annotations

import itertools
import threading
import time
from datetime import datetime

from . import areas
from .ui.theme import clock, diff, short


class StreamFeed:
    """Turns engine snapshots into what the overlay shows, plus short pop-ups for moments
    viewers care about (new map, level up). Shared by every open overlay."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.lock = threading.Lock()
        self.ids = itertools.count(1)
        self.toasts: list[dict] = []           # newest last
        self.seen: dict = {}                    # what the last poll saw, to spot changes
        self.deaths: dict = {}                  # caption state (same rules as the tracker)

    def _toast(self, text: str, kind: str) -> None:
        self.toasts.append({"id": next(self.ids), "text": text, "kind": kind, "at": time.time()})
        del self.toasts[:-10]

    def data(self) -> dict:
        from .ui.pages import _death_tick       # same caption picking as the tracker
        ctx = self.ctx
        snap = ctx.engine.snapshot(datetime.now(), ctx.game_running())
        run, maps = snap["run"], snap.get("maps")
        live = bool(run and run["status"] == "live")
        complete = bool(run and run["status"] == "complete" and run["character"] == snap["deaths_char"])
        out = {"deaths": snap["deaths"], "char": snap["deaths_char"] or ""}

        if live:
            paused = snap["paused"] or run.get("away")
            d, c = diff(run["vs_last"])
            where = f'Act {run["zone_act"]} · {run["zone"]}' if run["zone_act"] else (run["zone"] or "")
            out.update(mode="campaign", label="Paused" if paused else "Campaign", time=clock(run["elapsed"]),
                       sub=where, side=f"{d} vs last" if d else "", side_cls=c, paused=bool(paused))
        elif maps:
            cur = maps["cur"]
            avg = maps["today"]["avg"]
            out.update(mode="maps", label="In map" if maps["in_map"] else "Last map", time=clock(cur["seconds"]),
                       sub=f'{cur["name"]} · {cur["tier"]}', side=f"avg {short(avg)}" if avg else "",
                       side_cls="grey", paused=bool(snap["paused"]))
        elif complete:
            out.update(mode="complete", label="Campaign complete", time=clock(run["elapsed"]),
                       sub=f'{run["character"]} · {run["char_class"] or ""}', side="", side_cls="grey", paused=False)
        else:
            out.update(mode="waiting", label="Campaign", time="0:00:00", sub="Waiting for a new character",
                       side="", side_cls="grey", paused=False)

        with self.lock:
            _death_tick(ctx, self.deaths, snap["deaths"])
            out["caption"] = self.deaths.get("caption", "")
            # pop-ups: a new map, a level-up (not on the first poll)
            key = (maps["cur"]["name"], maps["cur"]["start"]) if maps else None
            level = run["level"] if run else None
            if self.seen:
                if maps and maps["in_map"] and key != self.seen.get("map"):
                    self._toast(f'New map · {maps["cur"]["name"]} {maps["cur"]["tier"]}', "map")
                if live and level and self.seen.get("level") and level > self.seen["level"]:
                    self._toast(f"Level {level}", "level")
            self.seen = {"map": key, "level": level}
            out["toasts"] = [t for t in self.toasts if time.time() - t["at"] < 8]
        return out


STREAM_HTML = r"""<!doctype html>
<html><head><meta charset="utf-8"><title>Aspirant's Record · Stream</title>
<style>
@font-face { font-family: 'Cinzel'; src: url('/fonts/Cinzel.ttf') format('truetype'); font-weight: 400 900; }
@font-face { font-family: 'Cormorant'; src: url('/fonts/CormorantGaramond-Italic.ttf') format('truetype'); font-style: italic; font-weight: 300 700; }
html, body { margin: 0; height: 100%; overflow: hidden; background: transparent; }
/* Drawn on a fixed stage and scaled to the Browser Source size, so it looks the same at any size. */
.stage { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%) scale(var(--s, 1)); transform-origin: 50% 50%;
         font-family: 'DejaVu Sans', 'Segoe UI', Verdana, sans-serif; color: #e8dcc0; }
.stack { width: 400px; height: 250px; }
.strip { width: 880px; height: 110px; }
.plate { position: absolute; inset: 0; border: 1px solid rgba(176,130,64,.72); border-radius: 5px;
         background: linear-gradient(180deg, rgba(18,13,9,.90), rgba(10,8,6,.86));
         box-shadow: inset 0 1px 0 rgba(255,222,165,.10), 0 4px 18px rgba(0,0,0,.55);
         backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px); }
.bg-none .plate { display: none; }
.bg-solid .plate { background: #0c0a08; }
/* Readable over bright scenes: every text gets a dark outline. */
.o { text-shadow: 0 0 3px #000, 0 0 3px #000, 0 2px 4px #000, 1px 1px 0 #000, -1px -1px 0 #000, 1px -1px 0 #000, -1px 1px 0 #000,
              2px 0 0 #000, -2px 0 0 #000, 0 2px 0 #000, 0 -2px 0 #000; }
.gold { background: linear-gradient(180deg, #fffaf0, #f6dfa8 50%, #dcae62); -webkit-background-clip: text; background-clip: text; color: transparent;
        filter: drop-shadow(0 0 1px #000) drop-shadow(0 0 1px #000) drop-shadow(0 2px 3px rgba(0,0,0,.9)); }
.label { font-family: 'Cinzel', serif; font-weight: 700; font-size: 18px; letter-spacing: 2.5px; text-transform: uppercase; color: #f2c47a; }
.time { font-family: 'Cinzel', serif; font-weight: 700; line-height: 1; font-variant-numeric: tabular-nums; }
.sub { font-family: 'Cinzel', serif; font-weight: 700; color: #ffffff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.side { font-family: 'Cinzel', serif; font-size: 18px; font-weight: 700; letter-spacing: .5px; white-space: nowrap; } .pos { color: #9fe08a; } .neg { color: #ff8a72; } .grey { color: #efe4cc; }
.dnum { font-family: 'Cinzel', serif; font-weight: 700; line-height: 1; text-align: center; }
.dlab { font-family: 'Cinzel', serif; font-weight: 700; font-size: 17px; letter-spacing: 1.5px; color: #f2c47a; text-transform: uppercase;
        white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.dlab b { color: #fff0c4; font-weight: 700; letter-spacing: .5px; text-transform: none; }
.cap { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 700; color: #ffffff; line-height: 1.12; letter-spacing: .2px;
       display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.paused .time { opacity: .8; }
@keyframes pop { 0% { transform: scale(1.25); filter: drop-shadow(0 0 16px rgba(224,122,100,1)) drop-shadow(0 0 2px #000); } 100% { transform: scale(1); } }
.hit { animation: pop .9s ease-out; }
.rule { height: 1px; background: linear-gradient(to right, rgba(176,130,64,.75), rgba(176,130,64,.15)); }
.hd { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; }
.time { margin-left: -2px; }        /* Cinzel digits sit a touch right of the text edge */
/* stacked card: one left edge, 8px rhythm */
.stack .in { position: absolute; inset: 14px 20px 15px; display: flex; flex-direction: column; }
.stack .time { font-size: 74px; margin-top: 2px; }
.stack .sub { font-size: 23px; margin-top: 4px; }
.stack .rule { margin: 12px 0 11px; }
.stack .dead { display: flex; align-items: center; gap: 14px; min-height: 0; }
.stack .dnum { font-size: 56px; }
.stack .dmid { min-width: 0; flex: 1; } .stack .cap { font-size: 22px; margin-top: 3px; }
/* wide strip: timer block | deaths block */
.strip .in { position: absolute; inset: 10px 22px 11px; display: flex; align-items: center; gap: 22px; }
.strip .left { flex: 1.1; min-width: 0; }
.strip .label { font-size: 15px; } .strip .side { font-size: 16px; }
.strip .time { font-size: 44px; margin-top: 1px; }
.strip .sub { font-size: 19px; margin-top: 2px; }
.strip .vr { width: 1px; align-self: stretch; margin: 4px 0; background: rgba(176,130,64,.45); }
.strip .dead { flex: 1; min-width: 0; display: flex; align-items: center; gap: 16px; }
.strip .dnum { font-size: 58px; } .strip .dmid { min-width: 0; flex: 1; } .strip .cap { font-size: 22px; margin-top: 3px; }
/* pop-ups */
.toast { position: absolute; left: 50%; top: 0px; transform: translateX(-50%); white-space: nowrap; padding: 5px 14px;
         font-family: 'Cinzel', serif; font-weight: 600; font-size: 16px; letter-spacing: 1px; color: #fff4da;
         background: linear-gradient(180deg, rgba(58,42,22,.96), rgba(24,18,11,.96)); border: 1px solid #d9a35a;
         box-shadow: 0 0 18px rgba(217,163,90,.35), 0 4px 12px rgba(0,0,0,.6); opacity: 0; transition: opacity .35s, top .35s; z-index: 5; }
.toast.show { opacity: 1; top: 8px; }      /* stays inside the Browser Source, never clipped */
.stack .toast { left: auto; right: 14px; transform: none; }
.strip .toast { left: 22px; transform: none; }
</style></head>
<body>
<div class="stage" id="stage">
  <div class="plate"></div>
  <div class="toast o" id="toast"></div>
  <div class="in" id="in"></div>
</div>
<script>
(function () {
  var q = new URLSearchParams(location.search);
  var layout = q.get('layout') === 'strip' ? 'strip' : 'stack';
  var stage = document.getElementById('stage');
  stage.classList.add(layout, 'bg-' + (q.get('bg') || 'plate'));
  var W = layout === 'strip' ? 880 : 400, H = layout === 'strip' ? 110 : 250;
  function fit() {
    var s = Math.min(window.innerWidth / W, window.innerHeight / H);
    stage.style.setProperty('--s', Math.max(0.2, s).toFixed(4));
  }
  window.addEventListener('resize', fit); window.addEventListener('load', fit); fit();
  if (window.ResizeObserver) new ResizeObserver(fit).observe(document.documentElement);

  function esc(t) { return String(t || '').replace(/[&<>"]/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  var lastDeaths = null, seenToast = 0, toastTimer = null, failures = 0;

  function draw(d) {
    fit();
    var hit = lastDeaths !== null && d.deaths > lastDeaths;
    lastDeaths = d.deaths;
    var side = d.side ? '<span class="side o ' + d.side_cls + '">' + esc(d.side) + '</span>' : '';
    var timer = '<div class="hd"><span class="label o">' + esc(d.label) + '</span>' + side + '</div>' +
      '<div class="time gold">' + esc(d.time) + '</div>' +
      '<div class="sub o">' + esc(d.sub) + '</div>';
    var dead = '<div class="dnum gold' + (hit ? ' hit' : '') + '">' + d.deaths + '</div>' +
      '<div class="dmid"><div class="dlab o">Deaths' + (d.char ? ' · <b>' + esc(d.char) + '</b>' : '') + '</div>' +
      '<div class="cap o">' + esc(d.caption) + '</div></div>';
    var html = layout === 'strip'
      ? '<div class="left">' + timer + '</div><div class="vr"></div><div class="dead">' + dead + '</div>'
      : timer + '<div class="rule"></div><div class="dead">' + dead + '</div>';
    var t = (d.toasts || []).filter(function (x) { return x.id > seenToast; }).pop();
    if (t) {
      seenToast = t.id;
      var el = document.getElementById('toast');
      el.textContent = t.text; el.classList.add('show');
      clearTimeout(toastTimer); toastTimer = setTimeout(function () { el.classList.remove('show'); }, 4500);
    }
    var box = document.getElementById('in');
    if (!hit && box.dataset.last === html) return;     // nothing changed
    box.dataset.last = html;
    box.innerHTML = html;
    stage.classList.toggle('paused', !!d.paused);
  }
  function tick() {
    fetch('/stream/data', { cache: 'no-store' }).then(function (r) { return r.json(); })
      .then(function (d) { failures = 0; stage.style.opacity = 1; draw(d); })
      .catch(function () { if (++failures > 20) stage.style.opacity = 0; })   // app closed: fade out after ~10 s
      .finally(function () { setTimeout(tick, 500); });
  }
  tick();
})();
</script>
</body></html>
"""
