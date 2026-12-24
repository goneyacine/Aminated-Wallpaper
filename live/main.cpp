// Rainy Desk: the live room.
//   RainyDesk.exe                         a normal window, for trying it out
//   RainyDesk.exe --wallpaper [--mute]    behind the desktop icons, with a menu in the tray
//   RainyDesk.scr /s                      as the screensaver
//   RainyDesk.exe --install               as the wallpaper, now and whenever Windows starts, with an entry in the Start menu
//   RainyDesk.exe --remove                undoes that. --quiet asks and starts nothing, --as NAME uses another name (for tests)
//   RainyDesk.exe --shot FILE.bmp SECONDS [--weather calm|mist|drizzle|rain|storm|wind|snow] [--flash]   one picture, for checking
//   RainyDesk.exe --film START SECONDS     raw 1920x1080 RGBA frames to standard output, 30 per second
//   RainyDesk.exe --bench SECONDS         measures the speed
// For tests: --home DIR uses the files there, --hand FILE plays mouse movements (lines of: second x y button, x and y from 0 to 1).
// --date Y-M-D-H-M[-S] sets the starting time, --pray holds the prayer light, --silent runs the sound without speakers and prints its loudness.
#include <dxgi1_4.h>
#include <psapi.h>

#include "desktop.h"
#include "gpu.h"
#include "choice.h"
#include "clouds.h"
#include "areas.h"
#include "crowd.h"
#include "desk.h"
#include "menu.h"
#include "notes.h"
#include "pcb.h"
#include "player.h"
#include "prayer.h"
#include "sky.h"
#include "sound.h"
#include "swarm.h"
#include "terminal.h"
#include "touch.h"
#include "weather.h"

#include <fcntl.h>
#include <io.h>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstring>
#include <cwctype>
#include <fstream>
#include <memory>
#include <random>
#include <sstream>

namespace fs = std::filesystem;
using std::max;
using std::min;

struct V3 { float x, y, z; };
static V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V3 operator*(V3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static V3 unit(V3 a) { return a * (1 / std::sqrt(dot(a, a))); }
static float ease(float a, float b, float v) { v = std::clamp((v - a) / (b - a), 0.f, 1.f); return v * v * (3 - 2 * v); }
static float hash(float n) { const float s = std::sin(n * 127.1f) * 43758.5453f; return s - std::floor(s); }

struct F4 { float x = 0, y = 0, z = 0, w = 0; };
static F4 f4(V3 v, float w = 0) { return {v.x, v.y, v.z, w}; }

struct Frame {  // must match the cbuffer in shaders.hlsl
    float viewProj[16];
    F4 C0, F0, R0, U0, C1, F1, R1, U1, light, air, screen, glassBox, clockAt, clockSize, flameAt, steamAt, incenseAt, ledAt, skyMix, calendarDay, leafLight[8], leafTint[8], car[4];
    F4 daySky, sunTone, sunWay, lamps, snowy, plant[3], sway, note[9], thing[12], thingBox[12], thingMore[12], thingHome[12], bone[15], lampAt, mapBox, lampSuns, hand, board;
};

struct Item { V3 center, size; };
struct Light { V3 at; float energy; V3 color; float pad; };
struct Spot { V3 at; float size, power, pad[3]; };
struct Drop { float x, z, size, tall; };

// Everything Blender exported for us, read in the order prepare.py wrote it.
struct Data {
    V3 eye{}, target{}, drift{};
    float lens = 0, sensor = 0, wall = 0, street = 0, window[4]{};
    Item clock{}, candle{}, mug{}, incense{}, pcb{};
    std::vector<Light> lights;
    std::vector<Spot> halos, smoke;
    std::vector<V3> road;
    std::vector<F4> wires;  // pairs of points
    std::vector<F4> days;   // month index * 31 + day: center x, y and radius in the calendar page
    int firstYear = 0, firstMonth = 0, months = 0;

    explicit Data(const fs::path& file) {
        std::ifstream in(file, std::ios::binary);
        if (!in) fail("cannot open " + file.string());
        auto get = [&](void* p, size_t n) { if (!in.read(static_cast<char*>(p), std::streamsize(n))) fail("damaged file " + file.string()); };
        auto list = [&](auto& v) { uint32_t n; get(&n, 4); if (n > 1000000) fail("damaged file " + file.string()); v.resize(n); if (n) get(v.data(), n * sizeof v[0]); };
        get(&eye, 12), get(&target, 12), get(&drift, 12), get(&lens, 4), get(&sensor, 4), get(&wall, 4), get(&street, 4), get(window, 16);
        for (Item* i : {&clock, &candle, &mug, &incense, &pcb}) get(i, 24);
        list(lights), list(halos), list(smoke), list(road), list(wires), list(days);
        get(&firstYear, 4), get(&firstMonth, 4), get(&months, 4);
    }
};

// The things that can be moved, in the order in which export_loose.py wrote them. The arm comes last and only turns.
constexpr int kThings = 12, kArm = 11, kMug = 0;
constexpr const wchar_t* kThingNames[kThings] = {L"mug", L"pen", L"calculator", L"padPink", L"padYellow", L"padBlue", L"eraser", L"beads", L"glasses", L"notebook", L"tablet", L"robot"};

// Drops that land, grow, run down the pane, swallow others on the way and leave a wiped trail.
class Glass {
public:
    static constexpr int kMax = 700;
    std::vector<Drop> all, running;

    Glass(const float* box) : x0_(box[0]), z0_(box[1]), w_(box[2]), h_(box[3]) {}

    void step(float dt, float rain, float wind) {
        wet_ = min(1.f, 0.15f + rain);
        spawn_ += dt * (rain < 0.02f ? 0.4f : 4 + 62 * rain);
        while (spawn_ > 1 && all.size() < kMax) {
            spawn_ -= 1;
            const float r = u_(rng_);
            all.push_back({x0_ + u_(rng_) * w_, z0_ + u_(rng_) * h_, 0.0011f + 0.0026f * r * r, 1.05f + 0.2f * u_(rng_)});
            speed_.push_back(0), wobble_.push_back(u_(rng_) * 6.28f);
        }
        spawn_ = min(spawn_, 8.f);
        running.clear();
        for (size_t i = 0; i < all.size(); i++) {
            Drop& d = all[i];
            if (speed_[i] <= 0) {
                d.size += dt * 0.000022f * rain;
                if (d.size > 0.0036f && u_(rng_) < dt * (0.10f + (d.size - 0.0036f) * 900)) speed_[i] = 0.01f;
                if (rain < 0.05f) d.size -= dt * 0.000012f;  // drying glass
                continue;
            }
            // runs in fits and starts, and drifts a little with the wind
            const float pull = 0.02f + 26 * (d.size - 0.0026f) * (0.35f + 0.65f * u_(rng_));
            speed_[i] += (max(pull, 0.f) - speed_[i]) * min(1.f, dt * 2.2f);
            wobble_[i] += dt * 2.3f;
            d.z -= speed_[i] * dt, d.x += speed_[i] * dt * (0.16f * std::sin(wobble_[i]) - 0.10f * wind), d.tall = 1.1f + min(1.f, speed_[i] * 9);
            d.size -= speed_[i] * dt * 0.0060f;
            if (u_(rng_) < speed_[i] * dt * 75 && all.size() < kMax) {  // small beads stay behind
                all.push_back({d.x + (u_(rng_) - 0.5f) * 0.0016f, d.z + d.size * 1.6f, d.size * (0.18f + 0.26f * u_(rng_)), 1.2f});
                speed_.push_back(0), wobble_.push_back(0);
            }
            Drop& me = all[i];  // the list may have moved
            for (size_t k = 0; k < all.size(); k++) {
                if (k == i || all[k].size <= 0) continue;
                const float dx = all[k].x - me.x, dz = all[k].z - me.z, r = (all[k].size + me.size) * 0.85f;
                if (dz < me.size * 0.4f && dx * dx + dz * dz < r * r) me.size = min(0.0068f, std::cbrt(me.size * me.size * me.size + all[k].size * all[k].size * all[k].size)), all[k].size = 0;
            }
            if (me.size < 0.0021f) speed_[i] = 0;
            running.push_back(me);
        }
        for (size_t i = 0; i < all.size();) {
            if (all[i].size < 0.0004f || all[i].z < z0_ - 0.01f) all[i] = all.back(), speed_[i] = speed_.back(), wobble_[i] = wobble_.back(), all.pop_back(), speed_.pop_back(), wobble_.pop_back();
            else i++;
        }
    }

    // A hand wipes over the glass: drops are swept away, and the water gathers and runs down behind it.
    void wipe(float ax, float az, float bx, float bz) {
        constexpr float r = 0.034f;  // the edge of a hand
        const float dx = bx - ax, dz = bz - az, len = std::sqrt(dx * dx + dz * dz);
        const int n = min(60, int(len / (r * 0.35f)) + 1);
        for (int i = 0; i < n; i++) {
            const float t = float(i + 1) / float(n), x = ax + dx * t, z = az + dz * t;
            strokes.push_back({x, z, r, 1});
            for (size_t k = 0; k < all.size(); k++) {
                const float a = all[k].x - x, b = all[k].z - z;
                if (a * a + b * b < r * r && !(speed_[k] > 0 && all[k].z < z - r * 0.5f)) water_ += all[k].size, all[k].size = 0;
            }
        }
        water_ += len * 0.020f * wet_;
        while (water_ > 0.011f && all.size() < kMax) {
            water_ -= 0.011f;
            all.push_back({bx + (u_(rng_) - 0.5f) * r * 1.4f, bz - r * 0.9f, 0.0036f + 0.0016f * u_(rng_), 1.3f});
            speed_.push_back(0.02f + 0.05f * u_(rng_)), wobble_.push_back(u_(rng_) * 6.28f);
        }
    }
    std::vector<Drop> strokes;  // where the hand has just been

private:
    float water_ = 0, wet_ = 0;
    float x0_, z0_, w_, h_, spawn_ = 0;
    std::vector<float> speed_, wobble_;
    std::mt19937 rng_{12};
    std::uniform_real_distribution<float> u_{0, 1};
};

// The two open pages: 1 and 2 on 24 December 2026, then two further every day, starting again after page 604.
static std::array<std::string, 2> mushafPages(const SYSTEMTIME& t) {
    SYSTEMTIME first{2026, 12, 0, 24, 0, 0, 0, 0}, now{t.wYear, t.wMonth, 0, t.wDay, 0, 0, 0, 0};
    FILETIME a, b;
    SystemTimeToFileTime(&first, &a), SystemTimeToFileTime(&now, &b);
    const auto ticks = [](FILETIME f) { return (int64_t(f.dwHighDateTime) << 32) | f.dwLowDateTime; };
    const int days = int((ticks(b) - ticks(a)) / 864000000000LL), spread = ((days % 302) + 302) % 302;
    char right[16], left[16];
    std::snprintf(right, sizeof right, "%03d.jpg", spread * 2 + 1), std::snprintf(left, sizeof left, "%03d.jpg", spread * 2 + 2);
    return {right, left};
}

// What the program needs from any world, whatever it shows.
class World {
public:
    virtual ~World() = default;
    // now: steady seconds for movement. wall: local time for clock, calendar and weather.
    virtual void draw(double now, const SYSTEMTIME& clock, double wall, float dt, ID3D11RenderTargetView* screen, int sw, int sh) = 0;

    Weather forced{-1, 0, 0, 0};
    SYSTEMTIME utc{};          // the moment that decides about sun and lamps
    desk::Desk things;         // what lies loose on the desk. Other worlds have nothing loose
    Touch touch;
    bool talk = false;         // for tests: say what the hand does
    bool lampOn = true, candleOn = true, switched = false;  // switched: lamp or candle was just clicked, save it
    float flash = -1;   // >= 0: hold the lightning at this strength
    static constexpr float kPrayer = 2.1f;
    float mosque = 1;   // brighter at prayer times
    bool struck = false;  // lightning has just begun: thunder will follow
    bool byHand = false;  // the hour stands still, set by hand
    Weather now{};      // what the sky is doing
    const PlayerCard* card = nullptr;  // what the radio, television or laptop shows
    int pressed = -1;   // one of its buttons, see PlayerCard::Button
    bool recites = false;
    bool resting = false;       // its pictures are out of the memory
    virtual void rest() {}      // behind a window for a while
    virtual void wake() {}      // and seen again
};

class Room : public World {
public:
    Room(Gpu& g, const fs::path& home, int w, int h, int style = 0) : g_(g), home_(home), style_(style), data_(home / "data/live.bin"), glass_(data_.window), terminal_(home / "data/terminal.txt"), w_(w), h_(h) { load(), loadLoose(); }

    // now: steady seconds for movement. wall: local time for clock, calendar and weather.
    void draw(double now, const SYSTEMTIME& clock, double wall, float dt, ID3D11RenderTargetView* screen, int sw, int sh) override {
        const Weather w = this->now = forced.rain >= 0 ? forced : weather::at(wall);
        const int minute = utc.wDay * 1440 + utc.wHour * 60 + utc.wMinute;
        if (minute != minute_ || utc.wSecond != second_) minute_ = minute, second_ = utc.wSecond, sun_ = sky::lightAt(utc.wYear, utc.wMonth, utc.wDay, utc.wHour + utc.wMinute / 60.0 + utc.wSecond / 3600.0);
        play(float(std::fmod(now, 36000.0)), min(dt, 0.1f));
        hang(clock, wall);
        fill(now, clock, w, dt);
        today(clock);
        suns();
        const bool typed = terminal_.step(min(dt, 0.2f));
        if (typed || (card && card->version != cardShown_)) {  // the recitation has a bar at the foot of the laptop
            laptop_.assign(terminal_.pixels(), terminal_.pixels() + size_t(Terminal::kW) * Terminal::kH);
            if (card) {
                cardShown_ = card->version;
                const int from = recites ? 0 : PlayerCard::kBarW * 3 / 4;  // only a small key while nothing plays
                for (int y = 0; y < PlayerCard::kBarH; y++) std::copy(card->bar() + y * PlayerCard::kBarW + from, card->bar() + (y + 1) * PlayerCard::kBarW, laptop_.begin() + (Terminal::kH - PlayerCard::kBarH + y) * Terminal::kW + from);
            }
            g_.paint(terminalPaper_.Get(), terminalView_.Get(), laptop_.data(), Terminal::kW * 4);
        }
        auto* c = g_.ctx.Get();
        g_.mark("texts");
        // ---- the town
        g_.into(town_, townDepth_.Get());
        g_.views(0, {outStatic_.Get(), outRooms_.Get(), outMosque_.Get(), outNight_.Get(), outFlash_.Get(), outData_.Get(), outDepth_.Get(), clouds_.view.Get(), noise_.Get()}, true);
        g_.views(17, {outDay_.Get(), sunView(0, sun_.from), sunView(0, sun_.to), outColor_.Get()});
        const D3D11_RECT pane = area();  // nothing outside the window is ever seen
        c->RSSetScissorRects(1, &pane);
        g_.use(outside_, g_.opaque.Get(), g_.depthAlways.Get()), full();
        g_.mark("town");
        g_.views(10, {leaves_.Get(), leafShape_.Get(), halos_.Get(), haloTex_.Get()}, true);
        g_.use(leaf_, g_.opaque.Get(), g_.depthWrite.Get()), c->Draw(leafCount_ * 6, 0);
        g_.use(falling_, g_.opaque.Get(), g_.depthWrite.Get()), c->Draw(110 * 6, 0);
        g_.use(blown_, g_.opaque.Get(), g_.depthWrite.Get()), c->Draw(260 * 6, 0);
        g_.views(9, {wires_.Get()}, true);
        g_.use(wire_, g_.opaque.Get(), g_.depthWrite.Get()), c->Draw(UINT(data_.wires.size() / 2) * 6, 0);
        if (carCount_) {
            g_.views(9, {cars_.Get()}, true);
            g_.use(car_, g_.opaque.Get(), g_.depthWrite.Get());
            for (int k = 0; k < 4; k++) {
                if (frame_.car[k].w < -50) continue;
                const uint32_t which[4] = {uint32_t(k), 0, 0, 0};
                g_.write(which_.Get(), which, sizeof which);
                c->Draw(carSize_[k % carKinds_], carStart_[k % carKinds_]);
            }
        }
        g_.use(smokeDraw_, g_.over.Get(), g_.depthRead.Get()), g_.views(12, {smoke_.Get()}, true), c->Draw(UINT(data_.smoke.size()) * 6, 0);
        g_.mark("leaves+cars");
        // fog reads the depth, so the depth buffer is released first
        c->OMSetRenderTargets(1, town_.rtv.GetAddressOf(), nullptr);
        g_.views(14, {townDepthView_.Get()});
        g_.use(fog_, g_.over.Get(), g_.depthOff.Get()), full();
        g_.views(14, {nullptr});
        c->OMSetRenderTargets(1, town_.rtv.GetAddressOf(), townDepth_.Get());
        g_.views(12, {halos_.Get()}, true);
        g_.use(halo_, g_.add.Get(), g_.depthRead.Get()), c->Draw(UINT(data_.halos.size()) * 6, 0);
        if (carCount_) g_.use(beams_, g_.add.Get(), g_.depthRead.Get()), c->Draw(4 * 4 * 6, 0);
        if (frame_.daySky.w < 0.9f && w.rain < 0.25f && w.snow < 0.25f) g_.use(firefly_, g_.add.Get(), g_.depthRead.Get()), c->Draw(105 * 6, 0);
        if (w.rain > 0.02f) g_.use(rain_, g_.over.Get(), g_.depthRead.Get()), c->Draw(5200 * 6, 0);
        if (w.snow > 0.02f) g_.use(snow_, g_.over.Get(), g_.depthRead.Get()), c->Draw(3600 * 6, 0);
        g_.mark("fog+rain");
        // ---- wet glass
        g_.into(wet_);
        const float zero[4]{};
        c->ClearRenderTargetView(wet_.rtv.Get(), zero);
        if (!glass_.all.empty()) {
            g_.write(dropBuffer_.Get(), glass_.all.data(), glass_.all.size() * sizeof(Drop));
            g_.views(15, {drops_.Get()}, true);
            g_.use(drop_, g_.opaque.Get(), g_.depthOff.Get()), c->Draw(UINT(glass_.all.size()) * 6, 0);
        }
        g_.into(trails_);
        g_.use(dry_, fade_.Get(), g_.depthOff.Get()), full();
        glass_.running.insert(glass_.running.begin(), glass_.strokes.begin(), glass_.strokes.end()), glass_.strokes.clear();
        if (!glass_.running.empty()) {
            g_.write(runBuffer_.Get(), glass_.running.data(), min(glass_.running.size(), size_t(Glass::kMax)) * sizeof(Drop));
            g_.views(15, {runs_.Get()}, true);
            g_.use(trail_, g_.trail.Get(), g_.depthOff.Get()), c->Draw(UINT(min(glass_.running.size(), size_t(Glass::kMax))) * 6, 0);
        }
        g_.mark("glass");
        // ---- the room and the desk in front of it
        g_.into(room_, roomDepth_.Get());
        c->GenerateMips(town_.view.Get());
        g_.views(0, {town_.view.Get(), roomStatic_.Get(), roomLamp_.Get(), roomLed_.Get(), roomCandle_.Get(), roomNight_.Get(), roomFlash_.Get(), roomDay_.Get(), noise_.Get(), sunView(1, sun_.from), sunView(1, sun_.to), roomData_.Get(), roomDepthTex_.Get(),
                      itemStatic_.Get(), itemLamp_.Get(), itemLed_.Get(), itemCandle_.Get()}, true);
        g_.views(21, {itemNight_.Get(), itemFlash_.Get(), itemDay_.Get(), sunView(2, sun_.from), sunView(2, sun_.to), itemData_.Get(), itemDepthTex_.Get(), wet_.view.Get(), trails_.view.Get(), pageRight_.Get(), pageLeft_.Get(), calendar_.Get(),
                       notesLarge_.Get(), notesTall_.Get(), notesWide_.Get(), notesSmall_.Get(), terminalView_.Get()});
        if (parts_[4].empty()) g_.use(finish_, g_.opaque.Get(), g_.depthAlways.Get()), full();
        else {
            const Shaders* kind[5] = {&finishGlass_, &finishBare_, &finishItem_, &finishStill_, &finish_};
            for (int i = 0; i < 5; i++) g_.use(*kind[i], g_.opaque.Get(), g_.depthAlways.Get()), g_.parts(parts_[i]);
            g_.whole(room_);
        }
        g_.mark("room");
        loose();
        g_.mark("loose");
        g_.views(8, {noise_.Get()}, true), g_.views(15, {board_.Get()}, true);
        g_.use(digits_, g_.opaque.Get(), g_.depthRead.Get()), c->Draw(30 * 6, 0);
        g_.use(incense_, g_.over.Get(), g_.depthRead.Get()), c->Draw(6, 0);
        g_.use(flameDraw_, g_.add.Get(), g_.depthRead.Get()), c->Draw(6, 0);
        g_.use(steam_, g_.over.Get(), g_.depthRead.Get()), c->Draw(6, 0);
        if (puff_ > 0.01f) g_.use(puffDraw_, g_.over.Get(), g_.depthRead.Get()), c->Draw(6, 0);
        g_.use(led_, g_.add.Get(), g_.depthRead.Get()), c->Draw(6, 0);
        g_.use(boardDraw_, g_.add.Get(), g_.depthRead.Get()), c->Draw(UINT(boardCount_) * 6, 0);
        g_.use(dust_, g_.add.Get(), g_.depthRead.Get()), c->Draw(130 * 6, 0);
        g_.mark("small");
        // ---- glow, then film color
        pass(bright_, room_, glow_[0]);
        for (int i = 1; i < kGlow; i++) pass(down_, glow_[i - 1], glow_[i]);
        for (int i = kGlow - 1; i > 0; i--) {
            g_.into(glow_[i - 1]);
            g_.views(0, {glow_[i].view.Get()});
            g_.use(up_, g_.add.Get(), g_.depthOff.Get()), full();
        }
        ID3D11ShaderResourceView* none[40]{};
        c->PSSetShaderResources(0, 40, none);
        const D3D11_VIEWPORT out{0, 0, float(sw), float(sh), 0, 1};
        const D3D11_RECT all{0, 0, sw, sh};
        auto onScreen = [&] { c->OMSetRenderTargets(1, &screen, nullptr), c->RSSetViewports(1, &out), c->RSSetScissorRects(1, &all); };
        g_.mark("glow");
        if (style_) g_.into(filmed_);
        else onScreen();
        g_.views(0, {room_.view.Get(), glow_[0].view.Get()});
        g_.use(film_, g_.opaque.Get(), g_.depthOff.Get()), full();
        g_.mark("film");
        if (!style_) return;
        c->PSSetShaderResources(0, 40, none), onScreen();
        g_.views(0, {filmed_.view.Get(), roomDepthView_.Get(), drawing_.Get()}), g_.views(8, {noise_.Get()});
        g_.use(styled_, g_.opaque.Get(), g_.depthOff.Get()), full();
        c->PSSetShaderResources(0, 40, none);
    }

private:
    static constexpr int kGlow = 6;
    Gpu& g_;
    fs::path home_;
    int style_ = 0;     // 1: pixels, 2: blueprint
    Target filmed_;
    Shaders styled_;
    View drawing_;
    Data data_;
    Glass glass_;
    Terminal terminal_;
    std::vector<uint32_t> laptop_;
    int cardShown_ = -1;
    int w_, h_, day_ = -1, leafCount_ = 0, carCount_ = 0, carKinds_ = 0, carStart_[8]{}, carSize_[8]{};
    double nextBolt_ = 0, bolt_ = -100;
    float boltSide_ = 0;
    Frame frame_{};
    Com<ID3D11Buffer> cb_, which_, dropBuffer_, runBuffer_;
    Com<ID3D11BlendState> fade_;
    Target town_, room_, wet_, trails_, glow_[kGlow];
    Com<ID3D11DepthStencilView> townDepth_, roomDepth_;
    View townDepthView_, roomDepthView_;
    Clouds clouds_;
    Areas::Parts parts_[5];  // only glass, room without items, only items, both, both with plants
    Shaders finishBare_, finishItem_, finishGlass_, finishStill_;
    // daylight, texts, the laptop and the loose things
    static constexpr int kTop = 560;  // loose things are only ever seen below this line of the picture
    View outDay_, outColor_, roomLamp_, roomLed_, roomDay_, itemLamp_, itemLed_, itemDay_, sunLight_[3][sky::kSuns], notesLarge_, notesTall_, notesWide_, notesSmall_, terminalView_, looseMesh_, looseColor_, looseGlow_, looseLamp_, looseWarm_, looseDay_, deskLight_, board_;
    Com<ID3D11Texture2D> terminalPaper_, loosePaint_, looseDepth_;
    Com<ID3D11RenderTargetView> loosePaintView_;
    Com<ID3D11DepthStencilView> looseDepthView_;
    Target looseDone_;
    int largeCount_ = 1, tallCount_ = 1, wideCount_ = 1, smallCount_ = 1, looseCount_ = 0, boardCount_ = 0, minute_ = -1, second_ = -1, mapFrame_ = 0;
    sky::Light sun_{};
    V3 joint_[4]{};
    std::array<float, 4> armAt_{}, armTo_{};  // turn of the foot, then three joints
    std::array<float, 3> lean_{}, leanSpeed_{};
    std::array<float, kThings> shine_{};
    std::array<uint8_t, size_t(Touch::kW) * Touch::kH> glassCells_{};
    float lampLevel_ = 1, candleLevel_ = 1, puff_ = 0, lively_ = 0, handX_ = -1, handY_ = -1, armIdle_ = 9, glowHeight_ = 0;
    bool wiping_ = false;
    V3 wipeAt_{};
    View outStatic_, outRooms_, outMosque_, outNight_, outFlash_, outData_, outDepth_, noise_, roomStatic_, roomCandle_, roomNight_, roomFlash_, roomData_, roomDepthTex_, itemStatic_, itemCandle_, itemNight_, itemFlash_, itemData_, itemDepthTex_;
    View leaves_, leafShape_, halos_, haloTex_, smoke_, wires_, cars_, drops_, runs_, pageRight_, pageLeft_, calendar_;
    Shaders firefly_, outside_, leaf_, falling_, blown_, wire_, car_, beams_, smokeDraw_, fog_, halo_, rain_, drop_, trail_, dry_, finish_, digits_, incense_, flameDraw_, steam_, led_, dust_, bright_, down_, up_, film_, snow_, looseDraw_, lay_, boardDraw_, puffDraw_;

    void full() { g_.ctx->Draw(3, 0); }
    void pass(const Shaders& s, const Target& from, const Target& to) {
        g_.into(to);
        g_.views(0, {from.view.Get()});
        g_.use(s, g_.opaque.Get(), g_.depthOff.Get()), full();
    }
    // The window glass on screen, with a margin for the bend of the drops.
    D3D11_RECT area() const {
        float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
        for (int k = 0; k < 4; k++) {
            const V3 p{data_.window[0] + (k & 1 ? data_.window[2] : 0), data_.wall + 0.05f, data_.window[1] + (k & 2 ? data_.window[3] : 0)}, d = p - V3{frame_.C1.x, frame_.C1.y, frame_.C1.z};
            const float z = dot(d, {frame_.F1.x, frame_.F1.y, frame_.F1.z});
            const float x = 0.5f + 0.5f * dot(d, {frame_.R1.x, frame_.R1.y, frame_.R1.z}) / z / frame_.F1.w, y = 0.5f - 0.5f * dot(d, {frame_.U1.x, frame_.U1.y, frame_.U1.z}) / z / frame_.R1.w;
            x0 = min(x0, x), x1 = max(x1, x), y0 = min(y0, y), y1 = max(y1, y);
        }
        const auto px = [](float v, int n) { return LONG(std::clamp(v, 0.f, 1.f) * n); };
        return {px(x0 - 0.06f, w_), px(y0 - 0.08f, h_), px(x1 + 0.06f, w_), px(y1 + 0.08f, h_)};
    }

    Com<ID3D11DepthStencilView> depth(View* readable) {
        D3D11_TEXTURE2D_DESC d{UINT(w_), UINT(h_), 1, 1, DXGI_FORMAT_R32_TYPELESS, {1, 0}, D3D11_USAGE_DEFAULT, D3D11_BIND_DEPTH_STENCIL | D3D11_BIND_SHADER_RESOURCE, 0, 0};
        Com<ID3D11Texture2D> t;
        check(g_.device->CreateTexture2D(&d, nullptr, &t), "depth buffer");
        D3D11_DEPTH_STENCIL_VIEW_DESC v{};
        v.Format = DXGI_FORMAT_D32_FLOAT, v.ViewDimension = D3D11_DSV_DIMENSION_TEXTURE2D;
        Com<ID3D11DepthStencilView> view;
        check(g_.device->CreateDepthStencilView(t.Get(), &v, &view), "depth view");
        if (readable) {
            D3D11_SHADER_RESOURCE_VIEW_DESC r{};
            r.Format = DXGI_FORMAT_R32_FLOAT, r.ViewDimension = D3D11_SRV_DIMENSION_TEXTURE2D, r.Texture2D = {0, 1};
            check(g_.device->CreateShaderResourceView(t.Get(), &r, readable->ReleaseAndGetAddressOf()), "depth as texture");
        }
        return view;
    }

    static std::vector<char> fileOf(const fs::path& f) {
        std::ifstream in(f, std::ios::binary | std::ios::ate);
        std::vector<char> v(in ? size_t(in.tellg()) : 0);
        if (!v.empty()) in.seekg(0), in.read(v.data(), std::streamsize(v.size()));
        return v;
    }

    // Everything large. It leaves the memory while the desk rests behind a window.
    std::vector<std::pair<View*, const char*>> large() {
        return {{std::addressof(outStatic_), "outside_static"}, {std::addressof(outRooms_), "outside_rooms"}, {std::addressof(outMosque_), "outside_mosque"}, {std::addressof(outColor_), "outside_color"}, {std::addressof(outData_), "outside_data"}, {std::addressof(outDepth_), "outside_depth"},
                {std::addressof(roomStatic_), "room_static"}, {std::addressof(roomLamp_), "room_lamp"}, {std::addressof(roomLed_), "room_led"}, {std::addressof(roomCandle_), "room_candle"}, {std::addressof(roomData_), "room_data"}, {std::addressof(roomDepthTex_), "room_depth"},
                {std::addressof(itemStatic_), "items_static"}, {std::addressof(itemLamp_), "items_lamp"}, {std::addressof(itemLed_), "items_led"}, {std::addressof(itemCandle_), "items_candle"}, {std::addressof(itemData_), "items_data"}, {std::addressof(itemDepthTex_), "items_depth"},
                {std::addressof(looseColor_), "loose_color"}, {std::addressof(looseGlow_), "loose_glow"}, {std::addressof(looseLamp_), "loose_lamp"}, {std::addressof(looseWarm_), "loose_warm"}, {std::addressof(looseDay_), "loose_day"}, {std::addressof(deskLight_), "desk_light"}};
    }
    void pictures() {
        const fs::path d = home_ / "data";
        std::vector<std::function<void()>> jobs;
        for (const auto& [to, name] : large()) jobs.push_back([this, to = to, file = d / "pack" / (std::string(name) + ".tex")] { *to = g_.packed(file); });
        jobs.push_back([&] { noise_ = g_.packed(d / "noise.tex"); });
        jobs.push_back([&] { notesLarge_ = g_.ink(d / "notes_verse_large.bin", &largeCount_); }), jobs.push_back([&] { notesTall_ = g_.ink(d / "notes_verse_small.bin", &tallCount_); });
        jobs.push_back([&] { notesWide_ = g_.ink(d / "notes_wide.bin", &wideCount_); }), jobs.push_back([&] { notesSmall_ = g_.ink(d / "notes_small.bin", &smallCount_); });
        Gpu::together(jobs);
        clouds_.open(g_, d / "clouds.tex");
        town_ = g_.target(w_, h_, DXGI_FORMAT_R16G16B16A16_FLOAT, true), room_ = g_.target(w_, h_, DXGI_FORMAT_R16G16B16A16_FLOAT);
        wet_ = g_.target(1536, 1088, DXGI_FORMAT_R16G16B16A16_FLOAT), trails_ = g_.target(768, 544, DXGI_FORMAT_R16_FLOAT);
        for (int i = 0; i < kGlow; i++) glow_[i] = g_.target(max(4, w_ >> (i + 1)), max(4, h_ >> (i + 1)), DXGI_FORMAT_R11G11B10_FLOAT);
        townDepth_ = depth(&townDepthView_), roomDepth_ = depth(&roomDepthView_);
        const float zero[4]{};
        g_.ctx->ClearRenderTargetView(trails_.rtv.Get(), zero);
        // drawn four times finer than the screen, so their edges are as soft as the rest
        D3D11_TEXTURE2D_DESC t{UINT(w_), UINT(h_ - kTop), 1, 1, DXGI_FORMAT_R16G16B16A16_FLOAT, {4, 0}, D3D11_USAGE_DEFAULT, D3D11_BIND_RENDER_TARGET, 0, 0};
        check(g_.device->CreateTexture2D(&t, nullptr, &loosePaint_), "loose things"), check(g_.device->CreateRenderTargetView(loosePaint_.Get(), nullptr, &loosePaintView_), "loose things");
        t.Format = DXGI_FORMAT_D32_FLOAT, t.BindFlags = D3D11_BIND_DEPTH_STENCIL;
        check(g_.device->CreateTexture2D(&t, nullptr, &looseDepth_), "loose depth"), check(g_.device->CreateDepthStencilView(looseDepth_.Get(), nullptr, &looseDepthView_), "loose depth");
        looseDone_ = g_.target(w_, h_ - kTop, DXGI_FORMAT_R16G16B16A16_FLOAT);
    }
    void rest() override {
        if (resting) return;
        resting = true, day_ = -1;
        for (const auto& [v, name] : large()) v->Reset();
        for (auto& l : sunLight_) for (View& v : l) v.Reset();
        for (View* v : {std::addressof(noise_), std::addressof(notesLarge_), std::addressof(notesTall_), std::addressof(notesWide_), std::addressof(notesSmall_), std::addressof(outDay_), std::addressof(roomDay_), std::addressof(itemDay_), std::addressof(outNight_), std::addressof(roomNight_), std::addressof(itemNight_), std::addressof(outFlash_), std::addressof(roomFlash_), std::addressof(itemFlash_), std::addressof(pageRight_), std::addressof(pageLeft_), std::addressof(calendar_), std::addressof(townDepthView_), std::addressof(roomDepthView_)}) v->Reset();
        clouds_ = {}, town_ = {}, room_ = {}, wet_ = {}, trails_ = {}, looseDone_ = {};
        for (Target& t : glow_) t = {};
        townDepth_.Reset(), roomDepth_.Reset(), loosePaint_.Reset(), loosePaintView_.Reset(), looseDepth_.Reset(), looseDepthView_.Reset();
        g_.rest();
        g_.ctx->VSSetConstantBuffers(1, 1, which_.GetAddressOf()), g_.ctx->VSSetConstantBuffers(0, 1, cb_.GetAddressOf()), g_.ctx->PSSetConstantBuffers(0, 1, cb_.GetAddressOf());
    }
    void wake() override { if (resting) resting = false, pictures(); }

    void load() {
        const fs::path p = home_ / "data/pack", d = home_ / "data";
        if (const Areas a(p / "tiles.bin", w_, h_); a.known()) for (int i = 0; i < 5; i++) parts_[i] = a.cut([&](int x, int y) { return a.at(x, y) == i; });
        pictures();
        terminalView_ = g_.canvas(Terminal::kW, Terminal::kH, &terminalPaper_);
        leafShape_ = g_.picture(d / "leaf.png", false), haloTex_ = g_.picture(d / "halo.png", false);
        auto bytes = &fileOf;
        const auto leaves = bytes(d / "leaves.bin");
        leafCount_ = int(leaves.size() / 80);
        if (!leafCount_) fail("no leaves in data/leaves.bin");
        leaves_ = g_.buffer(leaves.data(), 80, leafCount_);
        const auto cars = bytes(d / "cars.bin");  // count, sizes, then vertices of 48 bytes
        if (cars.size() > 40) {
            const auto* n = reinterpret_cast<const int*>(cars.data());
            carKinds_ = min(n[0], 8);
            for (int i = 0; i < carKinds_; i++) carStart_[i] = carCount_, carSize_[i] = n[1 + i], carCount_ += n[1 + i];
            cars_ = g_.buffer(cars.data() + 4 * (1 + n[0]), 48, carCount_);
        }
        halos_ = g_.buffer(data_.halos.data(), 32, int(data_.halos.size())), smoke_ = g_.buffer(data_.smoke.data(), 32, int(data_.smoke.size()));
        wires_ = g_.buffer(data_.wires.data(), 16, int(data_.wires.size()));
        drops_ = g_.buffer(nullptr, sizeof(Drop), Glass::kMax, &dropBuffer_), runs_ = g_.buffer(nullptr, sizeof(Drop), Glass::kMax, &runBuffer_);

        outside_ = g_.shaders("VSFull", "PSOutside"), leaf_ = g_.shaders("VSLeaf", "PSLeaf"), firefly_ = g_.shaders("VSFirefly", "PSFirefly"), falling_ = g_.shaders("VSFalling", "PSLeaf"), blown_ = g_.shaders("VSBlown", "PSLeaf"), wire_ = g_.shaders("VSWire", "PSPlain");
        car_ = g_.shaders("VSCar", "PSCar"), beams_ = g_.shaders("VSBeam", "PSHalo"), smokeDraw_ = g_.shaders("VSSmoke", "PSSmoke"), fog_ = g_.shaders("VSFull", "PSFog"), halo_ = g_.shaders("VSHalo", "PSHalo"), rain_ = g_.shaders("VSRain", "PSRain");
        snow_ = g_.shaders("VSSnow", "PSSnow"), looseDraw_ = g_.shaders("VSLoose", "PSLoose"), lay_ = g_.shaders("VSFull", "PSLay"), boardDraw_ = g_.shaders("VSBoard", "PSLed"), puffDraw_ = g_.shaders("VSPuff", "PSPuff");
        drop_ = g_.shaders("VSDrop", "PSDrop"), trail_ = g_.shaders("VSDrop", "PSTrail"), dry_ = g_.shaders("VSFull", "PSDry"), finish_ = g_.shaders("VSFull", "PSRoom"), finishBare_ = g_.shaders("VSFull", "PSRoomBare"), finishItem_ = g_.shaders("VSFull", "PSRoomItem"), finishGlass_ = g_.shaders("VSFull", "PSRoomGlass"), finishStill_ = g_.shaders("VSFull", "PSRoomStill"), digits_ = g_.shaders("VSDigits", "PSPlain");
        incense_ = g_.shaders("VSIncense", "PSIncense"), flameDraw_ = g_.shaders("VSFlame", "PSFlame"), steam_ = g_.shaders("VSSteam", "PSSteam"), led_ = g_.shaders("VSLed", "PSLed"), dust_ = g_.shaders("VSDust", "PSDust");
        bright_ = g_.shaders("VSFull", "PSBright"), down_ = g_.shaders("VSFull", "PSDown"), up_ = g_.shaders("VSFull", "PSUp"), film_ = g_.shaders("VSFull", "PSFilm");
        if (style_) filmed_ = g_.target(w_, h_, DXGI_FORMAT_R8G8B8A8_UNORM), styled_ = g_.shaders("VSFull", style_ == 1 ? "PSPixels" : "PSBlueprint"), drawing_ = g_.picture(home_ / "data/blueprint.png", false);

        D3D11_BLEND_DESC b{};
        auto& t = b.RenderTarget[0];
        t.BlendEnable = TRUE, t.SrcBlend = D3D11_BLEND_ZERO, t.DestBlend = D3D11_BLEND_SRC_COLOR, t.BlendOp = D3D11_BLEND_OP_ADD, t.SrcBlendAlpha = D3D11_BLEND_ZERO, t.DestBlendAlpha = D3D11_BLEND_ONE, t.BlendOpAlpha = D3D11_BLEND_OP_ADD, t.RenderTargetWriteMask = 15;
        check(g_.device->CreateBlendState(&b, &fade_), "fade state");
        D3D11_BUFFER_DESC c{sizeof(Frame), D3D11_USAGE_DYNAMIC, D3D11_BIND_CONSTANT_BUFFER, D3D11_CPU_ACCESS_WRITE, 0, 0};
        check(g_.device->CreateBuffer(&c, nullptr, &cb_), "frame constants");
        c.ByteWidth = 16;
        check(g_.device->CreateBuffer(&c, nullptr, &which_), "car constants");
        g_.ctx->VSSetConstantBuffers(1, 1, which_.GetAddressOf());
        g_.ctx->VSSetConstantBuffers(0, 1, cb_.GetAddressOf()), g_.ctx->PSSetConstantBuffers(0, 1, cb_.GetAddressOf());

        // the eight lights that matter most for leaves, rain and cars near the window
        std::vector<std::pair<float, int>> order;
        for (int i = 0; i < int(data_.lights.size()); i++) {
            float s = 0;
            for (float x : {-14.f, -2.f, 9.f, 20.f}) { const V3 v = data_.lights[i].at - V3{x, 34, 1}; s += data_.lights[i].energy / (dot(v, v) + 18); }
            order.push_back({-s, i});
        }
        std::sort(order.begin(), order.end());
        for (int i = 0; i < 7 && i < int(order.size()); i++) {
            const Light& l = data_.lights[order[i].second];
            frame_.leafLight[i] = f4(l.at), frame_.leafTint[i] = f4(l.color * (l.energy * 0.02533f));
        }
        frame_.leafLight[7] = {0.6f, 1.2f, 1.2f, 0}, frame_.leafTint[7] = {2.6f, 1.45f, 0.66f, 0};  // our own window lights the nearest branches
    }

    // Shapes and places of the loose things, the map of the desk, the joints of the arm and the lights of the PLC.
    void loadLoose() {
        const fs::path d = home_ / "data";
        std::ifstream in(d / "loose.bin", std::ios::binary);
        auto get = [&](void* to, size_t n) { if (!in.read(static_cast<char*>(to), std::streamsize(n))) fail("damaged file loose.bin"); };
        uint32_t n = 0, w = 0, h = 0;
        get(&n, 4);
        if (n != kThings) fail("loose.bin belongs to another version");
        for (int i = 0; i < kThings; i++) {
            float v[7];
            get(v, sizeof v);
            desk::Thing t;
            t.home = t.at = {v[0], v[1]}, t.half = {v[2], v[3]}, t.turn = v[4], t.homeRest = t.rest = max(0.f, v[5]), t.tall = v[6] - v[5];
            const std::wstring name = kThingNames[i];
            t.climbs = name == L"pen" || name == L"glasses" || name == L"eraser" || name == L"beads";
            if (!t.climbs && t.tall < 0.035f) t.tall = min(t.tall, 0.016f);  // notebook, tablet and pads are flat, whatever lies on them
            frame_.thingHome[i] = {v[0], v[1], max(0.f, v[5]), 0};
            if (i < kArm) things.things.push_back(t);
            else frame_.thing[i] = {v[0], v[1], max(0.f, v[5]), 1}, frame_.thingBox[i] = {0.040f, 0.040f, 1, 0}, frame_.thingMore[i] = {0.20f, 0.7f, 0, 0};
        }
        auto& g = things.ground;
        get(&g.x0, 4), get(&g.y0, 4), get(&g.cell, 4), get(&w, 4), get(&h, 4);
        if (w > 4000 || h > 4000) fail("damaged file loose.bin");
        g.w = int(w), g.h = int(h), g.high.resize(size_t(w) * size_t(h));
        get(g.high.data(), g.high.size() * 4), get(joint_, sizeof joint_), get(&n, 4);
        std::vector<F4> spots(min(n, 64u));
        get(spots.data(), spots.size() * sizeof(F4));
        boardCount_ = int(spots.size()), board_ = g_.buffer(spots.data(), 16, max(1, boardCount_));
        const std::vector<char> bytes = fileOf(d / "loose_mesh.bin");
        looseCount_ = int(bytes.size() / 48);
        if (!looseCount_) fail("no shapes in loose_mesh.bin");
        looseMesh_ = g_.buffer(bytes.data(), 48, looseCount_);
        std::ifstream cells(d / "window.bin", std::ios::binary);
        if (!cells.read(reinterpret_cast<char*>(glassCells_.data()), std::streamsize(glassCells_.size()))) fail("damaged file window.bin");
    }

    // Draws the loose things and the arm into the room.
    void loose() {
        auto* c = g_.ctx.Get();
        ID3D11ShaderResourceView* none[40]{};
        c->PSSetShaderResources(0, 40, none);
        const float zero[4]{};
        c->OMSetRenderTargets(1, loosePaintView_.GetAddressOf(), looseDepthView_.Get());
        c->ClearRenderTargetView(loosePaintView_.Get(), zero), c->ClearDepthStencilView(looseDepthView_.Get(), D3D11_CLEAR_DEPTH, 1, 0);
        const D3D11_VIEWPORT v{0, float(-kTop), float(w_), float(h_), 0, 1};
        const D3D11_RECT r{0, 0, w_, h_ - kTop};
        c->RSSetViewports(1, &v), c->RSSetScissorRects(1, &r);
        g_.views(0, {looseColor_.Get(), looseGlow_.Get(), looseLamp_.Get(), looseWarm_.Get(), looseDay_.Get(), deskLight_.Get(), roomDepthView_.Get()}, true);
        g_.views(10, {looseMesh_.Get()}, true);
        g_.use(looseDraw_, g_.opaque.Get(), g_.depthWrite.Get()), c->Draw(UINT(looseCount_), 0);
        c->PSSetShaderResources(0, 40, none), c->VSSetShaderResources(0, 12, none);
        c->OMSetRenderTargets(0, nullptr, nullptr);
        c->ResolveSubresource(looseDone_.texture.Get(), 0, loosePaint_.Get(), 0, DXGI_FORMAT_R16G16B16A16_FLOAT);
        c->OMSetRenderTargets(1, room_.rtv.GetAddressOf(), roomDepth_.Get());
        const D3D11_VIEWPORT low{0, float(kTop), float(w_), float(h_ - kTop), 0, 1}, whole{0, 0, float(w_), float(h_), 0, 1};
        const D3D11_RECT all{0, 0, w_, h_};
        c->RSSetViewports(1, &low), c->RSSetScissorRects(1, &all);
        g_.views(0, {looseDone_.view.Get()});
        g_.use(lay_, g_.over.Get(), g_.depthOff.Get()), full();
        c->RSSetViewports(1, &whole);
    }

    // Only the two saved suns on both sides of the real one are kept in memory.
    void suns() {
        static const char* kLayer[3] = {"outside", "room", "items"};
        std::vector<std::pair<View*, fs::path>> all;
        auto keep = [&](View& v, bool wanted, const std::string& name) { if (!wanted) v.Reset(); else if (!v) all.push_back({std::addressof(v), home_ / "data/pack" / (name + ".tex")}); };
        // daylight, moonlight and lightning are only there while they shine
        const bool day = frame_.daySky.w > 0, night = frame_.daySky.w < 1, storm = frame_.light.x > 0 || now.storm > 0.01f;
        keep(outDay_, day || frame_.snowy.y > 0, "outside_day"), keep(roomDay_, day, "room_day"), keep(itemDay_, day, "items_day");
        keep(outNight_, night, "outside_night"), keep(roomNight_, night, "room_night"), keep(itemNight_, night, "items_night");
        keep(outFlash_, storm, "outside_lightning"), keep(roomFlash_, storm, "room_lightning"), keep(itemFlash_, storm, "items_lightning");
        for (int l = 0; l < 3; l++)
            for (int i = 0; i < sky::kSuns; i++) {
                const bool wanted = sun_.day > 0 && (i == sun_.from || i == sun_.to) && (l == 0 || (i > 0 && i < sky::kSuns - 1));
                keep(sunLight_[l][i], wanted, std::string(kLayer[l]) + "_sun" + std::to_string(i));
            }
        g_.load(all);
    }
    ID3D11ShaderResourceView* sunView(int layer, int i) const { return sunLight_[layer][i].Get(); }

    // Which text hangs in which frame right now.
    void hang(const SYSTEMTIME& clock, double wall) {
        const long long day = notes::dayNumber(clock);
        const float large = float(notes::text(day, largeCount_)), tall = float(notes::text(day, tallCount_));
        frame_.note[0] = {large, large, 1, 0}, frame_.note[1] = {tall, tall, 1, 0};
        for (int i = 0; i < notes::kFrames; i++) { const auto n = notes::at(wall, i, wideCount_, smallCount_); frame_.note[2 + i] = {float(n.before), float(n.now), n.fade, 0}; }
    }

    // ---- everything that answers to the hand
    V3 rayOf(float x, float y) const {
        const V3 f{frame_.F1.x, frame_.F1.y, frame_.F1.z}, r{frame_.R1.x, frame_.R1.y, frame_.R1.z}, u{frame_.U1.x, frame_.U1.y, frame_.U1.z};
        return f + r * ((x * 2 - 1) * frame_.F1.w) + u * ((1 - 2 * y) * frame_.R1.w);
    }
    V3 eyeNow() const { return {frame_.C1.x, frame_.C1.y, frame_.C1.z}; }
    V3 onHeight(float x, float y, float z) const { const V3 e = eyeNow(), d = rayOf(x, y); return e + d * ((z - e.z) / min(d.z, -0.02f)); }
    V3 onWall(float x, float y, float wall) const { const V3 e = eyeNow(), d = rayOf(x, y); return e + d * ((wall - e.y) / max(d.y, 0.02f)); }
    static constexpr float kDesk = 0.76f;
    // Which part of the laptop's screen this ray meets, 0 to 1 from its upper left corner. The numbers are those of laptop() in scene/modern.py.
    static bool onLaptop(V3 e, V3 d, float* u, float* v) {
        constexpr float lean = 0.349066f, turn = 0.10f;
        const float c = std::cos(turn), s = std::sin(turn);
        auto way = [&](float a, float b, float h) { return V3{a * c - b * s, a * s + b * c, h}; };
        const V3 o = V3{-0.185f, 0.060f, kDesk} + way(0, 0.205f, 0.015f), across = way(1, 0, 0), up = way(0, std::sin(lean), std::cos(lean)), out = way(0, -std::cos(lean), std::sin(lean));
        const float k = dot(o - e, out) / min(dot(d, out), -0.01f);
        const V3 p = e + d * k - o;
        *u = (dot(p, across) + 0.194f) / 0.388f, *v = 1 - (dot(p, up) - 0.010f) / 0.217f;
        return *u >= 0 && *u <= 1 && *v >= 0 && *v <= 1;
    }

    // How far along this ray a loose thing is hit, or a negative number.
    float hit(const desk::Thing& t, V3 e, V3 d) const {
        const float c = std::cos(t.turn), s = std::sin(t.turn), grow = 0.006f, z0 = kDesk + t.rest + t.lift;
        const V3 o = e - V3{t.at.x, t.at.y, z0 + t.tall / 2};
        const float a[3] = {o.x * c + o.y * s, o.y * c - o.x * s, o.z}, b[3] = {d.x * c + d.y * s, d.y * c - d.x * s, d.z}, half[3] = {t.half.x + grow, t.half.y + grow, t.tall / 2 + grow};
        float in = 0, out = 1e9f;
        for (int i = 0; i < 3; i++) {
            const float u = (-half[i] - a[i]) / (std::fabs(b[i]) < 1e-6f ? 1e-6f : b[i]), v = (half[i] - a[i]) / (std::fabs(b[i]) < 1e-6f ? 1e-6f : b[i]);
            in = max(in, min(u, v)), out = min(out, max(u, v));
        }
        return in < out ? in : -1;
    }
    // Tells the mouse what lies under every part of the screen.
    void map() {
        const V3 e = eyeNow();
        const Item& c = data_.candle;
        for (int j = 0; j < Touch::kH; j++)
            for (int i = 0; i < Touch::kW; i++) {
                const int cell = j * Touch::kW + i;
                const float x = (float(i) + 0.5f) / Touch::kW, y = (float(j) + 0.5f) / Touch::kH;
                const V3 d = rayOf(x, y);
                int what = glassCells_[size_t(cell)] ? int(Touch::Window) : 0;
                const V3 k = onWall(x, y, c.center.y);
                if (std::fabs(k.x - c.center.x) < c.size.x * 0.62f && std::fabs(k.z - c.center.z - 0.012f) < c.size.z * 0.80f) what = Touch::Candle;
                const V3 l = onWall(x, y, frame_.lampAt.y);
                if (std::fabs(l.x - frame_.lampAt.x) < 0.145f && std::fabs(l.z - frame_.lampAt.z - 0.010f) < 0.030f) what = Touch::Lamp;
                float best = 1e9f, u, v;
                if (card && onLaptop(e, d, &u, &v) && v > 1 - float(PlayerCard::kBarH) / Terminal::kH) if (const int b = PlayerCard::onBar(u, recites); b >= 0) what = Touch::Player + b;
                if (y > 0.5f) for (int n = 0; n < kArm; n++) { const float s = hit(things.things[size_t(n)], e, d); if (s > 0 && s < best) best = s, what = n + 1; }
                touch.show(cell, uint8_t(what));
            }
    }
    void play(float t, float dt) {
        if (frame_.F1.w == 0) return;  // the camera is not known before the first picture
        const float x = touch.x(), y = touch.y();
        const bool over = touch.over();
        touch.check();
        for (const Touch::Event& e : touch.take()) {
            if (talk) std::fprintf(stderr, "touch: %s %d at %.3f %.3f\n", e.kind == Touch::Event::Up ? "up" : "down", e.what, e.x, e.y);
            if (e.kind == Touch::Event::Up) { things.drop(), wiping_ = false; continue; }
            if (e.what <= kArm) {
                const auto& g = things.things[size_t(e.what - 1)];
                glowHeight_ = kDesk + g.rest + g.tall * 0.5f;
                const V3 p = onHeight(e.x, e.y, glowHeight_);
                things.grab(e.what - 1, {p.x, p.y});
            } else if (e.what >= Touch::Player && e.what < Touch::Player + 5) pressed = e.what - Touch::Player;
            else if (e.what == Touch::Lamp) lampOn = !lampOn, switched = true;
            else if (e.what == Touch::Candle) { candleOn = !candleOn, switched = true; if (!candleOn) puff_ = 1; }
            else if (e.what == Touch::Window) wiping_ = true, wipeAt_ = onWall(e.x, e.y, data_.wall + 0.05f);
        }
        if (things.held >= 0) { const V3 p = onHeight(x, max(y, 0.30f), glowHeight_); things.move({p.x, p.y}); }
        if (wiping_) {
            const V3 p = onWall(x, y, data_.wall + 0.05f);
            if (std::fabs(p.x - wipeAt_.x) + std::fabs(p.z - wipeAt_.z) > 0.002f) glass_.wipe(wipeAt_.x, wipeAt_.z, p.x, p.z), wipeAt_ = p;
        }
        things.step(dt);
        // light under the pointer
        int under = -1;
        if (over && things.held < 0 && x >= 0 && x < 1 && y > 0.5f && y < 1) { float best = 1e9f; for (int n = 0; n < kArm; n++) { const float s = hit(things.things[size_t(n)], eyeNow(), rayOf(x, y)); if (s > 0 && s < best) best = s, under = n; } }
        for (int i = 0; i < kThings; i++) shine_[size_t(i)] += ((i == under || i == things.held ? 1.f : 0.f) - shine_[size_t(i)]) * min(1.f, dt * 9);
        // how lively the hand is, for smoke and leaves
        const float dx = handX_ < 0 || !over ? 0 : x - handX_, dy = handX_ < 0 || !over ? 0 : y - handY_;
        handX_ = over ? x : -1, handY_ = y;
        lively_ += (min(1.f, (std::fabs(dx) + std::fabs(dy)) / max(dt, 0.001f) * 1.6f) - lively_) * min(1.f, dt * 5);
        for (int i = 0; i < 3; i++) {
            const F4& p = frame_.plant[i];
            const V3 q = onWall(x, y, p.y);
            const bool beside = over && std::fabs(q.x - p.x) < p.w * 1.15f && q.z > p.z && q.z < p.z + 0.30f;
            float& s = leanSpeed_[size_t(i)];
            if (beside) s += std::clamp(dx, -0.05f, 0.05f) * 2.6f;
            s += (-46 * lean_[size_t(i)] - 3.4f * s) * dt;
            lean_[size_t(i)] = std::clamp(lean_[size_t(i)] + s * dt, -0.016f, 0.016f);
        }
        arm(t, dt, over, x, y);
        auto toward = [&](float& v, float to, float speed) { v += (to - v) * min(1.f, dt * speed); };
        toward(lampLevel_, lampOn ? 1.f : 0.f, 9), toward(candleLevel_, candleOn ? 1.f : 0.f, candleOn ? 3.f : 14.f), puff_ = max(0.f, puff_ - dt / 4.5f);
        if (++mapFrame_ % 6 == 0) map();
    }
    // The arm looks at the hand and follows it with its gripper. Left alone it dozes.
    void arm(float t, float dt, bool over, float x, float y) {
        const V3 foot = joint_[0], p = onHeight(x, max(y, 0.35f), kDesk + 0.06f);
        const float dx = p.x - foot.x, dy = p.y - foot.y, away = std::sqrt(dx * dx + dy * dy);
        armIdle_ = over && away < 0.42f && y > 0.4f ? 0 : armIdle_ + dt;
        const float home = std::atan2(joint_[2].y - joint_[1].y, joint_[2].x - joint_[1].x);
        if (armIdle_ < 1.6f) {
            float turn = std::atan2(dy, dx) - home;
            turn = std::remainder(turn, 6.2831853f);
            const float reach = std::clamp((away - 0.13f) * 2.6f, -0.45f, 0.60f);
            armTo_ = {std::clamp(turn, -2.3f, 2.3f), reach, -reach * 0.55f, 0};
        } else armTo_ = {0.10f * std::sin(t * 0.23f), 0.05f * std::sin(t * 0.31f + 1), 0.05f * std::sin(t * 0.27f + 2), 0};
        armTo_[3] = -(armTo_[1] + armTo_[2]);  // the gripper keeps pointing down
        for (size_t i = 0; i < 4; i++) armAt_[i] += (armTo_[i] - armAt_[i]) * min(1.f, dt * (armIdle_ < 1.6f ? 3.8f : 1.1f));
        struct M { float r[3][3]; V3 t; };
        auto times = [](const M& a, const M& b) {
            M c;
            for (int i = 0; i < 3; i++) for (int k = 0; k < 3; k++) c.r[i][k] = a.r[i][0] * b.r[0][k] + a.r[i][1] * b.r[1][k] + a.r[i][2] * b.r[2][k];
            c.t = {dot({a.r[0][0], a.r[0][1], a.r[0][2]}, b.t) + a.t.x, dot({a.r[1][0], a.r[1][1], a.r[1][2]}, b.t) + a.t.y, dot({a.r[2][0], a.r[2][1], a.r[2][2]}, b.t) + a.t.z};
            return c;
        };
        auto about = [](V3 p, V3 a, float w) {  // a turn by w around the axis a through p
            const float c = std::cos(w), s = std::sin(w), k = 1 - c;
            M m{{{c + a.x * a.x * k, a.x * a.y * k - a.z * s, a.x * a.z * k + a.y * s}, {a.y * a.x * k + a.z * s, c + a.y * a.y * k, a.y * a.z * k - a.x * s}, {a.z * a.x * k - a.y * s, a.z * a.y * k + a.x * s, c + a.z * a.z * k}}, {}};
            m.t = p - V3{dot({m.r[0][0], m.r[0][1], m.r[0][2]}, p), dot({m.r[1][0], m.r[1][1], m.r[1][2]}, p), dot({m.r[2][0], m.r[2][1], m.r[2][2]}, p)};
            return m;
        };
        const V3 side = unit({0.33f, 0.94f, 0});  // the axis of its joints
        const M a = times(about(joint_[0], {0, 0, 1}, armAt_[0]), about(joint_[0], side, armAt_[1])), b = times(a, about(joint_[1], side, armAt_[2])), c = times(b, about(joint_[2], side, armAt_[3] * 0.5f)), d = times(c, about(joint_[3], side, armAt_[3] * 0.5f));
        const M* all[4] = {&a, &b, &c, &d};
        for (int j = 0; j < 4; j++) for (int i = 0; i < 3; i++) frame_.bone[(j + 1) * 3 + i] = {all[j]->r[i][0], all[j]->r[i][1], all[j]->r[i][2], i == 0 ? all[j]->t.x : i == 1 ? all[j]->t.y : all[j]->t.z};
    }

    void today(const SYSTEMTIME& t) {
        const int day = t.wYear * 400 + t.wMonth * 32 + t.wDay;
        if (day == day_) return;
        day_ = day;
        char name[40];
        const auto [right, left] = style_ ? std::array<std::string, 2>{"plain_right.jpg", "plain_left.jpg"} : mushafPages(t);  // Quran text must stay readable, so the other styles show empty framed pages
        pageRight_ = g_.picture(home_ / "data/pages" / right, true), pageLeft_ = g_.picture(home_ / "data/pages" / left, true);
        const int month = std::clamp((t.wYear - data_.firstYear) * 12 + t.wMonth - data_.firstMonth, 0, data_.months - 1);
        std::snprintf(name, sizeof name, "calendar/%02d.png", month);
        calendar_ = g_.picture(home_ / "data" / name, true);
        frame_.calendarDay = data_.days[size_t(month) * 31 + t.wDay - 1];
    }

    void fill(double now, const SYSTEMTIME& clock, const Weather& w, float dt) {
        const float t = float(std::fmod(now, 36000.0));
        auto basis = [&](V3 eye, V3& f, V3& r, V3& u) { f = unit(data_.target - eye), r = unit(cross(f, {0, 0, 1})), u = cross(r, f); };
        V3 f, r, u;
        const float half = data_.sensor / 2 / data_.lens, over = 2048.f / 1920.f;
        basis(data_.eye, f, r, u);
        frame_.C0 = f4(data_.eye), frame_.F0 = f4(f, half * over), frame_.R0 = f4(r, half * over * 9 / 16), frame_.U0 = f4(u);
        // a slow breath: three rhythms per direction that never line up again
        auto sway = [&](float a, float b, float c, float p) { return 0.55f * std::sin(t * 6.2832f / a + p) + 0.30f * std::sin(t * 6.2832f / b + p * 2) + 0.15f * std::sin(t * 6.2832f / c + p * 3); };
        const V3 eye = data_.eye + V3{data_.drift.x * sway(47, 29, 83, 0), data_.drift.y * sway(61, 37, 97, 1), data_.drift.z * sway(39, 71, 23, 2)};
        basis(eye, f, r, u);
        const float hw = half, hh = half * 9 / 16, zn = 0.1f, zf = 2000;
        frame_.C1 = f4(eye, t), frame_.F1 = f4(f, hw), frame_.R1 = f4(r, hh), frame_.U1 = f4(u);
        const float a = zf / (zf - zn), rows[4][4] = {{r.x / hw, r.y / hw, r.z / hw, -dot(r, eye) / hw}, {u.x / hh, u.y / hh, u.z / hh, -dot(u, eye) / hh}, {f.x * a, f.y * a, f.z * a, (-dot(f, eye) - zn) * a}, {f.x, f.y, f.z, -dot(f, eye)}};
        for (int i = 0; i < 4; i++) for (int k = 0; k < 4; k++) frame_.viewProj[k * 4 + i] = rows[i][k];

        // lightning: only in a storm, now and then, always two or three quick beats
        if (now > nextBolt_) {
            if (w.storm > 0.6f && nextBolt_ > 0) bolt_ = now, boltSide_ = hash(float(now)), struck = true;
            nextBolt_ = now + 14 + 46 * hash(t + 3);
        }
        const float b = float(now - bolt_);
        float glow = b < 0 || b > 1.6f ? 0 : 0.9f * std::exp(-b * 9) + (b > 0.16f ? 1.3f * std::exp(-(b - 0.16f) * 7) : 0) + (b > 0.52f ? 0.5f * std::exp(-(b - 0.52f) * 5) : 0);
        if (flash >= 0) glow = flash;
        const float flicker = 1 + 0.10f * std::sin(t * 9.1f) * std::sin(t * 3.7f) + 0.07f * std::sin(t * 23.3f + 1) + 0.09f * std::sin(t * 1.7f);
        frame_.light = {glow, flicker * candleLevel_, w.moon, mosque};
        daylight(t, w);
        const float gust = 0.75f + 0.35f * std::sin(t * 0.21f) + 0.25f * std::sin(t * 0.083f + 2);
        frame_.air = {w.rain, w.fog, w.wind * gust, t};
        frame_.screen = {float(w_), float(h_), 1.f / w_, 1.f / h_};
        frame_.glassBox = {data_.window[0], data_.window[1], data_.window[2], data_.window[3]};
        const Item &k = data_.clock, &c = data_.candle, &m = data_.mug, &n = data_.incense, &p = data_.pcb;
        frame_.clockAt = {k.center.x, k.center.y - k.size.y / 2 - 0.0008f, k.center.z, float(clock.wHour * 100 + clock.wMinute)};
        frame_.clockSize = {k.size.z * 0.40f, 0, 0, data_.wall + 0.05f};
        frame_.flameAt = {c.center.x, c.center.y - 0.004f, c.center.z - c.size.z / 2 + c.size.z * 0.60f, puff_};
        const desk::Thing& mug = things.things[kMug];
        frame_.steamAt = {m.center.x + mug.at.x - mug.home.x, m.center.y - 0.010f + mug.at.y - mug.home.y, m.center.z + m.size.z / 2 - 0.012f + mug.rest + mug.lift - mug.homeRest, 0};
        frame_.incenseAt = {n.center.x + n.size.x * 0.42f, n.center.y, n.center.z - n.size.z / 2 + 0.072f, 0};
        const float ca = std::cos(0.14f), sa = std::sin(0.14f);
        frame_.ledAt = {p.center.x + 0.021f * ca - 0.020f * sa, p.center.y + 0.021f * sa + 0.020f * ca, p.center.z - p.size.z / 2 + 0.0105f, 0};
        // clouds: saved every few seconds, played forward and then back, with soft blends between
        const auto sky2 = clouds_.at(g_, t);
        frame_.skyMix = {sky2.a, sky2.b, sky2.share, boltSide_};
        drive(t);
        glass_.step(min(dt, 0.1f), w.rain, w.wind);
        g_.write(cb_.Get(), &frame_, sizeof frame_);
    }

    // Sun, sky, lamps, snow and everything loose, as the drawing code wants them.
    void daylight(float t, const Weather& w) {
        const sky::Light& s = sun_;
        const float shade = (1 - 0.32f * w.cloud) * (1 - 0.22f * s.dusk), through = std::pow(1 - min(1.f, w.cloud), 0.75f) * (w.cloud > 0.97f ? 0 : 1);
        const float grey = w.cloud * 0.55f, flat = (s.sky[0] + s.sky[1] + s.sky[2]) / 3;
        frame_.daySky = {(s.sky[0] + (flat - s.sky[0]) * grey) * shade, (s.sky[1] + (flat - s.sky[1]) * grey) * shade, (s.sky[2] + (flat - s.sky[2]) * grey) * shade, s.day};
        const float power = 2.6f * s.sun * through * (1 + 0.5f * s.dusk);
        frame_.sunTone = {s.tone[0] * power, s.tone[1] * power, s.tone[2] * power, w.cloud};
        const float a = s.side * 0.0174533f, e = max(s.high, 0.5f) * 0.0174533f;
        frame_.sunWay = {std::sin(a) * std::cos(e), std::cos(a) * std::cos(e), std::sin(e), s.mix};
        const float dark = max(s.lamps, 0.55f * w.storm);  // in a dark storm some lamps come on by day
        frame_.lamps = {dark, 1 - 0.50f * s.day, lampLevel_ * (1 - 0.35f * s.day), candleLevel_};
        const float cold = std::clamp(0.80f * w.snow + 0.30f * w.cover + 1.1f * max(0.f, w.fog - 1.15f), 0.f, 1.f);
        frame_.snowy = {w.snow, w.cover, cold, s.dusk};
        frame_.plant[0] = {-0.78f, 0.45f, 0.875f, 0.13f}, frame_.plant[1] = {1.36f, 0.42f, 0.905f, 0.20f}, frame_.plant[2] = {-0.245f, 0.62f, 1.035f, 0.08f};
        frame_.sway = {lean_[0], lean_[1], lean_[2], 0.9955f + 0.0033f * cold};
        for (int i = 0; i < kArm; i++) {
            const desk::Thing& g = things.things[size_t(i)];
            const std::wstring name = kThingNames[i];
            frame_.thing[i] = {g.at.x, g.at.y, g.rest + g.lift, g.seen};
            frame_.thingBox[i] = {g.half.x * 0.94f, g.half.y * 0.94f, std::cos(g.turn), std::sin(g.turn)};
            frame_.thingMore[i] = {g.tall, name == L"beads" || name == L"glasses" ? 0.30f : 1.f, shine_[size_t(i)], 0};
        }
        frame_.thingMore[kArm].z = armIdle_ < 1.6f ? 0.25f : 0;
        frame_.lampAt = {0.065f, 0.075f, 1.375f, kDesk};
        frame_.mapBox = {-1.25f, -0.5f, 2.8f, 1.2f};
        frame_.lampSuns = {float(std::clamp(s.from, 1, sky::kSuns - 2)), float(std::clamp(s.to, 1, sky::kSuns - 2)), float(kTop), 0};
        const V3 h = onWall(max(handX_, 0.f), handY_, handX_ > 0.62f ? data_.mug.center.y : data_.incense.center.y);
        frame_.hand = {h.x, h.y, h.z, handX_ < 0 ? 0 : 0.35f + lively_};
        // the PLC runs its program: inputs change, outputs follow. While it is flashed, RUN is off and the data light flickers
        const float beat = std::floor(t * 1.7f);
        int in = 0, out = 0;
        for (int i = 0; i < 8; i++) in |= int(hash(std::floor((beat + float(i) * 3) / 5) * 1.37f + float(i)) > 0.52f) << i, out |= int(hash(std::floor((beat - 1 + float(i) * 3) / 5) * 1.37f + float(i)) > 0.52f) << ((i * 3) % 8);
        frame_.board = terminal_.flashing ? F4{0, hash(std::floor(t * 13)) > 0.4f ? 1.f : 0.f, 0, 0} : F4{1, hash(std::floor(t * 4)) > 0.86f ? 1.f : 0.f, float(in), float(out)};
    }

    // Four cars take turns: two cross on the street in front, two use the road through the valley. x, y, z, heading. w < -50: not here.
    void drive(float t) {
        for (int k = 0; k < 4; k++) {
            const float every = 34.f + 13 * float(k), ride = std::fmod(t + 9.f * k + 5, every), trip = std::floor((t + 9.f * k + 5) / every);
            F4& c = frame_.car[k];
            c.w = -100;
            if (hash(trip * 7 + k) < 0.30f) continue;  // sometimes the street stays empty
            if (k < 2) {
                const float s = -34 + ride * (6.0f + 2 * hash(trip + k * 5));
                if (s < 46) c = k ? F4{12 - s, 30.6f, data_.street + 0.03f, 0.f} : F4{s, 27.6f, data_.street + 0.03f, 3.14159f};
            } else if (data_.road.size() > 4) {
                const float len = float(data_.road.size() - 2), s = ride * 0.5f * (4.2f + hash(trip + k)), at = k == 2 ? s : len - s;
                if (at < 0.5f || at > len - 0.5f) continue;
                const int i = int(at);
                const V3 a = data_.road[i], b = data_.road[i + 1], d = unit(b - a), p = a + (b - a) * (at - i);
                const float side = k == 2 ? 1.5f : -1.5f, go = k == 2 ? 1.f : -1.f;
                c = {p.x + d.y * side, p.y - d.x * side, p.z, std::atan2(d.y * go, d.x * go) + 3.14159f};
            }
        }
    }
};

#include "place.h"

// What the window procedure and the main loop share.
static struct App {
    enum Mode { Window, Wallpaper, Saver } mode = Window;
    int command = 0;        // -1: the panel, -2: the plain menu, -3: the panel, and never close it
    bool leave = false, again = false, icon = false;
    POINT mouse{-1, -1};
    UINT taskbar = 0;
    int width = 0, height = 0;
    Touch* touch = nullptr;
} g_app;

static LRESULT CALLBACK proc(HWND h, UINT m, WPARAM w, LPARAM l) {
    if (m == g_app.taskbar && m && g_app.mode == App::Wallpaper) g_app.icon = desktop::tray(h, true);  // Explorer came back
    switch (m) {
        case WM_APP + 1:
            if (LOWORD(l) == WM_LBUTTONUP) g_app.command = w == 3 ? -3 : -1;  // 3: the program was started a second time
            if (LOWORD(l) == WM_RBUTTONUP) g_app.command = -2;
            return 0;
        case WM_DISPLAYCHANGE:  // a new screen size needs a new start
            if (g_app.mode == App::Wallpaper && (GetSystemMetrics(SM_CXSCREEN) != g_app.width || GetSystemMetrics(SM_CYSCREEN) != g_app.height)) g_app.again = g_app.leave = true;
            return 0;
        case WM_SYSKEYDOWN: if (g_app.mode == App::Saver) g_app.leave = true; break;
        case WM_KEYDOWN: if (w == 'M' && g_app.mode == App::Window) { g_app.command = -1; return 0; } if (w == VK_ESCAPE || g_app.mode == App::Saver) g_app.leave = true; return 0;
        case WM_LBUTTONUP: if (g_app.mode == App::Window && g_app.touch) ReleaseCapture(), g_app.touch->press(false); return 0;
        case WM_LBUTTONDOWN: case WM_RBUTTONDOWN:
            if (g_app.mode == App::Saver) g_app.leave = true;
            else if (g_app.mode == App::Window && g_app.touch && m == WM_LBUTTONDOWN) SetCapture(h), g_app.touch->press(true);
            return 0;
        case WM_MOUSEMOVE:
            if (g_app.mode == App::Window && g_app.touch) { RECT r; GetClientRect(h, &r); g_app.touch->pointer(float(short(LOWORD(l))) / float(max(1L, r.right)), float(short(HIWORD(l))) / float(max(1L, r.bottom))); }
            if (g_app.mode == App::Saver) {
                const POINT p{short(LOWORD(l)), short(HIWORD(l))};
                if (g_app.mouse.x < 0) g_app.mouse = p;
                if (std::abs(p.x - g_app.mouse.x) + std::abs(p.y - g_app.mouse.y) > 12) g_app.leave = true;
            }
            return 0;
        case WM_SETCURSOR: if (g_app.mode == App::Saver) { SetCursor(nullptr); return TRUE; } break;
        case WM_CLOSE: g_app.leave = true; return 0;
        case WM_DESTROY:
            if (!g_app.leave) g_app.again = g_app.mode == App::Wallpaper;  // Explorer restarted and took our layer with it
            g_app.leave = true;
            return 0;
        case WM_ENDSESSION: if (w) ExitProcess(0); return 0;
    }
    return DefWindowProcW(h, m, w, l);
}

// The desk, and every finished world in data/worlds. A world that is not finished has no world.ini and is not shown.
static std::vector<WorldInfo> findWorlds(const fs::path& home) {
    using namespace weather;
    std::vector<WorldInfo> all{{"desk", L"Rainy Desk", {Calm, Mist, Drizzle, Rain, Storm, Wind, Snow}, {L"Clear", L"Mist", L"Drizzle", L"Rain", L"Storm", L"Wind", L"Snow"}, {}, {}, home / "data/previews/desk.jpg"}};
    WorldInfo pixel = all[0], blueprint = all[0];
    pixel.id = "pixel", pixel.name = L"Pixel art", pixel.style = 1, pixel.preview = home / "data/previews/pixel.jpg";
    blueprint.id = "blueprint", blueprint.name = L"Blueprint", blueprint.style = 2, blueprint.preview = home / "data/previews/blueprint.jpg";
    std::error_code none;
    std::vector<std::pair<int, WorldInfo>> found;
    for (const auto& d : fs::directory_iterator(home / "data/worlds", none)) {
        std::ifstream in(d.path() / "world.ini");
        WorldInfo w;
        int place = 99;
        w.id = d.path().filename().string(), w.folder = d.path(), w.preview = d.path() / "preview.jpg";
        for (std::string line; std::getline(in, line);) {
            if (!line.empty() && line.back() == '\r') line.pop_back();
            const size_t e = line.find('=');
            if (e == line.npos) continue;
            const std::string key = line.substr(0, e), v = line.substr(e + 1);
            auto kind = [](const std::string& k) { for (int n = 0; n < AllKinds; n++) if (k == kNames[n]) return n; return -1; };
            if (key == "name") w.name.assign(v.begin(), v.end());
            if (key == "place") place = std::atoi(v.c_str());
            if (key == "order") { std::istringstream s(v); for (std::string k; s >> k;) if (kind(k) >= 0) w.order.push_back(Kind(kind(k))); }
            if (key == "kind") if (const size_t c = v.find(' '); c != v.npos && kind(v.substr(0, c)) >= 0) w.kinds.push_back(Kind(kind(v.substr(0, c)))), w.kindNames.emplace_back(v.begin() + long(c) + 1, v.end());
        }
        if (!w.name.empty() && !w.kinds.empty() && !w.order.empty()) found.emplace_back(place, w);
    }
    found.emplace_back(4, pixel), found.emplace_back(6, blueprint);
    std::stable_sort(found.begin(), found.end(), [](const auto& a, const auto& b) { return a.first < b.first; });
    for (auto& f : found) all.push_back(std::move(f.second));
    return all;
}

static std::unique_ptr<World> makeWorld(const std::string& id, const std::vector<WorldInfo>& worlds, Gpu& gpu, const fs::path& home, int w, int h) {
    for (const WorldInfo& i : worlds) if (i.id == id) return i.desk() ? std::unique_ptr<World>(std::make_unique<Room>(gpu, home, w, h, i.style)) : std::make_unique<Place>(gpu, home, i.folder, w, h);
    return std::make_unique<Room>(gpu, home, w, h);
}

static Gpu* g_nap = nullptr;

// For checking: the panel as a picture, without opening it.
static int pictureOfMenu(Choice& choice, const std::vector<WorldInfo>& worlds, const fs::path& file, int reciter, int surah, int sleepy) {
    Menu menu(choice);
    Recital quran;
    if (reciter >= 0) quran.choose(reciter, surah);
    quran.sleepAfter(sleepy);
    menu.worlds = worlds, menu.quran = &quran;
    const float scale = 2;
    const UINT w = UINT(Menu::kWide * scale), h = UINT(menu.tall() * scale);
    Com<IWICImagingFactory> f;
    Com<IWICBitmap> b;
    Com<IWICStream> s;
    Com<IWICBitmapEncoder> e;
    Com<IWICBitmapFrameEncode> p;
    check(CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f)), "picture factory");
    check(f->CreateBitmap(w, h, GUID_WICPixelFormat32bppPBGRA, WICBitmapCacheOnDemand, &b), "picture");
    menu.picture(b.Get(), scale);
    check(f->CreateStream(&s), "stream"), check(s->InitializeFromFilename(file.c_str(), GENERIC_WRITE), "file");
    check(f->CreateEncoder(GUID_ContainerFormatPng, nullptr, &e), "png"), check(e->Initialize(s.Get(), WICBitmapEncoderNoCache), "png");
    check(e->CreateNewFrame(&p, nullptr), "png"), check(p->Initialize(nullptr), "png"), check(p->WriteSource(b.Get(), nullptr), "png"), check(p->Commit(), "png"), check(e->Commit(), "png");
    return 0;
}

int wmain(int argc, wchar_t** argv) {
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    CoInitializeEx(nullptr, COINIT_MULTITHREADED);
    wchar_t exe[MAX_PATH];
    GetModuleFileNameW(nullptr, exe, MAX_PATH);
    fs::path home = fs::path(exe).parent_path(), shot;
    if (!fs::exists(home / "shaders.hlsl")) home = home.parent_path() / "live";
    double shotTime = 0, bench = 0, film = 0, speed = 1;
    bool nap = false;             // --nap: rest and wake up right before the picture, to see that nothing changes
    int sleepy = 0;               // --sleep MINUTES: with the sleep timer of the recitation
    int reciter = -1, surah = 1;  // --quran: play this, without sound, for pictures and tests
    bool installing = false, removing = false, quiet = false;
    bool mute = false, silent = false, pray = false, always = false;  // always: keep drawing even when covered, for testing
    Weather forced{-1, 0, 0, 0};
    float flash = -1;
    SYSTEMTIME fixed{};
    Choice choice;
    fs::path menuShot;
    struct Move { double at; float x, y; int button; };
    std::vector<Move> moves;
    for (int i = 1; i < argc; i++) {
        const std::wstring a = argv[i];
        if (a == L"--shot" && i + 2 < argc) shot = argv[++i], shotTime = _wtof(argv[++i]);
        else if (a == L"--bench" && i + 1 < argc) bench = _wtof(argv[++i]);
        else if (a == L"--film" && i + 2 < argc) shotTime = _wtof(argv[++i]), film = _wtof(argv[++i]);
        else if (a == L"--speed" && i + 1 < argc) speed = _wtof(argv[++i]);  // with --film: the hours fly by, 3600 is an hour in a second
        else if (a == L"--home" && i + 1 < argc) home = argv[++i];
        else if (a == L"--hand" && i + 1 < argc) { std::ifstream in(argv[++i]); for (Move m; in >> m.at >> m.x >> m.y >> m.button;) moves.push_back(m); }
        else if (a == L"--wallpaper") g_app.mode = App::Wallpaper;
        else if (a == L"--install") installing = true, g_app.mode = App::Wallpaper;
        else if (a == L"--remove") removing = true;
        else if (a == L"--as" && i + 1 < argc) desktop::nameNow() = argv[++i];
        else if (a == L"--quiet") quiet = true;
        else if (a == L"/s" || a == L"/S") g_app.mode = App::Saver;
        else if (a.starts_with(L"/p") || a.starts_with(L"/P") || std::iswdigit(a[0])) return 0;  // no tiny preview
        else if (a.starts_with(L"/c") || a.starts_with(L"/C")) return MessageBoxW(nullptr, L"Rainy Desk has no settings here. Use its icon in the tray.", L"Rainy Desk", MB_OK), 0;
        else if (a == L"--mute") mute = true;
        else if (a == L"--time" && i + 1 < argc) { int hh = 0, mm = 0; swscanf(argv[++i], L"%d:%d", &hh, &mm), choice.minutes = hh * 60 + mm; }
        else if (a == L"--city" && i + 1 < argc) { const std::wstring k = argv[++i]; for (int n = 0; n < prayer::kCityCount; n++) if (k == std::wstring(prayer::kCities[n].name, prayer::kCities[n].name + std::strlen(prayer::kCities[n].name))) choice.city = n, prayer::here = prayer::kCities[n]; }
        else if (a == L"--menu" && i + 1 < argc) menuShot = argv[++i];
        else if (a == L"--world" && i + 1 < argc) { const std::wstring k = argv[++i]; choice.world.assign(k.begin(), k.end()); }
        else if (a == L"--always") always = true;
        else if (a == L"--nap") nap = true;
        else if (a == L"--sleep" && i + 1 < argc) sleepy = _wtoi(argv[++i]);
        else if (a == L"--quran" && i + 2 < argc) reciter = _wtoi(argv[++i]), surah = _wtoi(argv[++i]);
        else if (a == L"--silent") silent = true;
        else if (a == L"--pray") pray = true;
        else if (a == L"--flash") flash = 1;
        else if (a == L"--date" && i + 1 < argc) swscanf(argv[++i], L"%hu-%hu-%hu-%hu-%hu-%hu", &fixed.wYear, &fixed.wMonth, &fixed.wDay, &fixed.wHour, &fixed.wMinute, &fixed.wSecond);
        else if (a == L"--weather" && i + 1 < argc) {
            const std::wstring k = argv[++i];
            for (int n = 0; n < weather::AllKinds; n++) if (k == std::wstring(weather::kNames[n], weather::kNames[n] + std::strlen(weather::kNames[n]))) forced = weather::kLooks[n], forced.cover = n == weather::Snow ? 0.9f : 0;
            if (forced.rain < 0) return std::puts("unknown weather"), 2;
        }
        else return std::puts("see the top of main.cpp for the options"), 2;
    }
    if (removing) return desktop::remove(desktop::Settings(home / "settings.ini"), !quiet), 0;
    if (installing) { desktop::install(); if (quiet) return 0; desktop::closeOther(); }
    auto localNow = [&] { SYSTEMTIME s; GetLocalTime(&s); return fixed.wYear ? fixed : s; };
    auto wallNow = [] { FILETIME f; GetSystemTimeAsFileTime(&f); return double(((uint64_t(f.dwHighDateTime) << 32) | f.dwLowDateTime) / 10000) / 1000; };
    // The moment that sun, lamps and prayers follow, in UTC. With --date the clock starts there and runs on.
    auto utcNow = [&](double elapsed) {
        SYSTEMTIME utc;
        GetSystemTime(&utc);
        if (fixed.wYear) {
            FILETIME f;
            TzSpecificLocalTimeToSystemTime(nullptr, &fixed, &utc), SystemTimeToFileTime(&utc, &f);
            const uint64_t at = ((uint64_t(f.dwHighDateTime) << 32) | f.dwLowDateTime) + uint64_t(elapsed * 1e7);
            f = {DWORD(at), DWORD(at >> 32)}, FileTimeToSystemTime(&f, &utc);
        }
        return utc;
    };
    constexpr int W = 1920, H = 1080;
    const std::vector<WorldInfo> worlds = findWorlds(home);
    if (!menuShot.empty()) return pictureOfMenu(choice, worlds, menuShot, reciter, surah, sleepy);
    Gpu gpu;
    if (!shot.empty() || bench > 0 || film > 0) {
        gpu.start(nullptr, W, H, home / "shaders.hlsl");
        const std::unique_ptr<World> made = makeWorld(choice.world, worlds, gpu, home, W, H);
        World& room = *made;
        room.forced = forced, room.utc = choice.shown(utcNow(0));
        const Target out = gpu.target(W, H, DXGI_FORMAT_R8G8B8A8_UNORM);
        bool pressed = false;
        auto hand = [&](double t) {  // plays the recorded hand
            for (size_t i = 0; i + 1 < moves.size(); i++) {
                const Move &a = moves[i], &b = moves[i + 1];
                if (t < a.at || t >= b.at) continue;
                const float k = float((t - a.at) / (b.at - a.at));
                room.touch.pointer(a.x + (b.x - a.x) * k, a.y + (b.y - a.y) * k);
                if (bool(a.button) != pressed) pressed = a.button, room.touch.press(pressed);
            }
        };
        if (pray) room.mosque = Room::kPrayer;
        Recital recital;
        PlayerCard card;
        recital.volume = 0;
        room.card = &card;
        if (reciter >= 0) recital.choose(reciter, surah), recital.play(), recital.sleepAfter(sleepy);
        auto press = [&] {
            const int b = std::exchange(room.pressed, -1);
            if (b == PlayerCard::Play) recital.toggle();
            if (b == PlayerCard::Back || b == PlayerCard::Next) recital.turn(b == PlayerCard::Back ? -1 : 1);
            if (b == PlayerCard::Quieter || b == PlayerCard::Louder) recital.louder(b == PlayerCard::Quieter ? -1 : 1);
            if (b >= 0) std::fprintf(stderr, "button %d: state %d, source %d, surah %d, volume %.1f\n", b, int(recital.state()), recital.source(), recital.surah(), recital.volume);
        };
        auto listen = [&] { press(), recital.update(1 / 30.f, false), card.step(1 / 30.f, recital), room.recites = recital.on(); if (reciter >= 0) Sleep(28); };
        if (bench > 0) {
            D3D11_QUERY_DESC qd{D3D11_QUERY_EVENT, 0};
            Com<ID3D11Query> q;
            check(gpu.device->CreateQuery(&qd, &q), "query");
            std::vector<double> ms, hands;
            const auto begin = std::chrono::steady_clock::now();
            for (int i = 0; std::chrono::duration<double>(std::chrono::steady_clock::now() - begin).count() < bench; i++) {
                const auto a = std::chrono::steady_clock::now();
                recital.update(1 / 30.f, false), card.step(1 / 30.f, recital), room.recites = recital.on();
                gpu.time(true);
                room.draw(100 + i / 30.0, localNow(), wallNow(), 1 / 30.f, out.rtv.Get(), W, H);
                hands.push_back(std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - a).count());
                gpu.time(false);
                gpu.ctx->End(q.Get());
                BOOL done = FALSE;
                while (gpu.ctx->GetData(q.Get(), &done, sizeof done, 0) == S_FALSE) SwitchToThread();
                ms.push_back(std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - a).count());
            }
            std::sort(ms.begin(), ms.end()), std::sort(hands.begin(), hands.end());
            gpu.report(), std::printf("processor %.2f ms for each picture\n", hands[hands.size() / 10]);
            return std::printf("%zu frames: typical %.1f ms, slowest 1%% %.1f ms (%.0f frames per second possible)\n", ms.size(), ms[ms.size() / 2], ms[ms.size() * 99 / 100], 1000 / ms[ms.size() / 2]), 0;
        }
        if (film > 0) {
            _setmode(_fileno(stdout), _O_BINARY);
            for (double t = max(0.0, shotTime - 12); t < shotTime + film; t += 1 / 30.0) {
                hand(t), listen(), room.utc = choice.shown(utcNow(max(0.0, t - shotTime) * speed));
                room.draw(t, localNow(), wallNow(), 1 / 30.f, out.rtv.Get(), W, H);
                if (t >= shotTime) gpu.film(out.texture.Get(), stdout);
            }
            return 0;
        }
        for (double t = max(0.0, shotTime - 12); t < shotTime; t += 1 / 30.0) hand(t), listen(), room.draw(t, localNow(), wallNow(), 1 / 30.f, out.rtv.Get(), W, H);
        room.flash = flash;
        if (nap) {
            auto mb = [](const char* what) { PROCESS_MEMORY_COUNTERS_EX m{}; m.cb = sizeof m; GetProcessMemoryInfo(GetCurrentProcess(), reinterpret_cast<PROCESS_MEMORY_COUNTERS*>(&m), sizeof m); Com<IDXGIDevice> d; Com<IDXGIAdapter> a; Com<IDXGIAdapter3> a3; DXGI_QUERY_VIDEO_MEMORY_INFO l{}, n{}; if (SUCCEEDED(g_nap->device.As(&d)) && SUCCEEDED(d->GetAdapter(&a)) && SUCCEEDED(a.As(&a3))) a3->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_LOCAL, &l), a3->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_NON_LOCAL, &n); std::fprintf(stderr, "%s: program %zu MB, pictures %llu MB\n", what, size_t(m.PrivateUsage >> 20), static_cast<unsigned long long>((l.CurrentUsage + n.CurrentUsage) >> 20)); };
            g_nap = &gpu, mb("awake"), room.rest(), Sleep(400), mb("resting");
            const auto a = std::chrono::steady_clock::now();
            room.wake();
            std::fprintf(stderr, "awake again after %.0f ms\n", std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - a).count());
        }
        room.draw(shotTime, localNow(), wallNow(), 1 / 30.f, out.rtv.Get(), W, H);
        gpu.save(out.texture.Get(), shot);
        return 0;
    }
    const bool wallpaper = g_app.mode == App::Wallpaper, saver = g_app.mode == App::Saver;
    HANDLE only = wallpaper ? CreateMutexW(nullptr, TRUE, L"RainyDeskWallpaper") : nullptr;
    if (wallpaper && WaitForSingleObject(only, 0) == WAIT_TIMEOUT) {
        if (const HWND running = FindWindowW(L"RainyDesk", L"Rainy Desk menu")) {  // started a second time: open the panel of the one that runs. Its icon is easy to miss
            DWORD id = 0;
            GetWindowThreadProcessId(running, &id), AllowSetForegroundWindow(id), PostMessageW(running, WM_APP + 1, 3, WM_LBUTTONUP);
            return 0;
        }
        if (WaitForSingleObject(only, 8000) == WAIT_TIMEOUT) return 0;  // it is just closing, or hangs
    }
    const bool firstTime = wallpaper && !fs::exists(home / "settings.ini");
    WNDCLASSW cls{};
    cls.lpfnWndProc = proc, cls.hInstance = GetModuleHandleW(nullptr), cls.lpszClassName = L"RainyDesk", cls.hCursor = LoadCursorW(nullptr, IDC_ARROW);
    RegisterClassW(&cls);
    g_app.taskbar = RegisterWindowMessageW(L"TaskbarCreated");
    for (int i = 0; wallpaper && i < 120 && !desktop::icons(); i++) Sleep(500);  // right after sign-in the desktop may not be there yet
    const int sw = g_app.width = GetSystemMetrics(SM_CXSCREEN), sh = g_app.height = GetSystemMetrics(SM_CYSCREEN);
    RECT r{0, 0, W * 2 / 3, H * 2 / 3};
    AdjustWindowRect(&r, WS_OVERLAPPEDWINDOW, FALSE);
    HWND win = wallpaper || saver ? CreateWindowExW(saver ? WS_EX_TOPMOST : WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE, cls.lpszClassName, L"Rainy Desk", WS_POPUP, 0, 0, sw, sh, nullptr, nullptr, cls.hInstance, nullptr)
                                  : CreateWindowW(cls.lpszClassName, L"Rainy Desk", WS_OVERLAPPEDWINDOW, CW_USEDEFAULT, CW_USEDEFAULT, r.right - r.left, r.bottom - r.top, nullptr, nullptr, cls.hInstance, nullptr);
    const int bw = wallpaper || saver ? sw : W, bh = wallpaper || saver ? sh : H;
    // the tray icon belongs to a second, hidden window, because ours becomes part of Explorer's desktop
    HWND control = wallpaper ? CreateWindowW(cls.lpszClassName, L"Rainy Desk menu", WS_POPUP, 0, 0, 0, 0, nullptr, nullptr, cls.hInstance, nullptr) : nullptr;
    if (wallpaper) {  // join the desktop first: a drawing surface made before that is never shown
        SetWindowLongPtrW(win, GWL_STYLE, WS_CHILD | WS_CLIPSIBLINGS);
        SetParent(win, desktop::layer());
        SetWindowPos(win, HWND_TOP, 0, 0, sw, sh, SWP_NOACTIVATE | SWP_FRAMECHANGED | SWP_SHOWWINDOW);
        g_app.icon = desktop::tray(control, true);
    }
    ShowWindow(win, wallpaper ? SW_SHOWNA : SW_SHOW);
    if (saver) SetForegroundWindow(win);
    gpu.start(win, bw, bh, home / "shaders.hlsl");
    const desktop::Settings settings(home / "settings.ini");
    choice.load(settings);
    if (std::none_of(worlds.begin(), worlds.end(), [&](const WorldInfo& i) { return i.id == choice.world; })) choice.world = "desk";
    bool touching = settings.get(L"touch", 1) && !saver;
    std::unique_ptr<World> world;
    const WorldInfo* info = nullptr;
    Recital recital;  // silent until somebody presses play. It goes on when the world changes or a window covers the desktop
    PlayerCard card;
    recital.place({settings.get(L"quran.atof", 0), settings.get(L"quran.at", 0)});
    recital.order.after = std::clamp(settings.get(L"quran.after", 0), 0, 2), recital.volume = float(std::clamp(settings.get(L"quran.volume", 70), 0, 100)) / 100;
    // Leaves the old world and enters the one that was chosen, with everything as it was left there.
    auto enter = [&] {
        g_app.touch = nullptr, world.reset();
        gpu.ctx->ClearState(), gpu.ctx->Flush(), gpu.again();  // lets go of the pictures of the old world. Without the flush they stay in memory while the screen is dark
        world = makeWorld(choice.world, worlds, gpu, home, W, H);
        gpu.ctx->Flush();
        for (const WorldInfo& i : worlds) if (i.id == choice.world) info = &i;
        world->talk = silent;
        const std::wstring own = info->desk() ? L"" : std::wstring(info->id.begin(), info->id.end()) + L".";
        world->lampOn = settings.get((own + L"lamp").c_str(), 1), world->candleOn = settings.get((own + L"candle").c_str(), 1);
        if (!saver && info->desk()) {
            for (int i = 0; i < kArm; i++) {
                const std::wstring n = kThingNames[i];
                const int x = settings.get((n + L".x").c_str(), INT_MIN), y = settings.get((n + L".y").c_str(), INT_MIN);
                if (x != INT_MIN && y != INT_MIN) world->things.restore(i, {float(x) / 10000, float(y) / 10000});
            }
            world->things.settle();
        }
        world->card = &card, world->recites = recital.on();
        if (!recital.on()) {  // every world remembers its own station; in the two holy places that is their live channel
            const int usual = info->id == "makkah" ? 0 : info->id == "madinah" ? 1 : settings.get(L"quran.source", kFirstReciter);
            recital.choose(settings.get((std::wstring(info->id.begin(), info->id.end()) + L".quran").c_str(), usual), settings.get(L"quran.surah", 1)), recital.changed = false;
        }
        if (wallpaper && touching) world->touch.start(bw, bh);
        g_app.touch = saver ? nullptr : &world->touch;
        choice.jump();
    };
    enter();
    double fadeAt = -10, fadeIn = -10;  // a change of world: dark, load, light again
    Sound sound(home / "data/sound");
    sound.rainOn = !mute && settings.get(L"rain", 1), sound.adhanOn = !mute && settings.get(L"adhan", 1), sound.volume = float(settings.get(L"volume", 50)) / 100;
    sound.allOn = choice.sound;
    Menu menu(choice);
    menu.worlds = worlds, menu.quran = &recital;
    menu.changed = [&](Menu::What what) {
        if (what == Menu::More) { g_app.command = -2; return; }
        if (what == Menu::Sound) sound.allOn = choice.sound;
        if (what == Menu::World) fadeAt = -1;  // begins with the next picture
        choice.save(settings);
    };
    if (silent) sound.silent();
    if (HANDLE other = saver ? OpenMutexW(SYNCHRONIZE, FALSE, L"RainyDeskWallpaper") : nullptr) sound.adhanOn = false, CloseHandle(other);  // the wallpaper already calls
    bool paused = false, hidden = false, recited = false, called[prayer::Count]{};
    bool blind = false;  // the screen is locked or off
    int prayerDay = -1, second = -1;
    double shift[prayer::Count]{};  // seconds, from settings.ini, for example Asr=2 for two minutes later
    const auto begin = std::chrono::steady_clock::now();
    double last = 0, look = 0, restSince = -1;
    const double restAfter = settings.get(L"rest", 120);  // seconds behind a window until the pictures leave the memory
    bool greeted = false;
    auto now0 = [&] { return std::chrono::duration<double>(std::chrono::steady_clock::now() - begin).count(); };
    int frames = 0;
    while (!g_app.leave) {
        for (MSG m{}; PeekMessageW(&m, nullptr, 0, 0, PM_REMOVE);) TranslateMessage(&m), DispatchMessageW(&m);
        if (g_app.command == -1 || g_app.command == -3) { const bool always = g_app.command == -3; g_app.command = 0, menu.show(always); }
        if (firstTime && !greeted && now0() > 4) greeted = true, choice.save(settings), menu.show();  // the very first time the panel shows itself
        menu.tick();
        if (g_app.command == -2) {
            g_app.command = 0;
            if (wallpaper) world->touch.listen(false);  // clicks beside the menu must close it
            switch (const int id = desktop::menu(control ? control : win, sound.rainOn, sound.adhanOn, sound.volume, paused, touching)) {
                case desktop::Tidy: world->things.tidy(); break;
                case desktop::Touching: settings.set(L"touch", touching = !touching); if (touching) world->touch.start(bw, bh); else world->touch.stop(), world->touch.leave(); break;
                case desktop::Rain: settings.set(L"rain", sound.rainOn = !sound.rainOn); break;
                case desktop::Adhan: settings.set(L"adhan", sound.adhanOn = !sound.adhanOn); if (!sound.adhanOn) sound.hush(); break;
                case desktop::Loud25: case desktop::Loud50: case desktop::Loud75: case desktop::Loud100: sound.volume = 0.25f * float(id - desktop::Loud25 + 1), settings.set(L"volume", 25 * (id - desktop::Loud25 + 1)); break;
                case desktop::Pause: paused = !paused; break;
                case desktop::Icons: desktop::toggleIcons(); break;
                case desktop::Start: desktop::startWithWindows(!desktop::startsWithWindows()); break;
                case desktop::Saver: desktop::useAsSaver(!desktop::isSaver(), settings); break;
                case desktop::Credits: ShellExecuteW(nullptr, L"open", (home / "CREDITS.txt").c_str(), nullptr, nullptr, SW_SHOWNORMAL); break;
                case desktop::Quit: g_app.leave = true; break;
            }
        }
        const double now = std::chrono::duration<double>(std::chrono::steady_clock::now() - begin).count();
        const float dt = float(now - last);
        last = now;
        // prayer times: the mosque shines for ten minutes, and the adhan is heard from afar
        const SYSTEMTIME utc = utcNow(now);
        world->utc = choice.shown(utc), world->byHand = choice.minutes >= 0;
        world->forced = forced.rain >= 0 ? forced : choice.weatherNow(wallNow(), max(dt, 0.f), info->kinds, info->order);
        if (utc.wDay != prayerDay) {
            prayerDay = utc.wDay, std::fill(std::begin(called), std::end(called), false);
            for (int i = 0; i < prayer::Count; i++) shift[i] = 60.0 * settings.get(std::wstring(prayer::kNames[i], prayer::kNames[i] + std::strlen(prayer::kNames[i])).c_str(), 0);
        }
        const double hour = utc.wHour + utc.wMinute / 60.0 + (utc.wSecond + utc.wMilliseconds / 1000.0) / 3600;
        const auto due = prayer::times(utc.wYear, utc.wMonth, utc.wDay);
        float glow = 1;
        for (int i = 0; i < prayer::Count; i++) {
            const double since = std::remainder((hour - due[size_t(i)]) * 3600 - shift[i], 86400.0);  // across midnight too
            if (since >= 0 && since < 600) glow = max(glow, 1 + (Room::kPrayer - 1) * ease(0, 12, float(since)) * (1 - ease(570, 600, float(since))));
            if (since >= 0 && since < 45 && !called[i]) {
                called[i] = true;
                if (i != prayer::Fajr) sound.adhan();  // Fajr has its own words, and we have no recording of it yet
            }
        }
        world->mosque = glow;
        if (silent && int(now) != second) {
            second = int(now);
            const auto [peak, rms] = sound.loudness();
            std::fprintf(stderr, "%3d s  %02d:%02d:%02d UTC  light %.2f  adhan %s  peak %.4f  average %.4f%s\n", second, utc.wHour, utc.wMinute, utc.wSecond, glow, sound.praying() ? "yes" : "no ", peak, rms, hidden || blind ? "  covered" : "");
        }
        if (now > look) {
            look = now + 0.5, hidden = wallpaper && !always && desktop::covered();
            if (wallpaper && !g_app.icon) g_app.icon = desktop::tray(control, true);
            if (wallpaper && !IsWindow(win)) g_app.again = g_app.leave = true;  // Explorer went away
        }
        // the recitation: buttons, the adhan, and what to remember
        if (const int b = std::exchange(world->pressed, -1); b >= 0) {
            if (b == PlayerCard::Play) recital.toggle();
            if (b == PlayerCard::Back || b == PlayerCard::Next) recital.turn(b == PlayerCard::Back ? -1 : 1);
            if (b == PlayerCard::Quieter || b == PlayerCard::Louder) recital.louder(b == PlayerCard::Quieter ? -1 : 1);
        }
        if (recital.on() && !recited && !sound.allOn && !mute) choice.sound = sound.allOn = true, choice.save(settings);  // whoever presses play wants to hear it
        recited = recital.on();
        recital.update(max(dt, 0.f), mute || !sound.allOn || sound.praying());
        sound.softer = recital.heard() ? 0.30f : 1;
        world->recites = recital.on();
        if (!paused && !hidden && !blind) card.step(dt, recital);
        if (recital.changed) {
            recital.changed = false;
            settings.set(L"quran.at", recital.place().seconds), settings.set(L"quran.atof", recital.place().of);
            settings.set((std::wstring(info->id.begin(), info->id.end()) + L".quran").c_str(), recital.source());
            if (recital.now().kind != Source::Tv) settings.set(L"quran.source", recital.source());
            settings.set(L"quran.surah", recital.surah()), settings.set(L"quran.after", recital.order.after), settings.set(L"quran.volume", int(std::lround(recital.volume * 100)));
        }
        if (blind) blind = gpu.chain->Present(0, DXGI_PRESENT_TEST) == DXGI_STATUS_OCCLUDED;
        if (wallpaper && touching) world->touch.listen(!paused && !hidden && !blind);
        if (world->things.changed) {
            world->things.changed = false;
            for (int i = 0; info->desk() && i < kArm; i++) {
                const desk::Thing& t = world->things.things[size_t(i)];
                const std::wstring n = kThingNames[i];
                settings.set((n + L".x").c_str(), int(std::lround(t.at.x * 10000))), settings.set((n + L".y").c_str(), int(std::lround(t.at.y * 10000)));
            }
        }
        if (world->switched) {
            world->switched = false;
            const std::wstring own = info->desk() ? L"" : std::wstring(info->id.begin(), info->id.end()) + L".";
            settings.set((own + L"lamp").c_str(), world->lampOn), settings.set((own + L"candle").c_str(), world->candleOn);
        }
        if (fadeAt == -1) fadeAt = info->id == choice.world ? -10 : now;
        if (fadeAt >= 0 && (now - fadeAt > 0.35 || paused || hidden || blind)) {
            enter();
            fadeAt = -10, fadeIn = std::chrono::duration<double>(std::chrono::steady_clock::now() - begin).count(), last = fadeIn;
            continue;
        }
        if (paused || hidden || blind) {
            sound.update(max(dt, 0.f), world->now.rain, world->now.wind, false);
            if (restSince < 0) restSince = now;
            if (now - restSince > restAfter && !menu.open()) world->rest();
            Sleep(menu.open() ? 15 : 100);  // the panel stays quick even when the wallpaper rests
            continue;
        }
        restSince = -1;
        if (world->resting) world->wake();
        world->draw(now + 60, localNow(), wallNow(), dt, gpu.screen.Get(), bw, bh);
        gpu.dim(gpu.screen.Get(), bw, bh, fadeAt >= 0 ? 1 - ease(0, 0.33f, float(now - fadeAt)) : ease(0, 0.6f, float(now - fadeIn)));
        if (world->struck) world->struck = false, sound.thunder(1.2f + 3.5f * hash(float(now)));
        sound.update(dt, world->now.rain, world->now.wind, true);
        const HRESULT shown = gpu.chain->Present(2, 0);  // every second refresh: 30 frames per second on a 60 Hz screen
        blind = shown == DXGI_STATUS_OCCLUDED && !always;
        if (FAILED(shown)) {  // the graphics driver was reset or updated: start afresh, but never in a tight circle
            if (!wallpaper || now < 30) fail("the graphics device was lost", shown);
            g_app.again = g_app.leave = true;
        }
        if (always && ++frames % 60 == 1) std::fprintf(stderr, "frame %d: %s (0x%08lx)\n", frames, shown == S_OK ? "shown" : shown == DXGI_STATUS_OCCLUDED ? "hidden by Windows" : "problem", static_cast<unsigned long>(shown));
    }
    if (silent) std::fprintf(stderr, "mouse: %d played events, %d by a real hand, slowest answer %d microseconds, icons cover %d of 32400 cells\n", int(world->touch.played), int(world->touch.real), int(world->touch.slowest), world->touch.iconCells());
    world->touch.stop(), g_app.touch = nullptr;
    if (wallpaper) desktop::tray(control, false), ShowWindow(win, SW_HIDE), desktop::repaint(), ReleaseMutex(only), CloseHandle(only);
    if (g_app.again) {
        Sleep(3000);
        ShellExecuteW(nullptr, nullptr, exe, L"--wallpaper", nullptr, SW_SHOWNORMAL);
    }
    return 0;
}
