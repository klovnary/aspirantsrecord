"""Main App styles: the Record theme from the v2 design (colours and fonts as variables)."""

CSS = r"""
<style>
.ma { --bg:#0c0a08; --panel:#110d09; --side:#100c08; --line:#4a3820; --bronze:#8a6431; --title:#d9a35a;
      --text:#e8dcc0; --grey:#a89a80; --dim:#7a6e5a; --hi:#eed490; --pos:#8fcc7a; --neg:#e07a64;
      height: 100vh; display: grid; grid-template-rows: 44px 36px minmax(0,1fr); grid-template-columns: minmax(0,1fr); background: var(--bg); color: var(--text);
      font-family: 'DejaVu Sans', 'Segoe UI', Verdana, sans-serif; font-size: 13px; overflow: hidden; }
.ma a { color: inherit; text-decoration: none; cursor: pointer; }
.ma .gold { background: linear-gradient(180deg, #fff4da, #ecd29a 48%, #b98a45); -webkit-background-clip: text; background-clip: text; color: transparent; }
.ma .pos { color: var(--pos); } .ma .neg { color: var(--neg); } .ma .grey { color: var(--grey); } .ma .dim { color: var(--dim); } .ma .hi { color: var(--hi); }
.ma .white { color: var(--text); }
.cz { font-family: 'Cinzel', serif; }
.it { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 500; }

/* top bar */
.ma-top { overflow: hidden; display: flex; align-items: center; gap: 14px; padding: 0 14px; border-bottom: 1px solid var(--bronze);
          background: linear-gradient(180deg, #17110b, #0f0b08); }
.ma-word { font-family: 'Cinzel', serif; font-weight: 700; font-size: 19px; letter-spacing: 1.5px; white-space: nowrap; padding-right: 14px;
           border-right: 1px solid #3a2c1a; }
.ma-pick { display: flex; align-items: center; gap: 8px; font-family: 'Cinzel', serif; font-size: 12px; color: #a08a5c; letter-spacing: 1px; }
.ma-pick select { appearance: none; -webkit-appearance: none; background: #0c0a08 url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='8' height='5'><path d='M0 0h8L4 5z' fill='%23a89a80'/></svg>") no-repeat right 9px center;
           color: var(--text); border: 1px solid var(--bronze); height: 26px; padding: 0 26px 0 10px; font: 13px 'DejaVu Sans', sans-serif; cursor: pointer; max-width: 340px; }
.ma-pick select:focus { outline: none; border-color: var(--title); }
.ma-sp { flex: 1; }
.ma-btn { height: 26px; display: inline-flex; align-items: center; padding: 0 12px; border: 1px solid var(--bronze); white-space: nowrap;
          background: linear-gradient(#2a2016, #15110c); font-family: 'Cinzel', serif; font-size: 13px; color: #efe3c8; }
.ma-btn:hover { border-color: var(--title); }
.ma-btn.upd { border-color: var(--title); color: var(--hi); }

/* tabs */
.ma-tabs { overflow: hidden; display: flex; align-items: flex-end; gap: 3px; padding: 0 12px; border-bottom: 1px solid var(--bronze); background: #0e0b08; }
.ma-tab { height: 27px; display: flex; align-items: center; padding: 0 13px; border: 1px solid #3a2c1a; border-bottom: 0;
          font-family: 'Cinzel', serif; font-size: 13px; color: #b9ac92; background: linear-gradient(#17110b, #110d09); white-space: nowrap; }
.ma-tab:hover { color: var(--hi); border-color: var(--bronze); }
.ma-tab.on { height: 30px; margin-bottom: -1px; border-color: var(--bronze); background: var(--bg); color: var(--hi); }
.ma-tab.off { color: #5f5446; cursor: default; } .ma-tab.off:hover { border-color: #3a2c1a; color: #5f5446; }
.ma-watch { margin-left: auto; align-self: center; font-size: 11.5px; color: var(--grey); white-space: nowrap; display: flex; align-items: center; gap: 6px; }
.ma-watch i { width: 7px; height: 7px; border-radius: 50%; background: var(--pos); display: inline-block; }

/* body */
.ma-body { display: grid; grid-template-columns: 300px minmax(0,1fr); min-height: 0; }
.lp { background: var(--side); border-right: 1px solid var(--bronze); display: flex; flex-direction: column; min-height: 0; overflow: hidden; }
.lp-banner { padding: 14px 16px 12px; border-bottom: 1px solid #2a2016; }
.lp-name { font-family: 'Cinzel', serif; font-size: 20px; letter-spacing: .5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.lp-bar { margin-top: 6px; padding: 2px 8px; font-family: 'Cinzel', serif; font-size: 12px; color: #e8dcc0;
          background: linear-gradient(90deg, rgba(58,42,24,.75) 0 55%, transparent); border-left: 1px solid var(--bronze); }
.lp-bar.dim { color: var(--dim); }
.lp-h { display: flex; align-items: center; gap: 8px; margin: 12px 16px 5px; font-family: 'Cinzel', serif; font-size: 12px; letter-spacing: 1.5px;
        color: var(--title); text-transform: uppercase; }
.lp-h::after { content: ""; flex: 1; height: 1px; background: linear-gradient(to right, var(--bronze), transparent); }
.lp-st { display: grid; grid-template-columns: minmax(0,1fr) minmax(0,1fr); gap: 0 8px; margin: 0 10px 3px; padding: 1px 6px; line-height: 19px;
         background: linear-gradient(90deg, rgba(58,42,24,.75) 0 55%, transparent); border-left: 1px solid var(--bronze); }
.lp-st span:first-child { text-align: right; color: var(--grey); } .lp-st span:last-child { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.lp-rc { display: flex; justify-content: space-between; gap: 10px; margin: 0 16px; line-height: 20px; white-space: nowrap; }
.lp-rc a { min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.lp-rc a:hover { color: var(--hi); } .lp-rc span { color: var(--grey); }
.lp-foot { margin-top: auto; padding: 8px 10px; font-size: 11px; color: var(--dim); border-top: 1px solid #2a2016; line-height: 1.45; }

/* page */
.pg { display: flex; flex-direction: column; min-height: 0; min-width: 0; overflow: hidden; padding: 0 12px 10px; }
.ph { flex-shrink: 0; display: flex; align-items: baseline; gap: 14px; padding: 12px 2px 9px; border-bottom: 1px solid #2a2016; margin-bottom: 16px; }
.ph h1 { margin: 0; line-height: 1.2; letter-spacing: .5px; font-family: 'Cinzel', serif; font-weight: 600; font-size: 22px; }
.ph .it { font-size: 17px; color: #cbbfa8; }
.chips { margin-left: auto; display: flex; gap: 8px; align-self: center; }
.chip { border: 1px solid var(--line); background: #120d08; padding: 3px 10px; white-space: nowrap; font-size: 12.5px; }
.chip b { font-weight: 400; color: var(--text); margin-left: 6px; font-size: 13.5px; }
.cols { flex: 1; min-height: 0; display: grid; gap: 14px 14px; }
.col { display: flex; flex-direction: column; gap: 16px; min-height: 0; min-width: 0; }

/* boxes: title sits on the top border */
.box { position: relative; border: 1px solid var(--line); background: var(--panel); padding: 13px 10px 8px; min-height: 0;
       display: flex; flex-direction: column; flex: 0 0 auto; }
.box.grow { flex: 1 1 0; }
.box > .bt { position: absolute; top: -9px; left: 10px; padding: 0 6px; background: var(--panel); font-family: 'Cinzel', serif; font-weight: 600;
             font-size: 12.5px; letter-spacing: 1px; color: var(--title); text-transform: uppercase; white-space: nowrap; }
.box > .bt i { font-family: 'DejaVu Sans', sans-serif; font-style: normal; font-weight: 400; letter-spacing: 0; text-transform: none; color: var(--dim); font-size: 11.5px; margin-left: 6px; }
.box > .br { position: absolute; top: -8px; right: 10px; padding: 0 6px; background: var(--panel); font-size: 11.5px; color: var(--grey); }

/* tables: rows that don't fit drop out whole (no scrolling) */
.tbl { display: flex; flex-direction: column; min-height: 0; flex: 1 1 auto; }
.th, .tr { display: grid; gap: 0 8px; align-items: center; padding: 0 4px; }
.th { font-size: 11.5px; color: var(--dim); line-height: 20px; border-bottom: 1px solid #2a2016; }
.tbody { flex: 1 1 auto; min-height: 0; overflow: hidden; display: flex; flex-direction: column; flex-wrap: wrap; align-content: flex-start; }
.tr { width: 100%; box-sizing: border-box; line-height: 19px; flex-shrink: 0; }
.tr:nth-child(even) { background: rgba(58,42,24,.16); }
.tr .r, .th .r { text-align: right; } .tr span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tr.sel { box-shadow: inset 2px 0 0 var(--title); } .tr.sel span:first-child { color: var(--hi); }
.tr.click { cursor: pointer; } .tr.click:hover { background: rgba(217,163,90,.10); }
.tr.tot { border-top: 1px solid #2a2016; color: var(--hi); }
.kv { display: grid; grid-template-columns: minmax(0,1fr) auto; gap: 0 10px; line-height: 20px; padding: 0 4px; }
.kv span:first-child { color: var(--grey); } .kv span:last-child { text-align: right; white-space: nowrap; }
.empty { color: var(--dim); padding: 10px 4px; font-style: italic; font-family: 'Cormorant', Georgia, serif; font-size: 16px; }
.sel-in { display: flex; align-items: center; gap: 10px; flex-shrink: 0; margin-bottom: 14px; color: var(--grey); }
.sel-in select { appearance: none; -webkit-appearance: none; background: #0c0a08 url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='8' height='5'><path d='M0 0h8L4 5z' fill='%23a89a80'/></svg>") no-repeat right 9px center;
                 color: var(--text); border: 1px solid var(--bronze); height: 25px; padding: 0 26px 0 9px; font: 13px 'DejaVu Sans', sans-serif; }

/* Journey */
.jh { position: relative; flex-shrink: 0; height: 150px; margin: 0 -12px; border-bottom: 1px solid var(--bronze); overflow: hidden;
      background: radial-gradient(ellipse 60% 120% at 20% 40%, rgba(150,105,50,.22), transparent 70%), linear-gradient(180deg, #17110b, #0c0a08); }
.jh img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 50% 30%; opacity: .35; }
.jh .in { position: absolute; inset: 0; padding: 18px 18px; display: flex; gap: 20px; }
.jh .nm { font-family: 'Cinzel', serif; font-weight: 600; font-size: 26px; letter-spacing: .5px; }
.jh .sub { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-size: 17px; color: #ddd5c6; margin-top: 4px; }
.plaque { margin-left: auto; align-self: center; width: 320px; height: 84px; border: 1px solid var(--title); background: rgba(12,10,8,.75);
          display: flex; flex-direction: column; align-items: center; justify-content: center; }
.plaque .l { font-family: 'Cinzel', serif; font-size: 13px; color: var(--title); letter-spacing: 1px; }
.plaque .v { font-family: 'Cinzel', serif; font-size: 36px; line-height: 1.05; }
.plaque .s { font-family: 'Cinzel', serif; font-size: 10px; letter-spacing: 1.2px; color: var(--grey); text-transform: uppercase; }
.mile { flex-shrink: 0; display: flex; align-items: center; gap: 8px; margin: 0 -12px 16px; padding: 0 18px; height: 34px; border-bottom: 1px solid #2a2016;
        background: linear-gradient(90deg, rgba(58,42,24,.5), transparent 70%); white-space: nowrap; overflow: hidden; }
.mile .h { font-family: 'Cinzel', serif; color: var(--title); font-size: 13px; margin-right: 6px; }
.mile b { font-weight: 400; font-size: 15px; color: var(--text); margin: 0 6px 0 4px; } .mile .gap { color: var(--dim); }
.mile .last { margin-left: auto; color: var(--grey); font-size: 12px; }
.graph { flex: 1; min-height: 0; padding: 6px 10px 18px 28px; }
.plot { position: relative; height: 100%; }
.plot svg { position: absolute; inset: 0; width: 100%; height: 100%; display: block; overflow: visible; }
.gl { position: absolute; font-size: 11px; color: var(--dim); white-space: nowrap; }
.gl.act { top: 0; transform: translateX(4px); font-family: 'Cinzel', serif; color: #a08a5c; }
.gl.tick { top: 100%; margin-top: 3px; transform: translateX(-50%); }
.gl.lv { left: -26px; width: 20px; text-align: right; transform: translateY(-50%); }
.gm { position: absolute; width: 0; height: 0; }
.gm i { position: absolute; left: -4px; top: -4px; width: 8px; height: 8px; border-radius: 50%; background: #0c0a08; border: 1.5px solid #efc87a; box-sizing: border-box; }
.gm b { position: absolute; left: 7px; bottom: 4px; font-family: 'Cinzel', serif; font-weight: 400; font-size: 11px; color: #e8c88a; white-space: nowrap;
        text-shadow: 0 0 3px #0c0a08, 0 0 3px #0c0a08; }
.gm.below b { bottom: auto; top: 5px; }
.gm.now i { width: 10px; height: 10px; left: -5px; top: -5px; background: #efc87a; }
.gm.now b { left: auto; right: 9px; bottom: -7px; font-family: 'DejaVu Sans', sans-serif; font-size: 12px; color: var(--hi); }
.chron .tr { grid-template-columns: 16px minmax(0,1fr) auto 64px; line-height: 23px; }
.chron .ev { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-size: 16px; color: #ece2cc; }
.chron .dt { color: var(--grey); font-size: 11.5px; }
.chron .dot { width: 9px; height: 9px; border-radius: 50%; border: 1.5px solid #a07a40; box-sizing: border-box; justify-self: center; position: relative; }
.chron .tr { background: none !important; position: relative; }
.chron .tr::before { content: ""; position: absolute; left: 13.5px; top: 0; bottom: 0; width: 1px; background: #3a2c1a; }
.chron .dot { background: var(--panel); z-index: 1; } .chron .dot.new { border-color: #e8c04a; background: #e8c04a; }
.feat .tr { grid-template-columns: 16px minmax(0,1fr) auto; line-height: 24px; }
.feat .ring { width: 12px; height: 12px; border-radius: 50%; border: 2px solid; box-sizing: border-box; }
.feat .nm { font-family: 'Cinzel', serif; font-size: 13px; }
.t-gold { color: #e8c04a; } .t-silver { color: #c8c8c8; } .t-bronze { color: #c08850; } .t-red { color: #e07a64; } .t-dim { color: #5f5446; }

/* weekday bars */
.wk { display: grid; grid-template-columns: 30px minmax(0,1fr) 60px; align-items: center; gap: 8px; line-height: 19px; padding: 0 4px; }
.wk .b { height: 9px; background: #1c150d; } .wk .b i { display: block; height: 100%; background: #5f8a4c; }
.wk span:last-child { text-align: right; }

/* half-monitor and narrower: no side panel, third column under the second */
@media (max-width: 1100px) {
  .ma-body { grid-template-columns: minmax(0,1fr); }
  .lp { display: none; }
  .ma-word { display: none; }
  .ma-pick select { max-width: 220px; }
  .ma-watch b { display: none; }
  .ma-tab { padding: 0 9px; }
}
</style>
"""
