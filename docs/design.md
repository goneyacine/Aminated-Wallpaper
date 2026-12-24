# Rainy Desk: live wallpaper design

Date: 23 December 2026. Status: approved 23 December. **New direction from 24 December in section 0 replaces anything below that contradicts it.**

Items marked **(my call)** are choices I made. Everything else comes from your answers.

## 0. New direction, 24 December 2026

**Out:** all lanterns, the oil lamp, the Ottoman style, the Ottoman mosque, and the old scholar's tools (astrolabe, inkwell, scrolls, hourglass, magnifying glass).

**Room: dark and warm modern**
- Exposed dark red-brown brick wall, dark walnut desk and shelves, matte black metal.
- Light: hidden warm LED strips (behind the shelves, under each shelf board, behind the desk) and one slim curved desk lamp in black and brass. No lanterns.
- Large window with thin matte black frames.
- Verses, calendar and prints in slim black frames, dark lettering on cream paper. The seven notes become a neat set of small matching prints.
- Desk: laptop with a dim circuit design, tablet with notes, fountain pen and leather notebook, walnut organizer, small robot arm model, candle in glass, simple vase. The notebooks, engineering corner and dates stay.
- **Quran (your change, 24 December):** it lies open directly on the desk. The stand, the cloth under it and the tea tray with its pot and glasses are removed. Nothing lies on it or touches it.

**Outside: a brick town in an autumn forest, like Canada and the northeastern US**
- A few old red-brick family houses and a wet street close by. Behind them the town goes down into a foggy forest valley.
- Deep night, layered fog, soft halos around lights. Dark sky with one soft moonlit patch.
- Many trees: tall maples behind and between the houses, in the gardens, along the road and over the hills.
- Maples in orange, red and gold, moving in the wind, with some leaves falling.
- Mosque in classic Maghrebi style: square minaret and horseshoe arches in the same red brick, green tile details.
- Details: cars and wet reflections, street lamps, balconies and porches, curtains, silhouettes, TV flicker, antennas, a lit cafe and bookshop, a small square with benches, people with umbrellas, gardens, puddles, gutters, a cat.

Unchanged: the painted feel, the Quran's place and care, all approved texts, prayer times, sound, clock, calendar and slow camera.

## 1. What this is

A live Windows wallpaper, written in C++, that turns your rainy-night desk image into a real 3D room. It should feel like a frame from a high-end animated film: warm lamp light inside, a cold storm outside, a mosque glowing in the distance. The room is a study desk with Islamic books, an open Quran, and Arabic and Islamic quotes.

**It succeeds if** you stop to look at it, it feels warm, and it never seems to repeat.

**It fails if**
- it looks like a video game or a looping video
- any Quran or hadith text is wrong
- the Quran is placed disrespectfully
- it makes normal work on the laptop unpleasant

## 2. The scene

```
+--------------------------------------------------------------------------+
| BOOKSHELF   |  [framed verse]   |      WINDOW       |      WINDOW        |
| Islamic     |  [calendar]       |  trees in wind    |  clouds, lightning |
| books (top) |                   |  rain on glass    |   mosque + minaret |
| study books |   (lantern)       |  drops sliding    |   town lights      |
| (lower)     |    star pattern   |                   |        [notes]     |
|-------------+----on the wall----+---windowsill------+--------------------|
|  plant        desk lamp ~~~light~~~>              clock 20:15    plant   |
|                                    QURAN on                              |
|  notebook, pens                    carved stand         book pile   mug  |
|  misbaha                           (heart of scene)                 ~~   |
+--------------------------------------------------------------------------+
  darker, calmer side                 brightest, most detailed side
```

- **Composition (my call):** the left side is darker and calmer because Windows fills icons from the left. The Quran, mosque, clock and mug sit from the center to the right.
- **Note:** you have 114 items on your desktop, which will hide much of the scene. The tray menu will have "Hide desktop icons" so you can switch them off and on.
- **Light (changed 24 December):** no electric lamp. A brass oil lamp with a glass chimney stands on the desk, a large glass-and-brass lantern hangs above it, and two smaller lanterns hang beside the window. The pierced one throws star patterns on the wall. The night outside is cold blue.
- **Desk (added 24 December):** much fuller. Tea and dates on an engraved tray at the far left, scholar's tools (inkwell and reed pens, scrolls, hourglass, magnifying glass, astrolabe), an engineering corner at the front right (circuit board with a blinking light, breadboard, multimeter, caliper, calculator), and glasses, a candle, incense, flowers and a cloth under the Quran's stand.
- **Window:** wooden frame like the original, wet glass, warm reflections of the room in it.
- **Outside (more detail added 24 December):** carved stone, patterned domes and arcades on the mosque, a fuller town with gardens, and trees whose branches and leaves sway separately in the wind. An Ottoman-style mosque with a blue-grey dome and a slender round minaret on a hill, houses below, trees close to the window.
- **Desk:** open notebooks, pens, plants, a mug with **only the leaf**, a digital clock. The toast from the original is left out **(my call)**. A misbaha (prayer beads) is added **(my call, easy to drop)**.

### The Quran
- Open on a carved wooden rehal, raised above the books and notebooks on the desk, in the lamp's light.
- Nothing on top of it or leaning on it. The mug is at the far right, on the other side of the book pile.
- **Warsh** reading, from the 604-page Madinah mushaf of the King Fahd Complex.
- Two facing pages, moving to the next two each day at midnight, in order, starting with Al-Fatiha. A full round takes 302 days.

### Books
- **Upper shelves and desk pile, Arabic spines:** صحيح البخاري، صحيح مسلم، الموطأ، رياض الصالحين، تفسير ابن كثير، الرحيق المختوم، زاد المعاد، الأربعون النووية، حصن المسلم
- **Lower shelf, from your original:** Sapiens, Homo Deus, Atomic Habits, The Innovator's Dilemma
- **Lower shelf, study books (my call):** Embedded Systems, Digital Electronics, Control Engineering, Robotics
- Religious books are always placed higher than the others.

## 3. The Arabic text

Before anything is put into the scene, you get one image showing every text at large size, and I wait for your OK.

**Quran verses (framed calligraphy, never on sticky notes).** The spelling below is a reference. The final lettering and verse numbers are copied from the King Fahd Complex's certified Warsh document, because marks and numbering differ in Warsh.

| Where | Text | Reference |
|---|---|---|
| Large frame | فَإِنَّ مَعَ ٱلْعُسْرِ يُسْرًا ۝ إِنَّ مَعَ ٱلْعُسْرِ يُسْرًا | Ash-Sharh |
| Small frame | وَقُل رَّبِّ زِدْنِى عِلْمًا | Ta-Ha |

**Dhikr, dua, hadith and sayings (handwritten notes and cards)**

| Text | Source |
|---|---|
| سُبْحَانَ اللَّهِ الْعَظِيمِ، سُبْحَانَ اللَّهِ وَبِحَمْدِهِ | Sahih al-Bukhari 6406 |
| الحمد لله | Common dhikr |
| اللَّهُمَّ إِنِّي أَسْأَلُكَ عِلْمًا نَافِعًا، وَرِزْقًا طَيِّبًا، وَعَمَلًا مُتَقَبَّلًا | Sunan Ibn Majah 925, graded sahih (Darussalam) |
| مَنْ سَلَكَ طَرِيقًا يَلْتَمِسُ فِيهِ عِلْمًا سَهَّلَ اللَّهُ لَهُ بِهِ طَرِيقًا إِلَى الْجَنَّةِ | Sahih Muslim 2699a (part of a longer hadith) |
| أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ تَعَالَى أَدْوَمُهَا وَإِنْ قَلَّ | Sahih Muslim 783b |
| نِعْمَتَانِ مَغْبُونٌ فِيهِمَا كَثِيرٌ مِنَ النَّاسِ، الصِّحَّةُ وَالْفَرَاغُ | Sahih al-Bukhari 6412 |
| ابن آدم إنما أنت أيام، كلما ذهب يوم ذهب بعضك | Al-Hasan al-Basri, in Hilyat al-Awliya 2/148 |

These keep the spirit of your original notes: the hadith on consistent deeds echoes "Discipline is Freedom", and the last two echo "Don't waste today".

## 4. What moves

| Part | Behavior |
|---|---|
| Camera | Slow breathing drift of a few centimeters that never repeats exactly |
| Glass | Drops land, merge, slide and leave trails, and they bend the lights behind them |
| Storm | Layered rain, moving clouds, trees in the wind, distant lightning that briefly lights the room, thunder a few seconds later |
| Room | Steam from the mug, dust in the lamp light, lantern flicker, a very small lamp flicker, leaves stirring |
| Town | House windows switch on and off, mist moves around the minaret, now and then a bird or car light |
| Weather | Always night. Heavy rain, drizzle, mist and clear moonlight change slowly, each lasting 20 to 40 minutes, with changes over a few minutes **(my call)** |
| Clock | Real time, 24-hour |
| Calendar | Real month with today marked, week starting Sunday, Algerian month names such as ديسمبر and جانفي **(my call)** |

## 5. Prayer times and sound

- **Times** are calculated on your PC for Alger, with no internet. Method: Algeria (Fajr 18°, Isha 17°), standard Asr. I'll compare them with an official Alger timetable. You can correct each prayer by a few minutes in a settings file.
- **Lights:** the mosque grows brighter at all five prayers, for about 10 minutes **(my call)**.
- **Adhan:** soft, distant and through the rain, for all five prayers, even while you work in other apps or full screen. If the PC was asleep at the prayer time, it doesn't play late **(my call)**.
- **Rain and thunder:** on by default, quiet, fading out when a window covers the desktop.
- **Tray menu:** volume, mute rain, mute adhan, pause, hide desktop icons, quit.

**Recordings**

| Sound | Source | License |
|---|---|---|
| Adhan | "Call to prayer from the Prophet's Mosque" by ejaz215, Freesound 33937 / Wikimedia Commons | CC BY 3.0, credited in the app |
| Rain with thunder | "rain on window" by ikayuka, Freesound 273333 | CC0 |
| Fajr adhan | **Not found yet** | Must include "الصلاة خير من النوم" and have a clear license |

Until a suitable Fajr recording is found, Fajr has the light only. You can also give me a recording you're allowed to use.

## 6. How it's built

### Approaches considered
| Approach | Trade-off |
|---|---|
| **A. Real 3D room with pre-calculated light (you picked this)** | Film-quality light and a live scene. Moving an object means recalculating the light. |
| B. Everything calculated live | Fully flexible, but Vega 8 graphics can't reach this quality. |
| C. Pre-made video loop | Easy to make beautiful, but it repeats and can't react to time or weather. |

### Technical choices (my calls)
- **Modeling and light:** Blender with Cycles, driven by scripts so every step can be repeated. Rendering uses the CPU, because Cycles doesn't support this GPU.
- **Separate light layers:** lamp, lantern (several flame positions), night sky and lightning are saved separately in high-dynamic-range textures. The program adds them together live, so each light can flicker or flash correctly. The mosque has its own prayer-light layer.
- **Highlights:** shine on wood, brass and paper is calculated from the central camera position. The drift is small enough for this to hold.
- **Program:** C++20 and Direct3D 11, one program with no game engine.
- **Glass:** drops are simulated on the CPU and drawn into a texture that bends a blurred image of the outside.
- **Painted style:** brushy color variation in the surfaces, a brush-stroke pass over the picture, rich oranges against deep blue. The Quran pages and calligraphy are left out of the brush pass, so the text stays exact and sharp.
- **Final image:** film-style color, soft glow around lights, light grain, gentle depth blur.
- **Windows integration:** the window sits behind the desktop icons. The same program also runs as the screensaver.

### Targets on this laptop
- 1920x1080 at a steady 30 frames per second. If beauty and speed conflict, beauty wins down to 24.
- Under 1 GB of memory in total, graphics included, because the PC has 7 GB.
- When a window fully covers the desktop, drawing stops. Only the clock and prayer times keep running.
- It also runs on battery, as you chose, and will shorten battery life.

### Where files go
- Project and program: `(project folder)`. Windows' ransomware protection can block new programs from writing to protected folders, and this one isn't protected.
- Things for you to look at: this folder on your Desktop.

## 7. Downloads and disk space

You have 9.7 GB free. Unpacked sizes are my estimates.

| Download | Source | Download size | Unpacked |
|---|---|---|---|
| Blender 4.5.9 portable | download.blender.org | 399 MB | about 1.3 GB |
| C++ compiler (llvm-mingw 20261215) | GitHub, mstorsjo | 191 MB | about 1 GB |
| Warsh mushaf pages, PDF | assabile.com, King Fahd Complex edition | 134 MB | about 0.5 GB while processing |
| Warsh font and certified text | qurancomplex.gov.sa | 1 MB | small |
| Adhan and rain | Wikimedia Commons, Freesound | under 15 MB | small |
| Wood, paper and wall textures | Poly Haven / ambientCG (CC0) | up to 300 MB | the same |
| Arabic handwriting font | Google Fonts (open license) | under 2 MB | small |

With renders and working files I expect to use 5 to 6 GB, so it fits. I stop and tell you if free space falls below 2 GB. Blender, the compiler and the working files can be deleted at the end.

Blender isn't installed at the moment. The folders in Program Files are leftovers. CMake and Ninja are already on the PC with the STM32 tools.

## 8. Stages

You see a result at the end of each stage, and I wait for your OK after stages 1, 2 and 6.

1. **Layout:** simple grey 3D shapes with rough light, to agree on the camera and where things go.
2. **The still image:** full materials, light and Arabic text, after you approve the text sheet. This sets the look.
3. **The live room:** the C++ program shows the room with the camera drift, clock, calendar and Quran pages.
4. **The storm:** glass, rain, clouds, trees, town, lightning, steam, lantern and changing weather.
5. **Sound and prayer times.**
6. **Installing it:** behind the icons, start with Windows, screensaver, then a long test on the laptop. An uninstall script puts back your current wallpaper and settings.

## 9. How it's checked

- **Text:** every verse is compared character by character with the certified document, and the Quran pages are used as published, with no retyping or redrawing.
- **Look:** live screenshots are compared side by side with the approved still image.
- **Prayer times:** compared with an official timetable for several dates across the year.
- **Dates:** tested at midnight, month end, year end and a leap day.
- **Speed and memory:** measured during an 8-hour run, including lock, sleep, wake and full-screen apps.

## 10. Not included

- Daytime, mouse interaction, several monitors, or changing the room from a menu
- Hijri dates on the calendar, since calculated dates can differ from the ones announced in Algeria
- Sharing the wallpaper publicly. The mushaf pages' terms for redistribution would need checking first.
