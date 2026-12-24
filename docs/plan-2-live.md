# Rainy Desk, Plan 2: The Live Version

**Goal:** One C++ program that shows the approved picture moving, on this laptop, at 1920x1080 and 30 frames per second.

**How it works:** Blender saves the scene from the central camera in three layers (outside, room, things on the desk). Each layer has its real depth and its light split by source. The program rebuilds the layers in 3D from the depth, so the slow camera has true parallax, and adds the light sources together live. Everything that moves is drawn live on top, in the same 3D space.

This differs from the first design in one way: the room's thousands of objects are not redrawn one by one. Their finished, film-quality surfaces are placed in 3D from the saved depth. With a camera drift of a few centimeters the result looks the same, and it is far lighter on the Vega 8.

**Spec:** `design.md`, section 0 first.

## Saved data

| File | Content |
|---|---|
| `outside`, `room`, `items` | Light by source: `static` (lamp, LEDs, fill, screens or street, haze), `candle`, `night`, `lightning`, and for outside also `rooms` and `mosque` |
| `*_depth` | Distance from the camera |
| `*_data` | Which surface it is, and page coordinates for the Quran, calendar and clock |
| `leaves` | Every maple leaf: position, pivot, flex, rhythm, color and light |

## Program parts (`live/`)

| File | Job |
|---|---|
| `main.cpp` | Window, modes (test window, wallpaper, screensaver), timing, pause when covered |
| `gpu.cpp/.h` | Direct3D 11 device, textures, shaders |
| `scene.cpp/.h` | Layers, camera drift, light mixing |
| `weather.cpp/.h` | Rain, drops on glass, fog, leaves, lightning, slow weather changes |
| `shaders/*.hlsl` | Drawing, painted finish, glow, film color |
| `clock.cpp/.h` | Time, calendar, Quran page of the day |
| `prayer.cpp/.h`, `sound.cpp/.h` | Plan 3 |

## Tasks

1. Export the layers and check that their sum matches the approved picture.
2. Program shows the layers with camera drift at 30 frames per second.
3. Live light: candle flicker, lightning, windows switching, TV flicker.
4. Live outside: rain, drops that slide and bend the view, fog banks, halos, moving clouds, maples in the wind, falling leaves, smoke, cars.
5. Live room: candle flame, steam, incense, blinking light on the board, dust.
6. Real clock, calendar for any month, Quran pages by day.
7. Speed, memory and an unattended test, then show the user.

Plan 3 covers sound, adhan, prayer times, running behind the icons, starting with Windows, and the screensaver.

## Must hold

- The Quran pages are the publisher's pages, never redrawn, and always the right pair.
- No live effect may cover a verse, a print or the Quran.
- Nothing outside the saved picture may show at any camera position.
