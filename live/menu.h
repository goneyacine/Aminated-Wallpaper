// The Rainy Desk panel above the tray: worlds with moving previews, time of day, weather, city and sound.
#pragma once
#include <windows.h>
#include <windowsx.h>
#include <d2d1.h>
#include <dwrite.h>
#include <dwmapi.h>
#include <wincodec.h>
#include <wrl/client.h>

#include <filesystem>
#include <functional>
#include <string>
#include <vector>

#include "choice.h"
#include "recital.h"

// A world as the menu shows it. The desk itself is always the first.
struct WorldInfo {
    std::string id;
    std::wstring name;
    std::vector<weather::Kind> kinds;     // what may be chosen by hand
    std::vector<std::wstring> kindNames;
    std::vector<weather::Kind> order;     // its natural order. Empty: that of the desk
    std::filesystem::path folder, preview;
    int style = 0;                        // 0: a place, or the desk as it is. 1: the desk as pixels. 2: as a blueprint
    bool desk() const { return folder.empty(); }
};

class Menu {
public:
    enum What { World, Time, Sky, City, Sound, Quran, More };
    std::vector<WorldInfo> worlds;
    Recital* quran = nullptr;  // the panel has a section for it when there is one
    std::function<void(What)> changed;

    Menu(Choice& c) : c_(c) {}
    ~Menu() { if (window_) DestroyWindow(window_); }
    bool open() const { return window_ && IsWindowVisible(window_); }
    HWND window() const { return window_; }

    void show(bool always = false) {  // always: never closes it
        if (open()) {
            if (always) SetForegroundWindow(window_);
            else if (GetTickCount64() - opened_ > GetDoubleClickTime() + 250) hide();  // the second half of a double click must not close what the first has opened
            return;
        }
        if (!always && GetTickCount64() - closed_ < 300) return;  // this very click on the tray icon has just closed it
        make();
        focus_ = -1, hot_ = -1;
        place();
        opened_ = GetTickCount64();
        ShowWindow(window_, SW_SHOW), SetForegroundWindow(window_), SetFocus(window_);
        paint();
    }
    void hide() { if (open()) ShowWindow(window_, SW_HIDE), closed_ = GetTickCount64(), pictures_.clear(), target_.Reset(); }
    void tick() {  // call often: moves the previews
        if (!open()) return;
        const int f = int(GetTickCount64() / 125);
        if (f != frame_) { frame_ = f; if (quran && !dragging_ && !louding_) lay(); paint(); }  // the time of the recitation runs on
    }
    // For tests: draws into a picture instead of the screen, and presses things by name.
    std::vector<std::wstring> labels() { lay(); std::vector<std::wstring> v; for (const Item& i : items_) v.push_back(i.text); return v; }
    bool press(const std::wstring& text) { lay(); for (size_t i = 0; i < items_.size(); i++) if (items_[i].text == text) return use(items_[i]), true; return false; }
    void slide(float share) { setTime(share); }
    void picture(IWICBitmap* to, float scale) {
        factories();
        Microsoft::WRL::ComPtr<ID2D1RenderTarget> t;
        if (FAILED(d2d_->CreateWicBitmapRenderTarget(to, D2D1::RenderTargetProperties(D2D1_RENDER_TARGET_TYPE_DEFAULT, D2D1::PixelFormat(DXGI_FORMAT_B8G8R8A8_UNORM, D2D1_ALPHA_MODE_PREMULTIPLIED), 96 * scale, 96 * scale), &t))) return;
        pictures_.clear(), lay(), draw(t.Get()), pictures_.clear();
    }
    float tall() { lay(); return height_; }
    static constexpr float kWide = 440;

private:
    enum Kind { WorldTile, Segment, Chip, Slider, CityBox, SourceBox, SurahBox, SleepBox, PlayerButton, Loudness, SoundButton, MoreButton };
    struct Item { D2D1_RECT_F at; Kind kind; int group, value; std::wstring text; };
    struct Line { D2D1_RECT_F at; std::wstring text; int style; };  // 0 title, 1 label, 2 quiet, 3 hour
    template <class T> using Ptr = Microsoft::WRL::ComPtr<T>;

    Choice& c_;
    HWND window_ = nullptr;
    Ptr<ID2D1Factory> d2d_;
    Ptr<IDWriteFactory> write_;
    Ptr<IDWriteTextFormat> title_, text_, small_, center_, smallCenter_, signs_;
    Ptr<IWICImagingFactory> wic_;
    Ptr<ID2D1HwndRenderTarget> target_;
    std::vector<Ptr<ID2D1Bitmap>> pictures_;
    std::vector<Item> items_;
    std::vector<Line> lines_;
    std::vector<float> rules_;
    float height_ = 400, scale_ = 1;
    int focus_ = -1, hot_ = -1, frame_ = 0;
    bool dragging_ = false, louding_ = false, busy_ = false;
    ULONGLONG closed_ = 0, opened_ = 0;

    void factories() {
        if (d2d_) return;
        D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED, d2d_.GetAddressOf());
        DWriteCreateFactory(DWRITE_FACTORY_TYPE_SHARED, __uuidof(IDWriteFactory), reinterpret_cast<IUnknown**>(write_.GetAddressOf()));
        CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&wic_));
        auto font = [&](float size, DWRITE_FONT_WEIGHT weight, bool middle, Ptr<IDWriteTextFormat>& f) {
            write_->CreateTextFormat(L"Segoe UI", nullptr, weight, DWRITE_FONT_STYLE_NORMAL, DWRITE_FONT_STRETCH_NORMAL, size, L"en-us", &f);
            f->SetParagraphAlignment(DWRITE_PARAGRAPH_ALIGNMENT_CENTER), f->SetWordWrapping(DWRITE_WORD_WRAPPING_NO_WRAP);
            if (middle) f->SetTextAlignment(DWRITE_TEXT_ALIGNMENT_CENTER);
        };
        font(17, DWRITE_FONT_WEIGHT_SEMI_BOLD, false, title_), font(13.5f, DWRITE_FONT_WEIGHT_NORMAL, false, text_), font(12, DWRITE_FONT_WEIGHT_NORMAL, false, small_);
        font(13.5f, DWRITE_FONT_WEIGHT_NORMAL, true, center_), font(12.5f, DWRITE_FONT_WEIGHT_NORMAL, true, smallCenter_);
        write_->CreateTextFormat(L"Segoe MDL2 Assets", nullptr, DWRITE_FONT_WEIGHT_NORMAL, DWRITE_FONT_STYLE_NORMAL, DWRITE_FONT_STRETCH_NORMAL, 15, L"en-us", &signs_);
        signs_->SetParagraphAlignment(DWRITE_PARAGRAPH_ALIGNMENT_CENTER), signs_->SetTextAlignment(DWRITE_TEXT_ALIGNMENT_CENTER);
    }
    float width(const std::wstring& s, IDWriteTextFormat* f) {
        Ptr<IDWriteTextLayout> l;
        DWRITE_TEXT_METRICS m{};
        if (SUCCEEDED(write_->CreateTextLayout(s.c_str(), UINT32(s.size()), f, 1000, 100, &l))) l->GetMetrics(&m);
        return m.width;
    }
    static std::wstring clock(int h, int m) { wchar_t t[8]; swprintf(t, 8, L"%02d:%02d", h, m); return t; }
    static std::wstring wide(const char* s) { return {s, s + strlen(s)}; }
    static SYSTEMTIME utc() { SYSTEMTIME t; GetSystemTime(&t); return t; }
    size_t chosen() const { for (size_t i = 0; i < worlds.size(); i++) if (worlds[i].id == c_.world) return i; return 0; }

    // Decides where everything is. All sizes are for a normal screen; Windows scales them.
    void lay() {
        factories();
        items_.clear(), lines_.clear(), rules_.clear();
        constexpr float P = 16, L = 106;
        float y = 12;
        lines_.push_back({{P, y, 300, y + 32}, L"Rainy Desk", 0});
        items_.push_back({{kWide - P - 34, y - 1, kWide - P, y + 33}, SoundButton, 0, 0, c_.sound ? L"Sound is on" : L"Sound is off"});
        y += 42;
        const float gap = 8, w = (kWide - 2 * P - 3 * gap) / 4, h = w * 9 / 16;
        int cell = 0;
        for (size_t i = 0; i < worlds.size(); i++) {
            const int span = i || worlds.size() % 4 == 0 ? 1 : 2;  // the first one is wide where that fills the rows
            const float x = P + float(cell % 4) * (w + gap), top = y + float(cell / 4) * (h + 27);
            items_.push_back({{x, top, x + w * float(span) + gap * float(span - 1), top + h}, WorldTile, 0, int(i), worlds[i].name});
            cell += span;
        }
        y += float((cell + 3) / 4) * (h + 27) + 2;
        auto segments = [&](const wchar_t* label, int group, std::initializer_list<const wchar_t*> names) {
            rules_.push_back(y), y += 11;
            lines_.push_back({{P, y, L, y + 30}, label, 1});
            float x = L + 2;
            int v = 0;
            for (const wchar_t* n : names) { const float wide = width(n, center_.Get()) + 26; items_.push_back({{x, y + 2, x + wide, y + 28}, Segment, group, v++, n}), x += wide; }
            y += 36;
        };
        if (quran) {
            const Recital& q = *quran;
            const auto state = q.state();
            rules_.push_back(y), y += 11;
            lines_.push_back({{P, y, L, y + 30}, L"Quran", 1});
            items_.push_back({{L, y, kWide - P, y + 30}, SourceBox, 0, 0, called(q.source())});
            y += 36;
            wchar_t t[24];
            const int s = int(q.time());
            swprintf(t, 24, s >= 3600 ? L"%d:%02d:%02d" : L"%.0d%d:%02d", s >= 3600 ? s / 3600 : 0, s >= 3600 ? s / 60 % 60 : s / 60, s % 60);
            lines_.push_back({{P, y, L, y + 30}, state == Recital::Off ? L"Stopped" : state == Recital::Loading ? L"Connecting" : state == Recital::Failed ? L"No connection" : state == Recital::Paused ? L"Paused" : q.surahs() ? t : L"Live", 2});
            const float right = kWide - P - 3 * 40 - 2 * 4;
            if (q.surahs()) items_.push_back({{L, y, right - 8, y + 30}, SurahBox, 0, 0, std::to_wstring(q.surah()) + L"  " + kSurahs[q.surah() - 1].latin});
            else lines_.push_back({{L + 2, y, right - 8, y + 30}, q.now().about, 2});
            const bool plays = state == Recital::Playing || state == Recital::Loading;
            for (int i = 0; i < 3; i++) items_.push_back({{right + 44 * float(i), y, right + 44 * float(i) + 40, y + 30}, PlayerButton, 0, i, i == 0 ? L"Previous" : i == 2 ? L"Next" : plays ? L"Pause" : L"Play"});
            y += 36;
            float x = L + 2;
            if (q.surahs()) { int v = 0; for (const wchar_t* n : {L"In order", L"Shuffle", L"Repeat"}) { const float wide = width(n, center_.Get()) + 18; items_.push_back({{x, y + 2, x + wide, y + 28}, Segment, 2, v++, n}), x += wide; } }
            items_.push_back({{x + (q.surahs() ? 34.f : 24.f), y + 3, kWide - P, y + 27}, Loudness, 0, 0, L"Volume of the recitation"});
            y += 38;
            lines_.push_back({{P, y, L, y + 30}, L"Sleep timer", 1});
            items_.push_back({{L, y, kWide - P, y + 30}, SleepBox, 0, 0, sleeping(q)});
            y += 40;
        }
        segments(L"Time of day", 0, {L"Auto", L"Manual"});
        if (c_.minutes < 0) lines_.push_back({{L, y, kWide - P, y + 24}, L"Follows the real sun in " + wide(prayer::here.name), 2});
        else items_.push_back({{L, y, kWide - P - 52, y + 24}, Slider, 0, 0, L"Hour"}), lines_.push_back({{kWide - P - 44, y, kWide - P, y + 24}, clock(c_.minutes / 60, c_.minutes % 60), 3});
        y += 33;
        segments(L"Weather", 1, {L"Auto", L"Random", L"Manual"});
        if (c_.sky != Choice::Manual) lines_.push_back({{L, y, kWide - P, y + 24}, c_.sky == Choice::Auto ? L"Changes by itself, slowly and naturally" : L"A surprise every quarter of an hour", 2}), y += 33;
        else {
            const WorldInfo& now = worlds[chosen()];
            float x = L;
            for (size_t i = 0; i < now.kinds.size(); i++) {
                const float wide = width(now.kindNames[i], smallCenter_.Get()) + 22;
                if (x + wide > kWide - P) x = L, y += 31;
                items_.push_back({{x, y, x + wide, y + 25}, Chip, 0, int(now.kinds[i]), now.kindNames[i]}), x += wide + 6;
            }
            y += 34;
        }
        rules_.push_back(y), y += 11;
        lines_.push_back({{P, y, L, y + 30}, L"Adhan city", 1});
        items_.push_back({{L, y, kWide - P, y + 30}, CityBox, 0, 0, wide(prayer::here.name)});
        y += 35;
        const auto [which, at] = Choice::next(utc());
        lines_.push_back({{L, y, kWide - P, y + 22}, L"Next adhan: " + wide(prayer::kNames[which]) + L" at " + clock(at.wHour, at.wMinute), 2});
        items_.push_back({{kWide - P - 66, y - 1, kWide - P, y + 24}, MoreButton, 0, 0, L"More"});
        height_ = y + 34;
    }

    void picturesFrom(ID2D1RenderTarget* t) {
        pictures_.resize(worlds.size());
        for (size_t i = 0; i < worlds.size(); i++) {
            Ptr<IWICBitmapDecoder> d;
            Ptr<IWICBitmapFrameDecode> f;
            Ptr<IWICFormatConverter> v;
            if (worlds[i].preview.empty() || FAILED(wic_->CreateDecoderFromFilename(worlds[i].preview.c_str(), nullptr, GENERIC_READ, WICDecodeMetadataCacheOnDemand, &d)) || FAILED(d->GetFrame(0, &f)) || FAILED(wic_->CreateFormatConverter(&v))) continue;
            v->Initialize(f.Get(), GUID_WICPixelFormat32bppPBGRA, WICBitmapDitherTypeNone, nullptr, 0, WICBitmapPaletteTypeCustom);
            t->CreateBitmapFromWicBitmap(v.Get(), nullptr, &pictures_[i]);
        }
    }
    void draw(ID2D1RenderTarget* t) {
        if (pictures_.empty()) picturesFrom(t);
        Ptr<ID2D1SolidColorBrush> b;
        auto ink = [&](UINT32 rgb, float a = 1) { if (!b) t->CreateSolidColorBrush(D2D1::ColorF(rgb, a), &b); else b->SetColor(D2D1::ColorF(rgb, a)); return b.Get(); };
        constexpr UINT32 kBack = 0x1C1613, kText = 0xF4EBDF, kSoft = 0xBFB0A0, kAmber = 0xEFB56A, kDark = 0x241708, kGlaze = 0xFFECD6;
        auto round = [](const D2D1_RECT_F& r, float k) { return D2D1::RoundedRect(r, k, k); };
        auto grow = [](D2D1_RECT_F r, float k) { return D2D1_RECT_F{r.left - k, r.top - k, r.right + k, r.bottom + k}; };
        auto words = [&](const std::wstring& s, const D2D1_RECT_F& r, IDWriteTextFormat* f, ID2D1Brush* c) { t->DrawTextW(s.c_str(), UINT32(s.size()), f, r, c, D2D1_DRAW_TEXT_OPTIONS_CLIP); };
        t->BeginDraw();
        t->Clear(D2D1::ColorF(kBack));
        for (float y : rules_) t->DrawLine({16, y + 0.5f}, {kWide - 16, y + 0.5f}, ink(kGlaze, 0.13f));
        for (const Line& l : lines_) words(l.text, l.at, l.style == 0 ? title_.Get() : l.style == 2 ? small_.Get() : text_.Get(), ink(l.style == 2 ? kSoft : kText));
        for (int g = 0; g < 3; g++) {  // one quiet frame around each row of switches
            D2D1_RECT_F all{1e9f, 0, 0, 0};
            for (const Item& i : items_) if (i.kind == Segment && i.group == g) all = {std::min(all.left, i.at.left), i.at.top, std::max(all.right, i.at.right), i.at.bottom};
            if (all.right > 0) t->FillRoundedRectangle(round(grow(all, 2), 8), ink(kGlaze, 0.08f));
        }
        for (size_t n = 0; n < items_.size(); n++) {
            const Item& i = items_[n];
            const bool hot = int(n) == hot_;
            const D2D1_RECT_F& r = i.at;
            if (i.kind == WorldTile) {
                const bool on = size_t(i.value) == chosen();
                if (ID2D1Bitmap* p = pictures_[size_t(i.value)].Get()) {
                    // a sheet of 6 x 4 frames, played as a loop
                    const auto all = p->GetSize();
                    const float fw = all.width / 6, fh = all.height / 4, cut = fw * (r.bottom - r.top) / (r.right - r.left);
                    const int f = frame_ % 24;
                    const float x = float(f % 6) * fw, y = float(f / 6) * fh + std::max(0.f, (fh - cut) * 0.55f);
                    t->DrawBitmap(p, r, 1, D2D1_BITMAP_INTERPOLATION_MODE_LINEAR, D2D1_RECT_F{x + 0.5f, y, x + fw - 0.5f, std::min(y + cut, float(f / 6 + 1) * fh)});
                } else t->FillRectangle(r, ink(kGlaze, 0.1f));
                t->DrawRoundedRectangle(round(grow(r, on ? 1.5f : 0.5f), on ? 5.f : 3.f), ink(on ? kAmber : kGlaze, on ? 1 : hot ? 0.5f : 0.16f), on ? 2.4f : 1);
                words(i.text, {r.left, r.bottom + 2, r.right + 6, r.bottom + 21}, small_.Get(), ink(on ? kAmber : hot ? kText : kSoft));
            } else if (i.kind == Segment) {
                const bool on = i.group == 2 ? quran && quran->order.after == i.value : i.group ? c_.sky == i.value : (c_.minutes >= 0) == bool(i.value);
                if (on || hot) t->FillRoundedRectangle(round(r, 6), ink(on ? kAmber : kGlaze, on ? 1 : 0.08f));
                words(i.text, r, center_.Get(), ink(on ? kDark : kSoft));
            } else if (i.kind == Chip) {
                const bool on = c_.kind == i.value;
                t->FillRoundedRectangle(round(r, 7), ink(kGlaze, hot ? 0.16f : 0.08f));
                if (on) t->DrawRoundedRectangle(round(grow(r, -0.8f), 6.4f), ink(kAmber), 1.6f);
                words(i.text, r, smallCenter_.Get(), ink(on ? kAmber : kText));
            } else if (i.kind == PlayerButton) {
                t->FillRoundedRectangle(round(r, 7), ink(i.value == 1 ? kAmber : kGlaze, i.value == 1 ? (hot ? 1 : 0.88f) : hot ? 0.18f : 0.08f));
                words(i.value == 0 ? L"\uE892" : i.value == 2 ? L"\uE893" : i.text == L"Pause" ? L"\uE769" : L"\uE768", r, signs_.Get(), ink(i.value == 1 ? kDark : kText));
            } else if (i.kind == Slider || i.kind == Loudness) {
                if (i.kind == Loudness) words(L"\uE767", {r.left - 26, r.top, r.left - 4, r.bottom}, signs_.Get(), ink(kSoft));
                const float mid = (r.top + r.bottom) / 2, k = i.kind == Loudness ? (quran ? quran->volume : 0) : float(c_.minutes) / 1439, x = r.left + 9 + (r.right - r.left - 18) * k;
                t->FillRoundedRectangle(round({r.left, mid - 2, r.right, mid + 2}, 2), ink(kGlaze, 0.2f));
                t->FillRoundedRectangle(round({r.left, mid - 2, x, mid + 2}, 2), ink(kAmber));
                t->FillEllipse(D2D1::Ellipse({x, mid}, hot || (i.kind == Loudness ? louding_ : dragging_) ? 9.f : 8.f, hot || (i.kind == Loudness ? louding_ : dragging_) ? 9.f : 8.f), ink(kAmber));
            } else if (i.kind == CityBox || i.kind == SourceBox || i.kind == SurahBox || i.kind == SleepBox) {
                t->FillRoundedRectangle(round(r, 7), ink(kGlaze, hot ? 0.16f : 0.08f));
                words(i.text, {r.left + 12, r.top, r.right - 30, r.bottom}, text_.Get(), ink(kText));
                const float x = r.right - 18, y = (r.top + r.bottom) / 2;
                t->DrawLine({x - 5, y - 2.5f}, {x, y + 2.5f}, ink(kSoft), 1.6f), t->DrawLine({x, y + 2.5f}, {x + 5, y - 2.5f}, ink(kSoft), 1.6f);
            } else if (i.kind == MoreButton) {
                if (hot) t->FillRoundedRectangle(round(r, 7), ink(kGlaze, 0.12f));
                words(i.text, r, smallCenter_.Get(), ink(hot ? kText : kSoft));
            } else {  // the loudspeaker
                if (hot) t->FillRoundedRectangle(round(r, 8), ink(kGlaze, 0.12f));
                const float x = r.left + 8, y = (r.top + r.bottom) / 2;
                Ptr<ID2D1PathGeometry> g;
                Ptr<ID2D1GeometrySink> s;
                d2d_->CreatePathGeometry(&g), g->Open(&s);
                s->BeginFigure({x, y - 3}, D2D1_FIGURE_BEGIN_FILLED);
                for (D2D1_POINT_2F p : {D2D1_POINT_2F{x + 4, y - 3}, {x + 9, y - 7.5f}, {x + 9, y + 7.5f}, {x + 4, y + 3}, {x, y + 3}}) s->AddLine(p);
                s->EndFigure(D2D1_FIGURE_END_CLOSED);
                auto arc = [&](float k) { s->BeginFigure({x + 9 + k * 0.62f, y - k}, D2D1_FIGURE_BEGIN_HOLLOW), s->AddArc({{x + 9 + k * 0.62f, y + k}, {k * 1.25f, k * 1.25f}, 0, D2D1_SWEEP_DIRECTION_CLOCKWISE, D2D1_ARC_SIZE_SMALL}), s->EndFigure(D2D1_FIGURE_END_OPEN); };
                if (c_.sound) arc(3.4f), arc(6.8f);
                s->Close();
                ID2D1Brush* c = ink(c_.sound ? kAmber : kSoft);
                t->FillGeometry(g.Get(), c), t->DrawGeometry(g.Get(), c, 1.7f);
                if (!c_.sound) t->DrawLine({x + 12.5f, y - 3.5f}, {x + 19.5f, y + 3.5f}, c, 1.7f), t->DrawLine({x + 19.5f, y - 3.5f}, {x + 12.5f, y + 3.5f}, c, 1.7f);
            }
            if (int(n) == focus_) t->DrawRoundedRectangle(round(grow(r, 3.5f), 8), ink(kText), 1.6f);
        }
        t->DrawRectangle({0.5f, 0.5f, kWide - 0.5f, height_ - 0.5f}, ink(kGlaze, 0.16f));
        if (t->EndDraw() == D2DERR_RECREATE_TARGET) target_.Reset(), pictures_.clear();
    }

    void make() {
        if (window_) return;
        factories();
        WNDCLASSW c{};
        c.lpfnWndProc = proc, c.hInstance = GetModuleHandleW(nullptr), c.lpszClassName = L"RainyDeskMenu", c.hCursor = LoadCursorW(nullptr, IDC_ARROW), c.style = CS_DROPSHADOW;
        RegisterClassW(&c);
        window_ = CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_TOPMOST, c.lpszClassName, L"Rainy Desk settings", WS_POPUP, 0, 0, 10, 10, nullptr, nullptr, c.hInstance, this);
    }
    // In the corner next to the tray, wherever the taskbar is.
    void place() {
        lay();
        POINT p;
        GetCursorPos(&p);
        MONITORINFO m{sizeof m, {}, {}, 0};
        GetMonitorInfoW(MonitorFromPoint(p, MONITOR_DEFAULTTOPRIMARY), &m);
        scale_ = float(GetDpiForSystem()) / 96;
        const RECT a = m.rcWork;
        scale_ = std::min(scale_, float(a.bottom - a.top - 16) / height_);  // never taller than the screen
        const int w = int(kWide * scale_ + 0.5f), h = int(height_ * scale_ + 0.5f);
        const bool left = m.rcMonitor.left != a.left, top = m.rcMonitor.top != a.top;
        SetWindowPos(window_, HWND_TOPMOST, left ? a.left + 8 : a.right - w - 8, top ? a.top + 8 : a.bottom - h - 8, w, h, SWP_NOACTIVATE);
        SetWindowRgn(window_, CreateRoundRectRgn(0, 0, w + 1, h + 1, int(18 * scale_), int(18 * scale_)), TRUE);
        if (target_) target_->Resize({UINT32(w), UINT32(h)}), target_->SetDpi(96 * scale_, 96 * scale_);
    }
    void paint() {
        if (!open()) return;
        if (!target_) {
            RECT r;
            GetClientRect(window_, &r);
            if (FAILED(d2d_->CreateHwndRenderTarget(D2D1::RenderTargetProperties(D2D1_RENDER_TARGET_TYPE_DEFAULT, D2D1::PixelFormat(), 96 * scale_, 96 * scale_), D2D1::HwndRenderTargetProperties(window_, {UINT32(r.right), UINT32(r.bottom)}, D2D1_PRESENT_OPTIONS_IMMEDIATELY), &target_))) return;
            pictures_.clear();
        }
        draw(target_.Get());
    }
    void again() { if (window_) place(), paint(); else lay(); }

    void setTime(float share) { c_.minutes = std::clamp(int(share * 1439 / 5 + 0.5f) * 5, 0, 1435); if (changed) changed(Time); }
    void use(const Item i) {
        switch (i.kind) {
            case WorldTile:
                if (c_.world == worlds[size_t(i.value)].id) return;
                c_.world = worlds[size_t(i.value)].id;
                { const auto& k = worlds[size_t(i.value)].kinds; if (std::find(k.begin(), k.end(), c_.kind) == k.end()) c_.kind = k[0]; }  // the old weather may not exist there
                if (changed) changed(World);
                break;
            case Segment:
                if (i.group == 2) { if (quran) quran->order.after = i.value, quran->changed = true; if (changed) changed(Quran); break; }
                if (i.group) c_.sky = i.value;
                else if (!i.value) c_.minutes = -1;
                else if (c_.minutes < 0) { const SYSTEMTIME l = Choice::local(utc()); c_.minutes = (l.wHour * 60 + l.wMinute) / 5 * 5; }
                if (changed) changed(i.group ? Sky : Time);
                break;
            case Chip: c_.kind = i.value; if (changed) changed(Sky); break;
            case SoundButton: c_.sound = !c_.sound; if (changed) changed(Sound); break;
            case CityBox: cities(i.at); break;
            case SourceBox: sources(i.at); break;
            case SurahBox: surahs(i.at); break;
            case SleepBox: sleeps(i.at); break;
            case PlayerButton: if (quran) i.value == 1 ? quran->toggle() : quran->turn(i.value - 1); if (changed) changed(Quran); break;
            case Loudness: break;
            case MoreButton: if (changed) { hide(); changed(More); } return;
            case Slider: break;
        }
        again();
    }
    void cities(const D2D1_RECT_F& r) {
        if (!window_) return;
        HMENU m = CreatePopupMenu();
        for (int i = 0; i < prayer::kCityCount; i++) AppendMenuW(m, MF_STRING | (i == c_.city ? MF_CHECKED : 0) | (i && i % 14 == 0 ? MF_MENUBARBREAK : 0), UINT_PTR(i + 1), wide(prayer::kCities[i].name).c_str());
        if (const int id = popup(m, r); id > 0) setCity(id - 1);
    }
    int popup(HMENU m, const D2D1_RECT_F& r) {
        POINT p{LONG(r.left * scale_), LONG(r.top * scale_)};
        ClientToScreen(window_, &p);
        busy_ = true;
        const int id = TrackPopupMenu(m, TPM_RETURNCMD | TPM_NONOTIFY | TPM_BOTTOMALIGN, p.x, p.y, 0, window_, nullptr);
        busy_ = false;
        DestroyMenu(m);
        if (id <= 0 && GetForegroundWindow() != window_) hide();
        return id;
    }
    static std::wstring called(int source) { const Source& s = kSources[source]; return s.kind == Source::Reciter ? std::wstring(s.name) + L", " + s.about : s.name; }
    void sources(const D2D1_RECT_F& r) {
        if (!window_ || !quran) return;
        HMENU m = CreatePopupMenu();
        auto head = [&](const wchar_t* s, bool next) { AppendMenuW(m, MF_STRING | MF_GRAYED | (next ? MF_MENUBARBREAK : 0), 0, s); };
        for (int i = 0; i < kSourceCount; i++) {
            if (i == 0) head(L"Live and radio", false);
            if (i == kFirstReciter) AppendMenuW(m, MF_SEPARATOR, 0, nullptr), head(L"Whole surahs, reading of Warsh", false);
            if (i > kFirstReciter && kSources[i].about[0] == L'H' && kSources[i - 1].about[0] == L'W') head(L"Whole surahs, reading of Hafs", true);
            AppendMenuW(m, MF_STRING | (i == quran->source() ? MF_CHECKED : 0), UINT_PTR(i + 1), called(i).c_str());
        }
        if (const int id = popup(m, r); id > 0) setRecital(id - 1, quran->surah());
    }
    void surahs(const D2D1_RECT_F& r) {
        if (!window_ || !quran) return;
        HMENU m = CreatePopupMenu();
        for (int i = 1; i <= 114; i++) AppendMenuW(m, MF_STRING | (i == quran->surah() ? MF_CHECKED : 0) | (i > 1 && i % 23 == 1 ? MF_MENUBARBREAK : 0), UINT_PTR(i), (std::to_wstring(i) + L"  " + kSurahs[i - 1].latin + L"\t" + kSurahs[i - 1].arabic).c_str());
        if (const int id = popup(m, r); id > 0) setRecital(quran->source(), id);
    }
    static std::wstring sleeping(const Recital& q) {
        const int m = q.sleep.minutes;
        if (m == SleepTimer::Off) return L"Off";
        if (m == SleepTimer::Surah) return L"Stops after this surah";
        if (!q.sleep.counts()) return std::to_wstring(m) + L" minutes, from when you press play";
        const int left = q.sleep.left(GetTickCount64());
        return left > 1 ? L"Stops in " + std::to_wstring(left) + L" minutes" : L"Stops in less than a minute";
    }
    void sleeps(const D2D1_RECT_F& r) {
        if (!window_ || !quran) return;
        HMENU m = CreatePopupMenu();
        const int now = quran->sleep.minutes;
        AppendMenuW(m, MF_STRING | (now == SleepTimer::Off ? MF_CHECKED : 0), 1000, L"Off");
        AppendMenuW(m, MF_SEPARATOR, 0, nullptr);
        for (int v : SleepTimer::kChoices) AppendMenuW(m, MF_STRING | (now == v ? MF_CHECKED : 0), UINT_PTR(v), (std::to_wstring(v) + L" minutes").c_str());
        if (quran->surahs()) AppendMenuW(m, MF_SEPARATOR, 0, nullptr), AppendMenuW(m, MF_STRING | (now == SleepTimer::Surah ? MF_CHECKED : 0), 1001, L"After this surah");
        if (const int id = popup(m, r); id > 0) quran->sleepAfter(id == 1000 ? int(SleepTimer::Off) : id == 1001 ? int(SleepTimer::Surah) : id);
    }
public:
    void setRecital(int source, int surah) { if (quran) quran->choose(source, surah); if (changed) changed(Quran); }
    void setCity(int i) { c_.city = i, prayer::here = prayer::kCities[i]; if (changed) changed(City); }
private:
    int at(float x, float y) const {
        for (size_t i = 0; i < items_.size(); i++) { D2D1_RECT_F r = items_[i].at; if (items_[i].kind == WorldTile) r.bottom += 21; if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) return int(i); }
        return -1;
    }
    float share(float x, Kind which = Slider) const { for (const Item& i : items_) if (i.kind == which) return std::clamp((x - i.at.left - 9) / (i.at.right - i.at.left - 18), 0.f, 1.f); return 0; }

    LRESULT handle(UINT m, WPARAM w, LPARAM l) {
        const float x = float(GET_X_LPARAM(l)) / scale_, y = float(GET_Y_LPARAM(l)) / scale_;
        switch (m) {
            case WM_ACTIVATE: if (LOWORD(w) == WA_INACTIVE && !busy_) hide(); return 0;
            case WM_PAINT: ValidateRect(window_, nullptr), paint(); return 0;
            case WM_ERASEBKGND: return 1;
            case WM_CLOSE: hide(); return 0;
            case WM_MOUSEMOVE: {
                if (dragging_) { setTime(share(x)), lay(), paint(); return 0; }
                if (louding_) { quran->volume = share(x, Loudness), paint(); return 0; }
                TRACKMOUSEEVENT t{sizeof t, TME_LEAVE, window_, 0};
                TrackMouseEvent(&t);
                if (const int h = at(x, y); h != hot_) hot_ = h, paint();
                return 0;
            }
            case WM_MOUSELEAVE: hot_ = -1, paint(); return 0;
            case WM_LBUTTONDOWN:
                focus_ = -1;
                if (const int h = at(x, y); h >= 0 && items_[size_t(h)].kind == Slider) dragging_ = true, SetCapture(window_), setTime(share(x)), lay(), paint();
                else if (h >= 0 && items_[size_t(h)].kind == Loudness && quran) louding_ = true, SetCapture(window_), quran->volume = share(x, Loudness), paint();
                return 0;
            case WM_LBUTTONUP:
                if (dragging_) dragging_ = false, ReleaseCapture(), paint();
                else if (louding_) { louding_ = false, ReleaseCapture(), quran->changed = true, paint(); if (changed) changed(Quran); }
                else if (const int h = at(x, y); h >= 0) use(items_[size_t(h)]);
                return 0;
            case WM_KEYDOWN: {
                const int n = int(items_.size());
                if (w == VK_ESCAPE) hide();
                else if (w == VK_TAB) focus_ = ((focus_ < 0 ? (GetKeyState(VK_SHIFT) < 0 ? 0 : -1) : focus_) + (GetKeyState(VK_SHIFT) < 0 ? n - 1 : 1)) % n, paint();
                else if (focus_ >= 0 && focus_ < n) {
                    const Item i = items_[size_t(focus_)];
                    if (i.kind == Loudness && quran && (w == VK_LEFT || w == VK_RIGHT)) quran->louder(w == VK_LEFT ? -1 : 1), paint();
                    else if (i.kind == Slider && (w == VK_LEFT || w == VK_RIGHT)) c_.minutes = std::clamp(c_.minutes + (w == VK_LEFT ? -15 : 15), 0, 1435), changed ? changed(Time) : void(), lay(), paint();
                    else if (w == VK_SPACE || w == VK_RETURN) use(i), focus_ = std::min(focus_, int(items_.size()) - 1), paint();
                    else if (w == VK_LEFT || w == VK_UP) focus_ = (focus_ + n - 1) % n, paint();
                    else if (w == VK_RIGHT || w == VK_DOWN) focus_ = (focus_ + 1) % n, paint();
                }
                return 0;
            }
        }
        return DefWindowProcW(window_, m, w, l);
    }
    static LRESULT CALLBACK proc(HWND h, UINT m, WPARAM w, LPARAM l) {
        if (m == WM_NCCREATE) SetWindowLongPtrW(h, GWLP_USERDATA, LONG_PTR(reinterpret_cast<CREATESTRUCTW*>(l)->lpCreateParams)), reinterpret_cast<Menu*>(reinterpret_cast<CREATESTRUCTW*>(l)->lpCreateParams)->window_ = h;
        if (Menu* me = reinterpret_cast<Menu*>(GetWindowLongPtrW(h, GWLP_USERDATA)); me && me->window_) return me->handle(m, w, l);
        return DefWindowProcW(h, m, w, l);
    }
};
