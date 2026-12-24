// What the radio, the television and the laptop show about the recitation. Drawn small, so everything is large and simple.
#pragma once
#include <string>
#include <vector>

#include "recital.h"

class PlayerCard {
public:
    static constexpr int kW = Recital::kW, kH = Recital::kH, kBarW = 1024, kBarH = 92;
    enum Button { Back, Play, Next, Quieter, Louder };
    int version = 0;  // grows with every new picture

    PlayerCard() { card_.make(kW, kH), bar_.make(kBarW, kBarH); }

    void step(float dt, Recital& r) {
        time_ += dt;
        const bool video = r.on() && r.now().kind == Source::Tv && r.picture(frame_);
        const int beat = int(time_ * 6);
        std::wstring now = std::to_wstring(int(r.state())) + L"|" + std::to_wstring(r.source()) + L"|" + std::to_wstring(r.surah()) + L"|" + std::to_wstring(r.order.after) + L"|" + std::to_wstring(int(r.volume * 10)) + (r.justTurned() ? L"v" : L"");
        if (r.state() == Recital::Playing || r.state() == Recital::Loading) now += L"|" + std::to_wstring(beat);
        if (r.sleep.minutes) now += L"|z" + std::to_wstring(r.sleep.minutes) + L"," + std::to_wstring(r.sleep.left(GetTickCount64()));
        if (now == shown_ && !video) return;
        const bool words = now != shown_;
        shown_ = now;
        if (r.seen() && r.state() != Recital::Off) film(r); else card(r);
        if (words) bar(r);
        version++;
    }
    const uint32_t* pixels() const { GdiFlush(); return card_.px; }
    const uint32_t* bar() const { GdiFlush(); return bar_.px; }
    // Which button of the bar on the laptop lies here (0 to 1 across the bar), or -1.
    static int onBar(float x, bool on) { if (!on) return x > 0.74f ? int(Play) : -1; const int i = int(x * kBarW - 14) / 88; return x * kBarW >= 14 && i < 5 ? i : -1; }

private:
    struct Paper {
        HDC dc = nullptr;
        HBITMAP bitmap = nullptr;
        uint32_t* px = nullptr;
        int w = 0, h = 0;
        void make(int width, int height) {
            BITMAPINFO b{};
            b.bmiHeader = {sizeof(BITMAPINFOHEADER), w = width, -(h = height), 1, 32, BI_RGB, 0, 0, 0, 0, 0};
            dc = CreateCompatibleDC(nullptr), bitmap = CreateDIBSection(dc, &b, DIB_RGB_COLORS, reinterpret_cast<void**>(&px), nullptr, 0);
            SelectObject(dc, bitmap), SetBkMode(dc, TRANSPARENT);
        }
        ~Paper() { DeleteDC(dc), DeleteObject(bitmap); }
    } card_, bar_;
    std::vector<uint32_t> frame_;
    std::wstring shown_;
    float time_ = 0;

    static COLORREF ink(int r, int g, int b) { return RGB(b, g, r); }  // the picture is read as red, green, blue
    static void fill(const Paper& p, int x0, int y0, int x1, int y1, COLORREF c) { const RECT r{x0, y0, x1, y1}; HBRUSH b = CreateSolidBrush(c); FillRect(p.dc, &r, b), DeleteObject(b); }
    static void shape(const Paper& p, std::initializer_list<POINT> points, COLORREF c) {
        HGDIOBJ b = SelectObject(p.dc, CreateSolidBrush(c)), n = SelectObject(p.dc, GetStockObject(NULL_PEN));
        Polygon(p.dc, points.begin(), int(points.size())), DeleteObject(SelectObject(p.dc, b)), SelectObject(p.dc, n);
    }
    static void words(const Paper& p, const std::wstring& s, RECT r, int size, COLORREF c, UINT how = DT_LEFT, bool arabic = false, bool bold = true) {
        HFONT f = CreateFontW(-size, 0, 0, 0, bold ? FW_SEMIBOLD : FW_NORMAL, FALSE, FALSE, FALSE, DEFAULT_CHARSET, OUT_TT_PRECIS, CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY, DEFAULT_PITCH, arabic ? L"Sakkal Majalla" : L"Segoe UI");
        HGDIOBJ old = SelectObject(p.dc, f);
        SetTextColor(p.dc, c), DrawTextW(p.dc, s.c_str(), int(s.size()), &r, how | DT_SINGLELINE | DT_VCENTER | DT_NOPREFIX | DT_END_ELLIPSIS | (arabic ? DT_RTLREADING : 0));
        SelectObject(p.dc, old), DeleteObject(f);
    }
    static std::wstring clock(double s) { wchar_t t[24]; const int n = int(s); if (n >= 3600) swprintf(t, 24, L"%d:%02d:%02d", n / 3600, n / 60 % 60, n % 60); else swprintf(t, 24, L"%d:%02d", n / 60, n % 60); return t; }
    static std::wstring arabic(const Recital& r) { return L"\u0633\u0648\u0631\u0629 " + std::wstring(kSurahs[r.surah() - 1].arabic); }

    static void sign(const Paper& p, int what, int x, int y, int s, COLORREF c, bool playing) {  // middle and half size
        if (what == Back) fill(p, x - s, y - s, x - s + s / 3, y + s, c), shape(p, {{x + s, y - s}, {x + s, y + s}, {x - s / 2, y}}, c);
        if (what == Next) fill(p, x + s - s / 3, y - s, x + s, y + s, c), shape(p, {{x - s, y - s}, {x - s, y + s}, {x + s / 2, y}}, c);
        if (what == Play && playing) fill(p, x - s * 2 / 3, y - s, x - s / 5, y + s, c), fill(p, x + s / 5, y - s, x + s * 2 / 3, y + s, c);
        if (what == Play && !playing) shape(p, {{x - s * 2 / 3, y - s}, {x - s * 2 / 3, y + s}, {x + s, y}}, c);
        if (what == Quieter || what == Louder) fill(p, x - s, y - s / 5, x + s, y + s / 5 + 1, c);
        if (what == Louder) fill(p, x - s / 5, y - s, x + s / 5 + 1, y + s, c);
    }
    static void moon(const Paper& p, int x, int y, int r, COLORREF c) {
        const HRGN a = CreateEllipticRgn(x - r, y - r, x + r, y + r), b = CreateEllipticRgn(x - r / 3, y - r - 3, x + r * 5 / 3, y + r - 3);
        CombineRgn(a, a, b, RGN_DIFF);
        const HBRUSH k = CreateSolidBrush(c);
        FillRgn(p.dc, a, k), DeleteObject(k), DeleteObject(a), DeleteObject(b);
    }
    void loudness(const Recital& r) {
        fill(card_, 60, 288, 580, 336, ink(8, 22, 22));
        for (int i = 0; i < 10; i++) fill(card_, 76 + i * 49, 300, 76 + i * 49 + 40, 324, float(i) < r.volume * 10 - 0.5f ? ink(255, 196, 110) : ink(40, 66, 62));
    }
    void film(const Recital& r) {
        for (size_t i = 0; i < frame_.size(); i++) { const uint32_t v = frame_[i]; card_.px[i] = (v & 0x0000FF00) | ((v & 0xFF) << 16) | ((v >> 16) & 0xFF) | 0xFF000000; }
        if (r.state() == Recital::Failed) fill(card_, 0, 140, kW, 220, ink(10, 14, 14)), words(card_, L"No connection, trying again", {0, 140, kW, 220}, 40, ink(255, 200, 140), DT_CENTER);
        if (r.justTurned()) loudness(r);
    }
    void card(const Recital& r) {
        const auto state = r.state();
        if (state == Recital::Off) {  // asleep: only a hint
            fill(card_, 0, 0, kW, kH, ink(5, 9, 9));
            words(card_, L"\u0627\u0644\u0642\u0631\u0622\u0646 \u0627\u0644\u0643\u0631\u064A\u0645", {0, 40, kW, 210}, 128, ink(66, 92, 84), DT_CENTER, true);
            sign(card_, Play, kW / 2, 276, 34, ink(110, 92, 56), false);
            return;
        }
        for (int y = 0; y < kH; y += 4) fill(card_, 0, y, kW, y + 4, ink(8 + y / 40, 46 - y / 14, 44 - y / 16));
        const COLORREF gold = ink(255, 198, 112), white = ink(246, 240, 226), soft = ink(150, 186, 172);
        if (r.surahs()) {
            words(card_, r.now().name, {28, 10, kW - 130, 72}, 46, gold);
            words(card_, arabic(r), {16, 66, kW - 16, 214}, 138, white, DT_CENTER, true);
            words(card_, std::to_wstring(r.surah()) + L"  " + kSurahs[r.surah() - 1].latin, {16, 206, kW - 16, 262}, 46, white, DT_CENTER);
        } else {
            words(card_, r.now().kind == Source::Tv ? L"LIVE" : L"RADIO", {28, 10, 300, 72}, 42, r.now().kind == Source::Tv ? ink(255, 110, 92) : gold);
            words(card_, r.now().name, {16, 84, kW - 16, 196}, 84, white, DT_CENTER);
            words(card_, r.now().about, {16, 196, kW - 16, 256}, 36, soft, DT_CENTER, false, false);
        }
        if (state == Recital::Failed) words(card_, L"No connection, trying again", {16, 268, kW - 16, 342}, 40, ink(255, 150, 110), DT_CENTER);
        else if (r.justTurned()) loudness(r);
        else if (state == Recital::Loading) for (int i = 0; i < 3; i++) fill(card_, 272 + i * 40, 296, 272 + i * 40 + 20, 316, i == int(time_ * 3) % 3 ? gold : ink(44, 74, 68));
        else {
            const double at = r.time(), all = r.length();
            words(card_, clock(at), {28, 300, 220, 350}, 34, soft, DT_LEFT, false, false);
            if (all > 0) {
                words(card_, clock(all), {kW - 220, 300, kW - 28, 350}, 34, soft, DT_RIGHT, false, false);
                fill(card_, 28, 276, kW - 28, 290, ink(34, 62, 58)), fill(card_, 28, 276, 28 + int((kW - 56) * std::min(1.0, at / all)), 290, gold);
            }
            const int left = r.sleep.left(GetTickCount64());
            if (left || r.sleep.minutes == SleepTimer::Surah) moon(card_, 212, 326, 13, gold), words(card_, left ? L"stops in " + std::to_wstring(left) + L" min" : L"last surah", {236, 300, kW - 170, 350}, 32, gold, DT_LEFT, false, false);
            else words(card_, r.surahs() ? (r.order.after == Order::Shuffle ? L"shuffle" : r.order.after == Order::Repeat ? L"repeat" : L"") : L"", {200, 300, kW - 200, 350}, 32, soft, DT_CENTER, false, false);
        }
        // small bars that move while it plays
        if (state == Recital::Paused) sign(card_, Play, kW - 60, 42, 20, gold, true);
        else for (int i = 0; i < 5; i++) { const int h = state == Recital::Playing ? 8 + int(15 * (1 + std::sin(time_ * (5 + i * 1.7f) + i * 2))) : 6; fill(card_, kW - 104 + i * 16, 60 - h, kW - 94 + i * 16, 60, gold); }
    }
    void bar(const Recital& r) {
        const bool on = r.on();
        fill(bar_, 0, 0, kBarW, kBarH, ink(14, 46, 44)), fill(bar_, 0, 0, kBarW, 3, ink(255, 198, 112));
        if (!on) { sign(bar_, Play, kBarW - 226, kBarH / 2 + 2, 19, ink(255, 198, 112), false), words(bar_, L"Quran", {kBarW - 190, 4, kBarW - 12, kBarH}, 50, ink(246, 240, 226)); return; }
        for (int i = 0; i < 5; i++) fill(bar_, 14 + i * 88, 13, 14 + i * 88 + 78, kBarH - 9, ink(30, 78, 72)), sign(bar_, i, 14 + i * 88 + 39, kBarH / 2 + 2, 19, ink(255, 214, 150), r.state() == Recital::Playing || r.state() == Recital::Loading);
        const std::wstring what = r.justTurned() ? L"Volume " + std::to_wstring(int(std::round(r.volume * 10)) * 10) + L" %" : r.state() == Recital::Failed ? L"No connection, trying again" : r.surahs() ? std::to_wstring(r.surah()) + L" " + kSurahs[r.surah() - 1].latin + L", " + r.now().name : r.now().name;
        words(bar_, what, {470, 4, kBarW - 14, kBarH}, 44, ink(246, 240, 226));
    }
};
