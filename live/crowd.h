// People at the two holy mosques, seen from far away: how many are there, where they walk, and when they stand in rows.
// Everything follows the prayer times of the chosen city. Meters, x east, y north, from the middle of the map of each place.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <utility>
#include <vector>

namespace crowd {

inline float ease(float a, float b, float v) { v = std::clamp((v - a) / (b - a), 0.f, 1.f); return v * v * (3 - 2 * v); }
constexpr float kPi = 3.14159265f;

// Minutes from the adhan until the prayer begins, how long it takes, how many parts it has, and how many people come.
constexpr float kWait[5] = {20, 15, 15, 8, 15}, kLong[5] = {11, 10, 10, 8, 11}, kComing[5] = {0.80f, 0.76f, 0.80f, 1.00f, 0.96f};
constexpr int kParts[5] = {2, 4, 4, 3, 4};

struct State {
    float fill = 0.4f;    // how full the place is, 0 to 1
    bool rows = false;    // everyone stands in rows, or is walking to their place
    float praying = -1;   // seconds since the prayer began, or -1
    int prayer = 0;
};
// How tall everyone is at this moment of the prayer: standing 1, bowing, prostrating or sitting.
inline float pose(int prayer, float seconds) {
    const float all = kLong[prayer] * 60, part = (all - 50) / float(kParts[prayer]);
    if (seconds < 0 || seconds >= all) return 1;
    if (seconds > all - 50) return 1 - 0.48f * ease(all - 50, all - 48, seconds) * (1 - ease(all - 3, all, seconds));  // the last sitting
    const float t = std::fmod(seconds, part);
    auto between = [&](float from, float to, float v) { return ease(from, from + 1.6f, t) * (1 - ease(to, to + 1.6f, t)) * v; };  // soft changes
    const float bow = part - 46, down = part - 31, sit = part - 20, down2 = part - 14;
    float low = std::max(between(bow, bow + 9, 0.38f), 0.f);
    low = std::max(low, between(down, sit, 0.70f)), low = std::max(low, between(sit, down2, 0.48f)), low = std::max(low, between(down2, part - 3.2f, 0.70f));
    return 1 - low;
}
// `since`: minutes after each of the five adhans, from -720 to 720. `hour`: on the clock of the city. `steady`: seconds that always run.
inline State at(const std::array<float, 5>& since, float hour, bool friday, bool byHand, double steady) {
    State s;
    // without a prayer: quiet around noon, most people in the cool of the evening, never empty
    const float base = 0.30f + 0.17f * std::exp(-std::pow(std::remainder(hour - 21.5f, 24.f) / 3.4f, 2.f)) + 0.07f * std::exp(-std::pow(std::remainder(hour - 7.5f, 24.f) / 2.4f, 2.f)) - 0.05f * std::exp(-std::pow((hour - 13.5f) / 2.f, 2.f));
    s.fill = base;
    for (int i = 0; i < 5; i++) {
        const float m = since[size_t(i)], end = kWait[i] + kLong[i], come = ease(-55, kWait[i] - 2, m) * (1 - ease(end + 2, end + 75, m)), most = friday && i == 1 ? 1.f : kComing[i];
        s.fill = std::max(s.fill, base + (most - base) * come);
        if (m >= kWait[i] - 4 && m < end) s.rows = true, s.prayer = i;
        if (m >= kWait[i] && m < end) s.praying = byHand ? float(std::fmod(steady, double(kLong[i]) * 60)) : (m - kWait[i]) * 60;
    }
    return s;
}

struct Person { float x, y, z, tall, look, umbrella, phase, seen; };  // what the drawing needs. Must match place.hlsl

class Crowd {
public:
    std::vector<Person> out;   // everyone who can be drawn now
    virtual ~Crowd() = default;
    virtual void settle(const State& s) = 0;  // everybody is where they would be, at once
    virtual void walk(float dt, const State& s) = 0;
    void step(float dt, const State& s, float shade) {  // shade: how many open an umbrella, 0 to 1
        if (fresh_ || std::fabs(s.fill - before_.fill) > 0.08f || (s.rows != before_.rows && dt <= 0)) settle(s), fresh_ = false;
        before_ = s, time_ += dt, shade_ += (shade * (s.praying >= 0 ? 0 : 1) - shade_) * std::min(1.f, dt * 0.15f);
        walk(std::min(dt, 0.2f), s);
    }

protected:
    State before_;
    bool fresh_ = true;
    float time_ = 0, shade_ = 0;
    uint32_t seed_ = 77;
    float any() { seed_ = seed_ * 1664525u + 1013904223u; return float(seed_ >> 8) / 16777216.f; }
    static float mix(uint32_t n) { n = (n ^ 61) ^ (n >> 16), n *= 9, n ^= n >> 4, n *= 0x27d4eb2d, n ^= n >> 15; return float(n >> 8) / 16777216.f; }
    // In prayer everyone moves together, but each a heartbeat apart.
    float tall(const State& s, uint32_t n, bool placed) const { return placed && s.praying >= 0 ? pose(s.prayer, s.praying - 1.3f * mix(n * 7 + 3)) : 1; }
};

// Around the Kaaba: always with it on the left. For the prayer the circles become rows.
class Haram : public Crowd {
public:
    static constexpr int kMost = 7600;
    static constexpr float kX = 1.2f, kY = 0.7f, kEdge = 66;
    // The Kaaba with its base, and the Hijr. Nobody walks through them.
    static bool blocked(float x, float y) {
        const float dx = x - kX, dy = y - kY, a = 0.847f, b = 0.532f, p = dx * a + dy * b, q = -dx * b + dy * a;  // along the wall of the Hijr, and across it
        if (std::fabs(p) < 6.6f && std::fabs(q) < 7.4f) return true;
        const float hx = x + 4.2f, hy = y - 9.6f;
        return hx * hx + hy * hy < 7.6f * 7.6f;
    }
    static float inner(float a) {  // how close one can come from this side
        float r = 9;
        while (r < 24 && blocked(kX + r * std::cos(a), kY + r * std::sin(a))) r += 0.25f;
        return r + 0.4f;
    }
    void settle(const State& s) override {
        all_.clear();
        const int n = int(s.fill * kMost);
        for (int i = 0; i < n; i++) all_.push_back(someone());
        if (s.rows) { line(); for (One& o : all_) if (o.mode == Row) o.a = o.toA, o.r = o.toR, o.placed = true; }
        lined_ = s.rows;
    }
    void walk(float dt, const State& s) override {
        if (near_.empty()) {
            std::array<float, 360> wall{};
            for (int i = 0; i < 360; i++) wall[size_t(i)] = inner(float(i) * kPi / 180);
            for (int i = 0; i < 360; i++) {  // everyone sees the Hijr coming and begins to curve around it early
                float n = wall[size_t(i)];
                for (int k = -70; k <= 70; k++) n = std::max(n, wall[size_t((i + k + 360) % 360)] - 0.75f * 14 * std::fabs(float(k)) * kPi / 180);
                near_.push_back(n);
            }
        }
        if (s.rows && !lined_) line(), lined_ = true;
        if (!s.rows && lined_) { lined_ = false; for (One& o : all_) if (o.mode == Row) o.mode = any() < 0.80f ? Round : Leaving, o.placed = false; }
        // people come and go through the galleries, a few at a time
        const int want = int(s.fill * kMost), here = int(all_.size()) - leaving_;
        const float rate = dt * std::min(60.f, 2 + 0.06f * std::fabs(float(want - here)));
        for (flow_ += rate; flow_ >= 1; flow_--) {
            if (want > here) { One o = someone(); o.r = kEdge, o.mode = lined_ ? Row : Round, o.placed = false; if (lined_) o.toA = o.a, o.toR = 46 + 14 * any(); all_.push_back(o); }
            else if (!all_.empty() && !lined_) { One& o = all_[size_t(any() * float(all_.size())) % all_.size()]; if (o.mode != Leaving) o.mode = Leaving; }
        }
        out.clear(), leaving_ = 0;
        for (size_t i = 0; i < all_.size(); i++) {
            One& o = all_[i];
            if (o.mode == Round) {
                const float close = nearest(o.a);
                const float thick = s.fill * std::exp(-(o.r - 9) / 16), speed = o.speed * (1 - 0.55f * std::min(1.f, thick * 1.15f));  // slower where it is crowded
                o.r += std::clamp((std::max(o.want + 0.8f * std::sin(time_ * 0.11f + o.id * 2.1f), close + 0.9f * mix(o.id)) - o.r) * std::min(1.f, dt * 0.20f), -1.1f * dt, 1.1f * dt), o.r = std::max(o.r, close);  // at walking pace
                o.a += speed * dt / o.r;
            } else if (o.mode == Still) {
            } else if (o.mode == Row) {
                if (!o.placed) {
                    const float da = std::remainder(o.toA - o.a, 2 * kPi), dr = o.toR - o.r, way = std::sqrt(da * da * o.r * o.r + dr * dr), go = 1.35f * dt;
                    if (way <= go) o.a = o.toA, o.r = o.toR, o.placed = true;
                    else o.a += da * go / way, o.r += dr * go / way;
                    if (blocked(kX + o.r * std::cos(o.a), kY + o.r * std::sin(o.a))) o.r += 2 * go;
                }
            } else {
                o.r += 1.25f * dt, o.a += 0.35f * dt / o.r, leaving_++;
                if (o.r > kEdge) { o = all_.back(), all_.pop_back(), i--; continue; }
            }
            if (o.a > kPi) o.a -= 2 * kPi;
            const bool moving = o.mode != Still && !(o.mode == Row && o.placed);
            out.push_back({kX + o.r * std::cos(o.a), kY + o.r * std::sin(o.a), 0, (o.mode == Still && s.praying < 0 ? 0.60f : tall(s, o.id, o.mode == Row && o.placed)), mix(o.id * 13 + 5), mix(o.id * 31 + 11) < shade_ && moving ? 1.f : 0.f, moving ? time_ * 5.2f + float(o.id) : 0, ease(kEdge, kEdge - 5, o.r)});
        }
    }

private:
    enum Mode { Round, Row, Still, Leaving };
    struct One { float a, r, want, speed, toA, toR; uint32_t id; Mode mode; bool placed; };
    std::vector<One> all_;
    std::vector<float> near_;
    int leaving_ = 0;
    uint32_t next_ = 1;
    float flow_ = 0;
    bool lined_ = false;

    float nearest(float a) const {  // between two degrees
        const float d = std::fmod(a * 180 / kPi + 720, 360.f), part = d - std::floor(d);
        return near_[size_t(d) % 360] * (1 - part) + near_[(size_t(d) + 1) % 360] * part;
    }
    One someone() {
        One o{};
        o.id = next_++, o.a = (any() * 2 - 1) * kPi, o.want = 9.6f + 39 * std::pow(any(), 1.45f), o.speed = 0.75f + 0.45f * any();
        o.r = std::max(o.want, inner(o.a)), o.mode = any() < 0.07f ? Still : Round;
        if (o.mode == Still) o.r = 47 + 15 * any();
        return o;
    }
    // Circles around the Kaaba, filled from the inside. Everyone takes the nearest free place, so that nobody has to cross the crowd.
    void line() {
        std::vector<One*> who;
        for (One& o : all_) if (o.mode != Leaving) who.push_back(&o);
        std::sort(who.begin(), who.end(), [](const One* a, const One* b) { return a->r < b->r; });
        size_t next = 0;
        for (float r = 10.4f; r < kEdge - 2 && next < who.size(); r += 1.28f) {
            std::vector<float> places;
            const int n = int(2 * kPi * r / 0.66f);
            for (int i = 0; i < n; i++) { const float a = (float(i) / float(n) * 2 - 1) * kPi; if (!blocked(kX + r * std::cos(a), kY + r * std::sin(a))) places.push_back(a); }
            const size_t take = std::min(places.size(), who.size() - next);
            std::vector<One*> row(who.begin() + long(next), who.begin() + long(next + take));
            std::sort(row.begin(), row.end(), [](const One* a, const One* b) { return a->a < b->a; });
            for (size_t i = 0; i < take; i++) row[i]->toA = places[take == places.size() ? i : i * places.size() / take], row[i]->toR = r, row[i]->mode = Row, row[i]->placed = false;
            next += take;
        }
    }
};

// The courts south of the Prophet's Mosque: people cross them, stream to the gates before a prayer and out again after it.
// During the prayer rows stand in the courts beside the old hall and on the roof, facing south.
class Nabawi : public Crowd {
public:
    static constexpr int kMost = 1500, kRoof = 2600;
    static constexpr float kGates[7][2] = {{-75, 4}, {-130, -6}, {-172, 3}, {75, 3}, {118, -5}, {165, 2}, {49, -20}};
    static bool blocked(float x, float y) { return (x > -51 && x < 47.5f && y > -54.5f) || y > 5; }  // the old hall, and the mosque behind the courts
    void settle(const State& s) override {
        all_.clear();
        const int n = int(s.fill * kMost);
        for (int i = 0; i < n; i++) { One o = someone(); for (int k = 0; k < 8; k++) { o.x = -190 + 380 * any(), o.y = -112 + 116 * any(); if (!blocked(o.x, o.y)) break; } if (blocked(o.x, o.y)) o.y = -80; aim(o, s); all_.push_back(o); }
        roof_ = s.rows ? s.fill : 0;
        if (s.rows) { line(); for (One& o : all_) if (o.mode == Row) o.x = o.tx, o.y = o.ty, o.placed = true; }
        lined_ = s.rows, was_ = s.fill;
    }
    void walk(float dt, const State& s) override {
        tide_ += ((dt > 0 ? (s.fill - was_) / dt * 900 : 0) - tide_) * std::min(1.f, dt * 0.05f), was_ = s.fill;  // coming (above 0) or going
        if (s.rows && !lined_) line(), lined_ = true;
        if (!s.rows && lined_) { lined_ = false; for (One& o : all_) if (o.mode == Row) o.placed = false, o.mode = Walk, edge(o); }
        roof_ += ((s.rows ? s.fill : 0) - roof_) * std::min(1.f, dt / 40);
        const int want = int(s.fill * kMost * (s.praying >= 0 ? 0.75f : 1));
        for (flow_ += dt * std::min(40.f, 1.5f + 0.05f * std::fabs(float(want - int(all_.size())))); flow_ >= 1; flow_--)
            if (want > int(all_.size())) { One o = someone(); const bool in = any() < 0.5f + std::clamp(tide_, -0.45f, 0.45f); if (in) start(o), gate(o); else { const auto& g = kGates[size_t(any() * 6.99f)]; o.x = g[0], o.y = g[1] - 2, edge(o); } all_.push_back(o); }
        out.clear();
        for (size_t i = 0; i < all_.size(); i++) {
            One& o = all_[i];
            if (!o.placed) {
                const auto [gx, gy] = next(o);
                const float dx = gx - o.x, dy = gy - o.y, way = std::sqrt(dx * dx + dy * dy), go = o.speed * dt;
                if (way <= std::max(go, 0.05f)) {
                    o.x = gx, o.y = gy;
                    if (gx != o.tx || gy != o.ty) {}  // a corner of the old hall: on from here
                    else if (o.mode == Row) o.placed = true;
                    else if (o.mode == Stroll && int(all_.size()) <= want + 20) aim(o, s);
                    else { o = all_.back(), all_.pop_back(), i--; continue; }  // through the gate, or out of view
                } else {
                    const float sway = 0.22f * std::sin(time_ * 0.4f + float(o.id)) * ease(1, 9, way) * (free(o.x, o.y, gx, gy, 3) ? 1.f : 0.f);
                    o.x += (dx - dy * sway) * go / way, o.y += (dy + dx * sway) * go / way;
                }
            }
            const float edges = std::min({ease(-116, -110, o.y), ease(230, 215, std::fabs(o.x)), o.mode == Row ? 1.f : ease(5.5f, 1.5f, o.y)});
            out.push_back({o.x, o.y, 0, tall(s, o.id, o.mode == Row && o.placed), 0.62f * mix(o.id * 13 + 5) + 0.30f, mix(o.id * 31 + 11) < shade_ && !o.placed ? 1.f : 0.f, o.placed ? 0 : time_ * 5.4f + float(o.id), edges});
        }
        if (roof_ > 0.02f) for (int i = 0; i < kRoof; i++) {  // rows on the roof, between the sliding domes
            const uint32_t id = uint32_t(i) + 90000;
            if (mix(id * 3) > roof_) continue;
            const float x = (i % 2 ? 1.f : -1.f) * (66 + 0.80f * float(i / 2 % 146)), y = 14 + 1.4f * float(i / 292);
            out.push_back({x, y, 12.75f, tall(s, id, true), 0.62f * mix(id * 13 + 5) + 0.30f, 0, 0, ease(0.02f, 0.3f, roof_)});
        }
    }

private:
    enum Mode { Walk, Stroll, Row };
    struct One { float x, y, tx, ty, speed; uint32_t id; Mode mode; bool placed; };
    std::vector<One> all_;
    uint32_t next_ = 1;
    float flow_ = 0, roof_ = 0, tide_ = 0, was_ = 0.4f;
    bool lined_ = false;

    // Is the straight way free, or does the old hall stand in between? With some meters of distance to its walls.
    static bool free(float x0, float y0, float x1, float y1, float away) {
        const float lo[2] = {-51 - away, -54.5f - away}, hi[2] = {47.5f + away, 60}, p[2] = {x0, y0}, d[2] = {x1 - x0, y1 - y0};
        float in = 0, out_ = 1;
        for (int i = 0; i < 2; i++) {
            if (std::fabs(d[i]) < 1e-5f) { if (p[i] <= lo[i] || p[i] >= hi[i]) return true; continue; }
            float a = (lo[i] - p[i]) / d[i], b = (hi[i] - p[i]) / d[i];
            if (a > b) std::swap(a, b);
            in = std::max(in, a), out_ = std::min(out_, b);
        }
        return in >= out_;
    }
    // Where to go now: straight to the goal, or first to the right corner of the hall.
    static std::array<float, 2> next(const One& o) {
        if (free(o.x, o.y, o.tx, o.ty, 0.3f)) return {o.tx, o.ty};
        const float side = o.y > -57 ? o.x : o.tx;  // out of the side court first, or toward the court of the goal
        return {side > 0 ? 50.f : -53.5f, -57.5f};
    }

    One someone() { One o{}; o.id = next_++, o.speed = 0.85f + 0.6f * any(); return o; }
    void start(One& o) { const float k = any(); if (k < 0.55f) o.x = -190 + 380 * any(), o.y = -114; else o.x = k < 0.78f ? -222.f : 222.f, o.y = -105 + 100 * any(); }
    void edge(One& o) { One e = o; start(e), o.tx = e.x, o.ty = e.y, o.mode = Walk; }
    void gate(One& o) { size_t best = 0; float least = 1e9f; for (size_t i = 0; i < 7; i++) { const float d = std::fabs(kGates[i][0] - o.x) * (0.6f + 0.8f * any()); if (d < least) least = d, best = i; } o.tx = kGates[best][0] + (best < 6 ? 5 * (any() - 0.5f) : 0), o.ty = kGates[best][1], o.mode = Walk; }
    void aim(One& o, const State&) {  // a slow walk to some place in the courts, or on to a gate or the street
        const float k = any();
        if (k < 0.55f) { o.mode = Stroll; for (int i = 0; i < 8; i++) { o.tx = std::clamp(o.x + 120 * (any() - 0.5f), -188.f, 188.f), o.ty = -108 + 108 * any(); if (!blocked(o.tx, o.ty) && !(std::fabs(o.tx) < 62 && o.ty > -57)) return; } o.ty = -84; }
        else if (k < 0.78f + 0.2f * std::clamp(tide_, -1.f, 1.f)) gate(o);
        else edge(o);
    }
    void line() {
        std::vector<One*> who;
        for (One& o : all_) who.push_back(&o);
        size_t next = 0;
        for (float y = -2; y > -44 && next < who.size(); y -= 1.35f)
            for (float x = 58; x < 188 && next < who.size(); x += 0.72f)
                for (float side : {1.f, -1.f}) if (next < who.size()) { One& o = *who[next++]; o.tx = side * x, o.ty = y, o.mode = Row, o.placed = false; }
    }
};

// Al-Aqsa: between the gates, up and down the real stairs to the Dome of the Rock, and in rows in front of the Qibli mosque.
class Aqsa : public Crowd {
public:
    static constexpr int kMost = 1700, kRows = 6600;
    static constexpr float kUp = 4.2f;  // the platform of the Rock above the esplanade
    using P2 = std::array<float, 2>;
    static constexpr P2 kTop[4] = {{69, -48}, {66, 104}, {-64, 88}, {-50, -58}};  // where people stroll on the platform
    // The platform as it is on the map, in convex pieces: it has recesses in the west and the south-east, where the stairs come down.
    static const std::vector<std::vector<P2>>& platform() {
        static const std::vector<std::vector<P2>> all{{{53.1f, -65}, {74, -60.3f}, {69.8f, 113}, {53.1f, 110.9f}}, {{53.2f, 110.9f}, {-43, 98.8f}, {-43, -69.6f}, {10.7f, -60.3f}, {53.2f, -52.6f}}, {{-43, -68}, {-43, -17.4f}, {-63.8f, -21}, {-58.2f, -51}, {-53.6f, -66.2f}}, {{-43, -2.5f}, {-43, 80}, {-68.6f, 78.9f}, {-82, 77.3f}, {-84.2f, 74.7f}, {-66.7f, -7.5f}}, {{-43, 78}, {-43, 98.8f}, {-70.8f, 95.4f}, {-68.8f, 78.3f}}};
        return all;
    }
    static bool onPlatform(float x, float y, float more) { for (const auto& q : platform()) if (in(q.data(), int(q.size()), x, y, more)) return true; return false; }
    static constexpr P2 kCourt[6] = {{151, 244}, {201, -209}, {-72, -256}, {-90, -153}, {-126, 47}, {-155, 212}};  // everything inside the walls
    static constexpr P2 kRock{-9.9f, 2.0f};
    static constexpr float kStairs[8][4] = {{46.8f, -53.2f, 0.17f, -0.985f}, {3.7f, -60.4f, 0.17f, -0.985f}, {-54.8f, -60.8f, -0.985f, -0.17f}, {-45.4f, -10.3f, -0.985f, -0.17f}, {-68.4f, 86.9f, -0.985f, -0.17f}, {-19.8f, 102.5f, -0.12f, 0.99f}, {23.0f, 107.8f, -0.12f, 0.99f}, {71.1f, 12.8f, 1, 0.02f}};  // upper end, and the way down
    static constexpr P2 kGates[10] = {{-90, -82}, {-102, 0}, {-108, 30}, {-115, 62}, {-146, 202}, {0, 224}, {62, 230}, {140, 238}, {-77, -183}, {11.9f, -148.5f}};  // the last one: the doors of the Qibli mosque
    static P2 hall(float u, float v) { return {13.95f + 0.9859f * u - 0.1676f * v, -160.75f + 0.1676f * u + 0.9859f * v}; }  // along its front, and away from it to the north
    static bool in(const P2* q, int n, float x, float y, float more = 0) {  // inside a convex outline, made larger by `more`
        float turn = 0;
        for (int i = 0; i < n; i++) turn += q[i][0] * q[(i + 1) % n][1] - q[(i + 1) % n][0] * q[i][1];
        for (int i = 0; i < n; i++) {
            const P2 &a = q[i], &b = q[(i + 1) % n];
            const float dx = b[0] - a[0], dy = b[1] - a[1], l = std::sqrt(dx * dx + dy * dy), side = (dx * (y - a[1]) - dy * (x - a[0])) / l * (turn > 0 ? 1.f : -1.f);
            if (side < -more) return false;
        }
        return true;
    }
    static const std::array<P2, 4>& mosque() { static const std::array<P2, 4> q{hall(30, 8), hall(-30, 8), hall(-30, -92), hall(30, -92)}; return q; }
    static bool blocked(float x, float y, bool up) {
        if (up) return !in(kTop, 4, x, y) || std::hypot(x - kRock[0], y - kRock[1]) < 30.5f || (x < -40 && y > -20 && y < 0);
        return !in(kCourt, 6, x, y) || onPlatform(x, y, 1) || in(mosque().data(), 4, x, y, 0.2f);
    }
    void settle(const State& s) override {
        all_.clear();
        for (int i = 0, n = int(s.fill * kMost); i < n; i++) { One o = someone(); o.up = o.to = any() < 0.4f; const P2 p = place(o.up); o.x = p[0], o.y = p[1]; aim(o); all_.push_back(o); }
        rows_ = s.rows ? s.fill : 0, lined_ = false;
        if (s.rows) { line(); for (One& o : all_) if (o.mode == Row) o.x = o.tx, o.y = o.ty, o.up = false, o.stair = -1, o.placed = true; }
        was_ = s.fill;
    }
    void walk(float dt, const State& s) override {
        tide_ += ((dt > 0 ? (s.fill - was_) / dt * 900 : 0) - tide_) * std::min(1.f, dt * 0.05f), was_ = s.fill;
        if (s.rows && !lined_) line();
        if (!s.rows && lined_) { lined_ = false; for (One& o : all_) if (o.mode == Row) o.placed = false, aim(o); }
        rows_ += ((s.rows ? s.fill : 0) - rows_) * std::min(1.f, dt / 45);
        const int want = int(s.fill * kMost);
        for (flow_ += dt * std::min(30.f, 1.2f + 0.05f * std::fabs(float(want - int(all_.size())))); flow_ >= 1; flow_--)
            if (want > int(all_.size())) { One o = someone(); const P2& g = kGates[size_t(any() * 9.99f)]; o.x = g[0] + 2 * any() - 1, o.y = g[1] + 2 * any() - 1; aim(o); if (s.rows && lined_) o.mode = Leave, leave(o); all_.push_back(o); }
        out.clear();
        for (size_t i = 0; i < all_.size(); i++) {
            One& o = all_[i];
            float z = o.up ? kUp : 0;
            if (!o.placed) {
                const P2 goal = next(o);
                const float dx = goal[0] - o.x, dy = goal[1] - o.y, way = std::sqrt(dx * dx + dy * dy), go = o.speed * dt * (o.stair >= 0 ? 0.6f : 1);
                if (way <= std::max(go, 0.06f)) {
                    o.x = goal[0], o.y = goal[1], o.sure = false;
                    if (o.stair >= 0) o.up = !o.up, o.stair = -1;                                     // arrived at the other end of the stairs
                    else if (o.up != o.to && there(o, end(o.via, o.up))) o.stair = o.via;             // now up, or down
                    else if (goal[0] == o.tx && goal[1] == o.ty && o.up == o.to) {
                        if (o.mode == Row) o.placed = true;
                        else if (o.mode == Stroll && int(all_.size()) <= want + 15) aim(o);
                        else { if (&o != &all_.back()) o = all_.back(); all_.pop_back(), i--; continue; }  // out through the gate
                    }
                } else o.x += dx * go / way, o.y += dy * go / way;
                if (o.stair >= 0) { const P2 a = end(o.stair, true), b = end(o.stair, false); z = kUp * std::clamp(std::hypot(o.x - b[0], o.y - b[1]) / std::hypot(a[0] - b[0], a[1] - b[1]), 0.f, 1.f); }
                else z = o.up ? kUp : 0;
            }
            out.push_back({o.x, o.y, z, tall(s, o.id, o.mode == Row && o.placed), 0.62f * mix(o.id * 13 + 5) + 0.30f, mix(o.id * 31 + 11) < shade_ && !o.placed ? 1.f : 0.f, o.placed ? 0 : time_ * 5.4f + float(o.id), 1});
        }
        if (rows_ > 0.02f) for (int i = int(all_.size()); i < kRows; i++) {  // the rows fill up from the front
            const float k = float(i) / kRows;
            if (k > rows_) break;
            const P2 p = slot(i);
            const uint32_t id = uint32_t(i) + 90000;
            out.push_back({p[0], p[1], 0, tall(s, id, true), 0.62f * mix(id * 13 + 5) + 0.30f, 0, 0, ease(rows_, rows_ - 0.05f, k)});
        }
    }
    // The places in the rows, from the first row to the last, each row from its middle outward.
    static P2 slot(int i) {
        constexpr int wide = 150;
        const int row = i / wide, n = i % wide;
        const P2 p = hall((n % 2 ? 1.f : -1.f) * (0.36f + 0.72f * float(n / 2)), 12 + 1.4f * float(row));
        return p;
    }

private:
    enum Mode { Leave, Stroll, Row };
    struct One { float x, y, tx, ty, speed; uint32_t id; Mode mode; bool up, to, placed; int via, stair; P2 way; bool sure; };  // way: where to go first
    std::vector<One> all_;
    uint32_t next_ = 1;
    float flow_ = 0, rows_ = 0, tide_ = 0, was_ = 0.4f;
    bool lined_ = false;

    static P2 end(int s, bool top) { const float* k = kStairs[s]; const float d = top ? -2.f : 10.5f; return {k[0] + k[2] * d, k[1] + k[3] * d}; }
    static bool there(const One& o, const P2& p) { return std::fabs(o.x - p[0]) + std::fabs(o.y - p[1]) < 0.3f; }
    One someone() { One o{}; o.id = next_++, o.speed = 0.85f + 0.55f * any(), o.stair = -1; return o; }
    P2 place(bool up) { for (int i = 0; i < 60; i++) { const float x = up ? -66 + 138 * any() : -150 + 345 * any(), y = up ? -62 + 172 * any() : -205 + 440 * any(); if (!blocked(x, y, up) && (up || x < 110 || any() < 0.3f)) return {x, y}; } return up ? P2{40, 40} : P2{0, -110}; }
    void toward(One& o, const P2& p, bool up) {
        o.tx = p[0], o.ty = p[1], o.to = up, o.placed = o.sure = false;
        float best = 1e9f;
        for (int i = 0; i < 8; i++) { const P2 a = end(i, o.up), b = end(i, up); const float d = (std::hypot(a[0] - o.x, a[1] - o.y) + std::hypot(b[0] - p[0], b[1] - p[1])) * (1 + 0.25f * any()); if (d < best) best = d, o.via = i; }
    }
    void leave(One& o) { size_t g = 0; float best = 1e9f; for (size_t i = 0; i < 10; i++) { const float d = std::hypot(kGates[i][0] - o.x, kGates[i][1] - o.y) * (0.5f + any()); if (d < best) best = d, g = i; } o.mode = Leave, toward(o, kGates[g], false); }
    void aim(One& o) { if (any() < 0.80f - 0.2f * std::clamp(-tide_, 0.f, 1.f)) { o.mode = Stroll; const bool up = any() < 0.42f; toward(o, place(up), up); } else leave(o); }
    // The ways around the buildings: straight where it is free, otherwise the shortest way from corner to corner.
    struct Ways {
        std::vector<std::vector<P2>> blocks;  // convex, one meter or more away from every corner
        std::vector<P2> corners;
        std::vector<float> far_;              // between any two corners, on foot
        static bool cuts(const std::vector<P2>& q, const P2& a, const P2& b) {
            float turn = 0, in_ = 0, out_ = 1;
            const size_t n = q.size();
            for (size_t i = 0; i < n; i++) turn += q[i][0] * q[(i + 1) % n][1] - q[(i + 1) % n][0] * q[i][1];
            for (size_t i = 0; i < n; i++) {
                const P2 &p = q[i], &r = q[(i + 1) % n];
                const float dx = (r[0] - p[0]) * (turn > 0 ? 1.f : -1.f), dy = (r[1] - p[1]) * (turn > 0 ? 1.f : -1.f), sa = dx * (a[1] - p[1]) - dy * (a[0] - p[0]), sb = dx * (b[1] - p[1]) - dy * (b[0] - p[0]);
                if (sa <= 0 && sb <= 0) return false;
                if (sa < 0) in_ = std::max(in_, sa / (sa - sb)); else if (sb < 0) out_ = std::min(out_, sa / (sa - sb));
            }
            return in_ < out_ - 1e-5f;
        }
        bool free(const P2& a, const P2& b) const { for (const auto& q : blocks) if (cuts(q, a, b)) return false; return true; }
        void ready() {
            const size_t n = corners.size();
            far_.assign(n * n, 1e9f);
            for (size_t i = 0; i < n; i++) for (size_t j = 0; j < n; j++) if (i == j || free(corners[i], corners[j])) far_[i * n + j] = std::hypot(corners[i][0] - corners[j][0], corners[i][1] - corners[j][1]);
            for (size_t k = 0; k < n; k++) for (size_t i = 0; i < n; i++) for (size_t j = 0; j < n; j++) far_[i * n + j] = std::min(far_[i * n + j], far_[i * n + k] + far_[k * n + j]);
        }
        P2 first(const P2& a, const P2& b) const {
            if (free(a, b)) return b;
            const size_t n = corners.size();
            float to[32], best = 1e9f;
            P2 way = b;
            for (size_t j = 0; j < n; j++) to[j] = free(corners[j], b) ? std::hypot(corners[j][0] - b[0], corners[j][1] - b[1]) : 1e9f;
            for (size_t i = 0; i < n; i++) {
                const float d = std::hypot(corners[i][0] - a[0], corners[i][1] - a[1]);
                if (d < 0.2f || !free(a, corners[i])) continue;
                for (size_t j = 0; j < n; j++) if (d + far_[i * n + j] + to[j] < best) best = d + far_[i * n + j] + to[j], way = corners[i];
            }
            return way;
        }
    };
    static const Ways& ways(bool up) {
        static const std::array<Ways, 2> all = [] {
            std::array<Ways, 2> w;
            auto add = [](Ways& to, std::vector<P2> q, float away) {
                P2 m{0, 0};
                for (const P2& p : q) m[0] += p[0] / float(q.size()), m[1] += p[1] / float(q.size());
                for (const P2& p : q) { const float l = std::hypot(p[0] - m[0], p[1] - m[1]); to.corners.push_back({p[0] + (p[0] - m[0]) / l * away, p[1] + (p[1] - m[1]) / l * away}); }
                to.blocks.push_back(std::move(q));
            };
            for (const auto& q : platform()) add(w[0], q, 3.5f);
            add(w[0], {mosque().begin(), mosque().end()}, 3);
            std::vector<P2> rock;
            for (int i = 0; i < 8; i++) rock.push_back({kRock[0] + 29.5f * std::cos(float(i) * kPi / 4), kRock[1] + 29.5f * std::sin(float(i) * kPi / 4)});
            add(w[1], rock, 1.5f), add(w[1], {{-43.2f, -17.8f}, {-46.2f, -2.6f}, {-67, -6}, {-64, -22}}, 1.5f);
            add(w[1], {{-31.5f, 100.5f}, {-31.2f, 96}, {-25.1f, 96.7f}, {-25.7f, 101.2f}}, 1.2f), add(w[1], {{10.5f, 105.8f}, {10.9f, 102.2f}, {18.8f, 103.2f}, {18.2f, 106.8f}}, 1.2f);  // two small cuts in the northern edge
            // a corner is of use only where one can stand
            std::erase_if(w[0].corners, [](const P2& c) { return !in(kCourt, 6, c[0], c[1]) || onPlatform(c[0], c[1], 0.8f) || in(mosque().data(), 4, c[0], c[1], 0.8f); });
            std::erase_if(w[1].corners, [](const P2& c) { return !onPlatform(c[0], c[1], -0.5f); });
            w[0].ready(), w[1].ready();
            return w;
        }();
        return all[up ? 1 : 0];
    }
    P2 next(One& o) const {
        if (o.stair >= 0) return end(o.stair, !o.up);
        if (!o.sure) o.way = ways(o.up).first({o.x, o.y}, o.up == o.to ? P2{o.tx, o.ty} : end(o.via, o.up)), o.sure = true;
        return o.way;
    }
    void line() {  // those who are here take the first places
        lined_ = true;
        int n = 0;
        for (One& o : all_) if (o.stair < 0) o.mode = Row, toward(o, slot(n++), false);
    }
};

}  // namespace crowd
