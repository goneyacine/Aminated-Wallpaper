# Rainy Desk, part 2: the living desk

**Built and installed on 24 December 2026.**

Written 24 December 2026. This adds to `design.md` and replaces its "always night" rule and its "no mouse, no daytime" limits. Everything not mentioned here stays as it is.

## What you asked for

- Touch and move things on the desk.
- Real daytime: when it is day in Alger, it is day in the wallpaper.
- Weather that keeps changing: rain, storm, snow and wind.
- No red and blue windows in the house. **Done.**
- Another Arabic font, and notes that change by themselves.
- The laptop shows a terminal with Claude Code at work, with code appearing line by line.

## 1. Touching

**Where:** only where no icon is, as you chose. Your icons fill most of the desk, so for more room use "Show desktop icons" in the tray menu.

| You do | What happens |
|---|---|
| Drag a small thing | It slides over the desk, bumps softly into others and stays where you leave it, even after a restart |
| Click the desk lamp | On or off, and the whole room changes with it |
| Click the candle | You blow it out with a little smoke, or light it again |
| Move the mouse near the robot arm | It turns and follows the pointer, then goes back to rest |
| Brush the plants | They sway. Steam and incense smoke curl around the pointer |
| Drag over the window | You wipe the wet glass, and drops run down behind your hand. In snow and fog you can draw in the mist |

**Things that move:** mug (its steam comes along), pen, calculator, sticky notes, erasers, prayer beads, glasses, small notebook, tablet.

**Rules**
- The mushaf cannot be touched, and nothing can be pushed onto it or against it.
- Nothing falls off the desk.
- A new menu line, **Tidy the desk**, puts everything back.
- Windows' blue selection box does not appear while you hold something from the desk. Everywhere else your mouse works as always.

## 2. Real day and night

- Sunrise, noon and sunset are calculated for Alger every day, like the prayer times. No internet.
- The window faces south: the sun comes from the left in the morning, stands in front at noon and goes down on the right.
- Real daylight falls through the window onto the desk. The LED strips glow gently by day. After sunset it becomes the dark warm room you have now.
- Street lamps and house windows come on at dusk and go off after sunrise. The mosque still shines brighter at all five prayers.

## 3. Weather

Each kind of weather stays about 20 to 40 minutes and melts slowly into the next. All of them come by day and by night.

| Weather | What you see and hear |
|---|---|
| Rain | Today's rain, from drizzle to heavy |
| Storm | Heavy rain, lightning, thunder, trees bending hard |
| Snow | Soft flakes. Snow slowly grows on roofs, trees, street and window sill, then melts. Very quiet |
| Wind | Dry and clear, fast clouds, many leaves flying, sun or moon between the clouds |
| Calm | A short rest between the others, sometimes with fog |

Changes stay natural: a storm grows out of rain, and snow comes after it turns cold and quiet.

## 4. Wall notes

- **Font:** Arabic Typesetting for the notes and the calendar. The verses keep the certified Warsh mushaf font, because other fonts lack its marks.
- **Change:** every 5 minutes one of the seven notes fades softly to a new text. The two verse frames change once a day, with the mushaf pages.
- **Texts:** about 40 short ones: dhikr, duas, sahih hadith and sayings of the scholars. Every one is checked letter by letter against its source, and **you approve the full list before any of it goes on the wall.**
- The small frames become a little larger, so the texts are easier to read.

## 5. Laptop

- A dark terminal with Claude Code working: a request, thinking, files being read, code typed line by line, green and red changes, tests passing. Then the next job.
- It takes turns with STM32 firmware, a PLC runtime, robot arm code and this wallpaper.
- All code is made up. Nothing is read from your real files or projects.

**Your Compact PLC (added at your request):** the new v3 design stands on a small rail holder, 15% larger than life so its name can be read. A USB cable runs to the laptop and the 24 V supply comes from behind. Its lights are live: inputs and outputs change, and while the terminal says "Flashing", RUN goes off and the data light flickers.

## How it is built

| Way | Good | Bad |
|---|---|---|
| **Extend what we have (my pick)** | Keeps the picture quality. Daylight becomes extra saved light, movable things become real 3D pieces with saved light, snow grows live | Needs new rendering |
| Calculate all light live | Everything could move | Your graphics chip cannot do it at this quality |
| Ready-made videos for day, night and snow | Simple | Nothing can be touched, and the videos would fill your disk |

One honest limit: a thing you move gets a new soft shadow and the brightness of its new place, but not perfectly calculated light. The nine movable things are small, so it should look right.

## Limits

- 30 pictures per second, still pausing when a window covers the desktop.
- Less than 1 GB of extra disk space. I stop and tell you if less than 2 GB is free.
- About two hours of rendering, at low priority. Your PC will feel slower during it.

## Not in this version

- Moving the laptop, lamp, candle, books or plants.
- Seasons, or real weather from the internet.

## Order of work

1. Laptop terminal, new font and changing notes, after you approve the texts.
2. Day and night.
3. Weather with snow.
4. Touching and moving.

The wallpaper you have keeps running, and each step replaces it only when it is tested.
