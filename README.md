# Rainy Desk

A live desktop wallpaper for Windows, written in C++. A warm study desk in front of a rainy window, with a red-brick town and a mosque outside. It follows the real time of day, and you can touch what lies on the desk.

![The desk on a rainy night](docs/pictures/rainy-night.jpg)

![Sunrise, windy noon, snow, storm, dusk and a snowy night](docs/pictures/day-and-weather.jpg)

A 45-second video of the desk is in [docs/living-desk.mp4](docs/living-desk.mp4).

**Eleven more worlds**, all with the mushaf on the table: an electronics lab, a balcony in Algiers, a Ramadan night, pixel art, a snowy cabin, a blueprint, the desert, a fire watchtower, Makkah, Madinah and Al-Aqsa.

![The eleven other worlds](docs/pictures/eleven-worlds.jpg)

![Makkah from the hotel room, at Maghrib](docs/pictures/makkah.jpg)

![Al-Aqsa from the Mount of Olives, with the flag of Palestine on the table](docs/pictures/aqsa.jpg)

## Install

Windows 10 or 11, 64 bit, 4 GB of free space. No administrator needed.

**The quick way.** Open the Start menu, type `cmd`, press Enter, paste this line and press Enter:

```
cmd /c "cd /d %LOCALAPPDATA% && curl -fL -C - -o r.zip https://github.com/goneyacine/Aminated-Wallpaper/releases/latest/download/Rainy-Desk.zip && (md RainyDesk 2>nul & tar -xf r.zip -C RainyDesk --strip-components 1 && start RainyDesk\live\RainyDesk.exe --install & del r.zip)"
```

It downloads the program (about 790 MB) into your own user folder and starts it. It becomes the wallpaper, starts with Windows, and takes the city for the prayer times from your time zone. Everything it does stands in the line itself. If the download breaks off, paste the line again: it goes on where it stopped.

**To update:** right-click the icon next to the clock, "Quit", then paste the same line again. Your settings stay.

**Or by hand.** [Download the zip](https://github.com/goneyacine/Aminated-Wallpaper/releases/latest/download/Rainy-Desk.zip), unpack all of it (right-click, "Extract All..."), and double-click **Start Rainy Desk**. If Windows says "Windows protected your PC", click "More info" and "Run anyway": the program has no paid signature, but its source code is here.

The first time, its panel opens by itself: choose your world. Later, double-click "Rainy Desk menu" on the desktop to open the panel, or click its icon next to the clock (Windows often hides it behind the small arrow there).

**To save space (optional):** Windows can keep the pictures compressed without any loss, 2.3 GB become about 0.8. It takes a few minutes: `compact /c /i /q /exe:lzx /s:"%LOCALAPPDATA%\RainyDesk\live\data" *.tex *.bin`

**To remove it:** Windows Settings, Apps, "Rainy Desk", Uninstall.

## What it does

- **Real day and night.** Sunrise, noon and sunset are calculated for Algiers. Street lamps and windows come on at dusk.
- **Weather that changes by itself.** Rain, storm, snow, wind, mist and calm take turns, by day and by night. Snow slowly covers the roofs and melts again.
- **A desk you can touch.** Drag the mug, pen, calculator, notes, prayer beads, glasses, notebook and tablet. Click the lamp or the candle. The robot arm follows your mouse, plants sway, and you can wipe the wet window. Nothing can be moved onto the mushaf.
- **A laptop at work.** A terminal shows Claude Code writing firmware and shaders. All of it is made up, and the script is in `live/data/terminal.txt`.
- **Mushaf and wall texts.** Two new mushaf pages every day (riwayat Warsh). One wall note changes every five minutes, the verses once a day.
- **Prayer times** for 29 cities, Algiers first. The mosque shines brighter at all five prayers. A soft adhan plays for all except Fajr.
- **Quran.** A radio in every world, a television with the live channels in Makkah and Madinah: 22 reciters, all surahs, in order or shuffled, with a sleep timer. Plays from the internet, only when you press play.
- **More worlds.** The same desk as pixel art or as a living blueprint, and real places seen from a room: see [docs/design-3-ten-worlds.md](docs/design-3-ten-worlds.md).
- **Behind your icons, and light.** It pauses when one window, or several together, cover the desktop. After two minutes there its pictures leave the memory; they are back in about a quarter of a second. Only what can be seen is drawn. It can start with Windows and also works as a screensaver.

It needs Windows 10 or 11, a graphics chip with Direct3D 11, and about 300 to 550 MB of memory. It was made and tested on a laptop with a Ryzen 5 3500U and Vega 8 graphics, at 1920x1080.

## Build and run

1. Clone the repository with git. (The zip files of GitHub hold only the ready-made program, not the source.) It is large, because the rendered light is included.
2. Download [llvm-mingw](https://github.com/mstorsjo/llvm-mingw/releases) (the ucrt x86_64 zip) and unpack it into `tools/`. If its folder has another name than the one in `live/build.sh`, change that line.
3. In Git Bash:

```sh
mkdir -p build
sh live/build.sh
./build/RainyDesk.exe --wallpaper
```

Without `--wallpaper` it opens in a normal window. With it, click the icon in the tray: a panel opens with all worlds, time of day, weather, city and a sound button. "More" holds the rest: volume, tidy the desk, start with Windows, screensaver, quit. More options for testing are listed at the top of `live/main.cpp`.

To check the logic (sun, weather, notes, desk):

```sh
tools/llvm-mingw-*/bin/clang++.exe -std=c++20 -O1 -DUNICODE -D_WIN32_WINNT=0x0A00 -static -o build/live_tests.exe live/tests.cpp -lole32 -luuid -lgdi32 -luser32 -ladvapi32 -ldwmapi -ld2d1 -ldwrite -lwindowscodecs -loleaut32 -lmfuuid && ./build/live_tests.exe
```

## How it works

The room is a real 3D scene, built by Python scripts in Blender. Cycles renders it once from the middle of the camera's path, with the light split by source: lamp, LED strips, candle, street, windows, moon, sky, and the sun from seven directions. Depth, color and slope of every surface are saved too.

The C++ program rebuilds the picture from these layers, so the slowly moving camera has true depth, and mixes the light by the real sun and weather. Everything that moves is drawn live: rain, snow, drops on the glass, fog, leaves, cars, smoke, the loose things and the robot arm.

| Folder | Content |
|---|---|
| `live/` | The program, its shaders and its data |
| `scene/` | The Blender scene and the export of the light layers |
| `scene/places/` | The other worlds: what is outside, true to scale where the place is real, and the rooms |
| `text/` | Verses and notes, their sources, and the scripts that copy them letter by letter |
| `assets/` | Scripts and generated pictures for the scene |
| `tests/` | Checks for the layout, the texts and the brush pass |
| `docs/` | Design, plans, pictures and video |

## Render the scene again

Only needed if you change the room or the town. It takes about an hour on the laptop above.

1. Put Blender 4.5 into `tools/` (see the path in `scene/render_all.sh`).
2. Run `assets/fetch_textures.py` and `assets/fetch_models.py` to get the Poly Haven files.
3. Build the brush program from `tools-src/paint.cpp` as `build/paint.exe`.
4. Run `scene/render_all.sh`, then `scene/export_loose.py` in Blender, then `python live/pack.py`.

To render one of the other worlds: `sh scene/places/night.sh madinah`. It takes about 25 minutes and packs the result into `live/data/worlds/`. What a world is called, its weather and its numbers are in `live/worlds.json`.

The things on the tables are in `scene/places/tabletop.py`. After a change there only the room has to be rendered again (`rooms.py`, about 6 minutes) and packed with `python live/pack_world.py madinah --room`.

Some things are left out of this repository:

- **The 3D model of the Compact PLC.** Without it, that place on the desk stays empty.
- **The original mushaf PDF, the Warsh document and its font** from the King Fahd Complex. The page pictures the program needs are included. The text tests and the scripts in `text/` need the originals.
- **Arabic Typesetting**, the font of the notes, which comes with Windows.

## Credits

See [live/CREDITS.txt](live/CREDITS.txt). In short:

- Quran text and mushaf pages: King Fahd Complex for the Printing of the Holy Quran. The pages are only made smaller. Please keep them unchanged.
- Hadith texts: [fawazahmed0/hadith-api](https://github.com/fawazahmed0/hadith-api)
- Adhan: ejaz215, [freesound.org/s/33937](https://freesound.org/s/33937), CC BY 3.0
- Cars: "Generic passenger car pack" by [Comrade1280](https://sketchfab.com/comrade1280), CC BY 4.0
- Rain: ikayuka, [freesound.org/s/273333](https://freesound.org/s/273333), CC0
- Textures and other models: [Poly Haven](https://polyhaven.com), CC0
- Made with [Claude Code](https://claude.com/claude-code)
