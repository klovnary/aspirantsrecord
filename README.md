# Aspirant's Record

A desktop companion for Path of Exile 2. It reads the game's `Client.txt` log and keeps a record of each character's journey: campaign times by act and zone, and a death counter.

**Download:** grab `AspirantsRecord.exe` from the [latest release](https://github.com/klovnary/aspirantsrecord/releases/latest) and run it. Installed copies check this page for updates and show an **Update** button when a new version is out.

Windows may say "Windows protected your PC" because the app isn't signed yet. Click **More info → Run anyway**.

## What it does and doesn't do

- Reads `Client.txt` only. Chat lines are skipped entirely; other players' messages are never stored.
- Never writes, moves or deletes anything in the game folder.
- Never talks to the game client or GGG's servers. The only network call is this repo's update check.
- Your data stays on your PC, in `%APPDATA%\Aspirant's Record`.

---

Not affiliated with or endorsed by Grinding Gear Games.
