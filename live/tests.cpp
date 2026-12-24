// Checks everything that can be checked without a screen. Built and run by build.sh --test
#include "desk.h"
#include "desktop.h"
#include "choice.h"
#include "crowd.h"
#include "menu.h"
#include "notes.h"
#include "pcb.h"
#include "player.h"
#include "sky.h"
#include "swarm.h"
#include "weather.h"

#include <cstdio>
#include <map>
#include <set>

#undef near  // an old word of windows.h
static int failed = 0, checked = 0;
static void ok(bool good, const char* what, double a = 0, double b = 0) { checked++; if (!good) failed++, std::printf("FAIL %s (%g, %g)\n", what, a, b); }
static bool near(double a, double b, double by) { return std::fabs(a - b) <= by; }

static void sun() {
    for (auto [y, m, d] : {std::array{2026, 12, 24}, {2027, 3, 21}, {2027, 6, 21}, {2028, 2, 29}, {2031, 9, 22}}) {
        const auto t = prayer::times(y, m, d);
        const double noon = t[prayer::Dhuhr], set = t[prayer::Maghrib], rise = 2 * noon - set;
        ok(near(sky::sunAt(y, m, d, set).high, -0.833, 0.15), "sunset agrees with the prayer clock", sky::sunAt(y, m, d, set).high);
        ok(near(sky::sunAt(y, m, d, noon).side, 0, 1.0), "at noon the sun is in the south", sky::sunAt(y, m, d, noon).side);
        ok(sky::sunAt(y, m, d, rise + 1).side < -40 && sky::sunAt(y, m, d, set - 1).side > 40, "it goes from east to west");
        ok(near(sky::sunAt(y, m, d, t[prayer::Fajr]).high, -18, 0.3), "dawn agrees too", sky::sunAt(y, m, d, t[prayer::Fajr]).high);
        // the light never jumps
        sky::Light last = sky::lightAt(y, m, d, 0);
        for (double h = 0; h < 24; h += 1 / 60.0) {
            const sky::Light l = sky::lightAt(y, m, d, h);
            ok(std::fabs(l.day - last.day) < 0.03 && std::fabs(l.sun - last.sun) < 0.05 && std::fabs(l.lamps - last.lamps) < 0.06, "light changes softly", h, l.day);
            auto weight = [](const sky::Light& q, int k) { return q.from == k ? 1 - q.mix : q.to == k ? q.mix : 0; };
            for (int k = 0; k < sky::kSuns; k++) ok(std::fabs(weight(l, k) - weight(last, k)) < 0.08, "the sun wanders without a jump", h, k);
            last = l;
        }
        ok(sky::lightAt(y, m, d, noon).day == 1 && sky::lightAt(y, m, d, noon).lamps == 0 && sky::lightAt(y, m, d, 0).day == 0 && sky::lightAt(y, m, d, 0).lamps == 1, "noon is day and midnight is night");
        ok(sky::lightAt(y, m, d, noon).from == 3 || sky::lightAt(y, m, d, noon).to == 3, "noon uses the middle sun");
    }
    // known full and new moons
    for (auto [y, m, d, h, p] : {std::array<double, 5>{2026, 12, 24, 1.5, 0.5}, {2026, 8, 12, 17.6, 0}, {2026, 8, 28, 4.3, 0.5}, {2027, 1, 7, 20.4, 0}, {2027, 1, 22, 12.3, 0.5}, {2024, 4, 8, 18.3, 0}}) {
        const double off = std::remainder(sky::moonPhase(int(y), int(m), int(d), h) - p, 1.0);
        ok(std::fabs(off) < 0.025, "the moon has its real phase", d, off);
    }
    // the same suns as in Blender, or shadows and sky would not agree
    const float makkah[5][2] = {{70.04f, 6.7f}, {89.9f, 44.29f}, {157.4f, 68.58f}, {-135.1f, 44.29f}, {-115.24f, 6.7f}}, algiers[5][2] = {{-10.67f, 5.76f}, {19.19f, 36.92f}, {75.0f, 53.21f}, {130.81f, 36.92f}, {160.67f, 5.76f}};
    for (int i = 0; i < 5; i++) {
        const auto a = sky::overPlace(sky::kShares[i], 21.42f, 22.6f), b = sky::overPlace(sky::kShares[i], 36.79f, 105);
        ok(near(a[0], makkah[i][0], 0.05) && near(a[1], makkah[i][1], 0.05) && near(b[0], algiers[i][0], 0.05) && near(b[1], algiers[i][1], 0.05), "the suns of the places", i, a[0]);
    }
    ok(near(sky::sunAt(2026, 12, 24, 11.8).high, 29.8, 0.5), "winter noon height", sky::sunAt(2026, 12, 24, 11.8).high);
    ok(near(sky::sunAt(2027, 6, 21, 11.8).high, 76.7, 0.5), "summer noon height", sky::sunAt(2027, 6, 21, 11.8).high);
}

static void weatherTest() {
    std::set<int> days[7];
    const double start = std::floor(1.3e10 / weather::kChapter) * weather::kChapter;
    for (int i = 0; i < 48 * 60; i++) {
        const double c = start / weather::kChapter + i;
        const auto k = weather::kind(c), before = weather::kind(c - 1), after = weather::kind(c + 1);
        days[k].insert(i / 48);
        if (k == weather::Storm) ok(before == weather::Rain || before == weather::Drizzle || after == weather::Rain || after == weather::Drizzle, "a storm belongs to rain", c);
        if (k == weather::Storm) ok(before == weather::Rain || before == weather::Drizzle, "a storm grows out of rain", c, before);
        if (k == weather::Snow) ok(before == weather::Mist || before == weather::Snow || before == weather::Calm, "snow comes when it is quiet", c, before);
    }
    for (int k = 0; k < weather::Kinds; k++) ok(days[k].size() >= 57, "every kind of weather comes nearly every day", k, double(days[k].size()));
    Weather last = weather::at(start);
    float most = 0;
    for (double s = 0; s < 86400 * 3; s += 5) {
        const Weather w = weather::at(start + s);
        ok(std::fabs(w.rain - last.rain) < 0.03f && std::fabs(w.wind - last.wind) < 0.04f && std::fabs(w.cover - last.cover) < 0.01f && std::fabs(w.snow - last.snow) < 0.03f, "weather never jumps", s);
        ok(w.cover >= 0 && w.cover <= 1 && w.rain * w.snow < 0.2f, "sensible values", w.cover, w.rain * w.snow);
        most = std::max(most, w.cover), last = w;
    }
    ok(most > 0.8f, "snow really lies on the ground", most);
    for (double c = start / 1800; c < start / 1800 + 2000; c++)
        if (weather::kind(c) != weather::Snow && weather::kind(c + 1) != weather::Snow && weather::kind(c - 1) != weather::Snow) ok(weather::coverAfter(c + 1) < 0.01f, "snow melts within an hour or so", c, weather::coverAfter(c + 1));
}

static void notesTest() {
    const int wide = 28, small = 16;
    for (int count : {4, 5, 16, 28, 31}) { std::set<int> seen; for (int i = 0; i < count; i++) seen.insert(notes::text(i, count)); ok(int(seen.size()) == count, "every text has its turn", count, double(seen.size())); }
    const double t0 = 1.345e10;
    std::array<int, 7> last{};
    for (int f = 0; f < 7; f++) last[size_t(f)] = notes::at(t0, f, wide, small).now;
    for (double s = 0; s < 86400; s += 300) {
        int changed = 0;
        std::set<int> w, m;
        for (int f = 0; f < 7; f++) {
            const auto n = notes::at(t0 + s + 60, f, wide, small);
            changed += n.now != last[size_t(f)], last[size_t(f)] = n.now;
            (f < 4 ? w : m).insert(n.now);
            ok(n.fade == 1, "settled after a minute");
        }
        ok(w.size() == 4 && m.size() == 3, "no text hangs twice");
        if (s > 0) ok(changed == 1, "one note every five minutes", changed);
    }
    for (int f = 0; f < 7; f++) {  // the old text is exactly the one that was there
        for (double s = 0; s < 4200; s += 300) { const double e = std::floor((t0 + s) / 300) * 300; ok(notes::at(e + 0.001, f, wide, small).before == notes::at(e - 1, f, wide, small).now || notes::at(e + 0.001, f, wide, small).fade == 1, "fades from what was there"); }
    }
}

static desk::Desk table() {
    desk::Desk d;
    d.ground = {-1.2f, -0.5f, 0.005f, 540, 230, std::vector<float>(540 * 230, 0.f)};
    for (int k = 0; k < 230; k++) for (int i = 0; i < 540; i++) {
        const float x = -1.2f + 0.005f * (float(i) + 0.5f), y = -0.5f + 0.005f * (float(k) + 0.5f);
        float& h = d.ground.high[size_t(k) * 540 + size_t(i)];
        if (x < -1.0f || x > 1.2f || y < -0.35f || y > 0.5f) h = desk::Ground::kNever;     // edges
        if (x > 0.18f && x < 0.72f && y > -0.29f && y < 0.12f) h = desk::Ground::kNever;    // mushaf and its free space
        if (x > -0.40f && x < 0.02f && y > 0.06f && y < 0.30f) h = 0.24f;                   // laptop
        if (x > -0.45f && x < -0.03f && y > -0.30f && y < -0.01f) h = 0.021f;               // open notebook
    }
    auto put = [&](float x, float y, float hx, float hy, float tall, bool climbs) { desk::Thing t; t.half = {hx, hy}, t.tall = tall, t.climbs = climbs, t.home = t.at = {x, y}; d.things.push_back(t); };
    put(1.0f, 0.0f, 0.045f, 0.045f, 0.095f, false);    // 0 mug
    put(-0.2f, -0.2f, 0.05f, 0.012f, 0.010f, true);    // 1 pen on the notebook
    put(0.45f, 0.26f, 0.09f, 0.06f, 0.016f, false);    // 2 small notebook
    put(0.46f, 0.26f, 0.06f, 0.05f, 0.045f, true);     // 3 glasses on it
    put(0.80f, 0.0f, 0.03f, 0.05f, 0.015f, false);     // 4 calculator
    d.things[1].homeRest = 0.021f, d.things[3].homeRest = 0.016f;  // the pen lies on the open notebook, the glasses on the small one
    d.settle();
    return d;
}
static void drag(desk::Desk& d, int i, desk::V2 to, int frames = 90) {
    d.grab(i, d.things[size_t(i)].at);
    const desk::V2 from = d.things[size_t(i)].at;
    for (int f = 1; f <= frames; f++) d.move(from + (to - from) * std::min(1.f, float(f) / (float(frames) * 0.6f))), d.step(1 / 30.f);
    d.drop();
    for (int f = 0; f < 60; f++) d.step(1 / 30.f);
}
static bool clear(const desk::Desk& d) {  // nothing in the mushaf's space
    for (const auto& t : d.things) {
        const float c = std::cos(t.turn), s = std::sin(t.turn);
        for (float a = -1; a <= 1; a += 0.1f) for (float b = -1; b <= 1; b += 0.1f) {
            const float x = t.at.x + a * t.half.x * c - b * t.half.y * s, y = t.at.y + a * t.half.x * s + b * t.half.y * c;
            if (x > 0.186f && x < 0.714f && y > -0.284f && y < 0.114f) return false;
        }
    }
    return true;
}
static void deskTest() {
    { auto d = table(); drag(d, 0, {1.0f, 0.3f}); ok(desk::length(d.things[0].at - desk::V2{1.0f, 0.3f}) < 0.01f, "a thing follows the hand", d.things[0].at.x, d.things[0].at.y); ok(d.changed, "and its new place is saved"); }
    { auto d = table(); drag(d, 0, {0.45f, -0.08f}); ok(clear(d), "never onto the mushaf", d.things[0].at.x); ok(d.things[0].at.x > 0.72f, "it stops beside it", d.things[0].at.x); }
    { auto d = table(); drag(d, 0, {5, 5}); ok(d.things[0].at.x < 1.2f && d.things[0].at.y < 0.5f, "never off the desk", d.things[0].at.x, d.things[0].at.y); }
    { auto d = table(); drag(d, 4, {-0.2f, 0.2f}, 200); ok(d.free(d.things[4], d.things[4].at) && clear(d), "never into the laptop"); }
    { auto d = table(); drag(d, 0, {0.79f, 0.02f}); ok(clear(d), "pushing others never touches the mushaf", d.things[4].at.x); ok(d.things[0].at.x - d.things[4].at.x > 0.07f || std::fabs(d.things[0].at.y - d.things[4].at.y) > 0.09f, "they bump, they do not merge", d.things[0].at.x, d.things[4].at.x); }
    { auto d = table(); const auto g = d.things[3].at - d.things[2].at; drag(d, 2, {0.60f, 0.36f}); ok(desk::length(d.things[3].at - d.things[2].at - g) < 0.004f && d.things[2].at.x > 0.55f, "glasses ride on the notebook", d.things[2].at.x, d.things[3].at.x); }
    { auto d = table(); drag(d, 3, {0.95f, 0.30f}); ok(d.things[3].rest < 0.002f && d.things[2].at.x == 0.45f, "taken off, they lie on the desk", d.things[3].rest); }
    { auto d = table(); drag(d, 1, {-0.7f, -0.2f}); ok(d.things[1].rest < 0.002f, "the pen comes down from the notebook", d.things[1].rest); drag(d, 1, {-0.2f, -0.2f}); ok(d.things[1].rest > 0.018f, "and goes up again", d.things[1].rest); }
    { auto d = table(); drag(d, 0, {0.95f, 0.35f}); drag(d, 4, {0.9f, -0.2f}); d.tidy(); for (int i = 0; i < 90; i++) { d.step(1 / 30.f); ok(clear(d), "tidying never crosses the mushaf"); } for (const auto& t : d.things) ok(desk::length(t.at - t.home) < 0.001f && t.seen == 1, "tidy puts everything home"); }
    { auto d = table(); ok(!d.restore(0, {0.45f, 0}) && !d.restore(0, {NAN, 0}) && !d.restore(0, {900, 1}) && d.restore(0, {1.05f, 0.2f}), "bad saved places are refused"); d.restore(4, {1.05f, 0.21f}); d.settle(); ok(desk::length(d.things[0].at - d.things[0].home) < 0.001f, "things saved inside each other go home"); }
    { auto d = table(); unsigned seed = 7; auto r = [&] { seed = seed * 1103515245u + 12345u; return float((seed >> 16) & 0x7fff) / 32767.f; };  // a wild child
      for (int n = 0; n < 400; n++) { const int i = int(r() * 4.99f); d.grab(i, d.things[size_t(i)].at); for (int f = 0; f < 12; f++) d.move({-1.3f + 2.8f * r(), -0.6f + 1.3f * r()}), d.step(1 / 30.f); d.drop(); for (int f = 0; f < 6; f++) d.step(1 / 30.f); ok(clear(d), "wild dragging never reaches the mushaf", n, i); for (const auto& t : d.things) ok(d.free(t, t.at) && std::isfinite(t.at.x), "everything stays on the desk", t.at.x, t.at.y); } }
}

struct Memory {  // settings that live only for the test
    mutable std::map<std::wstring, std::string> all;
    int get(const wchar_t* k, int n) const { return all.count(k) ? std::atoi(all[k].c_str()) : n; }
    void set(const wchar_t* k, int v) const { all[k] = std::to_string(v); }
    std::string word(const wchar_t* k, const char* n, bool write = false) const { if (write) all[k] = n; return all.count(k) ? all[k] : n; }
};
static SYSTEMTIME moment(int y, int m, int d, int h, int n) { return {WORD(y), WORD(m), 0, WORD(d), WORD(h), WORD(n), 0, 0}; }

static void cityTest() {
    std::set<std::string> names;
    for (const prayer::City& c : prayer::kCities) {
        prayer::here = c;
        ok(names.insert(c.name).second, "no city twice");
        for (auto [y, m, d] : {std::array{2026, 12, 24}, {2027, 3, 21}, {2027, 6, 21}, {2027, 9, 23}}) {
            const auto t = prayer::times(y, m, d);
            for (int i = 0; i < 5; i++) ok(t[size_t(i)] == t[size_t(i)] && t[size_t(i)] > -1 && t[size_t(i)] < 23 && (!i || t[size_t(i)] > t[size_t(i - 1)]), c.name, i, t[size_t(i)]);
            ok(near(sky::sunAt(y, m, d, t[prayer::Fajr] - c.how.add[0] / 60).high, -c.how.fajr, 0.3), "Fajr has the angle of its country", sky::sunAt(y, m, d, t[prayer::Fajr]).high, c.how.fajr);
            ok(near(sky::sunAt(y, m, d, t[prayer::Maghrib] - c.how.add[3] / 60).high, -0.833, 0.15), "Maghrib is sunset", sky::sunAt(y, m, d, t[prayer::Maghrib]).high);
            if (c.how.after > 0) ok(near(t[prayer::Isha] - t[prayer::Maghrib], c.how.after / 60, 1e-6), "Isha follows by the clock");
            const auto [noon, set] = prayer::noonAndSunset(y, m, d);
            ok(sky::lightAt(y, m, d, noon).day == 1 && sky::lightAt(y, m, d, noon).from >= 2, "noon is day in every city", noon, set);
            // on the wall of the city, noon is around noon
            SYSTEMTIME u = moment(y, m, d, int(noon), int(noon * 60) % 60), l = Choice::local(u);
            ok(l.wHour >= 11 && l.wHour <= 13, "its clock is right", l.wHour, l.wMinute);
        }
    }
    prayer::here = prayer::kCities[0];
    const auto a = Choice::next(moment(2026, 12, 24, 14, 25));
    ok(a.first == prayer::Maghrib && a.second.wHour == 17 && std::abs(a.second.wMinute - 37) <= 1, "Maghrib in Alger", a.second.wHour, a.second.wMinute);
    const auto b = Choice::next(moment(2026, 12, 24, 23, 30));
    for (const prayer::City& c : prayer::kCities) {  // around the clock, in every city: the next prayer is always ahead, and less than half a day away
        prayer::here = c;
        for (int m = 0; m < 2880; m += 7) {
            const SYSTEMTIME u = moment(2027, 6, 20 + m / 1440, m / 60 % 24, m % 60), l = Choice::local(u);
            const auto n = Choice::next(u);
            const int wait = ((n.second.wDay - l.wDay) * 1440 + (n.second.wHour - l.wHour) * 60 + n.second.wMinute - l.wMinute);
            ok(wait >= 0 && wait < 720, c.name, m, wait);
        }
    }
    prayer::here = prayer::kCities[0];
    ok(b.first == prayer::Fajr && b.second.wDay == 25 && b.second.wHour == 6, "after Isha comes the Fajr of tomorrow", b.second.wDay, b.second.wHour);
}

static void choiceTest() {
    prayer::here = prayer::kCities[0];
    Choice c;
    const SYSTEMTIME now = moment(2026, 12, 24, 14, 25);
    ok(c.shown(now).wHour == 14 && c.shown(now).wMinute == 25, "automatic time is the real time");
    for (int m = 0; m < 1440; m += 5) {
        c.minutes = m;
        const SYSTEMTIME l = Choice::local(c.shown(now));
        ok(l.wHour * 60 + l.wMinute == m, "the hour set by hand is the hour on the city's clock", m, l.wHour * 60 + l.wMinute);
    }
    // saved and read again
    Memory s;
    c.world = "makkah", c.city = 19, c.minutes = 620, c.sky = Choice::Manual, c.kind = weather::Snow, c.sound = false, c.save(s);
    Choice d;
    d.load(s);
    ok(d.world == "makkah" && d.city == 19 && d.minutes == 620 && d.sky == Choice::Manual && d.kind == weather::Snow && !d.sound, "the choice survives a restart");
    ok(std::string(prayer::here.name) == "Makkah", "and the city is in use again");
    s.all[L"time"] = "99999", s.all[L"kind"] = "77", s.all[L"sky"] = "-4", s.all[L"city"] = "Atlantis";
    Choice e;
    e.load(s);
    ok(e.minutes == 1439 && e.kind == weather::AllKinds - 1 && e.sky == 0 && e.city == 0, "nonsense in the file does no harm", e.minutes, e.kind);
    // weather by hand arrives softly
    prayer::here = prayer::kCities[0];
    const std::vector<weather::Kind> kinds{weather::Calm, weather::Dust, weather::Rain}, order{weather::Calm, weather::Dust, weather::Calm, weather::Rain};
    Choice w;
    w.sky = Choice::Manual, w.kind = weather::Calm;
    Weather last = w.weatherNow(0, 0.03f, kinds, {});
    w.kind = weather::Storm;
    for (int i = 0; i < 900; i++) { const Weather n = w.weatherNow(i / 30.0, 1 / 30.f, kinds, {}); ok(std::fabs(n.rain - last.rain) < 0.03f && std::fabs(n.storm - last.storm) < 0.03f, "no jump after a click", i); last = n; }
    ok(last.storm > 0.98f && last.rain > 1.1f, "and then the storm is there", last.storm, last.rain);
    std::set<int> seen;
    int before = -1;
    for (int i = 0; i < 4000; i++) { const int k = weather::surprise(1.7e9 + i * 900.0, kinds); ok(k != before && std::find(kinds.begin(), kinds.end(), k) != kinds.end(), "a surprise is always something new that this world knows", i, k); before = k, seen.insert(k); }
    ok(seen.size() == kinds.size(), "everything comes at some time");
    Weather was = weather::at(1.7e9, order);
    for (int i = 0; i < 86400; i += 5) { const Weather n = weather::at(1.7e9 + i, order); ok(std::fabs(n.dust - was.dust) < 0.03f && std::fabs(n.rain - was.rain) < 0.03f, "another world's weather never jumps", i); was = n; }
}

static void swarmTest() {
    auto awake = [](int kind, weather::Kind w, float day, float night = 0) { Swarm s; s.kind = kind, s.night = night; return s.awake(weather::kLooks[w], day); };
    ok(awake(Swarm::Fireflies, weather::Calm, 0) > 0.95f, "fireflies love a quiet night");
    for (weather::Kind w : {weather::Rain, weather::Storm, weather::Snow, weather::Dust, weather::Blizzard}) ok(awake(Swarm::Fireflies, w, 0) == 0 && awake(Swarm::Moths, w, 0) <= 1, "and hide from this", w);
    ok(awake(Swarm::Fireflies, weather::Calm, 1) == 0 && awake(Swarm::Moths, weather::Calm, 1) == 0, "nobody glows by day");
    ok(awake(Swarm::Birds, weather::Calm, 1) == 1 && awake(Swarm::Birds, weather::Calm, 0) == 0 && awake(Swarm::Birds, weather::Calm, 0, 0.7f) > 0.6f, "birds sleep, except over a lit mosque");
    ok(awake(Swarm::Birds, weather::Storm, 1) < 0.3f, "in a storm most birds stay down", awake(Swarm::Birds, weather::Storm, 1));
    ok(awake(Swarm::Petals, weather::Wind, 1) > awake(Swarm::Petals, weather::Calm, 1), "wind brings petals");
    for (int k = 0; k < Swarm::Kinds; k++) for (int w = 0; w < weather::AllKinds; w++) for (float d : {0.f, 0.3f, 1.f}) { const float a = awake(k, weather::Kind(w), d, 0.5f); ok(a >= 0 && a <= 1.001f, "a sensible share", k, a); }
}

static void crowdTest() {
    using namespace crowd;
    auto sinceAt = [](float hour) { std::array<float, 5> s{}; const float due[5] = {5.6f, 12.35f, 15.4f, 17.75f, 19.25f}; for (int i = 0; i < 5; i++) s[size_t(i)] = std::remainder(hour - due[i], 24.f) * 60; return s; };
    // over a whole day
    float last = at(sinceAt(0), 0, false, false, 0).fill;
    int praying = 0;
    for (int m = 0; m < 1440; m++) {
        const float h = float(m) / 60;
        const State s = at(sinceAt(h), h, false, false, 0);
        ok(s.fill > 0.2f && s.fill <= 1 && std::fabs(s.fill - last) < 0.05f, "the crowd swells and thins slowly", h, s.fill), last = s.fill;
        if (s.praying >= 0) praying++, ok(s.rows, "whoever prays stands in a row", h);
    }
    ok(praying >= 48 && praying <= 52, "five prayers, fifty minutes in all", praying);
    ok(at(sinceAt(17.95f), 17.95f, false, false, 0).fill > 0.97f && at(sinceAt(10.5f), 10.5f, false, false, 0).fill < 0.45f, "full at Maghrib, quiet in the late morning");
    ok(at(sinceAt(12.65f), 12.65f, true, false, 0).fill > at(sinceAt(12.65f), 12.65f, false, false, 0).fill + 0.1f, "more people on Friday");
    for (int p = 0; p < 5; p++) {
        float low = 1, before = pose(p, 0);
        int bows = 0, downs = 0;
        for (float t = 0; t < kLong[p] * 60; t += 0.1f) { const float v = pose(p, t); ok(v >= 0.29f && v <= 1.001f && std::fabs(v - before) < 0.09f, "one moves calmly from standing to prostrating", t, v); if (before > 0.65f && v <= 0.65f && v > 0.5f) bows++; if (before > 0.36f && v <= 0.36f) downs++; low = std::min(low, v), before = v; }
        ok(downs == 2 * kParts[p], "two prostrations in every rak'ah", p, downs);
        ok(low < 0.32f && bows >= kParts[p], "and a bow before them", low, bows);
    }
    // nobody walks through the Kaaba, the Hijr or the walls, and nobody jumps
    auto follow = [](Crowd& c, auto closed, float from, float hours, float fastest, const char* where) {
        auto s = [&](float h) { std::array<float, 5> v{}; const float due[5] = {5.6f, 12.35f, 15.4f, 17.75f, 19.25f}; for (int i = 0; i < 5; i++) v[size_t(i)] = std::remainder(h - due[i], 24.f) * 60; return crowd::at(v, h, false, false, 0); };
        c.step(0, s(from), 0);
        std::vector<Person> was = c.out;
        float most = 0, rowsAt = -1;
        size_t top = 0, low = 99999;
        for (int i = 0; i < int(hours * 3600 / 0.2f); i++) {
            const float h = from + float(i) * 0.2f / 3600;
            const State now = s(h);
            c.step(0.2f, now, 0.3f);
            top = std::max(top, c.out.size()), low = std::min(low, c.out.size());
            if (i % 50) continue;
            size_t inWall = 0, standing = 0;
            float atX = 0, atY = 0;
            for (const Person& p : c.out) { if (p.z < 1 && p.seen > 0.05f && closed(p.x, p.y)) inWall++, atX = p.x, atY = p.y; if (p.phase == 0 && p.tall > 0.65f) standing++; }
            ok(inWall == 0, where, atX, atY);
            if (now.praying > 60 && rowsAt < 0) rowsAt = float(standing) / float(std::max<size_t>(1, c.out.size()));
        }
        // the same people from one moment to the next
        c.step(0.03f, s(from + hours), 0), was = c.out, c.step(0.03f, s(from + hours), 0);
        for (size_t i = 0; i < std::min(was.size(), c.out.size()); i++) if (was[i].look == c.out[i].look) most = std::max(most, std::hypot(was[i].x - c.out[i].x, was[i].y - c.out[i].y));
        ok(most < fastest * 0.03f * 3, "nobody jumps", most);
        std::printf("%s: %zu to %zu people, %.0f%% in rows during the prayer\n", where, low, top, rowsAt * 100);
        ok(rowsAt > 0.6f, "the rows are formed when the prayer begins", rowsAt);
    };
    Haram makkah;
    follow(makkah, [](float x, float y) { const float dx = x - Haram::kX, dy = y - Haram::kY, p = dx * 0.847f + dy * 0.532f, q = -dx * 0.532f + dy * 0.847f, hx = x + 4.2f, hy = y - 9.6f; return (std::fabs(p) < 5.6f && std::fabs(q) < 6.4f) || hx * hx + hy * hy < 6.4f * 6.4f; }, 17.45f, 1.0f, 1.6f, "Makkah, nobody in a wall");
    Nabawi madinah;
    follow(madinah, [](float x, float y) { return (x > -49 && x < 46 && y > -52.5f) || y > 7; }, 17.45f, 1.0f, 1.6f, "Madinah, nobody in a wall");
    // the platform of the Rock exactly as it is on the map: how far inside (above 0) or outside is a point?
    static const float edge[][2] = {{73.5f, -49.2f}, {73.7f, -60.0f}, {53.4f, -64.6f}, {53.3f, -52.9f}, {53.0f, -51.4f}, {46.8f, -52.4f}, {40.2f, -53.5f}, {40.5f, -55.1f}, {10.7f, -60.1f}, {10.4f, -58.4f}, {3.5f, -59.6f}, {-3.4f, -60.7f}, {-3.1f, -62.5f}, {-17.0f, -65.1f}, {-17.5f, -62.4f}, {-20.2f, -62.9f}, {-19.7f, -65.6f}, {-30.5f, -67.6f}, {-31.4f, -62.6f}, {-48.6f, -65.9f}, {-48.8f, -64.6f}, {-52.8f, -65.4f}, {-53.7f, -60.6f}, {-54.6f, -55.8f}, {-56.8f, -56.2f}, {-57.8f, -51.0f}, {-60.9f, -35.1f}, {-63.5f, -21.0f}, {-44.9f, -17.7f}, {-42.7f, -17.3f}, {-44.3f, -10.0f}, {-45.8f, -2.8f}, {-48.0f, -3.3f}, {-66.4f, -7.2f}, {-66.6f, -6.5f}, {-67.4f, -2.2f}, {-68.6f, 3.8f}, {-70.3f, 12.8f}, {-72.7f, 24.9f}, {-72.9f, 25.6f}, {-70.4f, 26.0f}, {-71.2f, 30.2f}, {-73.7f, 29.7f}, {-73.9f, 30.6f}, {-83.9f, 74.7f}, {-81.6f, 75.0f}, {-81.8f, 76.9f}, {-68.6f, 78.5f}, {-66.1f, 78.9f}, {-67.2f, 87.1f}, {-68.2f, 95.3f}, {-56.2f, 96.9f}, {-54.4f, 97.1f}, {-31.3f, 99.9f}, {-30.9f, 96.4f}, {-25.4f, 97.1f}, {-25.9f, 100.6f}, {-19.7f, 101.4f}, {-13.4f, 102.2f}, {-3.6f, 103.4f}, {2.2f, 104.1f}, {8.1f, 104.9f}, {10.8f, 105.2f}, {11.2f, 102.6f}, {18.5f, 103.6f}, {18.2f, 106.1f}, {23.1f, 106.7f}, {28.1f, 107.3f}, {35.3f, 108.2f}, {69.3f, 112.6f}, {69.2f, 99.7f}, {69.2f, 88.0f}, {69.0f, 72.4f}, {69.0f, 63.1f}, {68.9f, 57.9f}, {70.2f, 57.9f}, {71.0f, 22.1f}, {69.9f, 22.0f}, {70.1f, 12.2f}, {70.4f, 4.0f}, {72.5f, 4.0f}, {72.9f, -17.7f}, {73.4f, -43.9f}};
    auto inside = [](float x, float y) {
        const size_t n = std::size(edge);
        bool in = false;
        float least = 1e9f;
        for (size_t i = 0; i < n; i++) {
            const float *a = edge[i], *b = edge[(i + 1) % n], dx = b[0] - a[0], dy = b[1] - a[1], k = std::clamp(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy), 0.f, 1.f);
            least = std::min(least, std::hypot(x - a[0] - k * dx, y - a[1] - k * dy));
            if ((a[1] > y) != (b[1] > y) && x < dx * (y - a[1]) / dy + a[0]) in = !in;
        }
        return in ? least : -least;
    };
    Aqsa quds;
    follow(quds, [&](float x, float y) { return inside(x, y) > 0.3f || Aqsa::in(Aqsa::mosque().data(), 4, x, y, -0.6f) || !Aqsa::in(Aqsa::kCourt, 6, x, y, 6); }, 17.45f, 1.0f, 1.6f, "Al-Aqsa, nobody in a wall");
    // on the platform nobody walks into the Rock or into the air, and everyone has the ground under their feet
    size_t up = 0, stairs = 0;
    for (int i = 0; i < 1500; i++) {
        std::array<float, 5> none; none.fill(400);
        quds.step(0.2f, crowd::at(none, 21.0f, false, false, 0), 0);
        if (i % 25) continue;
        for (const Person& p : quds.out) {
            if (p.z > 4.19f) up++, ok(std::hypot(p.x - Aqsa::kRock[0], p.y - Aqsa::kRock[1]) > 26.5f && inside(p.x, p.y) > -0.6f, "on the platform, around the Rock", p.x, p.y);
            else if (p.z > 0.01f) stairs++;
            ok(p.z >= -0.01f && p.z <= Aqsa::kUp + 0.01f, "on the ground, on the stairs or on the platform", p.z);
        }
    }
    ok(up > 5000 && stairs > 60, "many are up at the Rock, some on the stairs", double(up), double(stairs));
    for (int i = 0; i < Aqsa::kRows; i++) { const auto p = Aqsa::slot(i); ok(!Aqsa::blocked(p[0], p[1], false), "every place in the rows is on the esplanade", p[0], p[1]); }
}

static void menuTest() {
    CoInitializeEx(nullptr, COINIT_MULTITHREADED);
    prayer::here = prayer::kCities[0];
    Choice c;
    Menu m(c);
    m.worlds = {{"desk", L"Rainy Desk", {weather::Calm, weather::Rain, weather::Snow}, {L"Clear", L"Rain", L"Snow"}, {}, {}, {}}, {"makkah", L"Makkah", {weather::Calm, weather::Dust}, {L"Clear", L"Dust"}, {weather::Calm}, {}, {}}};
    std::vector<int> told;
    m.changed = [&](Menu::What w) { told.push_back(w); };
    auto has = [&](const wchar_t* t) { for (const auto& l : m.labels()) if (l == t) return true; return false; };
    ok(has(L"Rainy Desk") && has(L"Makkah") && has(L"Alger") && has(L"Sound is on") && has(L"More"), "everything is on the panel");
    ok(!has(L"Hour") && !has(L"Snow"), "hour and kinds only appear when set by hand");
    float tall = m.tall();
    ok(m.press(L"Sound is on") && !c.sound && has(L"Sound is off") && m.press(L"Sound is off") && c.sound, "the small sound button");
    c.sky = Choice::Manual, c.kind = weather::Snow;
    ok(has(L"Snow") && m.press(L"Rain") && c.kind == weather::Rain, "weather by hand");
    ok(m.press(L"Makkah") && c.world == "makkah" && c.kind == weather::Calm && has(L"Dust") && !has(L"Rain"), "another world brings its own weather", c.kind);
    ok(m.press(L"Random") && c.sky == Choice::Random && !has(L"Dust"), "random weather");
    told.clear(), m.press(L"Makkah");
    ok(told.empty(), "choosing the same world again does nothing");
    c.minutes = 300, m.slide(0.5f);
    ok(has(L"Hour") && c.minutes == 720, "the slider", c.minutes);
    m.slide(1), ok(c.minutes == 1435, "ends before midnight", c.minutes), m.slide(0), ok(c.minutes == 0, "and starts at midnight", c.minutes);
    m.setCity(20), ok(std::string(prayer::here.name) == "Madinah" && has(L"Madinah"), "the city");
    while (m.worlds.size() < 12) m.worlds.push_back(m.worlds[1]), m.worlds.back().id += std::to_string(m.worlds.size());
    ok(m.tall() > tall && m.tall() < 640, "twelve worlds still fit on a small screen", m.tall());
    prayer::here = prayer::kCities[0];
}

static void recitation() {
    // the order of the surahs
    Order o(5);
    ok(o.step(1, 1) == 2 && o.step(114, 1) == 1 && o.step(1, -1) == 114 && o.ended(18) == 19, "surahs follow each other");
    o.after = Order::Repeat, ok(o.ended(18) == 18 && o.step(18, 1) == 19, "repeat stays, but the button goes on");
    o.after = Order::Shuffle;
    int now = o.step(o.step(50, 1), -1);
    ok(now == 50, "back returns to the surah before", now, 50);
    for (int round = 0; round < 20; round++) {
        Order p(unsigned(100 + round));
        p.after = Order::Shuffle;
        std::set<int> seen;
        int s = 1 + round * 5;
        for (int i = 0; i < 2000 && seen.size() < 114; i++) { const int n = p.ended(s); ok(n >= 1 && n <= 114 && n != s, "a shuffled surah is another one", n, s); seen.insert(s = n); }
        ok(seen.size() == 114, "shuffle reaches every surah", double(seen.size()), 114);
    }
    // names and addresses
    std::set<std::wstring> names;
    for (const SurahName& n : kSurahs) ok(n.latin[0] && n.arabic[0] >= 0x600 && n.arabic[0] < 0x700, "every surah has both names"), names.insert(n.arabic);
    ok(names.size() == 114, "no surah name twice", double(names.size()), 114);
    ok(!lstrcmpW(kSurahs[17].latin, L"Al-Kahf") && !lstrcmpW(kSurahs[35].latin, L"Ya-Sin") && !lstrcmpW(kSurahs[113].latin, L"An-Nas"), "the numbers fit the names");
    ok(addressOf(kFirstReciter, 18) == L"https://cdn.mp3quran.net/audio/mahmoud-husary/r3/018.mp3" && addressOf(kFirstReciter, 114).ends_with(L"/114.mp3"), "the address of a surah");
    std::set<std::wstring> all;
    for (int i = 0; i < kSourceCount; i++) { ok(addressOf(i, 1).starts_with(L"https://"), "every source is encrypted on its way"), all.insert(addressOf(i, 1)); ok((kSources[i].kind == Source::Reciter) == (i >= kFirstReciter), "live channels first"); }
    ok(int(all.size()) == kSourceCount, "no source twice");
    ok(!lstrcmpW(kSources[6].name, L"Yassin al-Jazairi") && !lstrcmpW(kSources[24].name, L"Ahmad al-Ajmy") && !lstrcmpW(kSources[25].name, L"Haitham al-Dakhin"), "saved choices still mean the same reciter");
    // the city at the first start
    ok(Choice::cityOf(L"W. Central Africa Standard Time") == 0 && Choice::cityOf(L"Nowhere Standard Time") == 0, "Algiers in Algeria and where nothing fits");
    ok(!std::strcmp(prayer::kCities[Choice::cityOf(L"West Bank Standard Time")].name, "Al-Quds"), "Al-Quds in Palestine");
    {   // the calendar of the mosque itself for 24 December 2026 (mawaqit.net): 5:08, 11:38, 14:22, 18:07. Clocks there are two hours ahead in winter
        const auto old = prayer::here;
        for (const auto& c : prayer::kCities) if (!std::strcmp(c.name, "Al-Quds")) prayer::here = c;
        const auto due = prayer::times(2026, 12, 24);
        const double want[5] = {5 + 8 / 60.0, 11 + 38 / 60.0, 14 + 22 / 60.0, -1, 18 + 7 / 60.0};
        for (size_t i = 0; i < 5; i++) if (want[i] > 0) ok(std::fabs(due[i] + 2 - want[i]) < 1.6 / 60, "the prayer times of Al-Aqsa", due[i] + 2, want[i]);
        prayer::here = old;
    }
    ok(!std::strcmp(prayer::kCities[Choice::cityOf(L"Arab Standard Time")].name, "Makkah") && !std::strcmp(prayer::kCities[Choice::cityOf(L"Turkey Standard Time")].name, "Istanbul"), "the city follows the time zone");
    // the player without a line to the internet: only its choices
    Recital r;
    ok(r.state() == Recital::Off && !r.on() && r.surah() == 1, "silent until somebody presses play");
    r.choose(7, 36), ok(r.source() == 7 && r.surah() == 36 && !r.on() && r.changed, "choosing does not start it");
    r.choose(99, 500), ok(r.source() == kSourceCount - 1 && r.surah() == 114, "nonsense in the settings is held back");
    r.choose(5, 114), r.turn(1), ok(r.surah() == 1, "after the last comes the first");
    r.choose(0, 1), r.turn(-1), ok(r.source() == kStreams - 1, "on a live channel the buttons change the channel", r.source(), kStreams - 1);
    r.volume = 0.95f, r.louder(1), ok(std::fabs(r.volume - 1) < 1e-4f, "volume ends at 100"), r.volume = 0.1f, r.louder(-1), r.louder(-1), ok(r.volume == 0, "and at 0");
    for (int i = 0; i < 5; i++) ok(PlayerCard::onBar((14 + 88 * float(i) + 39) / PlayerCard::kBarW, true) == i, "keys on the laptop", i);
    ok(PlayerCard::onBar(0.2f, false) == -1 && PlayerCard::onBar(0.9f, false) == PlayerCard::Play && PlayerCard::onBar(0.8f, true) == -1, "asleep there is only play");
    // the sleep timer: soft at the end, once, and only while something plays
    {
        SleepTimer z;
        const ULONGLONG t0 = 5000000, min = 60000;
        ok(!z.over(t0) && z.voice(t0) == 1 && z.left(t0) == 0, "no timer, no end");
        z.set(30, true, t0);
        ok(z.left(t0) == 30 && z.left(t0 + min) == 29 && z.left(t0 + 29 * min + 1) == 1 && !z.over(t0 + 30 * min - 1) && z.over(t0 + 30 * min), "thirty minutes", z.left(t0));
        float before = 1;
        for (ULONGLONG t = t0; t <= t0 + 30 * min + 5000; t += 250) { const float v = z.voice(t); ok(v <= before && before - v < 0.02f && (v == 1) == (t <= t0 + 30 * min - SleepTimer::kFade), "the voice fades only at the end", double(t - t0), v); before = v; }
        ok(before == 0, "until it is silent");
        z.set(15, false, t0), ok(!z.counts() && !z.over(t0 + 99 * min) && z.voice(t0 + 99 * min) == 1, "set before play it waits");
        z.begin(t0 + 99 * min), ok(z.left(t0 + 99 * min) == 15, "and counts from play"), z.begin(t0 + 105 * min), ok(z.left(t0 + 105 * min) == 9, "the next surah does not start it again", z.left(t0 + 105 * min));
        z.set(SleepTimer::Off, true, t0), ok(!z.counts() && z.minutes == 0, "off"), z.set(SleepTimer::Surah, true, t0), ok(!z.counts() && z.voice(t0 + 500 * min) == 1, "after the surah: no clock");
        z.set(-9, true, t0), ok(z.minutes == 0, "nonsense is no timer"), z.set(99999, true, t0), ok(z.minutes == 600, "and nothing endless", z.minutes);
        r.choose(kFirstReciter, 18), r.sleepAfter(45), ok(r.sleep.minutes == 45 && !r.sleep.counts() && !r.on(), "choosing a timer does not start the recitation");
        r.stop(), ok(r.sleep.minutes == 0, "stopping by hand ends the timer too");
        r.sleepAfter(SleepTimer::Surah), r.choose(0, 18), r.update(0.03f, false), ok(r.sleep.minutes == 0, "a live channel has no last surah");
        r.place({kFirstReciter * 1000 + 18, 340}), ok(r.place().seconds == 340, "the place is kept"), r.place({5, -3}), ok(r.place().of == 0, "but no nonsense");
    }
    // the panel
    Choice c;
    Menu m(c);
    m.worlds = {{"desk", L"Rainy Desk", {weather::Calm, weather::Rain}, {L"Clear", L"Rain"}}};
    const float before = m.tall();
    m.quran = &r, r.choose(kFirstReciter, 18);
    int told = 0;
    m.changed = [&](Menu::What w) { told += w == Menu::Quran; };
    ok(m.tall() > before + 90, "the panel grows by one section");
    ok(m.press(L"Shuffle") && r.order.after == Order::Shuffle && m.press(L"In order") && r.order.after == Order::Next, "order by a click");
    ok(m.press(L"Next") && r.surah() == 19 && m.press(L"Previous") && r.surah() == 18 && told == 4, "next and previous in the panel", r.surah(), told);
    auto shows = [&](const wchar_t* t) { for (const auto& s : m.labels()) if (s == t) return true; return false; };
    ok(shows(L"Off"), "the timer is off at first"), r.sleepAfter(30), ok(shows(L"30 minutes, from when you press play"), "it says when it begins"), r.sleepAfter(SleepTimer::Surah), ok(shows(L"Stops after this surah"), "or after the surah"), r.sleepAfter(0);
    r.choose(0, 18);
    const auto l = m.labels();
    ok(std::find(l.begin(), l.end(), L"Shuffle") == l.end() && std::find(l.begin(), l.end(), L"Makkah live") != l.end(), "a live channel has no order");
    // several windows together can hide the desktop
    const RECT work{0, 0, 1920, 1030};
    ok(desktop::hides(work, {{0, 0, 960, 1030}, {960, 0, 1920, 1030}}), "two windows side by side");
    ok(desktop::hides(work, {{-8, -8, 961, 1038}, {962, 0, 1920, 515}, {962, 516, 1928, 1040}}), "three, with a thin line between them");
    ok(!desktop::hides(work, {{0, 0, 960, 1030}, {980, 0, 1920, 1030}}) && !desktop::hides(work, {{0, 0, 1920, 900}, {0, 0, 900, 1030}}) && !desktop::hides(work, {}), "but a gap is seen");
    // the cards on the tables of the worlds
    std::set<int> texts;
    for (double t = 1e9; t < 1e9 + 300 * 80; t += 60) {
        const auto a = notes::card(t, 0, 28, 5), b = notes::card(t, 1, 16, 5), a2 = notes::card(t + 60, 0, 28, 5), b2 = notes::card(t + 60, 1, 16, 5);
        ok(!(a.now != a2.now && b.now != b2.now), "one card after the other"), texts.insert(a.now);
        if (a.now != a2.now) ok(a2.before == a.now, "a card fades from what was there");
    }
    ok(texts.size() == 28, "every text comes", double(texts.size()), 28);
    // the board in the lab
    pcb::Screen s;
    ok(s.board.clean(), "no track touches another net");
    ok(s.board.nets.size() >= 50, "enough to do", double(s.board.nets.size()), 50);
    size_t most = 0;
    bool again = false;
    for (int i = 0; i < 60; i++) { s.skip(12); if (s.finished() < most) again = true; most = std::max(most, s.finished()); }
    ok(most == s.board.nets.size() && again, "the board gets finished and begun again", double(most), double(s.board.nets.size()));
    std::printf("player and board: %d sources, board with %zu nets\n", kSourceCount, s.board.nets.size());
}

int main() {
    cityTest(), choiceTest(), swarmTest(), crowdTest(), menuTest();
    sun(), weatherTest(), notesTest(), deskTest();
    recitation();
    std::printf("%d checks, %d failed\n", checked, failed);
    return failed ? 1 : 0;
}
