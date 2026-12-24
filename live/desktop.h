// Living on the Windows desktop: behind the icons, tray menu, pausing when nobody can see us, start with Windows.
#pragma once
#include <windows.h>
#include <dwmapi.h>
#include <shellapi.h>

#include <filesystem>
#include <string>

namespace desktop {

// Windows keeps a hidden layer between the wallpaper picture and the icons. This asks for it.
inline HWND layer() {
    HWND progman = FindWindowW(L"Progman", nullptr);
    SendMessageTimeoutW(progman, 0x052C, 0xD, 0x1, SMTO_NORMAL, 1000, nullptr);
    HWND found = nullptr;
    EnumWindows([](HWND top, LPARAM out) -> BOOL {
        if (FindWindowExW(top, nullptr, L"SHELLDLL_DefView", nullptr))
            if (HWND w = FindWindowExW(nullptr, top, L"WorkerW", nullptr)) *reinterpret_cast<HWND*>(out) = w;
        return TRUE;
    }, reinterpret_cast<LPARAM>(&found));
    return found ? found : progman;
}

inline HWND icons() {
    HWND found = nullptr;
    EnumWindows([](HWND top, LPARAM out) -> BOOL {
        if (HWND v = FindWindowExW(top, nullptr, L"SHELLDLL_DefView", nullptr)) return *reinterpret_cast<HWND*>(out) = v, FALSE;
        return TRUE;
    }, reinterpret_cast<LPARAM>(&found));
    return found;
}
inline bool iconsShown() { HWND l = FindWindowExW(icons(), nullptr, L"SysListView32", nullptr); return l && IsWindowVisible(l); }
inline void toggleIcons() { SendMessageW(icons(), WM_COMMAND, 0x7402, 0); }  // the same command as View > Show desktop icons

// Puts the user's own wallpaper picture back on screen after we leave.
inline void repaint() {
    wchar_t file[MAX_PATH]{};
    SystemParametersInfoW(SPI_GETDESKWALLPAPER, MAX_PATH, file, 0);
    // if the picture file was deleted, Windows still has its own copy on screen: asking for the file again would turn the desktop black
    if (GetFileAttributesW(file) != INVALID_FILE_ATTRIBUTES) SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, file, 0);
    else RedrawWindow(layer(), nullptr, nullptr, RDW_INVALIDATE | RDW_ERASE | RDW_ALLCHILDREN | RDW_UPDATENOW);
}

// True when some window covers the whole working area, so drawing would be wasted.
inline bool covered() {
    MONITORINFO m{sizeof m, {}, {}, 0};
    GetMonitorInfoW(MonitorFromPoint({0, 0}, MONITOR_DEFAULTTOPRIMARY), &m);
    struct Ask { RECT work; bool yes; } ask{m.rcWork, false};
    EnumWindows([](HWND h, LPARAM p) -> BOOL {
        auto& a = *reinterpret_cast<Ask*>(p);
        if (!IsWindowVisible(h) || IsIconic(h)) return TRUE;
        int cloaked = 0;
        DwmGetWindowAttribute(h, DWMWA_CLOAKED, &cloaked, sizeof cloaked);
        wchar_t name[64]{};
        GetClassNameW(h, name, 64);
        const std::wstring c = name;
        if (cloaked || c == L"WorkerW" || c == L"Progman" || (GetWindowLongPtrW(h, GWL_EXSTYLE) & (WS_EX_TRANSPARENT | WS_EX_LAYERED)) == (WS_EX_TRANSPARENT | WS_EX_LAYERED)) return TRUE;
        RECT r;
        if (FAILED(DwmGetWindowAttribute(h, DWMWA_EXTENDED_FRAME_BOUNDS, &r, sizeof r))) GetWindowRect(h, &r);
        if (r.left <= a.work.left + 2 && r.top <= a.work.top + 2 && r.right >= a.work.right - 2 && r.bottom >= a.work.bottom - 2) return a.yes = true, FALSE;
        return TRUE;
    }, reinterpret_cast<LPARAM>(&ask));
    return ask.yes;
}

struct Settings {
    std::wstring file;
    explicit Settings(const std::filesystem::path& p) : file(p.wstring()) {}
    int get(const wchar_t* key, int normal) const { return GetPrivateProfileIntW(L"RainyDesk", key, normal, file.c_str()); }
    std::string word(const wchar_t* key, const char* normal, bool write = false) const {  // short plain words
        const std::wstring w(normal, normal + strlen(normal));
        if (write) return WritePrivateProfileStringW(L"RainyDesk", key, w.c_str(), file.c_str()), normal;
        wchar_t v[64]{};
        GetPrivateProfileStringW(L"RainyDesk", key, w.c_str(), v, 64, file.c_str());
        std::string out;
        for (const wchar_t* c = v; *c; c++) out += char(*c < 128 ? *c : '?');
        return out;
    }
    void set(const wchar_t* key, int v) const { WritePrivateProfileStringW(L"RainyDesk", key, std::to_wstring(v).c_str(), file.c_str()); }
};

constexpr const wchar_t* kRun = L"Software\\Microsoft\\Windows\\CurrentVersion\\Run";
inline bool startsWithWindows() { return RegGetValueW(HKEY_CURRENT_USER, kRun, L"RainyDesk", RRF_RT_REG_SZ, nullptr, nullptr, nullptr) == ERROR_SUCCESS; }
inline void startWithWindows(bool on) {
    if (!on) { RegDeleteKeyValueW(HKEY_CURRENT_USER, kRun, L"RainyDesk"); return; }
    wchar_t exe[MAX_PATH];
    GetModuleFileNameW(nullptr, exe, MAX_PATH);
    const std::wstring line = L"\"" + std::wstring(exe) + L"\" --wallpaper";
    RegSetKeyValueW(HKEY_CURRENT_USER, kRun, L"RainyDesk", REG_SZ, line.c_str(), DWORD((line.size() + 1) * sizeof(wchar_t)));
}

// Rainy Desk as the screensaver. What was set before is kept in our settings and comes back when it is switched off.
constexpr const wchar_t* kScreen = L"Control Panel\\Desktop";
inline std::wstring saverNow() {
    wchar_t v[MAX_PATH]{};
    DWORD n = sizeof v;
    return RegGetValueW(HKEY_CURRENT_USER, kScreen, L"SCRNSAVE.EXE", RRF_RT_REG_SZ, nullptr, v, &n) == ERROR_SUCCESS ? v : L"";
}
inline std::wstring saverOurs() {
    wchar_t exe[MAX_PATH], small[MAX_PATH]{};
    GetModuleFileNameW(nullptr, exe, MAX_PATH);
    const std::wstring file = std::filesystem::path(exe).replace_extension(L".scr").wstring();
    return GetShortPathNameW(file.c_str(), small, MAX_PATH) ? small : file;  // Windows is happier without spaces here
}
inline bool isSaver() { return !lstrcmpiW(saverNow().c_str(), saverOurs().c_str()); }
constexpr int kSaverWait = 600;  // seconds, used when Windows is set to never start a screensaver
inline int saverWait() { int v = 0; return SystemParametersInfoW(SPI_GETSCREENSAVETIMEOUT, 0, &v, 0) ? v : 0; }
inline void saverWait(int seconds) { SystemParametersInfoW(SPI_SETSCREENSAVETIMEOUT, UINT(seconds), nullptr, SPIF_UPDATEINIFILE | SPIF_SENDCHANGE); }
inline void useAsSaver(bool on, const Settings& s) {
    if (on && !isSaver()) {
        WritePrivateProfileStringW(L"RainyDesk", L"saverBefore", saverNow().c_str(), s.file.c_str());
        s.set(L"waitBefore", saverWait());
        if (!saverWait()) saverWait(kSaverWait);
    }
    std::wstring v = saverOurs();
    if (!on) {
        wchar_t old[MAX_PATH]{};
        GetPrivateProfileStringW(L"RainyDesk", L"saverBefore", L"", old, MAX_PATH, s.file.c_str());
        v = old;
        if (saverWait() == kSaverWait) saverWait(s.get(L"waitBefore", kSaverWait));  // unless the user chose another time since
    }
    if (v.empty()) RegDeleteKeyValueW(HKEY_CURRENT_USER, kScreen, L"SCRNSAVE.EXE");
    else RegSetKeyValueW(HKEY_CURRENT_USER, kScreen, L"SCRNSAVE.EXE", REG_SZ, v.c_str(), DWORD((v.size() + 1) * sizeof(wchar_t)));
    if (on) SystemParametersInfoW(SPI_SETSCREENSAVEACTIVE, TRUE, nullptr, SPIF_UPDATEINIFILE | SPIF_SENDCHANGE);
}

enum { Rain = 1, Adhan, Loud25, Loud50, Loud75, Loud100, Pause, Icons, Start, Saver, Credits, Quit, Tidy, Touching };

// False when Windows was too busy to take the icon, which happens right after sign-in: ask again later.
inline bool tray(HWND h, bool on) {
    NOTIFYICONDATAW n{};
    n.cbSize = sizeof n, n.hWnd = h, n.uID = 1, n.uFlags = NIF_ICON | NIF_MESSAGE | NIF_TIP, n.uCallbackMessage = WM_APP + 1, n.hIcon = LoadIconW(GetModuleHandleW(nullptr), MAKEINTRESOURCEW(1));
    lstrcpyW(n.szTip, L"Rainy Desk");
    return on ? Shell_NotifyIconW(NIM_ADD, &n) || Shell_NotifyIconW(NIM_MODIFY, &n) : Shell_NotifyIconW(NIM_DELETE, &n);
}

inline int menu(HWND h, bool rain, bool adhan, float volume, bool paused, bool touching) {
    HMENU m = CreatePopupMenu(), v = CreatePopupMenu();
    auto put = [](HMENU to, int id, const wchar_t* text, bool tick) { AppendMenuW(to, MF_STRING | (tick ? MF_CHECKED : 0), id, text); };
    for (int i = 0; i < 4; i++) put(v, Loud25 + i, (std::to_wstring(25 * (i + 1)) + L"%").c_str(), std::abs(volume - 0.25f * (i + 1)) < 0.05f);
    put(m, Rain, L"Rain and thunder", rain), put(m, Adhan, L"Adhan", adhan);
    AppendMenuW(m, MF_POPUP, UINT_PTR(v), L"Volume");
    AppendMenuW(m, MF_SEPARATOR, 0, nullptr);
    put(m, Touching, L"Touch the desk with the mouse", touching), put(m, Tidy, L"Tidy the desk", false);
    AppendMenuW(m, MF_SEPARATOR, 0, nullptr);
    put(m, Pause, L"Pause", paused), put(m, Icons, L"Show desktop icons", iconsShown()), put(m, Start, L"Start with Windows", startsWithWindows()), put(m, Saver, L"Use as screensaver", isSaver());
    AppendMenuW(m, MF_SEPARATOR, 0, nullptr);
    put(m, Credits, L"Credits", false), put(m, Quit, L"Quit", false);
    POINT p;
    GetCursorPos(&p), SetForegroundWindow(h);
    const int id = TrackPopupMenu(m, TPM_RETURNCMD | TPM_NONOTIFY | TPM_RIGHTBUTTON, p.x, p.y, 0, h, nullptr);
    DestroyMenu(m);
    return id;
}

}  // namespace desktop
