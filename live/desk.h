// The things on the desk that can be moved by hand: where they are, what stops them, what they push and carry.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace desk {

struct V2 { float x = 0, y = 0; };
inline V2 operator+(V2 a, V2 b) { return {a.x + b.x, a.y + b.y}; }
inline V2 operator-(V2 a, V2 b) { return {a.x - b.x, a.y - b.y}; }
inline V2 operator*(V2 a, float s) { return {a.x * s, a.y * s}; }
inline float dot(V2 a, V2 b) { return a.x * b.x + a.y * b.y; }
inline float length(V2 a) { return std::sqrt(dot(a, a)); }

// How high the fixed things reach above the desk, seen from above. Values of kNever and more: the mushaf and its free space.
struct Ground {
    float x0 = 0, y0 = 0, cell = 0.005f;
    int w = 0, h = 0;
    std::vector<float> high;
    static constexpr float kNever = 9;
    float at(V2 p) const {
        const int i = int(std::floor((p.x - x0) / cell)), k = int(std::floor((p.y - y0) / cell));
        return i < 0 || k < 0 || i >= w || k >= h ? kNever : high[size_t(k) * size_t(w) + size_t(i)];
    }
};

struct Thing {
    V2 half;            // half of its size on the desk
    float turn = 0;     // how it lies, in radians
    float tall = 0;     // height
    bool climbs = false;  // small enough to lie on papers, notebooks and other flat things
    V2 home, at, speed;
    float rest = 0;     // height of what it lies on
    float homeRest = 0; // the same at its first place
    float lift = 0;     // raised a little while it is held
    float seen = 1;     // fades while it goes home by itself
    int goingHome = 0;  // 0 no, 1 fading out, 2 fading in
};

class Desk {
public:
    static constexpr float kStep = 0.028f;  // a flat thing may lie over anything lower than this
    Ground ground;
    std::vector<Thing> things;
    int held = -1;
    bool changed = false;  // something came to rest at a new place: save it

    // May this thing be here, as far as the fixed things and the edges are concerned?
    bool free(const Thing& t, V2 at) const {
        bool ok = true;
        around(t, at, [&](V2 p) { ok = ok && ground.at(p) < (t.climbs || t.tall > 0.03f ? kStep : 0.012f) + allowance(t); });
        return ok;
    }
    void grab(int i, V2 hand) { held = i, grip_ = things[size_t(i)].at - hand, hand_ = hand; }
    void move(V2 hand) { hand_ = hand; }
    void drop() { held = -1; }
    void tidy() { for (Thing& t : things) if (length(t.at - t.home) > 0.001f && !t.goingHome) t.goingHome = 1; held = -1; }
    // Puts a remembered place back, unless nothing can stand there any more.
    bool restore(int i, V2 at) {
        Thing& t = things[size_t(i)];
        if (!std::isfinite(at.x) || !std::isfinite(at.y) || !free(t, at)) return false;
        t.at = at;
        return true;
    }
    // After all places are restored: whatever lies inside another thing goes home.
    void settle() {
        for (size_t i = 0; i < things.size(); i++)
            for (size_t k = 0; k < i; k++) {
                V2 push;
                const bool stacked = things[i].climbs || things[k].climbs;
                if (!stacked && overlap(things[i], things[i].at, things[k], push) && length(push) > 0.002f) for (Thing& t : things) t.at = t.home;
            }
        for (Thing& t : things) t.rest = support(t);
    }

    void step(float dt) {
        dt = std::min(dt, 0.05f);
        bool moving = false;
        for (size_t i = 0; i < things.size(); i++) {
            Thing& t = things[i];
            if (t.goingHome) {  // it does not slide over the desk, or it might cross the mushaf
                t.seen = std::clamp(t.seen + (t.goingHome == 1 ? -dt : dt) * 3, 0.f, 1.f);
                if (t.goingHome == 1 && t.seen <= 0) t.at = t.home, t.speed = {}, t.goingHome = 2;
                else if (t.goingHome == 2 && t.seen >= 1) t.goingHome = 0, changed = true;
                t.rest = support(t);
                continue;
            }
            const bool mine = int(i) == held;
            if (mine) t.speed = (hand_ + grip_ - t.at) * std::min(16.f, 1 / dt);
            else t.speed = t.speed * std::exp(-dt * 7);  // felt-soft gliding after letting go
            const float v = length(t.speed);
            if (v > 3) t.speed = t.speed * (3 / v);
            if (!mine && v < 0.004f) t.speed = {};
            else if (v > 0) slide(int(i), t.speed * dt, 0), moving = true;
            const float want = support(t);
            t.rest += (want - t.rest) * std::min(1.f, dt * 18);
            t.lift += ((mine ? 0.007f : 0.f) - t.lift) * std::min(1.f, dt * 14);
        }
        if (moving) moved_ = true;
        else if (moved_ && held < 0) moved_ = false, changed = true;
    }

    // Height of whatever is right under this thing.
    float support(const Thing& t) const {
        float h = 0;
        around(t, t.at, [&](V2 p) { const float g = ground.at(p); if (g < kStep) h = std::max(h, g); });
        if (length(t.at - t.home) < 0.002f) h = t.homeRest;
        if (t.climbs) for (const Thing& o : things) if (&o != &t && !o.climbs && o.tall < 0.02f && inside(o, t.at)) h = std::max(h, o.rest + o.tall);
        return h;
    }

private:
    V2 hand_, grip_;
    bool moved_ = false;

    // At their first place some things already touch papers or the like. What was fine there stays fine.
    float allowance(const Thing& t) const { return t.homeRest; }

    template <class F> static void around(const Thing& t, V2 at, F&& f) {
        const float c = std::cos(t.turn), s = std::sin(t.turn);
        for (int i = -2; i <= 2; i++)
            for (int k = -2; k <= 2; k++) {
                const V2 q{t.half.x * float(i) / 2, t.half.y * float(k) / 2};
                f(V2{at.x + q.x * c - q.y * s, at.y + q.x * s + q.y * c});
            }
    }
    static bool inside(const Thing& o, V2 p) {
        const V2 d = p - o.at;
        const float c = std::cos(o.turn), s = std::sin(o.turn);
        return std::fabs(d.x * c + d.y * s) < o.half.x && std::fabs(d.y * c - d.x * s) < o.half.y;
    }
    // Two turned rectangles. `push` moves the second one out of the first by the shortest way.
    static bool overlap(const Thing& a, V2 at, const Thing& b, V2& push) {
        float best = 1e9f;
        const V2 d = b.at - at;
        for (int k = 0; k < 4; k++) {
            const float turn = (k < 2 ? a.turn : b.turn) + (k & 1 ? 1.5707963f : 0);
            const V2 n{std::cos(turn), std::sin(turn)};
            auto reach = [&](const Thing& t) { const V2 x{std::cos(t.turn), std::sin(t.turn)}, y{-x.y, x.x}; return t.half.x * std::fabs(dot(x, n)) + t.half.y * std::fabs(dot(y, n)); };
            const float gap = reach(a) + reach(b) - std::fabs(dot(d, n));
            if (gap <= 0) return false;
            if (gap < best) best = gap, push = n * (dot(d, n) < 0 ? -gap : gap);
        }
        return true;
    }
    static bool bump(const Thing& a, const Thing& b) { return !(a.climbs && b.tall < 0.02f) && !(b.climbs && a.tall < 0.02f); }

    // Moves as far as allowed, along the edge if there is one, and pushes others softly. Returns what is left of the way.
    void slide(int i, V2 way, int depth) {
        const int n = std::max(1, int(std::ceil(length(way) / 0.003f)));
        const V2 one = way * (1.f / float(n));
        for (int k = 0; k < n; k++)
            if (!shift(i, one, depth) && !shift(i, {one.x, 0}, depth) && !shift(i, {0, one.y}, depth)) {
                things[size_t(i)].speed = {};
                return;
            }
    }
    bool shift(int i, V2 d, int depth) {
        if (std::fabs(d.x) + std::fabs(d.y) < 1e-7f) return false;
        Thing& t = things[size_t(i)];
        const V2 to = t.at + d;
        if (!free(t, to) || depth > 3) return false;
        for (size_t k = 0; k < things.size(); k++) {
            Thing& o = things[k];
            V2 push, already;
            if (int(k) == i || int(k) == held || o.goingHome || !bump(t, o) || !overlap(t, to, o, push)) continue;
            if (overlap(t, t.at, o, already) && length(already) >= length(push)) continue;  // moving apart
            if (!shift(int(k), push, depth + 1)) return false;
            o.speed = d * 12;
        }
        if (!t.climbs && t.tall < 0.02f)  // what lies on it comes along
            for (size_t k = 0; k < things.size(); k++) {
                Thing& o = things[k];
                if (int(k) != i && int(k) != held && o.climbs && !o.goingHome && inside(t, o.at) && o.rest > t.rest + t.tall * 0.5f && free(o, o.at + d)) o.at = o.at + d;
            }
        t.at = to;
        return true;
    }
};

}  // namespace desk
