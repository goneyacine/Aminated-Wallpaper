#include <cstdio>
#include "../live/prayer.h"
int main() {  // date and times in Alger (UTC+1), rounded to the minute
    const int days[][3] = {{2026, 12, 24}, {2027, 1, 15}, {2027, 3, 21}, {2027, 6, 21}, {2027, 8, 10}, {2027, 10, 5}, {2028, 2, 29}};
    for (auto& d : days) {
        std::printf("%04d-%02d-%02d", d[0], d[1], d[2]);
        for (double t : prayer::times(d[0], d[1], d[2])) { const int m = int(std::lround((t + 1) * 60)); std::printf(" %02d:%02d", m / 60, m % 60); }
        std::puts("");
    }
}
