// Where the sun stands over the chosen city, and what the light is like at that moment. No internet.
#pragma once
#include "prayer.h"

#include <algorithm>

namespace sky {

struct Sun { double high, side; };  // degrees above the horizon, degrees from south toward west

inline Sun sunAt(int year, int month, int day, double hourUtc) {
    constexpr double rad = 3.14159265358979323846 / 180;
    if (month <= 2) year--, month += 12;
    const double century = std::floor(year / 100.0);
    const double d = std::floor(365.25 * (year + 4716)) + std::floor(30.6001 * (month + 1)) + day + 2 - century + std::floor(century / 4) - 1524.5 + hourUtc / 24 - 2451545.0;
    const double g = std::fmod(357.529 + 0.98560028 * d, 360) * rad, q = std::fmod(280.459 + 0.98564736 * d, 360);
    const double l = (q + 1.915 * std::sin(g) + 0.020 * std::sin(2 * g)) * rad, e = (23.439 - 0.00000036 * d) * rad;
    const double dec = std::asin(std::sin(e) * std::sin(l)), ra = std::atan2(std::cos(e) * std::sin(l), std::cos(l));
    const double turn = std::fmod((18.697374558 + 24.06570982441908 * d) * 15 + prayer::here.lon, 360) * rad - ra;  // hour angle, west positive
    const double lat = prayer::here.lat * rad;
    const double high = std::asin(std::sin(lat) * std::sin(dec) + std::cos(lat) * std::cos(dec) * std::cos(turn));
    return {high / rad, std::atan2(std::sin(turn), std::cos(turn) * std::sin(lat) - std::tan(dec) * std::cos(lat)) / rad};
}

inline float ease(float a, float b, float v) { v = std::clamp((v - a) / (b - a), 0.f, 1.f); return v * v * (3 - 2 * v); }

// The scene was lit once by the sun from seven directions, left to right. These are the same numbers as in export_layers.py.
constexpr int kSuns = 7;
constexpr float kSide[kSuns] = {-101, -62, -34, 0, 34, 62, 101}, kHigh[kSuns] = {12, 11, 23, 30, 23, 11, 12};
constexpr float kWhen[kSuns] = {0, 0.17f, 0.33f, 0.5f, 0.67f, 0.83f, 1};  // share of the day between sunrise and sunset

struct Light {
    float day;        // 0 night, 1 full daylight
    float sun;        // strength of direct sunlight, before clouds
    float tone[3];    // color of direct sunlight
    float sky[3];     // color of the light from the sky
    float lamps;      // street lamps and windows: 1 on, 0 off
    int from, to;     // which two saved suns are shown
    float mix;        // 0 only `from`, 1 only `to`
    float side, high; // where the sun is drawn, in degrees
    float dusk;       // 1 while the horizon glows
};

inline Light lightAt(int year, int month, int day, double hourUtc) {
    const Sun s = sunAt(year, month, day, hourUtc);
    const float h = float(s.high);
    Light l{};
    l.day = ease(-7, 7, h), l.sun = ease(-0.8f, 6.5f, h), l.lamps = 1 - ease(-3, 4, h);
    l.dusk = ease(-9, -1, h) * (1 - ease(2, 14, h));
    const float warm = 1 - ease(0, 26, h);  // low sun is golden, high sun nearly white
    const float low[3] = {1.0f, 0.50f, 0.19f}, up[3] = {1.0f, 0.93f, 0.82f}, night[3] = {0.20f, 0.30f, 0.62f}, noon[3] = {0.62f, 0.78f, 1.0f}, rose[3] = {0.86f, 0.62f, 0.66f};
    for (int i = 0; i < 3; i++) {
        l.tone[i] = up[i] + (low[i] - up[i]) * warm;
        l.sky[i] = night[i] + (noon[i] - night[i]) * ease(-7, 10, h);
        l.sky[i] += (rose[i] - l.sky[i]) * 0.45f * l.dusk;
    }
    // sunrise and sunset, found by the turn of the sun: from -half to +half around noon
    const auto [noonAt, sunset] = prayer::noonAndSunset(year, month, day);
    const double half = sunset - noonAt;
    const float share = float(std::clamp((hourUtc - noonAt) / half * 0.5 + 0.5, 0.0, 1.0));
    int k = 0;
    while (k < kSuns - 2 && share >= kWhen[k + 1]) k++;
    l.from = k, l.to = k + 1, l.mix = ease(0, 1, (share - kWhen[k]) / (kWhen[k + 1] - kWhen[k]));
    const float t = std::clamp((share - kWhen[k]) / (kWhen[k + 1] - kWhen[k]), 0.f, 1.f);
    l.side = kSide[k] + (kSide[k + 1] - kSide[k]) * t, l.high = std::min(h, kHigh[k] + (kHigh[k + 1] - kHigh[k]) * t);
    return l;
}

// The phase of the real moon: 0 new, 0.25 first quarter, 0.5 full. Good to half a day.
inline float moonPhase(int year, int month, int day, double hourUtc) {
    if (month <= 2) year--, month += 12;
    const double century = std::floor(year / 100.0);
    const double julian = std::floor(365.25 * (year + 4716)) + std::floor(30.6001 * (month + 1)) + day + 2 - century + std::floor(century / 4) - 1524.5 + hourUtc / 24;
    const double turns = (julian - 2451550.26) / 29.530588853;  // since the new moon of 6 January 2000
    return float(turns - std::floor(turns));
}

// The other worlds were lit from five positions of the sun, on a day in spring. The same as SHARES and suns() in scene/places/lights.py.
constexpr float kShares[5] = {0.04f, 0.27f, 0.50f, 0.73f, 0.96f};
inline std::array<float, 2> overPlace(float share, float latitude, float heading) {  // degrees to the right of the view, and degrees high
    constexpr float pi = 3.14159265f;
    const float h = (share - 0.5f) * pi, la = latitude * pi / 180, high = std::asin(std::cos(la) * std::cos(h)), south = std::atan2(std::sin(h), std::cos(h) * std::sin(la));
    return {std::remainder(south * 180 / pi + 180 - heading, 360.f), high * 180 / pi};
}

}  // namespace sky
