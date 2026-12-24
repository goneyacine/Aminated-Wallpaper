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

}  // namespace crowd
