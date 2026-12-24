# Rainy Desk, Plan 1: Layout and Still Image

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce the approved room layout (stage 1), then the approved still image (stage 2) that sets the look of the wallpaper.

**Architecture:** One plain-Python layout module holds every position and size in meters. Blender scripts read it to build and render the room, and tests read it to check composition without Blender. The C++ program in Plan 2 will use an export of the same data.

**Tech Stack:** Python 3.13 (tests), Blender 4.5.9 portable with Cycles on the CPU.

**Spec:** `docs\design.md`

Plan 2 (live C++ room), Plan 3 (storm, glass, weather), and Plan 4 (sound, prayer times, installing) are written after the still image is approved, because they depend on it.

## Global Constraints

- Project root: `(project folder)`. Pictures for review go to `docs`.
- Units are meters, Z is up, the camera looks toward +Y. Output is 16:9, final size 1920x1080.
- Quran: open on a carved rehal, raised above the books and notebooks on the desk, nothing on top of it or leaning on it, mug on the far side of the book pile.
- Religious books are always placed higher than the others. The mug has only a leaf. No toast.
- Quran text comes only from the King Fahd Complex files. It is never typed, generated or redrawn.
- No Arabic text enters the scene before the text sheet is approved.
- Stop and report if free space on C: falls below 2 GB.
- Commit only if the user asks for version control.

## Review Focus

1. The camera drift shows the edge of a wall or the desk: nothing outside the room may be visible at any drift position (Task 1).
2. Desktop icons cover the Quran: it must stay right of 45% of the screen width (Task 1).
3. The rehal hides the mosque or the clock: each must be visible at every drift position (Task 1).
4. Arabic letters come out unjoined or reversed: the text sheet is compared with the source (Task 4).
5. A mushaf page is mirrored, or left and right are swapped: page 1 is on the right, page 2 on the left (Task 4).

---

### Task 1: Layout data and composition tests

**Files:** Create `scene/layout.py`, `tests/test_layout.py`

**Interfaces:** Produces `CAMERA` (dict: `pos`, `target`, `lens`, `sensor`, `drift`), `ITEMS` (dict of name to `Item(center, size, kind)`), `project(point, cam_pos=None) -> (u, v, depth)` with `u, v` in 0..1 from the top left, and `screen_box(name, cam_pos=None) -> (u0, v0, u1, v1)`.

- [ ] Write tests: Quran box is right of `u = 0.45` and fully on screen. Its lowest page point is higher than every notebook and book on the desk. No item overlaps the space above it. The mug is over 0.35 m away with the book pile between them. The mosque, minaret, clock, lamp and lantern are on screen, and the mosque and clock are not covered by the Quran. All of this also holds at the eight drift extremes. The room covers all four screen corners at each extreme.
- [ ] Run `python -m unittest discover -s tests`: fails, no `layout` module.
- [ ] Write `scene/layout.py`, run again: all pass.

### Task 2: Grey 3D layout and render (stage 1)

**Files:** Create `scene/build_layout.py`, `scene/render.py`

**Interfaces:** Consumes Task 1. Produces `build(scene) -> dict[str, Object]`, and the command `blender -b --factory-startup -P scene/render.py -- --out FILE --width N --samples N`.

- [ ] Verify downloads by checksum and unpack Blender and the compiler into `tools/`.
- [ ] Build simple shapes for every item, with one warm lamp, a small lantern light and a cold window light.
- [ ] Render 1280x720. Check: every item in the design's section 2 is recognizable, and measured positions match Task 1.
- [ ] **Show the user. Wait for approval of the camera and positions.**

### Task 3: Materials and light

**Files:** Create `scene/materials.py`, `scene/lights.py`. Modify `scene/build_layout.py` into final models under `scene/models/`, one file per object group: `desk.py`, `shelf.py`, `window.py`, `quran.py`, `lamp.py`, `lantern.py`, `plants.py`, `outside.py`.

**Interfaces:** Produces light groups named `lamp`, `lantern`, `night`, `lightning`, `mosque_prayer`, which Plan 2 bakes separately.

- [ ] Fetch only CC0 textures and record each in `assets/SOURCES.md` with its link and license.
- [ ] Finish one object group at a time, with a close-up render of each checked for scale, edges and material.
- [ ] Render each light group alone. Check: the sum of the groups equals the full render within 2%.

### Task 4: Arabic text

**Files:** Create `text/texts.json` (text, source, link), `text/make_sheet.py`, `text/mushaf_pages.py`, `tests/test_text.py`

- [ ] Extract the framed verses from the Complex's Warsh document. Test: each matches the document character by character and carries its Warsh verse number.
- [ ] Turn mushaf pages into images without altering them. Test: 604 pages, page 1 on the right and page 2 on the left, text not mirrored.
- [ ] Render the text sheet. **Show the user. Wait for approval.**

### Task 5: The still image (stage 2)

- [ ] Render 1920x1080 with all text, light and final color.
- [ ] Compare with the original wallpaper for warmth: the lit desk is clearly warm, the window clearly cold, shadows dark but readable.
- [ ] **Show the user. Wait for approval, then write Plan 2.**
