// Prayer times for Alger, worked out from the position of the sun. No internet.
// Method: Algeria (Fajr 18 degrees, Isha 17 degrees), Asr when the shadow is one length longer than at noon.
#pragma once
#include <array>
#include <cmath>

namespace prayer {

constexpr double kLatitude = 36.7538, kLongitude = 3.0588, kFajr = 18, kIsha = 17, kHorizon = 0.833;
enum { Fajr, Dhuhr, Asr, Maghrib, Isha, Count };
constexpr const char* kNames[Count] = {"Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"};

// Hours in UTC on the given day, as fractions.
inline std::array<double, Count> times(int year, int month, int day) {
    constexpr double rad = 3.14159265358979323846 / 180;
    auto wrap = [](double v, double n) { v = std::fmod(v, n); return v < 0 ? v + n : v; };
    if (month <= 2) year--, month += 12;
    const double century = std::floor(year / 100.0);
    const double julian = std::floor(365.25 * (year + 4716)) + std::floor(30.6001 * (month + 1)) + day + 2 - century + std::floor(century / 4) - 1524.5;
    // declination of the sun and equation of time at a given hour (UTC)
    auto sun = [&](double hour) {
        const double d = julian + hour / 24 - 2451545.0, g = wrap(357.529 + 0.98560028 * d, 360) * rad, q = wrap(280.459 + 0.98564736 * d, 360);
        const double l = wrap(q + 1.915 * std::sin(g) + 0.020 * std::sin(2 * g), 360) * rad, e = (23.439 - 0.00000036 * d) * rad;
        const double ra = wrap(std::atan2(std::cos(e) * std::sin(l), std::cos(l)) / rad / 15, 24);
        double eq = q / 15 - ra;
        if (eq > 12) eq -= 24;
        if (eq < -12) eq += 24;
        return std::array<double, 2>{std::asin(std::sin(e) * std::sin(l)), eq};
    };
    const double lat = kLatitude * rad;
    auto noon = [&](double guess) { return 12 - kLongitude / 15 - sun(guess)[1]; };
    // the hour when the sun stands `altitude` degrees above the horizon, before (-1) or after (+1) noon
    auto at = [&](double altitude, double guess, int side) {
        for (int i = 0; i < 3; i++) {
            const double dec = sun(guess)[0];
            const double c = (std::sin(altitude * rad) - std::sin(lat) * std::sin(dec)) / (std::cos(lat) * std::cos(dec));
            guess = noon(guess) + side * std::acos(std::fmax(-1, std::fmin(1, c))) / rad / 15;
        }
        return guess;
    };
    auto shadow = [&](double guess) {
        for (int i = 0; i < 3; i++) guess = at(std::atan(1 / (1 + std::tan(std::fabs(lat - sun(guess)[0])))) / rad, guess, 1);
        return guess;
    };
    return {at(-kFajr, 5, -1), noon(12), shadow(15), at(-kHorizon, 18, 1), at(-kIsha, 19, 1)};
}

}  // namespace prayer
