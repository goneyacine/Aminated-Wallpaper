# Rainy Desk, Plan 3: The Living Desk

**Goal:** Touchable desk, real day and night, changing weather with snow, changing wall notes and a live Claude Code terminal, in the wallpaper that already runs.

**How it works:** The saved light layers stay. Daylight is added as extra saved light (sky, and the sun from five directions) that the program mixes by the real sun. Things that move are taken out of the saved picture and drawn live as 3D pieces with their own saved light. Snow is calculated live from saved surface color and slope.

**Spec:** `design-2-living-desk.md` (approved 24 December 2026).

## Must hold

- The mushaf is never touched, covered or moved. Its pages are the publisher's pages.
- No text goes on the wall before the user has approved it. Every text matches its source letter by letter.
- Mouse handling runs on its own thread and answers at once, so the pointer never lags in any program.
- 30 pictures per second on the Vega 8. Pauses when covered. Under 1 GB extra disk, never below 2 GB free.
- The running wallpaper is replaced only by a tested build.

## What people will run into first (each gets a test)

1. Dragging a thing onto the mushaf, the laptop or off the desk: it stops at the edge and slides along it.
2. Icons lying over a thing: the icon gets the click, never the desk.
3. Letting go of the button outside the desktop: the thing is released, nothing sticks to the pointer.
4. A saved position that no longer fits (screen change, damaged file): the thing goes home.
5. Polar cases of time: sunrise minute, midnight, 21 June, 29 February, clock change by hand.

## Tasks

| # | Part | Files | Proof |
|---|---|---|---|
| 1 | Notes and verses: list, source check, approval sheet, pictures | `text/texts.json`, `text/verses.json`, `text/make_notes.py`, `tests/test_text.py` | Every text found in its source; sheet approved |
| 2 | Scene: larger frames, larger laptop screen, loose things and robot arm taken out, day light, surface color and slope | `scene/layout.py`, `modern.py`, `outside.py`, `export_layers.py`, `export_loose.py` | Layout tests; night picture still matches the approved one |
| 3 | Terminal on the laptop | `live/terminal.h`, `live/data/terminal.txt` | Text readable in a picture; film shows typing |
| 4 | Changing notes | `live/notes.h` | Test: one change per 5 minutes, never two equal notes, same after restart |
| 5 | Sun, daylight, lamps by time | `live/sun.h`, shaders | Test: sunrise and sunset agree with the prayer clock; pictures at 8 times of day |
| 6 | Weather: rain, storm, snow, wind, calm | `live/weather.h`, shaders, `sound.h` | Test: storm only next to rain, snow melts, no jumps; pictures of each, by day and night |
| 7 | Touch: desk physics, lamp, candle, arm, plants, window | `live/desk.h`, `live/touch.h`, shaders | Tests for the five cases above; real mouse test on the desktop |
| 8 | Speed, memory, long run, then install | | At least 30 per second, steady memory, sound levels checked |
