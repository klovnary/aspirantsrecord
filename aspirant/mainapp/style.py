"""Main App styles. Same language as the Campaign Tracker card and the stream overlay: rounded bronze
cards on near-black, bold Cinzel labels, gold numbers, section labels above their cards."""

CSS = r"""
<style>
@font-face { font-family: 'Cinzel'; src: url('/fonts/Cinzel.ttf') format('truetype'); font-weight: 400 900; }
@font-face { font-family: 'Cormorant'; src: url('/fonts/CormorantGaramond-Italic.ttf') format('truetype'); font-style: italic; font-weight: 300 700; }
html, body { margin: 0; height: 100%; background: #0b0907; overflow: hidden; scrollbar-width: none; }
::-webkit-scrollbar { display: none; }
.nicegui-content { padding: 0 !important; height: 100vh; }
.ma { --bg:#0b0907; --line:rgba(176,130,64,.42); --line2:rgba(176,130,64,.14); --bronze:#8a6431; --label:#a08a5c;
      --text:#e8dcc0; --grey:#a89a80; --dim:#7a6e5a; --hi:#f2d79a; --gold:#f2c47a; --pos:#9fe08a; --neg:#ff8a72;
      --card: linear-gradient(180deg, rgba(23,17,11,.97), rgba(13,10,7,.97));
      height: 100vh; display: grid; grid-template-rows: 52px 40px minmax(0,1fr); grid-template-columns: minmax(0,1fr);
      background: radial-gradient(ellipse 90% 60% at 50% -10%, rgba(120,84,40,.16), transparent 60%), var(--bg);
      color: var(--text); font-family: 'DejaVu Sans', 'Segoe UI', Verdana, sans-serif; font-size: 13px; overflow: hidden;
      font-variant-numeric: tabular-nums; }
.ma a { color: inherit; text-decoration: none; cursor: pointer; }
.ma .gold { background: linear-gradient(180deg, #fffaf0, #f6dfa8 50%, #dcae62); -webkit-background-clip: text; background-clip: text; color: transparent; }
.ma .pos { color: var(--pos); } .ma .neg { color: var(--neg); } .ma .grey { color: var(--grey); } .ma .dim { color: var(--dim); }
.ma .hi { color: var(--hi); } .ma .white { color: #fff; } .ma .warn { color: #e2a55a; }
.cz { font-family: 'Cinzel', serif; font-weight: 700; }
.it { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 600; }

/* ---------- top bar */
.ma-top { display: flex; align-items: center; gap: 16px; padding: 0 16px; overflow: hidden;
          border-bottom: 1px solid rgba(176,130,64,.28); background: linear-gradient(180deg, rgba(26,19,12,.9), rgba(12,9,7,.6)); }
.ma-word { font-family: 'Cinzel', serif; font-weight: 700; font-size: 20px; letter-spacing: 1.5px; white-space: nowrap;
           filter: drop-shadow(0 2px 2px rgba(0,0,0,.8)); }
.ma-pick { display: flex; flex-direction: column; gap: 1px; }
.ma-pick > span { font-family: 'Cinzel', serif; font-weight: 700; font-size: 9.5px; letter-spacing: 1.6px; color: var(--label); padding-left: 2px; }
.ma-pick select, .sel-in select { appearance: none; -webkit-appearance: none; height: 26px; padding: 0 28px 0 10px; max-width: 340px; cursor: pointer;
           color: #fff4da; font: 600 13px 'DejaVu Sans', sans-serif; border: 1px solid var(--line); border-radius: 5px;
           background: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='9' height='6'><path d='M.5.5l4 4 4-4' stroke='%23d9a35a' fill='none' stroke-width='1.3'/></svg>") no-repeat right 10px center, linear-gradient(180deg, #1c150d, #110d09); }
.ma-pick select:hover, .sel-in select:hover { border-color: rgba(217,163,90,.8); }
.ma-pick select:focus, .sel-in select:focus { outline: none; border-color: var(--gold); }
.ma-sp { flex: 1; }
.ma-btn { height: 30px; display: inline-flex; align-items: center; gap: 7px; padding: 0 14px; border-radius: 5px; white-space: nowrap;
          border: 1px solid rgba(217,163,90,.65); background: linear-gradient(180deg, #2b2014, #18120b);
          font-family: 'Cinzel', serif; font-weight: 700; font-size: 12.5px; letter-spacing: .8px; color: #f6e2b4;
          box-shadow: inset 0 1px 0 rgba(255,222,165,.12); }
.ma-btn:hover { border-color: var(--gold); color: #fff; box-shadow: inset 0 1px 0 rgba(255,222,165,.16), 0 0 10px rgba(217,163,90,.18); }
.ma-btn.upd { border-color: var(--pos); color: #dff6d4; }
.ma-btn.sm { height: 24px; padding: 0 10px; font-size: 11px; }

/* ---------- tabs: gold underline on the active one */
.ma-tabs { display: flex; align-items: stretch; gap: 2px; padding: 0 10px; overflow: hidden; border-bottom: 1px solid rgba(176,130,64,.28); }
.ma-tab { display: flex; align-items: center; padding: 0 12px; position: relative; white-space: nowrap;
          font-family: 'Cinzel', serif; font-weight: 700; font-size: 12.5px; letter-spacing: 1.1px; text-transform: uppercase; color: #9d8f76; }
.ma-tab:hover { color: #f0e2c2; }
.ma-tab.on { color: var(--gold); }
.ma-tab.on::after { content: ""; position: absolute; left: 10px; right: 10px; bottom: -1px; height: 2px; border-radius: 2px;
                    background: linear-gradient(90deg, #b98a45, #f6dfa8, #b98a45); box-shadow: 0 0 8px rgba(242,196,122,.55); }
.ma-watch { margin-left: auto; align-self: center; font-size: 11.5px; color: var(--grey); white-space: nowrap; display: flex; align-items: center; gap: 7px; }
.ma-watch i { width: 7px; height: 7px; border-radius: 50%; background: #8fcc7a; box-shadow: 0 0 6px rgba(143,204,122,.7); display: inline-block; }
.ma-watch i.off { background: #7a6e5a; box-shadow: none; }

/* ---------- body */
.ma-body { display: grid; grid-template-columns: 286px minmax(0,1fr); min-height: 0; }
.lp { display: flex; flex-direction: column; gap: 14px; min-height: 0; overflow: hidden; padding: 14px 12px 0 14px;
      border-right: 1px solid rgba(176,130,64,.2); background: linear-gradient(180deg, rgba(20,15,10,.7), rgba(11,9,7,.4)); }
.lp-banner { flex-shrink: 0; }
.lp-name { font-family: 'Cinzel', serif; font-weight: 700; font-size: 21px; line-height: 1.15; white-space: nowrap; overflow: hidden;
           text-overflow: ellipsis; filter: drop-shadow(0 2px 2px rgba(0,0,0,.9)); }
.lp-sub { margin-top: 3px; font-size: 12px; color: var(--grey); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.lp-tags { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 7px; }
.tag { display: inline-flex; align-items: center; height: 20px; padding: 0 8px; border-radius: 10px; font-size: 11px; white-space: nowrap;
       border: 1px solid var(--line); color: #e6d6b4; background: rgba(176,130,64,.08); }
.tag.gold { border-color: rgba(242,196,122,.7); color: var(--gold); background: rgba(242,196,122,.08); }
.tag.dim { color: var(--dim); border-color: rgba(176,130,64,.25); background: none; }
.tiles { display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 6px; flex-shrink: 0; }
.tile { border: 1px solid var(--line); border-radius: 5px; background: var(--card); padding: 6px 8px 6px; text-align: center; min-width: 0;
        box-shadow: inset 0 1px 0 rgba(255,222,165,.07); }
.tile .k { font-family: 'Cinzel', serif; font-weight: 700; font-size: 10px; letter-spacing: 1.2px; text-transform: uppercase; color: var(--label); white-space: nowrap; }
.tile .v { font-size: 16px; color: #fff4da; margin-top: 1px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tile .v.neg { color: var(--neg); } .tile .v.pos { color: var(--pos); }
.lp-sec { flex-shrink: 0; min-height: 0; }
.lp-sec.grow { flex: 1 1 0; display: flex; flex-direction: column; }
.lp-sec .card { padding: 2px 0; }
.lp .tbody .kv2 { width: 100%; box-sizing: border-box; }
.tr .bar { margin: 0; }
.kv2 { display: flex; justify-content: space-between; gap: 10px; height: 23px; align-items: center; padding: 0 10px; white-space: nowrap; flex-shrink: 0; }
.kv2 + .kv2 { border-top: 1px solid var(--line2); }
.kv2 span:first-child { color: var(--grey); flex-shrink: 0; max-width: 62%; overflow: hidden; text-overflow: ellipsis; } .kv2 span:last-child { color: #f3e8cf; overflow: hidden; text-overflow: ellipsis; }
.kv2.click { cursor: pointer; } .kv2.click:hover { background: rgba(217,163,90,.08); } .kv2.click:hover span:first-child { color: var(--hi); }
.kv2.cur { box-shadow: inset 2px 0 0 var(--gold); background: linear-gradient(90deg, rgba(217,163,90,.14), transparent); }
.kv2.cur span:first-child { color: var(--hi); font-family: 'Cinzel', serif; font-weight: 700; }
.lp-foot { margin-top: auto; padding: 9px 2px 10px; font-size: 10.5px; color: var(--dim); line-height: 1.45; border-top: 1px solid var(--line2); }

/* ---------- page */
.pg { display: flex; flex-direction: column; min-height: 0; min-width: 0; overflow: hidden; padding: 0 14px 12px; }
.ph { flex-shrink: 0; display: flex; align-items: center; gap: 14px; padding: 12px 2px 12px; }
.ph .tt { display: flex; flex-direction: column; min-width: 0; }
.ph h1 { margin: 0; font-family: 'Cinzel', serif; font-weight: 700; font-size: 25px; line-height: 1.1; letter-spacing: .5px;
         filter: drop-shadow(0 2px 2px rgba(0,0,0,.9)); }
.ph .it { font-size: 16.5px; color: #d8ccb2; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ph .note { font-size: 11px; color: var(--dim); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.chips { margin-left: auto; display: flex; gap: 6px; }
.chips .tile { min-width: 78px; padding: 5px 12px; }
.cols { flex: 1; min-height: 0; display: grid; gap: 14px; }
.col { display: flex; flex-direction: column; gap: 14px; min-height: 0; min-width: 0; }

/* sections: a small label row, then the card */
.sec { position: relative; display: flex; flex-direction: column; flex: 0 0 auto; min-height: 0; }
.sec.grow { flex: 1 1 0; min-height: 60px; }
.sh { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin: 0 2px 5px; white-space: nowrap; }
.sh > span:first-child { font-family: 'Cinzel', serif; font-weight: 700; font-size: 11.5px; letter-spacing: 1.6px; text-transform: uppercase; color: var(--label);
                         overflow: hidden; text-overflow: ellipsis; }
.sh > span:first-child i { font-family: 'DejaVu Sans', sans-serif; font-weight: 400; font-style: normal; letter-spacing: 0; text-transform: none;
                           color: var(--dim); font-size: 11px; margin-left: 7px; }
.sh > span:last-child { font-size: 11.5px; color: var(--dim); overflow: hidden; text-overflow: ellipsis; }
.card { position: relative; border: 1px solid var(--line); border-radius: 6px; background: var(--card); overflow: hidden;
        box-shadow: inset 0 1px 0 rgba(255,222,165,.07); display: flex; flex-direction: column; min-height: 0; flex: 1 1 auto; }
.sec:not(.grow) > .card { flex: 0 0 auto; }
.card.pad { padding: 10px 12px; }

/* tables: rows that don't fit drop out whole (no scrolling) */
.tbl { display: flex; flex-direction: column; min-height: 0; flex: 1 1 auto; }
.th, .tr { display: grid; gap: 0 10px; align-items: center; padding: 0 10px; }
.th { flex-shrink: 0; height: 24px; font-family: 'Cinzel', serif; font-weight: 700; font-size: 9.5px; letter-spacing: .6px; text-transform: uppercase;
      color: var(--label); background: rgba(176,130,64,.07); border-bottom: 1px solid var(--line2); }
.th span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tbody { flex: 1 1 auto; min-height: 0; overflow: hidden; display: flex; flex-direction: column; flex-wrap: wrap; align-content: flex-start; }
.tr { width: 100%; box-sizing: border-box; height: 24px; flex-shrink: 0; color: #e6dbc4; }
.tr + .tr { border-top: 1px solid var(--line2); }
.tr .r, .th .r { text-align: right; } .tr .c, .th .c { text-align: center; }
.tr span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tr .nm { color: #f3e8cf; }
.tr.sel { box-shadow: inset 2px 0 0 var(--gold); background: linear-gradient(90deg, rgba(217,163,90,.16), rgba(217,163,90,0)); }
.tr.sel span:first-child { color: var(--hi); font-weight: 600; }
.tr.click { cursor: pointer; } .tr.click:hover { background: rgba(217,163,90,.08); }
.tr.tot { border-top: 1px solid var(--line); color: var(--hi); font-weight: 600; }
.tr.miss span:first-child { color: var(--neg); }
.tr.dimrow, .tr.dimrow .nm { color: var(--dim); }
.kv { display: grid; grid-template-columns: minmax(0,1fr) auto; gap: 0 10px; height: 24px; flex-shrink: 0; align-items: center; padding: 0 12px; white-space: nowrap; }
.kv + .kv { border-top: 1px solid var(--line2); }
.kv span:first-child { color: var(--grey); overflow: hidden; text-overflow: ellipsis; } .kv span:last-child { text-align: right; color: #f3e8cf; }
.empty { color: var(--dim); padding: 12px; font-style: italic; font-family: 'Cormorant', Georgia, serif; font-weight: 600; font-size: 16px; line-height: 1.35; }
.msg { color: var(--grey); padding: 9px 12px; font-size: 12px; line-height: 1.55; }
.sel-in { display: flex; align-items: center; gap: 10px; flex-shrink: 0; margin: -2px 0 12px; color: var(--dim); font-size: 12px; white-space: nowrap; overflow: hidden; }
.sel-in .k { font-family: 'Cinzel', serif; font-weight: 700; font-size: 10.5px; letter-spacing: 1.4px; color: var(--label); }
.bar { height: 8px; border-radius: 4px; background: rgba(176,130,64,.12); overflow: hidden; }
.bar i { display: block; height: 100%; border-radius: 4px; background: linear-gradient(90deg, #5f8a4c, #8fcc7a); }
.bar.gold i { background: linear-gradient(90deg, #8a6431, #f2c47a); }

/* hero strip (Journey header, Overview) */
.hero { position: relative; flex-shrink: 0; height: 132px; margin: 12px 0 14px; border: 1px solid var(--line); border-radius: 8px; overflow: hidden;
        background: radial-gradient(ellipse 60% 140% at 18% 30%, rgba(160,110,50,.28), transparent 70%), linear-gradient(180deg, #1a130c, #0d0a07);
        box-shadow: inset 0 1px 0 rgba(255,222,165,.08); }
.hero img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 50% 30%; opacity: .32; }
.hero::after { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, rgba(11,9,7,.85), rgba(11,9,7,.2) 55%, rgba(11,9,7,.75)); }
.hero .in { position: absolute; inset: 0; z-index: 1; padding: 16px 18px; display: flex; gap: 22px; align-items: center; }
.hero .who { min-width: 0; }
.hero .nm { font-family: 'Cinzel', serif; font-weight: 700; font-size: 30px; letter-spacing: .5px; line-height: 1.1; white-space: nowrap;
            overflow: hidden; text-overflow: ellipsis; filter: drop-shadow(0 2px 3px rgba(0,0,0,.9)); }
.hero .sub { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 600; font-size: 18px; color: #eee3cc; margin-top: 3px; white-space: nowrap; }
.hero .tags { display: flex; gap: 6px; margin-top: 9px; flex-wrap: wrap; }
.big { margin-left: auto; display: flex; gap: 8px; flex-shrink: 0; }
.big .tile { min-width: 104px; padding: 8px 14px; background: rgba(12,9,7,.78); }
.big .tile .v { font-family: 'Cinzel', serif; font-weight: 700; font-size: 30px; line-height: 1.05; }
.big .tile .s { font-size: 10.5px; color: var(--grey); margin-top: 2px; white-space: nowrap; }

.mile { flex-shrink: 0; display: flex; align-items: center; gap: 4px; margin: -4px 0 14px; padding: 0 12px; height: 34px; white-space: nowrap; overflow: hidden;
        border: 1px solid var(--line2); border-radius: 6px; background: linear-gradient(90deg, rgba(176,130,64,.10), transparent 70%); }
.mile .h { font-family: 'Cinzel', serif; font-weight: 700; font-size: 11px; letter-spacing: 1.5px; color: var(--label); margin-right: 8px; }
.mile b { font-weight: 600; font-size: 14px; color: #fff4da; margin: 0 4px 0 3px; } .mile .gap { color: var(--dim); margin: 0 6px; }
.mile .last { margin-left: auto; color: var(--grey); font-size: 12px; padding-left: 12px; }

/* levelling graph */
.graph { flex: 1; min-height: 0; padding: 12px 14px 22px 36px; }
.plot { position: relative; height: 100%; }
.plot svg { position: absolute; inset: 0; width: 100%; height: 100%; display: block; overflow: visible; }
.gl { position: absolute; font-size: 10.5px; color: var(--dim); white-space: nowrap; }
.gl.act { top: 0; transform: translateX(4px); font-family: 'Cinzel', serif; font-weight: 700; color: #a08a5c; }
.gl.tick { top: 100%; margin-top: 5px; transform: translateX(-50%); }
.gl.lv { left: -32px; width: 22px; text-align: right; transform: translateY(-50%); }
.gm { position: absolute; width: 0; height: 0; }
.gm i { position: absolute; left: -4px; top: -4px; width: 8px; height: 8px; border-radius: 50%; background: #0b0907; border: 1.5px solid #efc87a; box-sizing: border-box; }
.gm b { position: absolute; left: 8px; bottom: 4px; font-family: 'Cinzel', serif; font-weight: 700; font-size: 10.5px; color: #e8c88a; white-space: nowrap;
        text-shadow: 0 0 3px #0b0907, 0 0 3px #0b0907; }
.gm.below b { bottom: auto; top: 5px; }
.gm.now i { width: 11px; height: 11px; left: -5.5px; top: -5.5px; background: #f6dfa8; box-shadow: 0 0 10px rgba(242,196,122,.8); border-color: #fff4da; }
.gm.now b { left: auto; right: 10px; bottom: -6px; font-family: 'DejaVu Sans', sans-serif; font-weight: 600; font-size: 12px; color: var(--hi); }

/* chronicle + feats */
.chron .tr { grid-template-columns: 18px minmax(0,1fr) 46px 64px; position: relative; border-top: 0 !important; background: none !important; }
.chron .tr::before { content: ""; position: absolute; left: 18.5px; top: 0; bottom: 0; width: 1px; background: rgba(176,130,64,.3); }
.chron .dot { width: 9px; height: 9px; border-radius: 50%; border: 1.5px solid #a07a40; box-sizing: border-box; justify-self: center; z-index: 1; background: #120d09; }
.chron .dot.new { border-color: #f6dfa8; background: #f2c47a; box-shadow: 0 0 8px rgba(242,196,122,.7); }
.chron .ev { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 600; font-size: 16.5px; color: #f1e7d2; }
.chron .dt { color: var(--dim); font-size: 11.5px; }
.feat .tr { grid-template-columns: 16px auto minmax(0,1fr); height: 27px; }
.feat .ring { width: 12px; height: 12px; border-radius: 50%; border: 2px solid; box-sizing: border-box; }
.feat .fn { font-family: 'Cinzel', serif; font-weight: 700; font-size: 12.5px; }

/* ascension plaques */
.slots { display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 8px; padding: 10px; }
.slot { border: 1px solid rgba(176,130,64,.28); border-radius: 6px; padding: 10px 6px 9px; text-align: center; background: rgba(12,9,7,.5); min-width: 0; }
.slot.won { border-color: rgba(242,196,122,.7); background: linear-gradient(180deg, rgba(242,196,122,.10), rgba(12,9,7,.5)); }
.slot .ring { width: 30px; height: 30px; margin: 0 auto 6px; border-radius: 50%; border: 2px solid #3a2c1a; box-sizing: border-box; }
.slot.won .ring { border-color: #f2c47a; background: radial-gradient(circle, rgba(242,196,122,.45), rgba(242,196,122,.05) 70%); box-shadow: 0 0 12px rgba(242,196,122,.45); }
.slot .n { font-family: 'Cinzel', serif; font-weight: 700; font-size: 13px; color: var(--gold); }
.slot:not(.won) .n { color: #8f8068; }
.slot .p { font-size: 11px; color: var(--dim); }
.slot .d { font-size: 11.5px; color: #f3e8cf; margin-top: 5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tick { display: inline-flex; align-items: center; gap: 6px; margin-top: 5px; font-size: 11.5px; color: var(--grey); cursor: pointer; }
.tick b { width: 13px; height: 13px; border: 1px solid var(--bronze); border-radius: 3px; display: inline-flex; align-items: center; justify-content: center;
          font-weight: 700; font-size: 10px; color: var(--pos); background: #0b0907; }
.tick:hover { color: var(--hi); } .tick:hover b { border-color: var(--gold); }

/* weekday bars */
.wk { display: grid; grid-template-columns: 34px minmax(0,1fr) 64px; align-items: center; gap: 10px; height: 24px; padding: 0 12px; flex-shrink: 0; }
.wk + .wk { border-top: 1px solid var(--line2); }
.wk span:first-child { color: var(--grey); } .wk span:last-child { text-align: right; white-space: nowrap; }

/* half-monitor and narrower: no side panel */
@media (max-width: 1100px) {
  .ma-body { grid-template-columns: minmax(0,1fr); }
  .lp { display: none; }
  .ma-word { display: none; }
  .ma-pick select { max-width: 230px; }
  .ma-watch b { display: none; }
  .ma-tab { padding: 0 7px; font-size: 11px; letter-spacing: .6px; }
  .chips .tile:nth-child(n+3) { display: none; }
  .big .tile:nth-child(n+2) { display: none; }
  .ph .note { display: none; }
}
</style>
"""
