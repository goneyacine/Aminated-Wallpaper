// Living on the Windows desktop: behind the icons, tray menu, pausing when nobody can see us, start with Windows.
#pragma once
#include <windows.h>
#include <dwmapi.h>
#include <shellapi.h>
#include <shlobj.h>
#include <shlwapi.h>
#include <wrl/client.h>

#include <filesystem>
#include <string>
#include <vector>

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

// Can one not see through this window? Many programs mark theirs as layered and still paint all of it.
inline bool solid(HWND h) {
    const LONG_PTR style = GetWindowLongPtrW(h, GWL_EXSTYLE);
    RECT box;
    if (GetWindowRgnBox(h, &box) != ERROR) return false;  // cut into another shape
    if (!(style & WS_EX_LAYERED)) return true;
    BYTE alpha = 0;
    DWORD how = 0;
    return !(style & WS_EX_TRANSPARENT) && GetLayeredWindowAttributes(h, nullptr, &alpha, &how) && !(how & LWA_COLORKEY) && (!(how & LWA_ALPHA) || alpha == 255);
}
// What is left of `free` when these windows lie on it. Lines of one or two points between windows do not count.
inline bool hides(const RECT& free, const std::vector<RECT>& windows) {
    const HRGN rest = CreateRectRgnIndirect(&free), one = CreateRectRgn(0, 0, 0, 0);
    for (const RECT& r : windows) SetRectRgn(one, r.left, r.top, r.right, r.bottom), CombineRgn(rest, rest, one, RGN_DIFF);
    std::vector<char> data(GetRegionData(rest, 0, nullptr));
    bool seen = false;
    if (!data.empty() && GetRegionData(rest, DWORD(data.size()), reinterpret_cast<RGNDATA*>(data.data()))) {
        const auto* d = reinterpret_cast<const RGNDATA*>(data.data());
        const RECT* r = reinterpret_cast<const RECT*>(d->Buffer);
        for (DWORD i = 0; i < d->rdh.nCount; i++) seen |= r[i].right - r[i].left > 2 && r[i].bottom - r[i].top > 2;
    }
    DeleteObject(rest), DeleteObject(one);
    return !seen;
}
// True when a window, or several together, cover the whole working area, so drawing would be wasted.
inline bool covered() {
    MONITORINFO m{sizeof m, {}, {}, 0};
    GetMonitorInfoW(MonitorFromPoint({0, 0}, MONITOR_DEFAULTTOPRIMARY), &m);
    struct Ask { RECT work; bool yes; std::vector<RECT> parts; } ask{m.rcWork, false, {}};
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
        if (r.right - r.left > 40 && r.bottom - r.top > 40 && solid(h)) a.parts.push_back(r);
        return TRUE;
    }, reinterpret_cast<LPARAM>(&ask));
    return ask.yes || (ask.parts.size() > 1 && hides(ask.work, ask.parts));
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

inline std::wstring& nameNow() { static std::wstring n = L"RainyDesk"; return n; }  // under which Windows knows us; another one only for tests
inline const wchar_t* name() { return nameNow().c_str(); }
constexpr const wchar_t* kRun = L"Software\\Microsoft\\Windows\\CurrentVersion\\Run";
inline bool startsWithWindows() { return RegGetValueW(HKEY_CURRENT_USER, kRun, name(), RRF_RT_REG_SZ, nullptr, nullptr, nullptr) == ERROR_SUCCESS; }
inline void startWithWindows(bool on) {
    if (!on) { RegDeleteKeyValueW(HKEY_CURRENT_USER, kRun, name()); return; }
    wchar_t exe[MAX_PATH];
    GetModuleFileNameW(nullptr, exe, MAX_PATH);
    const std::wstring line = L"\"" + std::wstring(exe) + L"\" --wallpaper";
    RegSetKeyValueW(HKEY_CURRENT_USER, kRun, name(), REG_SZ, line.c_str(), DWORD((line.size() + 1) * sizeof(wchar_t)));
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

// ---- the installed copy: starts with Windows, has an entry in the Start menu and one in the list of apps, from where it can be removed
inline const wchar_t* title() { return !lstrcmpW(name(), L"RainyDesk") ? L"Rainy Desk" : name(); }
inline std::wstring entry() { return L"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\" + std::wstring(name()); }
inline std::filesystem::path shortcut(bool onDesktop) {  // opens the panel, because the icon next to the clock is easy to miss
    PWSTR at = nullptr;
    if (FAILED(SHGetKnownFolderPath(onDesktop ? FOLDERID_Desktop : FOLDERID_Programs, 0, nullptr, &at))) return {};
    const std::filesystem::path p = std::filesystem::path(at) / (std::wstring(title()) + (onDesktop ? L" menu.lnk" : L".lnk"));
    CoTaskMemFree(at);
    return p;
}
// Asks a copy that is already running to close. It saves everything first. `mine`: only when it runs from this very file.
inline void closeOther(bool mine = false) {
    if (mine) {
        wchar_t exe[MAX_PATH], other[MAX_PATH]{};
        DWORD id = 0, n = MAX_PATH;
        GetModuleFileNameW(nullptr, exe, MAX_PATH);
        GetWindowThreadProcessId(FindWindowW(L"RainyDesk", L"Rainy Desk menu"), &id);
        const HANDLE p = id ? OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, id) : nullptr;
        const bool same = p && QueryFullProcessImageNameW(p, 0, other, &n) && !lstrcmpiW(exe, other);
        if (p) CloseHandle(p);
        if (!same) return;
    }
    for (int i = 0; i < 40; i++) {
        const HWND h = FindWindowW(L"RainyDesk", L"Rainy Desk menu");
        if (!h) return;
        if (!i) PostMessageW(h, WM_CLOSE, 0, 0);
        Sleep(250);
    }
}
inline void install() {
    wchar_t exe[MAX_PATH];
    GetModuleFileNameW(nullptr, exe, MAX_PATH);
    const std::filesystem::path file = exe;
    CopyFileW(exe, std::filesystem::path(file).replace_extension(L".scr").c_str(), FALSE);  // the screensaver is the same program
    startWithWindows(true);
    Microsoft::WRL::ComPtr<IShellLinkW> link;
    Microsoft::WRL::ComPtr<IPersistFile> save;
    if (SUCCEEDED(CoCreateInstance(CLSID_ShellLink, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&link))) && SUCCEEDED(link.As(&save))) {
        link->SetPath(exe), link->SetArguments(L"--wallpaper"), link->SetWorkingDirectory(file.parent_path().c_str());
        for (const bool d : {false, true}) save->Save(shortcut(d).c_str(), TRUE);
    }
    auto put = [&](const wchar_t* key, const std::wstring& v) { RegSetKeyValueW(HKEY_CURRENT_USER, entry().c_str(), key, REG_SZ, v.c_str(), DWORD((v.size() + 1) * sizeof(wchar_t))); };
    const std::wstring quoted = L"\"" + file.wstring() + L"\"";
    put(L"DisplayName", title()), put(L"DisplayVersion", L"2.3"), put(L"DisplayIcon", file.wstring()), put(L"InstallLocation", file.parent_path().parent_path().wstring());
    put(L"UninstallString", quoted + L" --remove" + (lstrcmpW(name(), L"RainyDesk") ? L" --as " + std::wstring(name()) : L"")), put(L"URLInfoAbout", L"https://github.com/goneyacine/Aminated-Wallpaper");
    const DWORD one = 1, size = 2400000;
    for (const wchar_t* k : {L"NoModify", L"NoRepair"}) RegSetKeyValueW(HKEY_CURRENT_USER, entry().c_str(), k, REG_DWORD, &one, sizeof one);
    RegSetKeyValueW(HKEY_CURRENT_USER, entry().c_str(), L"EstimatedSize", REG_DWORD, &size, sizeof size);
}
// Undoes all of it. The large picture files go too, but only from a folder that was really installed. This small program cannot delete itself.
inline void remove(const Settings& s, bool ask) {
    if (ask && MessageBoxW(nullptr, L"Remove Rainy Desk from this computer?", title(), MB_YESNO | MB_ICONQUESTION) != IDYES) return;
    closeOther(true);
    wchar_t exe[MAX_PATH], v[MAX_PATH * 2]{};
    GetModuleFileNameW(nullptr, exe, MAX_PATH);
    const std::filesystem::path live = std::filesystem::path(exe).parent_path(), root = live.parent_path();
    if (isSaver()) useAsSaver(false, s);
    DWORD n = sizeof v;
    if (RegGetValueW(HKEY_CURRENT_USER, kRun, name(), RRF_RT_REG_SZ, nullptr, v, &n) == ERROR_SUCCESS && StrStrIW(v, exe)) startWithWindows(false);
    n = sizeof v, v[0] = 0;
    const bool installed = RegGetValueW(HKEY_CURRENT_USER, entry().c_str(), L"InstallLocation", RRF_RT_REG_SZ, nullptr, v, &n) == ERROR_SUCCESS && !lstrcmpiW(v, root.c_str());
    if (installed) {
        DeleteFileW(shortcut(false).c_str()), DeleteFileW(shortcut(true).c_str()), RegDeleteTreeW(HKEY_CURRENT_USER, entry().c_str());
        std::error_code none;
        if (!std::filesystem::exists(root / ".git", none)) std::filesystem::remove_all(live / "data", none), std::filesystem::remove_all(live / "cache", none);
    }
    if (!ask) return;
    MessageBoxW(nullptr, L"Rainy Desk is removed. A small folder is left. You can delete it now.", title(), MB_OK | MB_ICONINFORMATION);
    ShellExecuteW(nullptr, L"open", root.parent_path().c_str(), nullptr, nullptr, SW_SHOWNORMAL);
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
