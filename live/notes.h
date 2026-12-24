// Which text hangs in which frame. Every five minutes one of the seven notes changes. It depends only on the clock.
#pragma once
#include <cmath>
#include <numeric>

namespace notes {

constexpr int kWide = 4, kSmall = 3, kFrames = kWide + kSmall;  // frames 0-3 are wide, 4-6 small
constexpr double kEvery = 300, kFade = 5;                       // seconds
constexpr int kOrder[kFrames] = {0, 4, 1, 5, 2, 6, 3};          // so that neighbors never change one after the other

struct Shown { int before, now; float fade; };  // fade: 0 only `before`, 1 only `now`

// A walk through all texts of a pool that visits each once before any comes back.
inline int text(long long number, int count) {
    int step = std::max(1, int(count * 0.38));
    while (std::gcd(step, count) != 1) step++;
    return int(((number % count + count) % count) * step % count);
}

inline Shown at(double seconds, int frame, int wideCount, int smallCount) {
    const long long tick = (long long)std::floor(seconds / kEvery);
    int place = 0;
    while (kOrder[place] != frame) place++;
    const long long last = tick - (((tick - place) % kFrames) + kFrames) % kFrames, round = (last - place) / kFrames;  // this frame's latest change
    const bool wide = frame < kWide;
    const int each = wide ? kWide : kSmall, rank = wide ? frame : frame - kWide, count = wide ? wideCount : smallCount;
    const long long number = round * each + rank;
    const float t = last == tick ? float(std::fmin(1, (seconds - double(tick) * kEvery) / kFade)) : 1;
    return {text(number - each, count), text(number, count), t * t * (3 - 2 * t)};
}

}  // namespace notes
