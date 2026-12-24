// The mouse on the desktop. Windows gives every click to the icons, so we listen before them and keep only
// the clicks that land on something of ours where no icon is. Runs on its own thread and answers at once.
#pragma once
#include <windows.h>
#include <oleacc.h>
#include <wrl/client.h>

#include <array>
#include <atomic>
#include <chrono>
#include <mutex>
#include <thread>
#include <vector>

class Touch {
public:
    static constexpr int kW = 240, kH = 135;           // the screen in coarse cells
    enum { Nothing = 0, Window = 200, Lamp = 201, Candle = 202, Player = 210 };  // 1 and up: a loose thing
    struct Event { enum Kind { Down, Up } kind; float x, y; int what; };

    std::atomic<int> played{0}, real{0}, slowest{0};  // for tests: mouse events from a program and from a hand, and the longest delay in microseconds

    ~Touch() { stop(); }
    // What can be touched in each cell. The picture thread keeps this up to date.
    void show(int cell, uint8_t what) { map_[size_t(cell)].store(what, std::memory_order_relaxed); }
    float x() const { return x_.load(std::memory_order_relaxed); }  // 0 to 1 across the screen
    float y() const { return y_.load(std::memory_order_relaxed); }
    bool over() const { return over_.load(std::memory_order_relaxed); }  // the pointer is on the free desktop
    bool holding() const { return holding_.load(std::memory_order_relaxed); }
    std::vector<Event> take() { std::lock_guard<std::mutex> l(lock_); return std::exchange(events_, {}); }

    // Own window: messages arrive the normal way.
    void pointer(float x, float y) { x_ = x, y_ = y, over_ = true, lastMove_ = GetTickCount64(); }
    void leave() { over_ = false; }
    void press(bool down) {
        if (down) { const int w = whatAt(x_, y_); if (w) holding_ = true, add({Event::Down, x_, y_, w}); }
        else if (holding_) holding_ = false, add({Event::Up, x_, y_, 0});
    }

    // Behind the icons. `listen` is off while a window covers the desktop: then no program's mouse passes through here at all.
    void start(int width, int height) {
        width_ = width, height_ = height, self_ = this;
        mouse_ = std::thread([this] { mouse(); });
        icons_ = std::thread([this] { icons(); });
        while (!thread_) Sleep(1);
    }
    void listen(bool on) {
        if (on == listening_ || !thread_) return;
        listening_ = on;
        PostThreadMessageW(thread_, WM_APP, on, 0);
        if (!on) release();
    }
    void stop() {
        if (!thread_) return;
        end_ = true;
        PostThreadMessageW(thread_, WM_QUIT, 0, 0);
        mouse_.join(), icons_.join();
        thread_ = 0, self_ = nullptr;
    }
    // Lets go if the button was released where we could not see it, for example under a password window.
    void check() { if (holding_ && GetTickCount64() - lastMove_ > 15000) release(); }

private:
    std::array<std::atomic<uint8_t>, size_t(kW) * kH> map_{}, icon_{};
    std::atomic<float> x_{-1}, y_{-1};
    std::atomic<bool> over_{false}, holding_{false}, end_{false};
    std::atomic<DWORD> thread_{0};
    std::atomic<ULONGLONG> lastMove_{0};
    std::mutex lock_;
    std::vector<Event> events_;
    std::thread mouse_, icons_;
    int width_ = 1, height_ = 1;
    std::atomic<bool> listening_{false};
    static inline Touch* self_ = nullptr;

    void add(Event e) { std::lock_guard<std::mutex> l(lock_); events_.push_back(e); }
    void release() { if (holding_.exchange(false)) add({Event::Up, x_, y_, 0}); }
public:
    int iconCells() const { int n = 0; for (const auto& c : icon_) n += c; return n; }

private:
    static int cell(float x, float y) { return x < 0 || y < 0 || x >= 1 || y >= 1 ? -1 : int(y * kH) * kW + int(x * kW); }
    int whatAt(float x, float y) const { const int c = cell(x, y); return c < 0 ? 0 : map_[size_t(c)].load(std::memory_order_relaxed); }
    bool iconAt(float x, float y) const { const int c = cell(x, y); return c >= 0 && icon_[size_t(c)].load(std::memory_order_relaxed); }
    static bool desktop(POINT p) {
        const HWND top = GetAncestor(WindowFromPoint(p), GA_ROOT);
        wchar_t name[32]{};
        GetClassNameW(top, name, 32);
        return !lstrcmpW(name, L"WorkerW") || !lstrcmpW(name, L"Progman");
    }

    // A menu, the Start screen or a taskbar window is open: the click is meant to close it, so it is not ours.
    static bool busy() {
        if (const HWND m = FindWindowW(L"#32768", nullptr); m && IsWindowVisible(m)) return true;
        wchar_t name[64]{};
        GetClassNameW(GetForegroundWindow(), name, 64);
        for (const wchar_t* c : {L"Windows.UI.Core.CoreWindow", L"NotifyIconOverflowWindow", L"Shell_TrayWnd", L"XamlExplorerHostIslandWindow", L"MultitaskingViewFrame"}) if (!lstrcmpW(name, c)) return true;
        return false;
    }

    static LRESULT CALLBACK hook(int code, WPARAM w, LPARAM l) {
        LARGE_INTEGER a, b, f;
        QueryPerformanceCounter(&a);
        const bool ours = keep(code, w, l);
        QueryPerformanceCounter(&b), QueryPerformanceFrequency(&f);
        if (Touch* t = self_; t && code == HC_ACTION) {
            (reinterpret_cast<const MSLLHOOKSTRUCT*>(l)->flags & LLMHF_INJECTED ? t->played : t->real)++;
            t->slowest = std::max(int(t->slowest), int((b.QuadPart - a.QuadPart) * 1000000 / f.QuadPart));
        }
        return ours ? 1 : CallNextHookEx(nullptr, code, w, l);
    }
    static bool keep(int code, WPARAM w, LPARAM l) {
        Touch* t = self_;
        if (code == HC_ACTION && t && t->listening_) {
            const POINT p = reinterpret_cast<const MSLLHOOKSTRUCT*>(l)->pt;
            const float x = float(p.x) / float(t->width_), y = float(p.y) / float(t->height_);
            if (w == WM_MOUSEMOVE) {
                t->x_ = x, t->y_ = y, t->lastMove_ = GetTickCount64();
                t->over_ = t->holding_ || (desktop(p) && !t->iconAt(x, y));
            } else if (w == WM_LBUTTONDOWN) {
                t->release();
                const int what = !t->iconAt(x, y) && desktop(p) && !busy() ? t->whatAt(x, y) : 0;
                if (what) { t->x_ = x, t->y_ = y, t->lastMove_ = GetTickCount64(), t->holding_ = true, t->add({Event::Down, x, y, what}); return true; }  // ours: Windows never sees it
            } else if (w == WM_LBUTTONUP && t->holding_) {
                t->release();
                return true;
            }
        }
        return false;
    }
    void mouse() {
        SetThreadDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
        SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);
        MSG m;
        PeekMessageW(&m, nullptr, 0, 0, PM_NOREMOVE);
        thread_ = GetCurrentThreadId();
        HHOOK h = nullptr;
        while (GetMessageW(&m, nullptr, 0, 0) > 0)
            if (m.message == WM_APP) {
                if (m.wParam && !h) h = SetWindowsHookExW(WH_MOUSE_LL, hook, GetModuleHandleW(nullptr), 0);
                if (!m.wParam && h) UnhookWindowsHookEx(h), h = nullptr;
            }
        if (h) UnhookWindowsHookEx(h);
    }
    // Where the icons are, asked the same way a screen reader asks. Only while the desktop is in view.
    void icons() {
        SetThreadDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
        CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);
        while (!end_) {
            if (listening_) {
                std::array<uint8_t, size_t(kW) * kH> now{};
                HWND list = nullptr;
                EnumWindows([](HWND top, LPARAM out) -> BOOL {
                    if (HWND v = FindWindowExW(top, nullptr, L"SHELLDLL_DefView", nullptr)) return *reinterpret_cast<HWND*>(out) = FindWindowExW(v, nullptr, L"SysListView32", nullptr), FALSE;
                    return TRUE;
                }, reinterpret_cast<LPARAM>(&list));
                Microsoft::WRL::ComPtr<IAccessible> a;
                if (list && IsWindowVisible(list) && SUCCEEDED(AccessibleObjectFromWindow(list, DWORD(OBJID_CLIENT), IID_PPV_ARGS(&a)))) {
                    long n = 0;
                    a->get_accChildCount(&n);
                    for (long i = 1; i <= n && !end_; i++) {
                        VARIANT v{};
                        v.vt = VT_I4, v.lVal = i;
                        long x, y, w, h;
                        if (a->accLocation(&x, &y, &w, &h, v) != S_OK) continue;
                        for (int k = std::max(0L, y * kH / height_); k <= std::min(long(kH) - 1, (y + h) * kH / height_); k++)
                            for (int j = std::max(0L, x * kW / width_); j <= std::min(long(kW) - 1, (x + w) * kW / width_); j++) now[size_t(k) * kW + size_t(j)] = 1;
                    }
                }
                for (size_t i = 0; i < now.size(); i++) icon_[i].store(now[i], std::memory_order_relaxed);
            }
            for (int i = 0; i < 12 && !end_; i++) Sleep(100);
        }
        CoUninitialize();
    }
};
