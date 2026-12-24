// What the user chose in the menu: world, city, time of day, weather and sound. Kept in settings.ini.
#pragma once
#include <windows.h>

#include <algorithm>
#include <cmath>
#include <string>
#include <vector>

#include "prayer.h"
#include "weather.h"

struct Choice {
    enum Sky { Auto, Random, Manual };
    std::string world = "desk";
    int city = 0;
    int minutes = -1;       // time of day set by hand, in minutes after midnight. -1: the real time
    int sky = Auto;
    int kind = weather::Rain;
    bool sound = true;

    template <class S> void load(const S& s) {
        world = s.word(L"world", "desk"), minutes = std::clamp(s.get(L"time", -1), -1, 1439), sky = std::clamp(s.get(L"sky", 0), 0, 2), kind = std::clamp(s.get(L"kind", int(weather::Rain)), 0, weather::AllKinds - 1), sound = s.get(L"sound", 1);
        const std::string name = s.word(L"city", prayer::kCities[usual()].name);
        for (int i = 0; i < prayer::kCityCount; i++) if (name == prayer::kCities[i].name) city = i;
        prayer::here = prayer::kCities[city];
    }
    template <class S> void save(const S& s) const {
        s.word(L"world", world.c_str(), true), s.word(L"city", prayer::kCities[city].name, true);
        s.set(L"time", minutes), s.set(L"sky", sky), s.set(L"kind", kind), s.set(L"sound", sound);
    }

    // Nobody has chosen a city yet: the first one in the time zone of this computer, or Algiers.
    static int cityOf(const wchar_t* zone) {
        for (int i = 0; i < prayer::kCityCount; i++) if (!lstrcmpiW(prayer::kCities[i].zone, zone)) return i;
        return 0;
    }
    static int usual() {
        DYNAMIC_TIME_ZONE_INFORMATION z{};
        return GetDynamicTimeZoneInformation(&z) == TIME_ZONE_ID_INVALID ? 0 : cityOf(z.TimeZoneKeyName);
    }

    // The clock on the wall of the chosen city.
    static SYSTEMTIME local(const SYSTEMTIME& utc, const prayer::City& c = prayer::here) { SYSTEMTIME l = utc; SystemTimeToTzSpecificLocalTimeEx(zone(c), &utc, &l); return l; }
    // The moment that decides about sun and lamps: the real one, or today at the hour set by hand. Prayers never use this.
    SYSTEMTIME shown(const SYSTEMTIME& utc) const {
        if (minutes < 0) return utc;
        SYSTEMTIME l = local(utc), u;
        l.wHour = WORD(minutes / 60), l.wMinute = WORD(minutes % 60), l.wSecond = 0;
        return TzSpecificLocalTimeToSystemTimeEx(zone(prayer::here), &l, &u) ? u : utc;
    }
    // The next prayer: which one, and its hour and minute on the city's clock.
    static std::pair<int, SYSTEMTIME> next(const SYSTEMTIME& utc) {
        constexpr int64_t kDay = 864000000000;
        FILETIME f;
        SystemTimeToFileTime(&utc, &f);
        const int64_t now = int64_t((uint64_t(f.dwHighDateTime) << 32) | f.dwLowDateTime);
        for (int64_t start = now / kDay * kDay;; start += kDay) {
            SYSTEMTIME day;
            f = {DWORD(start), DWORD(start >> 32)}, FileTimeToSystemTime(&f, &day);
            const auto t = prayer::times(day.wYear, day.wMonth, day.wDay);
            for (int i = 0; i < prayer::Count; i++) {
                const int64_t at = start + int64_t((t[size_t(i)] * 60 + 0.5) * 6e8);  // rounded to whole minutes
                if (at <= now) continue;
                f = {DWORD(at), DWORD(at >> 32)}, FileTimeToSystemTime(&f, &day);
                return {i, local(day)};
            }
        }
    }

    // The weather now. Changes made by hand arrive over a few seconds, snow on the ground over a minute.
    Weather weatherNow(double wall, float dt, const std::vector<weather::Kind>& kinds, const std::vector<weather::Kind>& order) {
        Weather to = weather::kLooks[sky == Random ? weather::surprise(wall, kinds) : weather::Kind(kind)];
        to.cover = to.snow > 0 ? 0.9f : 0;
        if (sky == Auto) to = order.empty() ? weather::at(wall) : weather::at(wall, order);
        const float cover = now_.cover;
        if (fresh_) now_ = to, fresh_ = false;
        else now_ = weather::blend(now_, to, 1 - std::exp(-dt / 2.5f)), now_.cover = cover + (to.cover - cover) * (1 - std::exp(-dt / 40));
        return now_;
    }
    void jump() { fresh_ = true; }  // another world: no slow change from the old sky

private:
    Weather now_{};
    bool fresh_ = true;
    static const DYNAMIC_TIME_ZONE_INFORMATION* zone(const prayer::City& c) {
        static DYNAMIC_TIME_ZONE_INFORMATION z{};
        static const wchar_t* which = nullptr;
        if (which != c.zone) {
            which = c.zone;
            for (DWORD i = 0; EnumDynamicTimeZoneInformation(i, &z) == ERROR_SUCCESS; i++) if (!lstrcmpiW(z.TimeZoneKeyName, c.zone)) return &z;
            GetDynamicTimeZoneInformation(&z);  // unknown to this Windows: the computer's own
        }
        return &z;
    }
};
