# Rainy Desk

A live desktop wallpaper for Windows, written in C++. A warm study desk in front of a rainy window, with a red-brick town and a mosque outside. It follows the real time of day, and you can touch what lies on the desk.

![The desk on a rainy night](docs/pictures/rainy-night.jpg)

![Sunrise, windy noon, snow, storm, dusk and a snowy night](docs/pictures/day-and-weather.jpg)

A 45-second video is in [docs/living-desk.mp4](docs/living-desk.mp4).

## What it does

- **Real day and night.** Sunrise, noon and sunset are calculated for Algiers. Street lamps and windows come on at dusk.
- **Weather that changes by itself.** Rain, storm, snow, wind, mist and calm take turns, by day and by night. Snow slowly covers the roofs and melts again.
- **A desk you can touch.** Drag the mug, pen, calculator, notes, prayer beads, glasses, notebook and tablet. Click the lamp or the candle. The robot arm follows your mouse, plants sway, and you can wipe the wet window. Nothing can be moved onto the mushaf.
- **A laptop at work.** A terminal shows Claude Code writing firmware and shaders. All of it is made up, and the script is in `live/data/terminal.txt`.
- **Mushaf and wall texts.** Two new mushaf pages every day (riwayat Warsh). One wall note changes every five minutes, the verses once a day.
- **Prayer times for Algiers.** The mosque shines brighter at all five prayers. A soft adhan plays for all except Fajr.
- **Behind your icons.** It pauses when a window covers the desktop. It can start with Windows and also works as a screensaver.

It needs Windows 10 or 11, a graphics chip with Direct3D 11, and about 800 MB of memory. It was made and tested on a laptop with a Ryzen 5 3500U and Vega 8 graphics, at 1920x1080.

## Build and run

1. Clone the repository. It is large, because the rendered light is included.
2. Download [llvm-mingw](https://github.com/mstorsjo/llvm-mingw/releases) (the ucrt x86_64 zip) and unpack it into `tools/`. If its folder has another name than the one in `live/build.sh`, change that line.
3. In Git Bash:

```sh
mkdir -p build
sh live/build.sh
./build/RainyDesk.exe --wallpaper
```

Without `--wallpaper` it opens in a normal window. With it, use the icon in the tray: rain, adhan, volume, tidy the desk, start with Windows, screensaver, quit. More options for testing are listed at the top of `live/main.cpp`.

To check the logic (sun, weather, notes, desk):

```sh
tools/llvm-mingw-*/bin/clang++.exe -std=c++20 -O1 -static -o build/live_tests.exe live/tests.cpp && ./build/live_tests.exe
```

## How it works

The room is a real 3D scene, built by Python scripts in Blender. Cycles renders it once from the middle of the camera's path, with the light split by source: lamp, LED strips, candle, street, windows, moon, sky, and the sun from seven directions. Depth, color and slope of every surface are saved too.

The C++ program rebuilds the picture from these layers, so the slowly moving camera has true depth, and mixes the light by the real sun and weather. Everything that moves is drawn live: rain, snow, drops on the glass, fog, leaves, cars, smoke, the loose things and the robot arm.

| Folder | Content |
|---|---|
| `live/` | The program, its shaders and its data |
| `scene/` | The Blender scene and the export of the light layers |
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
