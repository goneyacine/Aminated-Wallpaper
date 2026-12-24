// Prayer times, worked out from the position of the sun. No internet.
// Every city follows the official method of its own country. Asr when the shadow is one length longer than at noon.
#pragma once
#include <array>
#include <cmath>
#include <iterator>

namespace prayer {

struct Method {
    double fajr, isha;      // how far the sun is below the horizon, in degrees
    double after;           // when above 0: Isha comes this many minutes after Maghrib instead
    double add[5];          // minutes that the country adds to each prayer
};
constexpr Method kAlgeria{18, 17, 0, {}}, kSaudi{18.5, 0, 90, {}}, kTunisia{18, 18, 0, {}}, kMorocco{19, 17, 0, {}}, kEgypt{19.5, 17.5, 0, {}}, kTurkey{18, 17, 0, {0, 5, 4, 7, 0}}, kQatar{18, 0, 90, {}}, kEmirates{18.2, 18.2, 0, {0, 3, 3, 3, 0}}, kQuds{18, 18, 0, {}};
struct City { const char* name; double lat, lon; Method how; const wchar_t* zone; };  // zone: the name Windows gives to its time zone
constexpr const wchar_t *kWest = L"W. Central Africa Standard Time", *kArab = L"Arab Standard Time";
constexpr City kCities[] = {
    {"Alger", 36.7538, 3.0588, kAlgeria, kWest}, {"Oran", 35.6971, -0.6308, kAlgeria, kWest}, {"Constantine", 36.3650, 6.6147, kAlgeria, kWest}, {"Annaba", 36.9000, 7.7667, kAlgeria, kWest},
    {"Blida", 36.4700, 2.8277, kAlgeria, kWest}, {"Setif", 36.1911, 5.4137, kAlgeria, kWest}, {"Batna", 35.5559, 6.1741, kAlgeria, kWest}, {"Bejaia", 36.7559, 5.0843, kAlgeria, kWest},
    {"Tizi Ouzou", 36.7118, 4.0459, kAlgeria, kWest}, {"Tlemcen", 34.8783, -1.3150, kAlgeria, kWest}, {"Mostaganem", 35.9311, 0.0892, kAlgeria, kWest}, {"Djelfa", 34.6704, 3.2504, kAlgeria, kWest},
    {"Biskra", 34.8504, 5.7281, kAlgeria, kWest}, {"El Oued", 33.3683, 6.8674, kAlgeria, kWest}, {"Ghardaia", 32.4909, 3.6735, kAlgeria, kWest}, {"Ouargla", 31.9493, 5.3250, kAlgeria, kWest},
    {"Bechar", 31.6167, -2.2167, kAlgeria, kWest}, {"Adrar", 27.8743, -0.2939, kAlgeria, kWest}, {"Tamanrasset", 22.7850, 5.5228, kAlgeria, kWest},
    {"Makkah", 21.4225, 39.8262, kSaudi, kArab}, {"Madinah", 24.4672, 39.6111, kSaudi, kArab}, {"Riyadh", 24.7136, 46.6753, kSaudi, kArab},
    {"Al-Quds", 31.7767, 35.2347, kQuds, L"West Bank Standard Time"},
    {"Tunis", 36.8065, 10.1815, kTunisia, kWest}, {"Casablanca", 33.5731, -7.5898, kMorocco, L"Morocco Standard Time"}, {"Cairo", 30.0444, 31.2357, kEgypt, L"Egypt Standard Time"},
    {"Istanbul", 41.0082, 28.9784, kTurkey, L"Turkey Standard Time"}, {"Doha", 25.2854, 51.5310, kQatar, kArab}, {"Dubai", 25.2048, 55.2708, kEmirates, L"Arabian Standard Time"},
};
constexpr int kCityCount = int(std::size(kCities));
inline City here = kCities[0];  // the city that adhan and sun follow

constexpr double kHorizon = 0.833;
enum { Fajr, Dhuhr, Asr, Maghrib, Isha, Count };
constexpr const char* kNames[Count] = {"Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"};

// Hours in UTC on the given day, as fractions. In the far east Fajr can lie just before 0.
inline std::array<double, Count> times(int year, int month, int day, const City& city = here) {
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
    const double lat = city.lat * rad, east = city.lon / 15;
    auto noon = [&](double guess) { return 12 - east - sun(guess)[1]; };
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
    const Method& how = city.how;
    const double sunset = at(-kHorizon, 18 - east, 1);
    std::array<double, Count> t{at(-how.fajr, 5 - east, -1), noon(12 - east), shadow(15 - east), sunset, how.after > 0 ? sunset + how.after / 60 : at(-how.isha, 19 - east, 1)};
    for (int i = 0; i < Count; i++) t[size_t(i)] += how.add[i] / 60;
    return t;
}

// Noon and sunset by the sun alone, without the minutes that some countries add.
inline std::array<double, 2> noonAndSunset(int year, int month, int day) {
    City plain = here;
    plain.how = kAlgeria;
    const auto t = times(year, month, day, plain);
    return {t[Dhuhr], t[Maghrib]};
}

}  // namespace prayer
