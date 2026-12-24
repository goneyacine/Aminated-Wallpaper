// Checks everything that can be checked without a screen. Built and run by build.sh --test
#include "desk.h"
#include "notes.h"
#include "sky.h"
#include "weather.h"

#include <cstdio>
#include <set>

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

int main() {
    sun(), weatherTest(), notesTest(), deskTest();
    std::printf("%d checks, %d failed\n", checked, failed);
    return failed ? 1 : 0;
}
