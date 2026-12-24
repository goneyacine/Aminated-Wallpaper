// Weather that changes by itself. It depends only on the clock, so it is the same after a restart.
#pragma once
#include <algorithm>
#include <cmath>
#include <iterator>
#include <vector>

struct Weather {
    float rain, fog, wind, moon;   // moon: how much light the night sky gives
    float cloud = 0, snow = 0, storm = 0, cover = 0;  // cover: snow lying on the ground
    float dust = 0;
};

namespace weather {

enum Kind { Calm, Mist, Drizzle, Rain, Storm, Wind, Snow, Kinds, Dust = Kinds, Blizzard, AllKinds };  // the last two belong to other worlds only
constexpr const char* kNames[AllKinds] = {"calm", "mist", "drizzle", "rain", "storm", "wind", "snow", "dust", "blizzard"};
constexpr Weather kLooks[AllKinds] = {
    //  rain   fog    wind   moon   cloud  snow storm
    {0.00f, 0.60f, 0.45f, 1.50f, 0.28f, 0, 0},
    {0.06f, 1.55f, 0.40f, 0.85f, 0.75f, 0, 0},
    {0.45f, 1.00f, 0.75f, 0.90f, 0.82f, 0, 0},
    {0.95f, 0.95f, 1.15f, 0.75f, 0.95f, 0, 0},
    {1.15f, 1.00f, 2.10f, 0.65f, 1.00f, 0, 1},
    {0.00f, 0.45f, 2.00f, 1.45f, 0.48f, 0, 0},
    {0.00f, 0.95f, 0.55f, 0.95f, 0.88f, 1, 0},
    {0.00f, 0.70f, 2.10f, 0.60f, 0.35f, 0, 0, 0, 1},
    {0.00f, 1.60f, 2.30f, 0.60f, 1.00f, 1.6f, 0},
};
constexpr double kChapter = 1800;  // seconds
// Natural orders of three hours each. A storm grows out of rain. Snow comes when it is quiet and cold.
constexpr Kind kPlans[][6] = {{Wind, Drizzle, Rain, Storm, Rain, Calm}, {Mist, Snow, Snow, Calm, Wind, Drizzle}, {Mist, Snow, Calm, Wind, Rain, Storm}, {Wind, Rain, Storm, Drizzle, Mist, Snow}};
constexpr int kPlanCount = int(std::size(kPlans));

inline double chance(double n) { const double s = std::sin(n * 12.9898 + 4.1) * 43758.5453; return s - std::floor(s); }
inline int plan(double block) {
    // never the same plan twice in a row: each step moves on by one to three places
    int p = 0;
    const double start = std::floor(block / 64) * 64;
    for (double b = start; b <= block; b++) p = (p + 1 + int(chance(b) * (kPlanCount - 1))) % kPlanCount;
    return p;
}
inline Kind kind(double chapter) { const double block = std::floor(chapter / 6); return kPlans[plan(block)][int(chapter - block * 6)]; }

inline float coverAfter(double chapter) {
    float c = 0;
    for (double k = chapter - 5; k <= chapter; k++) {
        const Kind w = kind(k);
        c = std::clamp(c + (w == Snow ? 0.85f : w == Calm || w == Mist ? -0.55f : -1.0f), 0.f, 1.f);
    }
    return c;
}

inline float ease(float a, float b, float v) { v = std::clamp((v - a) / (b - a), 0.f, 1.f); return v * v * (3 - 2 * v); }
inline Weather blend(const Weather& a, const Weather& b, float t) {
    auto m = [t](float x, float y) { return x + (y - x) * t; };
    return {m(a.rain, b.rain), m(a.fog, b.fog), m(a.wind, b.wind), m(a.moon, b.moon), m(a.cloud, b.cloud), m(a.snow, b.snow), m(a.storm, b.storm), m(a.cover, b.cover), m(a.dust, b.dust)};
}

inline Weather at(double seconds) {
    const double chapter = std::floor(seconds / kChapter);
    const float part = float(seconds / kChapter - chapter);
    Weather w = blend(kLooks[kind(chapter)], kLooks[kind(chapter + 1)], ease(0.72f, 1, part));
    w.cover = coverAfter(chapter - 1) + (coverAfter(chapter) - coverAfter(chapter - 1)) * part;
    return w;
}

// The weather of another world: its own natural order, one chapter after the other.
inline Weather at(double seconds, const std::vector<Kind>& order) {
    const double chapter = std::floor(seconds / kChapter);
    auto look = [&](double c) { Weather w = kLooks[order[size_t(std::fmod(c, double(order.size())))]]; w.cover = w.snow > 0 ? 0.9f : 0; return w; };
    return blend(look(chapter), look(chapter + 1), ease(0.72f, 1, float(seconds / kChapter - chapter)));
}
// Surprise: every quarter of an hour anything may come, but never the same twice in a row.
inline Kind surprise(double seconds, const std::vector<Kind>& kinds) {
    const double part = std::floor(seconds / 900);
    const size_t n = kinds.size();
    const bool odd = std::fmod(part, 2) >= 1;
    if (n < 3) return kinds[n < 2 ? 0 : odd];
    auto any = [&](double p) { return size_t(chance(p + 0.5) * double(n)) % n; };
    if (!odd) return kinds[any(part)];
    // between two of them: something that is neither the one before nor the one after
    const size_t a = any(part - 1), b = any(part + 1);
    size_t k = any(part);
    while (k == a || k == b) k = (k + 1) % n;
    return kinds[k];
}

}  // namespace weather
