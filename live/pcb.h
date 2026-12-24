// The laptop in the lab: a board editor in which somebody lays out a circuit board. The parts and nets are made up here,
// but the tracks are real: a small router finds a way for each of them on two layers, without touching another net.
#pragma once
#include <windows.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <queue>
#include <random>
#include <string>
#include <vector>

namespace pcb {

constexpr int kGX = 193, kGY = 121;  // half millimetres on a board of 96 x 60 mm

struct Pad { float x, y, w, h; int net; bool through; };
struct Part { float x, y, w, h; std::wstring name; };
struct Spot { int x, y, layer; };
struct Net { int a, b; std::vector<Spot> way; };  // from pad a to pad b

class Board {
public:
    std::vector<Pad> pads;
    std::vector<Part> parts;
    std::vector<Net> nets;

    Board() {
        std::vector<int> in(12), out(12);
        parts.push_back({35.5f, 4.5f, 62, 8, L"J1"}), parts.push_back({35.5f, 55.5f, 62, 8, L"J2"});
        for (int i = 0; i < 12; i++) in[size_t(i)] = pad(8 + 5.f * float(i), 5, 2, 2, true), out[size_t(i)] = pad(8 + 5.f * float(i), 55, 2, 2, true);
        const auto mcu = quad(36, 30, 12, L"U1");  // top, right, bottom, left
        std::array<std::array<int, 8>, 4> opto{}, drive{};
        for (int k = 0; k < 4; k++) opto[size_t(k)] = eight(12.f + 11.f * float(k), 18, L"U" + std::to_wstring(2 + k)), drive[size_t(k)] = eight(12.f + 11.f * float(k), 43, L"Q" + std::to_wstring(1 + k));
        for (int i = 0; i < 8; i++) {
            const auto r = two(8.f + 5.5f * float(i) + (i > 3 ? 2.f : 0.f), 11, false, L"R" + std::to_wstring(1 + i));
            join(in[size_t(i)], r[0]), join(r[1], opto[size_t(i / 2)][size_t(i % 2 ? 2 : 0)]);
            join(opto[size_t(i / 2)][size_t(i % 2 ? 6 : 4)], mcu[size_t(2 + i)]);
            join(mcu[size_t(26 + i)], drive[size_t(i / 2)][size_t(i % 2 ? 2 : 0)]), join(drive[size_t(i / 2)][size_t(i % 2 ? 6 : 4)], out[size_t(i)]);
        }
        const auto bus = eight(76, 44, L"U6");
        std::array<int, 3> line{};
        parts.push_back({91, 46, 8, 17, L"J3"});
        for (int i = 0; i < 3; i++) line[size_t(i)] = pad(91, 41 + 5.f * float(i), 2, 2, true), join(bus[size_t(5 + i)], line[size_t(i)]), join(mcu[size_t(20 + i)], bus[size_t(i)]);
        parts.push_back({90, 23, 9, 10, L"USB"});
        const int plus = pad(85.5f, 22, 1.5f, 0.6f), minus = pad(85.5f, 24, 1.5f, 0.6f);
        const auto r1 = two(76, 21, true, L"R9"), r2 = two(76, 25, true, L"R10");
        join(plus, r1[1]), join(minus, r2[1]), join(r1[0], mcu[14]), join(r2[0], mcu[15]);
        const auto y = two(54, 21, false, L"Y1");
        join(y[0], mcu[12]), join(y[1], mcu[13]);
        for (int i = 0; i < 5; i++) {
            const auto d = two(70 + 4.5f * float(i), 6, false, L"D" + std::to_wstring(1 + i)), r = two(70 + 4.5f * float(i), 12, false, L"R" + std::to_wstring(11 + i));
            join(d[1], r[0]), join(r[1], mcu[size_t(16 + (i > 3 ? 7 : i))]);
        }
        const auto buck = eight(62, 36, L"U7");
        const auto coil = two(70, 33, true, L"L1");
        join(buck[3], coil[0]), join(buck[7], out[11]), join(buck[0], in[11]), join(coil[1], bus[3]);
        for (int k = 0; k < 6; k++) two(26.f + 4.f * float(k), 50, true, L"C" + std::to_wstring(1 + k));
        std::stable_sort(nets.begin(), nets.end(), [&](const Net& a, const Net& b) { return spanOf(a) < spanOf(b); });
        std::vector<Net> found;
        for (Net& n : nets) if (route(n)) found.push_back(std::move(n));
        lost = int(nets.size() - found.size()), nets = std::move(found);
    }
    int lost = 0;  // nets for which there was no way

    // For tests: every track keeps its distance from the copper of other nets.
    bool clean() const {
        std::vector<int> own(size_t(kGX * kGY * 2), 0);
        for (size_t i = 0; i < pads.size(); i++) for (int l = 0; l < (pads[i].through ? 2 : 1); l++) area(pads[i], 0, [&](int x, int y) { own[at(x, y, l)] = pads[i].net; });
        for (const Net& n : nets) {
            const int id = pads[size_t(n.a)].net;
            for (const Spot& s : n.way) { int& o = own[at(s.x, s.y, s.layer)]; if (o && o != id) return false; o = id; }
            for (size_t i = 1; i < n.way.size(); i++) if (std::abs(n.way[i].x - n.way[i - 1].x) > 1 || std::abs(n.way[i].y - n.way[i - 1].y) > 1) return false;
        }
        return true;
    }

private:
    std::vector<int> owner_ = std::vector<int>(size_t(kGX * kGY * 2), 0);  // who may use this place: 0 anyone, -1 nobody, else only this net
    int next_ = 0;

    static size_t at(int x, int y, int l) { return size_t((l * kGY + y) * kGX + x); }
    template <class F> static void area(const Pad& p, int more, F f) {
        for (int y = std::max(0, int(std::ceil((p.y - p.h / 2) * 2 - 0.01f)) - more); y <= std::min(kGY - 1, int(std::floor((p.y + p.h / 2) * 2 + 0.01f)) + more); y++)
            for (int x = std::max(0, int(std::ceil((p.x - p.w / 2) * 2 - 0.01f)) - more); x <= std::min(kGX - 1, int(std::floor((p.x + p.w / 2) * 2 + 0.01f)) + more); x++) f(x, y);
    }
    void claim(int x, int y, int l, int net) { int& o = owner_[at(x, y, l)]; o = o == 0 || o == net ? net : -1; }
    int pad(float x, float y, float w, float h, bool through = false) {
        pads.push_back({x, y, w, h, ++next_, through});
        const Pad p = pads.back();
        for (int l = 0; l < (through ? 2 : 1); l++) area(p, 1, [&](int a, int b) { claim(a, b, l, p.net); });
        return int(pads.size()) - 1;
    }
    std::array<int, 8> eight(float x, float y, const std::wstring& name) {  // four pins above, four below
        std::array<int, 8> p{};
        for (int i = 0; i < 8; i++) p[size_t(i)] = pad(x - 2.5f + 1.5f * float(i % 4), y + (i < 4 ? -2.5f : 2.5f), 0.6f, 1.5f);
        parts.push_back({x - 0.25f, y, 6, 3, name});
        return p;
    }
    std::array<int, 2> two(float x, float y, bool flat, const std::wstring& name) {
        parts.push_back({x, y, flat ? 3.4f : 1.6f, flat ? 1.6f : 3.4f, name});
        return {pad(x - (flat ? 1.f : 0.f), y - (flat ? 0.f : 1.f), 1, 1), pad(x + (flat ? 1.f : 0.f), y + (flat ? 0.f : 1.f), 1, 1)};
    }
    std::vector<int> quad(float x, float y, int n, const std::wstring& name) {
        std::vector<int> p;
        for (int side = 0; side < 4; side++) for (int i = 0; i < n; i++) {
            const float a = float(i) - float(n - 1) / 2, r = 7.5f;
            p.push_back(side == 0 ? pad(x + a, y - r, 0.5f, 1.6f) : side == 1 ? pad(x + r, y + a, 1.6f, 0.5f) : side == 2 ? pad(x + a, y + r, 0.5f, 1.6f) : pad(x - r, y + a, 1.6f, 0.5f));
        }
        parts.push_back({x, y, 12, 12, name});
        return p;
    }
    void join(int a, int b) {
        const int from = pads[size_t(b)].net, to = pads[size_t(a)].net;
        for (Pad& p : pads) if (p.net == from) p.net = to;
        for (int& o : owner_) if (o == from) o = to;
        nets.push_back({a, b, {}});
    }
    float spanOf(const Net& n) const { const Pad &a = pads[size_t(n.a)], &b = pads[size_t(n.b)]; return std::hypot(a.x - b.x, a.y - b.y); }

    bool route(Net& n) {
        const Pad &a = pads[size_t(n.a)], &b = pads[size_t(n.b)];
        const int ax = int(a.x * 2 + 0.5f), ay = int(a.y * 2 + 0.5f), bx = int(b.x * 2 + 0.5f), by = int(b.y * 2 + 0.5f), net = a.net;
        constexpr int kDX[8] = {1, 1, 0, -1, -1, -1, 0, 1}, kDY[8] = {0, 1, 1, 1, 0, -1, -1, -1};
        const size_t cells = size_t(kGX * kGY * 2);
        std::vector<float> cost(cells * 9, 1e9f);
        std::vector<int> from(cells * 9, -1);
        using Entry = std::pair<float, int>;
        std::priority_queue<Entry, std::vector<Entry>, std::greater<>> open;
        auto guess = [&](int x, int y) { const float dx = float(std::abs(x - bx)), dy = float(std::abs(y - by)); return std::max(dx, dy) + 0.414f * std::min(dx, dy); };
        auto free = [&](int x, int y, int l) { if (x < 1 || y < 1 || x >= kGX - 1 || y >= kGY - 1) return false; const int o = owner_[at(x, y, l)]; return o == 0 || o == net; };
        auto put = [&](int x, int y, int l, int way, float g, int before) { const size_t s = at(x, y, l) * 9 + size_t(way); if (g < cost[s] - 1e-4f) cost[s] = g, from[s] = before, open.push({g + guess(x, y), int(s)}); };
        put(ax, ay, 0, 8, 0, -1);
        if (a.through) put(ax, ay, 1, 8, 0, -1);
        while (!open.empty()) {
            const auto [f, s] = open.top();
            open.pop();
            const int cell = s / 9, way = s % 9, l = cell / (kGX * kGY), y = cell / kGX % kGY, x = cell % kGX;
            const float g = cost[size_t(s)];
            if (f > g + guess(x, y) + 1e-3f) continue;
            if (x == bx && y == by && (l == 0 || b.through)) {
                for (int k = s; k >= 0; k = from[size_t(k)]) { const int c = k / 9; n.way.push_back({c % kGX, c / kGX % kGY, c / (kGX * kGY)}); }
                std::reverse(n.way.begin(), n.way.end());
                for (const Spot& p : n.way) for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) if (p.x + dx >= 0 && p.y + dy >= 0 && p.x + dx < kGX && p.y + dy < kGY) claim(p.x + dx, p.y + dy, p.layer, net);
                return true;
            }
            for (int d = 0; d < 8; d++) {
                const int turn = way == 8 ? 0 : std::min((d - way + 8) % 8, (way - d + 8) % 8);
                if (turn > 2 || !free(x + kDX[d], y + kDY[d], l)) continue;
                put(x + kDX[d], y + kDY[d], l, d, g + (d % 2 ? 1.414f : 1.f) + (turn ? 0.4f + 0.6f * float(turn - 1) : 0.f) + (l == 0) * 0.02f, s);
            }
            if (free(x, y, 1 - l)) {  // a via needs room on both sides
                bool room = true;
                for (int dy = -1; dy <= 1 && room; dy++) for (int dx = -1; dx <= 1; dx++) if (!free(x + dx, y + dy, l) || !free(x + dx, y + dy, 1 - l)) room = false;
                if (room) put(x, y, 1 - l, 8, g + 9, s);
            }
        }
        return false;
    }
};

class Screen {
public:
    static constexpr int kW = 1024, kH = 604;
    Board board;

    Screen() {
        BITMAPINFO b{};
        b.bmiHeader = {sizeof(BITMAPINFOHEADER), kW, -kH, 1, 32, BI_RGB, 0, 0, 0, 0, 0};
        dc_ = CreateCompatibleDC(nullptr), bitmap_ = CreateDIBSection(dc_, &b, DIB_RGB_COLORS, reinterpret_cast<void**>(&px_), nullptr, 0);
        SelectObject(dc_, bitmap_), SetBkMode(dc_, TRANSPARENT);
        for (int i = 0; i < 3; i++) font_[i] = CreateFontW(i == 0 ? -25 : i == 1 ? -30 : -21, 0, 0, 0, i == 1 ? FW_SEMIBOLD : FW_NORMAL, FALSE, FALSE, FALSE, DEFAULT_CHARSET, OUT_TT_PRECIS, CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY, DEFAULT_PITCH, L"Segoe UI");
        done_.assign(board.nets.size(), false);
        for (size_t i = 0; i < board.nets.size() * 2 / 5; i++) done_[i] = true;  // the work has already begun
        look_ = aim_ = whole();
        plan();
    }
    ~Screen() { DeleteDC(dc_), DeleteObject(bitmap_); for (HFONT f : font_) DeleteObject(f); }
    Screen(const Screen&) = delete;
    Screen& operator=(const Screen&) = delete;

    // True when there is a new picture: about fifteen times a second.
    bool step(float dt) {
        time_ += dt, rest_ += dt;
        if (rest_ < 0.066f) return false;
        const float d = std::min(rest_, 0.2f);
        rest_ = 0, work(d), paint();
        return true;
    }
    const uint32_t* pixels() const { GdiFlush(); return px_; }
    void skip(float seconds) { for (float t = 0; t < seconds; t += 0.1f) work(0.1f), time_ += 0.1f; paint(); }
    size_t finished() const { return size_t(std::count(done_.begin(), done_.end(), true)); }

private:
    enum Kind { Go, Click, Route, Look, Check, Wait, Pour, Clear, Select };
    struct Act { Kind kind; float x, y, seconds; int net; bool onBoard; };
    struct View { float x, y, zoom; };
    HDC dc_ = nullptr;
    HBITMAP bitmap_ = nullptr;
    HFONT font_[3]{};
    uint32_t* px_ = nullptr;
    std::vector<bool> done_;
    std::vector<Act> acts_;
    size_t act_ = 0;
    float spent_ = 0, time_ = 0, rest_ = 0, mouseX_ = 500, mouseY_ = 300, fromX_ = 500, fromY_ = 300, along_ = 0, ring_ = 9, pour_ = 0, checking_ = -1;
    int routing_ = -1, layer_ = 0, picked_ = -1;
    bool poured_ = false;
    View look_{}, aim_{}, start_{};
    std::mt19937 rng_{7};
    static constexpr int kLeft = 58, kTop = 50, kRight = 800, kBottom = 566;  // the drawing area

    float random(float a, float b) { return std::uniform_real_distribution<float>(a, b)(rng_); }
    static View whole() { return {48, 30, 7.45f}; }
    static COLORREF ink(int r, int g, int b) { return RGB(b, g, r); }  // the picture is read as red, green, blue
    POINT on(float x, float y) const { return {LONG(float(kLeft + kRight) / 2 + (x - look_.x) * look_.zoom), LONG(float(kTop + kBottom) / 2 + (y - look_.y) * look_.zoom)}; }

    // The next minutes of work: looks closer, joins a few nets, checks, and at the end fills the ground.
    void plan() {
        acts_.clear(), act_ = 0, spent_ = 0;
        int since = 0;
        for (size_t i = 0; i < board.nets.size(); i++) {
            if (done_[i]) continue;
            const Pad &a = board.pads[size_t(board.nets[i].a)], &b = board.pads[size_t(board.nets[i].b)];
            if (since % 4 == 0) {
                if (since && since % 12 == 0) acts_.push_back({Go, 468, 24, random(0.6f, 1.0f), 0, false}), acts_.push_back({Click, 0, 0, 0.2f, 0, false}), acts_.push_back({Check, 0, 0, 2.6f, 0, false}), acts_.push_back({Go, 565, 372, 0.7f, 0, false}), acts_.push_back({Click, 0, 0, 0.3f, 0, false});
                const float zoom = std::clamp(460 / (std::hypot(a.x - b.x, a.y - b.y) + 12), 8.5f, 17.f);
                acts_.push_back({Look, std::clamp((a.x + b.x) / 2, 370 / zoom - 4, 100 - 370 / zoom), std::clamp((a.y + b.y) / 2, 258 / zoom - 4, 64 - 258 / zoom), 0.9f, 0, false}), acts_.back().seconds = zoom;
            }
            if (since % 7 == 3) { const int p = int(random(0, float(board.parts.size()) - 0.01f)); acts_.push_back({Go, board.parts[size_t(p)].x, board.parts[size_t(p)].y, random(0.5f, 0.9f), 0, true}), acts_.push_back({Select, 0, 0, random(0.8f, 1.6f), p, false}); }
            acts_.push_back({Go, a.x, a.y, random(0.45f, 0.95f), 0, true}), acts_.push_back({Click, 0, 0, 0.12f, 0, false});
            acts_.push_back({Route, 0, 0, 0, int(i), false}), acts_.push_back({Click, 0, 0, random(0.15f, 0.5f), 0, false});
            since++;
        }
        acts_.push_back({Look, 48, 30, whole().zoom, 0, false}), acts_.push_back({Go, 400, 24, 0.9f, 0, false}), acts_.push_back({Click, 0, 0, 0.3f, 0, false});
        acts_.push_back({Pour, 0, 0, 2.2f, 0, false}), acts_.push_back({Go, 468, 24, 0.5f, 0, false}), acts_.push_back({Click, 0, 0, 0.2f, 0, false}), acts_.push_back({Check, 0, 0, 3.4f, 0, false});
        acts_.push_back({Go, 640, 430, 1.0f, 0, false}), acts_.push_back({Wait, 0, 0, 14, 0, false}), acts_.push_back({Clear, 0, 0, 1, 0, false});
    }
    float length(const Net& n) const { float l = 0; for (size_t i = 1; i < n.way.size(); i++) l += std::hypot(float(n.way[i].x - n.way[i - 1].x), float(n.way[i].y - n.way[i - 1].y)) / 2; return l; }

    void work(float dt) {
        ring_ += dt;
        if (act_ >= acts_.size()) { plan(); return; }
        const Act a = acts_[act_];
        if (spent_ == 0) {
            fromX_ = mouseX_, fromY_ = mouseY_, start_ = look_;
            if (a.kind == Click) ring_ = 0;
            if (a.kind == Look) aim_ = {a.x, a.y, a.seconds};
            if (a.kind == Route) routing_ = a.net, along_ = 0, layer_ = board.nets[size_t(a.net)].way[0].layer;
            if (a.kind == Check) checking_ = 0;
            if (a.kind == Select) picked_ = a.net, ring_ = 0;
        }
        spent_ += dt;
        const float all = a.kind == Look ? 0.9f : a.seconds, k = std::clamp(spent_ / std::max(all, 0.01f), 0.f, 1.f), s = k * k * (3 - 2 * k);
        bool over = spent_ >= all;
        switch (a.kind) {
            case Go: {
                float x = a.x, y = a.y;
                if (a.onBoard) { const POINT p = on(a.x, a.y); x = float(p.x), y = float(p.y); }
                const float bend = std::sin(s * 3.1416f) * 0.06f;
                mouseX_ = fromX_ + (x - fromX_) * s + (y - fromY_) * bend, mouseY_ = fromY_ + (y - fromY_) * s - (x - fromX_) * bend;
                break;
            }
            case Look: look_ = {start_.x + (aim_.x - start_.x) * s, start_.y + (aim_.y - start_.y) * s, start_.zoom + (aim_.zoom - start_.zoom) * s}; break;
            case Route: {
                const Net& n = board.nets[size_t(a.net)];
                const float total = length(n);
                along_ = std::min(total, along_ + dt * (14 + 10 * std::sin(time_ * 1.7f) + total * 0.12f));
                const Spot p = walk(n, along_);
                if (p.layer != layer_) layer_ = p.layer, ring_ = 0;
                const POINT q = on(float(p.x) / 2, float(p.y) / 2);
                mouseX_ = float(q.x), mouseY_ = float(q.y);
                over = along_ >= total;
                if (over) done_[size_t(a.net)] = true, routing_ = -1;
                break;
            }
            case Check: checking_ = k; if (over && act_ + 1 < acts_.size() && acts_[act_ + 1].kind == Go && acts_[act_ + 1].x > 600) checking_ = -1; break;
            case Click: if (over && checking_ >= 1) checking_ = -1; break;
            case Select: if (over) picked_ = -1; break;
            case Pour: pour_ = k, poured_ = true; break;
            case Clear: if (over) { std::fill(done_.begin(), done_.end(), false), poured_ = false, pour_ = 0, checking_ = -1; for (size_t i = 0; i < done_.size(); i++) done_[i] = random(0, 1) < 0.25f; act_ = acts_.size(); spent_ = 0; return; } break;
            case Wait: break;
        }
        if (over) act_++, spent_ = 0;
    }
    static Spot walk(const Net& n, float to) {
        float l = 0;
        for (size_t i = 1; i < n.way.size(); i++) { l += std::hypot(float(n.way[i].x - n.way[i - 1].x), float(n.way[i].y - n.way[i - 1].y)) / 2; if (l >= to) return n.way[i]; }
        return n.way.back();
    }

    void fill(int x0, int y0, int x1, int y1, COLORREF c) { const RECT r{x0, y0, x1, y1}; HBRUSH b = CreateSolidBrush(c); FillRect(dc_, &r, b), DeleteObject(b); }
    void words(const std::wstring& s, int x, int y, COLORREF c, int font = 0) { SelectObject(dc_, font_[font]), SetTextColor(dc_, c), TextOutW(dc_, x, y, s.c_str(), int(s.size())); }
    void line(const std::vector<POINT>& p, float wide, COLORREF c) {
        const LOGBRUSH b{BS_SOLID, c, 0};
        HGDIOBJ old = SelectObject(dc_, ExtCreatePen(PS_GEOMETRIC | PS_SOLID | PS_ENDCAP_ROUND | PS_JOIN_ROUND, DWORD(std::max(1.f, wide)), &b, 0, nullptr));
        Polyline(dc_, p.data(), int(p.size())), DeleteObject(SelectObject(dc_, old));
    }
    void dot(POINT p, float r, COLORREF c) {
        HGDIOBJ b = SelectObject(dc_, CreateSolidBrush(c)), n = SelectObject(dc_, GetStockObject(NULL_PEN));
        Ellipse(dc_, int(float(p.x) - r), int(float(p.y) - r), int(float(p.x) + r + 1), int(float(p.y) + r + 1)), DeleteObject(SelectObject(dc_, b)), SelectObject(dc_, n);
    }
    void track(const Net& n, float to, int layer, float wide, COLORREF c) {
        std::vector<POINT> now;
        float l = 0;
        for (size_t i = 0; i < n.way.size(); i++) {
            if (i) l += std::hypot(float(n.way[i].x - n.way[i - 1].x), float(n.way[i].y - n.way[i - 1].y)) / 2;
            if (l > to) break;
            if (n.way[i].layer == layer) now.push_back(on(float(n.way[i].x) / 2, float(n.way[i].y) / 2));
            if ((n.way[i].layer != layer || i + 1 == n.way.size()) && !now.empty()) { if (now.size() > 1) line(now, wide, c); now.clear(); }
        }
        if (now.size() > 1) line(now, wide, c);
    }
    void paint() {
        const COLORREF front = ink(214, 60, 56), back = ink(72, 128, 214), edge = ink(236, 214, 72), silk = ink(226, 226, 206), panel = ink(44, 47, 54), text = ink(220, 222, 226), soft = ink(140, 146, 156);
        const float z = look_.zoom;
        HRGN area = CreateRectRgn(kLeft, kTop, kRight, kBottom);
        SelectClipRgn(dc_, area);
        fill(kLeft, kTop, kRight, kBottom, ink(4, 18, 34));
        for (float gx = std::ceil((look_.x - 400 / z) / 5) * 5; gx < look_.x + 400 / z; gx += 5) for (float gy = std::ceil((look_.y - 280 / z) / 5) * 5; gy < look_.y + 280 / z; gy += 5) { const POINT p = on(gx, gy); fill(p.x - 1, p.y - 1, p.x + 1, p.y + 1, ink(46, 66, 90)); }
        const POINT c0 = on(0, 0), c1 = on(96, 60);
        if (poured_) {  // the ground plane grows, and keeps its distance from every other net
            const POINT g1 = on(1 + 94 * pour_, 59), g0 = on(1, 1);
            fill(g0.x, g0.y, g1.x, g1.y, ink(26, 58, 110));
            for (const Net& n : board.nets) track(n, 1e9f, 1, 1.15f * z, ink(4, 18, 34));
            for (const Pad& p : board.pads) if (p.through) dot(on(p.x, p.y), 1.55f * z, ink(4, 18, 34));
        }
        for (size_t i = 0; i < board.nets.size(); i++) if (done_[i]) track(board.nets[i], 1e9f, 1, 0.42f * z, back);
        if (routing_ >= 0) track(board.nets[size_t(routing_)], along_, 1, 0.42f * z, ink(140, 196, 255));
        for (size_t i = 0; i < board.nets.size(); i++) if (done_[i]) track(board.nets[i], 1e9f, 0, 0.42f * z, front);
        if (routing_ >= 0) track(board.nets[size_t(routing_)], along_, 0, 0.42f * z, ink(255, 150, 140));
        for (const Pad& p : board.pads) {
            const POINT q = on(p.x, p.y);
            if (p.through) dot(q, 1.05f * z, ink(222, 176, 70)), dot(q, 0.52f * z, ink(4, 18, 34));
            else fill(int(float(q.x) - p.w * z / 2), int(float(q.y) - p.h * z / 2), int(float(q.x) + p.w * z / 2) + 1, int(float(q.y) + p.h * z / 2) + 1, ink(226, 84, 74));
        }
        for (size_t i = 0; i < board.nets.size(); i++) {  // vias
            const Net& n = board.nets[i];
            const float to = done_[i] ? 1e9f : int(i) == routing_ ? along_ : -1;
            float l = 0;
            for (size_t k = 1; k < n.way.size() && l <= to; k++) { l += std::hypot(float(n.way[k].x - n.way[k - 1].x), float(n.way[k].y - n.way[k - 1].y)) / 2; if (l <= to && n.way[k].layer != n.way[k - 1].layer) dot(on(float(n.way[k].x) / 2, float(n.way[k].y) / 2), 0.48f * z, ink(230, 226, 214)), dot(on(float(n.way[k].x) / 2, float(n.way[k].y) / 2), 0.22f * z, ink(4, 18, 34)); }
            if (done_[i]) continue;  // what is not joined yet hangs on a thin thread
            const Pad &a = board.pads[size_t(n.a)], &b = board.pads[size_t(n.b)];
            line({int(i) == routing_ ? POINT{LONG(mouseX_), LONG(mouseY_)} : on(a.x, a.y), on(b.x, b.y)}, 1, ink(150, 160, 176));
        }
        for (size_t i = 0; i < board.parts.size(); i++) {
            const Part& p = board.parts[i];
            const POINT a = on(p.x - p.w / 2, p.y - p.h / 2), b = on(p.x + p.w / 2, p.y + p.h / 2);
            line({a, {b.x, a.y}, b, {a.x, b.y}, a}, int(i) == picked_ ? 5 : 2, int(i) == picked_ ? ink(255, 255, 255) : silk);
            if (p.w > 5 || z > 11) { SIZE s; SelectObject(dc_, font_[p.w > 5 ? 0 : 2]), GetTextExtentPoint32W(dc_, p.name.c_str(), int(p.name.size()), &s); if (p.w > 5) words(p.name, (a.x + b.x - s.cx) / 2, (a.y + b.y - s.cy) / 2, silk, 0); }
        }
        line({c0, {c1.x, c0.y}, c1, {c0.x, c1.y}, c0}, 4, edge);
        SelectClipRgn(dc_, nullptr), DeleteObject(area);
        // ---- around it: tools, layers, what is happening
        fill(0, 0, kW, kTop, panel), fill(0, kTop, kLeft, kBottom, panel), fill(kRight, kTop, kW, kBottom, panel), fill(0, kBottom, kW, kH, ink(34, 36, 42));
        words(L"PCB Editor", 16, 6, text, 1);
        for (int i = 0; i < 9; i++) fill(210 + i * 34 + (i > 3 ? 20 : 0), 13, 234 + i * 34 + (i > 3 ? 20 : 0), 37, i == 5 ? ink(90, 170, 110) : i == 7 ? ink(210, 150, 70) : ink(92, 100, 114));
        for (int i = 0; i < 9; i++) fill(16, 66 + i * 52, 44, 94 + i * 52, i == 2 && routing_ >= 0 ? ink(120, 190, 255) : ink(92, 100, 114));
        words(L"Layers", kRight + 16, 58, text, 1);
        const std::pair<const wchar_t*, COLORREF> layers[] = {{L"F.Cu", front}, {L"B.Cu", back}, {L"F.Silk", silk}, {L"F.Mask", ink(150, 60, 150)}, {L"Edge.Cuts", edge}};
        for (int i = 0; i < 5; i++) {
            const int y = 104 + i * 40;
            if (i == layer_ && i < 2) fill(kRight + 6, y - 2, kW - 6, y + 36, ink(74, 82, 96));
            fill(kRight + 18, y + 7, kRight + 42, y + 27, layers[i].second), words(layers[i].first, kRight + 54, y, text);
        }
        words(L"Nets", kRight + 16, 322, text, 1);
        const int all = int(board.nets.size()), ready = int(finished());
        words(std::to_wstring(ready) + L" / " + std::to_wstring(all), kRight + 18, 364, text);
        fill(kRight + 18, 402, kW - 20, 416, ink(70, 76, 88)), fill(kRight + 18, 402, kRight + 18 + (kW - 38 - kRight) * ready / std::max(1, all), 416, ink(96, 196, 120));
        for (int i = 0; i < 4; i++) fill(kRight + 18, 440 + i * 28, kRight + 18 + 60 + (i * 53) % 110, 452 + i * 28, ink(84, 92, 106));
        wchar_t t[96];
        const float mx = look_.x + (mouseX_ - float(kLeft + kRight) / 2) / z, my = look_.y + (mouseY_ - float(kTop + kBottom) / 2) / z;
        swprintf(t, 96, L"X %.1f  Y %.1f    Z %.1f    %ls", mx, my, z, routing_ >= 0 ? L"Routing" : checking_ >= 0 ? L"Checking" : poured_ ? L"Zones filled" : L"Ready");
        words(t, 16, kBottom + 4, soft);
        if (checking_ >= 0) {  // the check of all rules
            fill(290, 210, 670, 404, ink(20, 22, 26)), fill(293, 213, 667, 401, ink(58, 62, 72)), words(L"Design rules check", 312, 224, text, 1);
            fill(312, 278, 648, 298, ink(36, 40, 48)), fill(312, 278, 312 + int(336 * checking_), 298, ink(96, 196, 120));
            words(checking_ < 1 ? L"Checking tracks\u2026" : L"0 errors, " + std::to_wstring(all - ready) + L" to route", 312, 308, checking_ < 1 ? soft : ink(150, 230, 160));
            fill(520, 352, 610, 390, ink(92, 104, 128)), words(L"Close", 534, 354, text);
        }
        if (ring_ < 0.35f) { const int r = int(10 + 70 * ring_); HGDIOBJ b = SelectObject(dc_, GetStockObject(NULL_BRUSH)), n = SelectObject(dc_, CreatePen(PS_SOLID, 4, ink(255, 236, 150))); Ellipse(dc_, int(mouseX_) - r, int(mouseY_) - r, int(mouseX_) + r, int(mouseY_) + r), DeleteObject(SelectObject(dc_, n)), SelectObject(dc_, b); }
        // the mouse
        if (routing_ >= 0) line({{LONG(mouseX_) - 26, LONG(mouseY_)}, {LONG(mouseX_) + 26, LONG(mouseY_)}}, 2, ink(255, 255, 255)), line({{LONG(mouseX_), LONG(mouseY_) - 26}, {LONG(mouseX_), LONG(mouseY_) + 26}}, 2, ink(255, 255, 255));
        const int x = int(mouseX_), y = int(mouseY_);
        const POINT arrow[] = {{x, y}, {x, y + 42}, {x + 10, y + 33}, {x + 18, y + 50}, {x + 26, y + 46}, {x + 18, y + 30}, {x + 31, y + 29}};
        HGDIOBJ b = SelectObject(dc_, CreateSolidBrush(ink(255, 255, 255))), n = SelectObject(dc_, CreatePen(PS_SOLID, 3, ink(10, 10, 12)));
        Polygon(dc_, arrow, 7), DeleteObject(SelectObject(dc_, b)), DeleteObject(SelectObject(dc_, n));
    }
};

}  // namespace pcb
