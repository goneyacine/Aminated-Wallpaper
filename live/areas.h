// Which parts of the screen need which drawing. tiles.py has worked it out beforehand, for every place the wandering eye can be.
#pragma once
#include <d3d11.h>

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <vector>

class Areas {
public:
    using Parts = std::vector<D3D11_RECT>;
    explicit Areas(const std::filesystem::path& file, int w, int h) : w_(w), h_(h) {
        std::ifstream in(file, std::ios::binary);
        char head[12];
        uint32_t n[2];
        if (!in.read(head, 12) || std::memcmp(head, "RDA1", 4)) return;
        std::memcpy(n, head + 4, 8);
        if (n[0] < 1 || n[1] < 1 || n[0] > 480 || n[1] > 270) return;
        std::vector<char> t(size_t(n[0]) * n[1]);
        if (in.read(t.data(), std::streamsize(t.size()))) nx_ = int(n[0]), ny_ = int(n[1]), t_ = std::move(t);
    }
    bool known() const { return !t_.empty(); }  // without the file everything is drawn everywhere
    int at(int x, int y) const { return t_[size_t(std::clamp(y, 0, ny_ - 1)) * size_t(nx_) + size_t(std::clamp(x, 0, nx_ - 1))]; }
    // All tiles for which wanted(x, y) is true, as few rectangles as possible. Together they cover each of them exactly once.
    template <class F> Parts cut(F&& wanted) const {
        Parts all;
        std::vector<char> todo(t_.size());
        for (int y = 0; y < ny_; y++) for (int x = 0; x < nx_; x++) todo[at_(x, y)] = wanted(x, y);
        for (int y = 0; y < ny_; y++) for (int x = 0; x < nx_; x++) {
            if (!todo[at_(x, y)]) continue;
            int x1 = x, y1 = y;
            while (x1 < nx_ && todo[at_(x1, y)]) x1++;
            auto full = [&](int b) { for (int a = x; a < x1; a++) if (!todo[at_(a, b)]) return false; return true; };
            while (y1 < ny_ && full(y1)) std::fill_n(todo.begin() + std::ptrdiff_t(at_(x, y1)), x1 - x, char(0)), y1++;
            all.push_back({right(x), down(y), right(x1), down(y1)});
        }
        return all;
    }

private:
    int w_, h_, nx_ = 0, ny_ = 0;
    std::vector<char> t_;
    size_t at_(int x, int y) const { return size_t(y) * size_t(nx_) + size_t(x); }
    // The tiles are squares of a picture of 1920 x 1080; the last row is cut by its lower edge.
    LONG right(int i) const { return i >= nx_ ? w_ : LONG(int64_t(i) * w_ / nx_); }
    LONG down(int i) const { return i >= ny_ ? h_ : LONG(std::min(int64_t(h_), int64_t(i) * 1920 / nx_ * h_ / 1080)); }
};
