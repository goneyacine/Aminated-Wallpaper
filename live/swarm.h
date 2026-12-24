#pragma once
#include <algorithm>

#include "weather.h"

// Small living things: what kind, how many, where they fly.
struct Swarm {
    enum Kind { Fireflies, Birds, Petals, Dust, Ice, Moths, Kinds };
    int kind = 0, count = 0;
    float strength = 1, near_ = 1, far_ = 10, low = 0, high = 1, size = 0.01f, tone = 0, night = 0;  // night: how active birds still are over a lit city
    // How many of them are out now.
    float awake(const Weather& w, float day) const {
        const float dry = std::clamp(1 - w.rain * 1.6f, 0.f, 1.f) * (1 - std::min(1.f, w.dust)), calm = std::clamp(1.8f - w.wind * 0.75f, 0.f, 1.f), dark = 1 - day;
        switch (kind) {
            case Fireflies: return dark * dry * calm * std::clamp(1 - w.snow * 3, 0.f, 1.f);
            case Birds: return std::max(day, night * dark) * (0.25f + 0.75f * dry) * std::clamp(1.2f - w.storm - 0.8f * w.snow, 0.f, 1.f);
            case Petals: return std::clamp(0.35f + 0.45f * w.wind, 0.f, 1.f);
            case Ice: return std::clamp(1 - w.snow * 1.5f, 0.f, 1.f) * (1 - 0.6f * w.cloud);
            case Moths: return dark * dry * calm;
            default: return 1;
        }
    }
};
