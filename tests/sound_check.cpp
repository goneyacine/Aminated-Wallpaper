// Runs the sound without speakers and prints how loud each part of the mix is.
#include <cstdio>
#include "../live/sound.h"
int main(int argc, char** argv) {  // argument 1 or 2: only that half
    const int half = argc > 1 ? std::atoi(argv[1]) : 0;
    CoInitializeEx(nullptr, COINIT_MULTITHREADED);
    Sound s("live/data/sound");
    s.volume = 0.5f;
    std::printf("engine %s, meter 0x%08lx\n", s.working() ? "running" : "missing", static_cast<unsigned long>(s.silent()));
    auto listen = [&](const char* what, double seconds, float rain, float wind, bool seen) {
        for (const ULONGLONG end = GetTickCount64() + ULONGLONG(seconds * 1000); GetTickCount64() < end;) s.update(1 / 64.f, rain, wind, seen), Sleep(15);
        float peak = 0, sum = 0;
        for (int i = 0; i < 24; i++) { s.update(1 / 30.f, rain, wind, seen), Sleep(33); const auto l = s.loudness(); peak = std::max(peak, l[0]), sum += l[1]; }
        std::printf("%-34s peak %.4f  average %.4f  (0x%08lx)\n", what, peak, sum / 24, static_cast<unsigned long>(s.last)), std::fflush(stdout);
    };
    if (half != 2) {
    listen("heavy rain and wind", 3, 1, 1.35f, true);
    listen("drizzle", 3, 0.45f, 0.75f, true);
    listen("clear night", 4, 0, 0.65f, true);
    s.thunder(0.1f), listen("thunder in heavy rain", 1.0, 1, 1.35f, true);
    listen("covered by a window", 7, 1, 1.35f, false);
    }
    if (half == 1) return 0;
    s.adhan(), listen("adhan while covered", 5, 1, 1.35f, false);
    listen("adhan with rain", 3, 1, 1.35f, true);
    s.adhanOn = false, s.hush(), listen("adhan switched off, rain again", 3, 1, 1.35f, true);
    s.rainOn = false, listen("rain switched off too", 6, 1, 1.35f, true);
    std::puts("finished");
}
