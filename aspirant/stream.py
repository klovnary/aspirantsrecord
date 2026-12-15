"""The stream overlay: a plain web page for an OBS Browser Source.

  http://127.0.0.1:<port>/stream                 the card (same card as the top of the tracker)
  http://127.0.0.1:<port>/stream?layout=strip    wide strip for a screen edge
  &recent=0..5   last maps / zones shown under the timer (default: the stream_recent setting, 3)
  &bg=none       no backing plate        &bg=solid   an opaque one

It's a separate, light page (no NiceGUI connection), so it stays sharp at any size in OBS, can be
transparent, and keeps its last picture if the app is closed (fading out after ~10 s). It polls
/stream/data twice a second; the card's HTML comes from the same code as the tracker's.
Only what's already on the tracker is shown: no chat, no account names.
"""
from __future__ import annotations

import itertools
import threading
import time
from datetime import datetime

from . import __version__
from .ui.card import CARD_CSS, card_data, card_html, strip_html


class StreamFeed:
    """Builds the overlay's card, plus short pop-ups for moments viewers care about
    (new map, level up). Shared by every open overlay."""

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

    def data(self, layout: str = "card", recent: int | None = None) -> dict:
        from .ui.pages import _death_tick       # same caption picking as the tracker
        ctx = self.ctx
        if recent is None:
            recent = int(ctx.settings["stream_recent"])
        recent = max(0, min(5, recent))
        snap = ctx.engine.snapshot(datetime.now(), ctx.game_running())
        run, maps = snap["run"], snap.get("maps")
        with self.lock:
            _death_tick(ctx, self.deaths, snap["deaths"])
            d = card_data(snap, self.deaths.get("caption", ""), recent=recent,
                          flash_until=self.deaths.get("flash", 0))
            # pop-ups: a new map, a level-up (not on the first poll)
            key = (maps["cur"]["name"], maps["cur"]["start"]) if maps else None
            live = bool(run and run["status"] == "live")
            level = run["level"] if run else None
            if self.seen:
                if maps and maps["in_map"] and key != self.seen.get("map"):
                    self._toast(f'New map · {maps["cur"]["name"]} {maps["cur"]["tier"]}', "map")
                if live and level and self.seen.get("level") and level > self.seen["level"]:
                    self._toast(f"Level {level}", "level")
            self.seen = {"map": key, "level": level}
            toasts = [t for t in self.toasts if time.time() - t["at"] < 8]
        html = strip_html(d, recent_rows=min(2, recent)) if layout == "strip" else card_html(d, deaths=True)
        return {"html": html, "deaths": snap["deaths"], "toasts": toasts, "v": __version__}


STREAM_HTML = r"""<!doctype html>
<html><head><meta charset="utf-8"><title>Aspirant's Record · Stream</title>
<style>
@font-face { font-family: 'Cinzel'; src: url('/fonts/Cinzel.ttf') format('truetype'); font-weight: 400 900; }
@font-face { font-family: 'Cormorant'; src: url('/fonts/CormorantGaramond-Italic.ttf') format('truetype'); font-style: italic; font-weight: 300 700; }
html, body { margin: 0; height: 100%; overflow: hidden; background: transparent; }
""" + CARD_CSS + r"""
/* The card is laid out at the tracker's width and scaled to the Browser Source, so it looks the
   same on stream as in the tracker, at any size. */
.stage { position: absolute; left: 0; top: 0; transform-origin: 0 0; transform: scale(var(--s, 1)); }
.card-l { width: 360px; } .strip-l { width: 880px; }
/* over the game: a see-through plate, and a dark outline on every text */
.kc { background: linear-gradient(180deg, rgba(18,13,9,.90), rgba(10,8,6,.86)); box-shadow: inset 0 1px 0 rgba(255,222,165,.10), 0 4px 18px rgba(0,0,0,.55);
      backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px); }
.bg-solid .kc { background: #0c0a08; }
.bg-none .kc { background: none; border-color: transparent; box-shadow: none; backdrop-filter: none; }
.kc-label, .kc-side, .kc-where, .kc-rh, .kc-r, .kc-dlab, .kc-cap {
  text-shadow: 0 0 3px #000, 0 0 3px #000, 0 2px 4px #000, 1px 1px 0 #000, -1px -1px 0 #000, 1px -1px 0 #000, -1px 1px 0 #000; }
.kc-gold { filter: drop-shadow(0 0 1px #000) drop-shadow(0 0 1px #000) drop-shadow(0 2px 3px rgba(0,0,0,.9)); }
@keyframes pop { 0% { transform: scale(1.25); filter: drop-shadow(0 0 16px rgba(224,122,100,1)) drop-shadow(0 0 2px #000); } 100% { transform: scale(1); } }
.hit .kc-dnum { animation: pop .9s ease-out; }
/* the wide strip */
.ks { display: flex; align-items: center; gap: 18px; padding: 9px 20px 10px; }
.ks-left { flex: 1.05; min-width: 0; } .ks .kc-time { font-size: 42px; }
.ks-mid { flex: 1; min-width: 0; } .ks-dead { flex: 1.1; min-width: 0; } .ks .kc-dnum { font-size: 50px; }
.ks-vr { width: 1px; align-self: stretch; margin: 2px 0; background: rgba(176,130,64,.45); }
/* pop-ups */
.toast { position: absolute; right: 12px; top: 0px; white-space: nowrap; padding: 4px 12px; z-index: 5;
         font-family: 'Cinzel', serif; font-weight: 700; font-size: 14px; letter-spacing: 1px; color: #fff4da;
         background: linear-gradient(180deg, rgba(58,42,22,.97), rgba(24,18,11,.97)); border: 1px solid #d9a35a; border-radius: 4px;
         box-shadow: 0 0 18px rgba(217,163,90,.35), 0 4px 12px rgba(0,0,0,.6); opacity: 0; transition: opacity .35s, top .35s; }
.toast.show { opacity: 1; top: 9px; }      /* inside the Browser Source, never clipped */
</style></head>
<body>
<div class="stage" id="stage"><div class="toast" id="toast"></div><div id="in"></div></div>
<script>
(function () {
  var q = new URLSearchParams(location.search);
  var layout = q.get('layout') === 'strip' ? 'strip' : 'card';
  var stage = document.getElementById('stage');
  stage.classList.add(layout + '-l', 'bg-' + (q.get('bg') || 'plate'));
  var W = layout === 'strip' ? 880 : 360;
  function fit() {
    var h = stage.offsetHeight || 1;
    var s = Math.min(window.innerWidth / W, window.innerHeight / h);
    stage.style.setProperty('--s', Math.max(0.2, s).toFixed(4));
  }
  window.addEventListener('resize', fit);
  var url = '/stream/data?layout=' + layout + (q.get('recent') !== null ? '&recent=' + encodeURIComponent(q.get('recent')) : '');
  var lastDeaths = null, seenToast = 0, toastTimer = null, failures = 0, lastHtml = '';

  var pageVersion = null;
  function draw(d) {
    // OBS keeps this page open across app updates: when the app's version changes, reload it
    // so the page and its data always come from the same version.
    if (pageVersion === null) pageVersion = d.v;
    else if (d.v && d.v !== pageVersion) { location.reload(); return; }
    var hit = lastDeaths !== null && d.deaths > lastDeaths;
    lastDeaths = d.deaths;
    var t = (d.toasts || []).filter(function (x) { return x.id > seenToast; }).pop();
    if (t) {
      seenToast = t.id;
      var el = document.getElementById('toast');
      el.textContent = t.text; el.classList.add('show');
      clearTimeout(toastTimer); toastTimer = setTimeout(function () { el.classList.remove('show'); }, 4500);
    }
    if (hit || d.html !== lastHtml) {
      lastHtml = d.html;
      var box = document.getElementById('in');
      box.innerHTML = d.html;
      box.classList.toggle('hit', hit);
    }
    fit();
  }
  function tick() {
    fetch(url, { cache: 'no-store' }).then(function (r) { return r.json(); })
      .then(function (d) { failures = 0; stage.style.opacity = 1; draw(d); })
      .catch(function () { if (++failures > 20) stage.style.opacity = 0; })   // app closed: fade out after ~10 s
      .finally(function () { setTimeout(tick, 500); });
  }
  tick();
})();
</script>
</body></html>
"""
