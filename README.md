# Aspirant's Record

A desktop companion for Path of Exile 2. It reads the game's `Client.txt` log and keeps a record of each character's journey.

- **Launcher**: opens the Main App and the Campaign Tracker (side by side if you like), the Death Counter from **Tools**, and your settings folder. Tick **Auto-open my pick** to skip it; the tracker's home button brings it back.
- **Main App**: pick a league and a character. **Journey** (milestones, levelling graph, chronicle, level pace, feats), **Campaign** (runs, acts and zones compared with any other full run, best splits), **Rewards** (every campaign skill point, by act, and the ones you skipped that your other characters found), **Maps** (latest day, by tier, most run), **Ascendancy** (first ascension from the log, tick the later ones yourself; Sekhemas and Chaos trial runs, keys), **Overview** (the league so far: timeline, your days, last campaign, classes, last league), **Characters**, **Atlas** (Atlas and Genesis Tree points by source, boss arenas, maps by tier, league content) and **Loot Filter** (your filters, which one is active and healthy, its sections, beams and sounds; read from Documents\My Games\Path of Exile 2, never the [LOGIN] part of the game's config). Leagues are told apart by date. Played time and maps after a login go to whoever levels up first, since the log doesn't say who you logged in as.
- **Campaign Tracker** (compact window):
  - campaign timer, with loading and AFK time taken out
  - act strip (I–VI) with each act's difference from your last campaign
  - the current act's zones, with the zone you're in at the bottom
  - deaths, loading time and time in towns
- **Mapping view** (after the campaign): the map you're in or the last one, its tier and your average, today's maps, time and deaths, and your recent maps. Portalling back into the same map adds to it; time in your hideout doesn't count. The **Maps / Campaign** button switches back to the finished campaign's acts and zones.
- **Death Counter**, inside the tracker by default. Pop it out into its own window with the corner button (handy for a stream layout), and put it back with **Attach**. The tracker's **Deaths** button shows or hides it:
  - big count for your current character
  - a random caption on each death
  - this session's deaths and time since the last one

Not affiliated with or endorsed by Grinding Gear Games.

## Download

Grab `AspirantsRecord.exe` from the [latest release](https://github.com/klovnary/aspirantsrecord/releases/latest) and run it. It checks this repo for new versions every 15 seconds and shows an **Update** button when one is out; one click installs it and restarts the app.

Windows may say "Windows protected your PC" because the app isn't signed yet. Click **More info → Run anyway**. The first start reads your whole log once (10–30 seconds).

## Run from source

1. Install Python 3.12 or newer (3.14 is fine) from python.org. Tick "Add python.exe to PATH".
2. Double-click `run.bat`. The first start sets everything up, which takes a minute or two.
3. The first start also reads your whole log once, about 10–30 seconds. Your earlier campaigns become the "vs last" comparisons.

From a terminal it's the same thing:
```
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m aspirant
```
Add `--browser` to get links to open in a browser instead of app windows.

Tests: `.venv\Scripts\python -m pytest -q`

## What it reads, and what it never does

- **Reads:** only `Client.txt` (found in your Steam library or the standalone install), and only these lines:
  - zone changes ("Generating level N area" and `[SCENE] Set Source`)
  - level-ups ("Name (Class) is now level N")
  - deaths ("Name has been slain.")
  - AFK on/off
  - game start ("LOG FILE OPENING")
- **Never touches:** chat lines are never parsed or stored. Party members' deaths are ignored.
- **Never writes** to the game folder or contacts the game or GGG's servers. It checks whether `PathOfExile*.exe` is running so the timer can pause.
- **Only network call:** the update check against this repo's releases (turn it off with `check_updates` in settings.json).

## Where your data lives

In `%APPDATA%\Aspirant's Record\`:

| File | What it is |
|---|---|
| `record.sqlite` | Your campaign runs, zone splits and deaths |
| `settings.json` | Window sizes and positions, keep-on-top, captions, log location |
| `deaths.txt` | The current death count. In OBS: add a Text source, tick "Read from file", pick this file |

### Stream overlay (OBS)

Open the launcher's **Tools** menu and drag **Stream overlay** or **Stream strip** onto the OBS preview: OBS adds it as a Browser Source at the right size. Or click it to copy the link and add a **Browser Source** yourself:

- `http://127.0.0.1:47300/stream`: the tracker's card (timer, zone or map, last 3 maps or zones, deaths); about 400×380
- `http://127.0.0.1:47300/stream?layout=strip`: a wide bar for a screen edge, with the last 2 maps or zones (about 880×120)
- add `&recent=0` to `&recent=5` to change how many recent maps or zones show (default from `stream_recent`, 3)
- add `&bg=none` to drop the dark backing plate, or `&bg=solid` for an opaque one

It's transparent, stays sharp at any size, shows a short pop-up for a new map or a level-up, and fades out if the app is closed. The port is fixed (`port` in settings.json) so the link keeps working.

### Launcher art

The app doesn't ship any game art. To get key art behind the launcher, save an image from GGG's press kit as `launcher.jpg` (or `.png`/`.webp`) in `%APPDATA%\Aspirant's Record\art\`. It shows up the next time the launcher opens.

### settings.json
- `client_txt`: full path to `Client.txt` if it isn't found automatically.
- `auto_open`: skip the launcher and open the Campaign Tracker (the launcher's tick box).
- `deaths_mode`: `attached` (inside the tracker), `window` (its own window) or `off`.
- `keep_on_top`: also toggled with the pin button in the tracker.
- `captions`: the silly lines shown on each death. Edit freely.
- `deaths_txt`: write `deaths.txt` for OBS (true/false).
- `stream_recent`: recent maps or zones on the stream card (0–5, default 3).
- `port`: the local port for the app and the stream links (default 47300).
- `check_updates`: look for new versions here (true/false).
- `show_chat_strip`: shows the "!deaths" strip in the Death Counter. The Twitch reply itself is a later, optional step and isn't built yet.

## How the timer works

- **Start:** when a new character arrives in The Riverbank (area level 1).
- **End:** at the first map (or the endgame town).
- **Zone time:** from arriving until the next zone starts loading. Loading is shown separately. Returning to a zone adds to that zone's row.
- **Paused:** when the game isn't running, while you're AFK, and over any stretch of more than 20 minutes with nothing in the log.
- **"vs last":** compares the moment you entered your current zone with when your last finished campaign first entered it.

## Known limits (v0.1)

- Acts V–VI are new in 1.0. Their area ids are assumed to be `G5_…`/`G6_…`; adjust `aspirant/areas.py` if 1.0 uses something else.
- If you go back to an older character's unfinished campaign after starting a new one, the older one isn't tracked. One live campaign at a time.
- Deaths count per character across all time (the log doesn't name the league).

## Releasing (maintainers)

Bump `__version__` in `aspirant/__init__.py` and push to main. GitHub Actions runs the tests, builds the .exe and publishes it as release `v<version>`. Open copies see it within about 15 seconds and show an **Update** button. Pushes that keep the same version only build; they don't release.
