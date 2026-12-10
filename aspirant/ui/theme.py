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
.msg { flex: 1; min-height: 0; overflow: hidden; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px; padding: 16px; text-align: center; }
.msg .t1 { font-family: 'Cinzel', serif; font-size: 15px; color: var(--hi); }
.msg .t2 { color: var(--grey); font-size: 13px; line-height: 1.45; }
.progress { width: 80%; height: 4px; background: #241b10; } .progress > div { height: 100%; background: var(--live); }
.sec { position: relative; margin: 14px 9px 0; border: 1px solid var(--border); background: var(--panel); padding: 12px 9px 8px; flex-shrink: 0; }
.sec > .st { position: absolute; left: 8px; top: -9px; background: var(--bg); padding: 0 5px; font-family: 'Cinzel', serif;
             font-weight: 600; font-size: 12.5px; color: var(--live); white-space: nowrap; }
.sec > .sr { position: absolute; right: 8px; top: -8px; background: var(--bg); padding: 0 5px; font-size: 11.5px; color: var(--grey); }
.ln { position: relative; height: 100vh; overflow: hidden; background: #0c0a08; color: var(--text);
      font-family: 'DejaVu Sans', 'Segoe UI', Verdana, sans-serif; user-select: none; }
.ln .art { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 50% 35%; }
.ln .shade { position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 34%, rgba(7,6,5,.36), rgba(7,6,5,.88) 72%); }
.ln .noart { position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 30%, rgba(150,105,50,.22), transparent 62%),
      radial-gradient(ellipse at 50% 120%, rgba(90,60,25,.25), transparent 60%), #0c0a08; }
.ln .head { position: absolute; left: 0; right: 0; top: 13%; text-align: center; }
.ln .name { display: inline-block; font-family: 'Cinzel', serif; font-weight: 600; font-size: 40px; line-height: 1.1; letter-spacing: 3px;
      filter: drop-shadow(0 2px 3px rgba(0,0,0,.9)) drop-shadow(0 0 14px rgba(217,163,90,.25)); }
.ln .rule { width: 300px; height: 1px; margin: 16px auto 18px; background: linear-gradient(to right, rgba(138,100,49,0), #a07a40 50%, rgba(138,100,49,0)); }
.ln .tag { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 500; font-size: 21px; line-height: 1.3; color: #ddd5c6; text-shadow: 0 1px 3px #000; }
.ln .picks { position: absolute; left: 48px; right: 48px; top: 63%; display: flex; gap: 16px; }
.ln .pick { position: relative; flex: 1 1 0; min-width: 0; height: 68px; display: flex; flex-direction: column; align-items: center; justify-content: center;
      background: linear-gradient(180deg, rgba(34,25,15,.94), rgba(14,11,8,.94)); border: 1px solid #9a7438; cursor: pointer;
      box-shadow: inset 0 1px 0 rgba(255,225,170,.08), 0 4px 14px rgba(0,0,0,.7); }
.ln .pick:hover { border-color: var(--live); }
.ln .pick .t { font-family: 'Cinzel', serif; font-size: 19px; letter-spacing: 1px; color: #f5e9cc; text-shadow: 0 1px 2px #000; }
.ln .pick .s { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 500; font-size: 15px; color: #cbbfa8; margin-top: 2px; }
.ln .pick.off { cursor: default; opacity: .6; } .ln .pick.off:hover { border-color: #9a7438; }
.ln .soon { position: absolute; top: -9px; right: 10px; padding: 0 6px; background: #0c0a08; border: 1px solid #4a3820;
      font-size: 10px; letter-spacing: 1px; color: var(--grey); }
.ln .lfoot { position: absolute; left: 0; right: 0; bottom: 0; height: 34px; background: #120d08; border-top: 1px solid #8a6431;
      box-shadow: inset 0 1px 0 #2e2416; display: flex; align-items: center; gap: 12px; padding: 0 10px 0 14px; font-size: 11px; color: #7f7f7f; white-space: nowrap; }
.ln .tick { display: flex; align-items: center; gap: 7px; color: #b5ab9a; cursor: pointer; }
.ln .tick .box { width: 11px; height: 11px; box-sizing: border-box; border: 1px solid #6b4d26; background: #0c0a08;
      display: inline-flex; align-items: center; justify-content: center; font-size: 10px; line-height: 1; color: var(--pos); }
.ln .lbtn { height: 22px; box-sizing: border-box; display: flex; align-items: center; gap: 6px; padding: 0 10px; border: 1px solid #8a6431;
      background: linear-gradient(#2a2016, #15110c); font-family: 'Cinzel', serif; font-size: 13px; color: #d9c48a; cursor: pointer; }
.ln .lbtn:hover, .ln .lbtn.on { border-color: var(--live); color: #efe3c8; }
.ln .menu { position: absolute; right: 86px; bottom: 40px; width: 250px; background: rgba(12,10,8,.97); border: 1px solid #8a6431;
      box-shadow: inset 0 0 0 1px #2a1f12, 0 6px 18px rgba(0,0,0,.8); }
.ln .menu .mt { padding: 8px 12px 6px; font-family: 'Cinzel', serif; font-size: 11px; letter-spacing: 2px; color: #a08a5c; }
.ln .menu .mi { display: flex; align-items: center; justify-content: space-between; padding: 8px 12px; border-top: 1px solid #241b10; }
.ln .menu a.mi { cursor: pointer; } .ln .menu a.mi:hover { background: rgba(217,163,90,.08); }
.ln .menu .mi .n { display: block; font-family: 'Cinzel', serif; font-size: 13px; color: #efe3c8; }
.ln .menu .mi .d { display: block; font-size: 10px; color: #8f8f8f; margin-top: 2px; }
.ln .menu .mi.later { opacity: .55; } .ln .menu .mi.later .n { color: #a9a9a9; }
.ln .menu .go { font-size: 11px; color: #a08a5c; }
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
