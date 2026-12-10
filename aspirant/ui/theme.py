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
.ar { height: 100vh; display: flex; flex-direction: column; background: var(--bg); color: var(--text);
      font-family: 'DejaVu Sans', 'Segoe UI', Verdana, sans-serif; font-size: 13.5px; user-select: none; }
.ar a { color: inherit; text-decoration: none; }
.cin { font-family: 'Cinzel', serif; }
.gold { background: linear-gradient(180deg, #fff4da, #ecd29a 48%, #b98a45); -webkit-background-clip: text; background-clip: text; color: transparent; }
.bar { height: 36px; flex-shrink: 0; display: flex; align-items: center; gap: 5px; padding: 0 7px;
       border-bottom: 1px solid var(--bronze); background: linear-gradient(180deg, #17110b, #0e0b08); }
.bar .title { font-family: 'Cinzel', serif; font-weight: 700; font-size: 14px; white-space: nowrap; }
.btn { height: 24px; box-sizing: border-box; display: inline-flex; align-items: center; justify-content: center; gap: 5px;
       padding: 0 9px; border: 1px solid var(--line); background: #15110c; color: #c8baa0; font-size: 12.5px;
       white-space: nowrap; cursor: pointer; }
.btn:hover { border-color: var(--bronze); color: var(--hi); }
.btn.on { border-color: var(--live); color: var(--hi); background: rgba(217,163,90,.14); }
.btn.upd { border-color: var(--bronze); color: var(--hi); background: rgba(232,192,74,.10); }
.hero { position: relative; flex-shrink: 0; padding: 10px 13px 9px; border-bottom: 1px solid var(--bronze);
        background: radial-gradient(ellipse at 85% 0%, rgba(217,163,90,.10), transparent 60%), linear-gradient(90deg, #0c0a08, #1c140c); }
.hero .label { font-family: 'Cinzel', serif; font-size: 12px; letter-spacing: 1.6px; color: var(--live); }
.hero .flav { font-family: 'Cormorant', serif; font-style: italic; font-size: 17px; color: #e2d6be; white-space: nowrap;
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
.cell.future { cursor: default; } .cell.future .n, .cell.future .d { color: var(--dim); }
.zones { flex: 1; min-height: 0; display: flex; flex-direction: column; padding: 8px 9px 6px; }
.zlist { flex: 1; min-height: 0; overflow: hidden; display: flex; flex-direction: column; justify-content: flex-end; }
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
.msg { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px; padding: 16px; text-align: center; }
.msg .t1 { font-family: 'Cinzel', serif; font-size: 15px; color: var(--hi); }
.msg .t2 { color: var(--grey); font-size: 13px; line-height: 1.45; }
.progress { width: 80%; height: 4px; background: #241b10; } .progress > div { height: 100%; background: var(--live); }
.sec { position: relative; margin: 14px 9px 0; border: 1px solid var(--border); background: var(--panel); padding: 12px 9px 8px; flex-shrink: 0; }
.sec > .st { position: absolute; left: 8px; top: -9px; background: var(--bg); padding: 0 5px; font-family: 'Cinzel', serif;
             font-weight: 600; font-size: 12.5px; color: var(--live); white-space: nowrap; }
.sec > .sr { position: absolute; right: 8px; top: -8px; background: var(--bg); padding: 0 5px; font-size: 11.5px; color: var(--grey); }
@keyframes arPulse { 0%,100% { opacity: 1 } 50% { opacity: .55 } }
.pulse { animation: arPulse 1.6s ease-in-out infinite; }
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
